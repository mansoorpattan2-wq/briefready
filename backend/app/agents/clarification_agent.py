"""Clarification Agent prototype for BriefReady 2.5 (Stage 2).

Generates concise, prioritized, non-duplicative client clarification questions
strictly from verified gaps, ambiguities, conditional/deferred items, and
detected contradictions. Never invents answers or touches confirmed scope.
"""

import re
from typing import Dict, List, Optional, Set, Tuple

from pydantic import BaseModel, Field

from app.agents.base_agent import BaseAgent
from app.llm.adapter import LLMAdapterError, StructuredLLMAdapter
from app.orchestration.state import (
    AgentRequirementClassification,
    AgentRequirementItem,
    UnresolvedInformationItem,
)
from app.schemas.requirement import (
    ClarificationQuestion,
    Contradiction,
    Priority,
    QuestionStatus,
)

CLARIFICATION_AGENT_SYSTEM_PROMPT = """You are the BriefReady Clarification Agent.

Your sole responsibility is to draft concise, polite, high-impact questions for the client based strictly on the verified gaps, unclear/conditional/deferred requirements, ambiguities, and contradictions supplied to you.

RULES:
1. Ask questions ONLY about real gaps provided in the input — never invent unrelated features or generic boilerplate checklists.
2. Always include a CRITICAL question resolving each supplied contradiction.
3. Prioritize by delivery impact: `critical`, `important`, or `optional`.
4. Avoid duplicate or overlapping questions.
5. Link each question to its exact `related_requirement_id` (e.g., `REQ-02`, `UNR-01`, `CON-01`) when applicable.
6. Provide 2-4 concise `suggested_options` when helpful, and state concrete `impact_if_unanswered`.
7. Never claim a question is answered. Return ONLY data conforming to the requested schema.
"""

PRIORITY_ORDER: Dict[Priority, int] = {
    Priority.CRITICAL: 0,
    Priority.IMPORTANT: 1,
    Priority.OPTIONAL: 2,
}


class ClarificationAgentInput(BaseModel):
    """Typed input for ClarificationAgent."""

    original_text: str
    requirements: List[AgentRequirementItem] = Field(default_factory=list)
    unresolved_information: List[UnresolvedInformationItem] = Field(default_factory=list)
    ambiguities: List[str] = Field(default_factory=list)
    contradictions: List[Contradiction] = Field(default_factory=list)


class RawClarificationQuestion(BaseModel):
    question: str
    priority: Priority = Priority.IMPORTANT
    related_requirement_id: Optional[str] = None
    reason: str
    suggested_options: List[str] = Field(default_factory=list)
    impact_if_unanswered: str = (
        "May lead to assumptions, rework, or scope drift during implementation."
    )


class RawClarificationPayload(BaseModel):
    questions: List[RawClarificationQuestion] = Field(default_factory=list)


class ClarificationAgentOutput(BaseModel):
    """Typed output owned exclusively by ClarificationAgent."""

    questions: List[ClarificationQuestion] = Field(default_factory=list)
    mode: str = Field(
        description="llm_generated | skipped_no_gaps | deterministic_fallback"
    )
    model_used: Optional[str] = None
    warning: Optional[str] = None


def _q_key(text: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9\s]", "", text.lower()).split())


def _normalize_question_list(
    raw_questions: List[RawClarificationQuestion],
    valid_ids: Set[str],
    contradictions: List[Contradiction],
) -> List[ClarificationQuestion]:
    seen: Set[str] = set()
    items: List[ClarificationQuestion] = []

    for q in raw_questions:
        q_text = (q.question or "").strip()
        if not q_text:
            continue
        if not q_text.endswith("?"):
            q_text = f"{q_text}?"
        key = _q_key(q_text)
        if key in seen:
            continue
        seen.add(key)

        rel = (
            q.related_requirement_id.strip()
            if q.related_requirement_id and q.related_requirement_id.strip() in valid_ids
            else None
        )
        priority = q.priority if isinstance(q.priority, Priority) else Priority.IMPORTANT
        items.append(
            ClarificationQuestion(
                id="",
                question=q_text,
                priority=priority,
                related_requirement_id=rel,
                reason=(q.reason or "Clarifies scope before implementation.").strip(),
                suggested_options=[o.strip() for o in q.suggested_options if o and o.strip()][:5],
                impact_if_unanswered=(
                    (q.impact_if_unanswered or "").strip()
                    or "May cause rework or misunderstood scope."
                ),
                status=QuestionStatus.OPEN,
            )
        )

    # Guarantee every contradiction has a CRITICAL resolution question
    covered_ids = {i.related_requirement_id for i in items if i.related_requirement_id}
    for con in contradictions:
        if con.id in covered_ids:
            continue
        q_text = con.resolution_question.strip()
        if not q_text.endswith("?"):
            q_text = f"{q_text}?"
        key = _q_key(q_text)
        if key in seen:
            continue
        seen.add(key)
        items.append(
            ClarificationQuestion(
                id="",
                question=q_text,
                priority=Priority.CRITICAL,
                related_requirement_id=con.id,
                reason=f"Resolves conflicting instructions on '{con.topic}'.",
                suggested_options=[],
                impact_if_unanswered="Building against the wrong conflicting statement causes major rework.",
                status=QuestionStatus.OPEN,
            )
        )

    items.sort(key=lambda q: PRIORITY_ORDER.get(q.priority, 1))
    return [
        q.model_copy(update={"id": f"Q-{idx:02d}"})
        for idx, q in enumerate(items, start=1)
    ]


def _build_deterministic_fallback_questions(
    payload: ClarificationAgentInput,
    valid_ids: Set[str],
) -> List[ClarificationQuestion]:
    """Generate honest gap-derived questions if the LLM is unavailable."""
    raw: List[RawClarificationQuestion] = []

    for con in payload.contradictions:
        raw.append(
            RawClarificationQuestion(
                question=con.resolution_question,
                priority=Priority.CRITICAL,
                related_requirement_id=con.id,
                reason=f"Conflicting client statements detected on '{con.topic}'.",
                impact_if_unanswered="Cannot safely proceed while instructions conflict.",
            )
        )

    for req in payload.requirements:
        if req.classification == AgentRequirementClassification.UNCLEAR:
            raw.append(
                RawClarificationQuestion(
                    question=f"Can you clarify specific expectations for: {req.requirement}",
                    priority=Priority.IMPORTANT,
                    related_requirement_id=req.id,
                    reason=req.validation_reason or "Requirement wording is ambiguous.",
                )
            )
        elif req.classification in (
            AgentRequirementClassification.CONDITIONAL,
            AgentRequirementClassification.DEFERRED,
        ):
            raw.append(
                RawClarificationQuestion(
                    question=f"Should '{req.requirement}' be included in the initial release or deferred?",
                    priority=Priority.IMPORTANT,
                    related_requirement_id=req.id,
                    reason="Prevents conditional or future ideas from leaking into initial scope.",
                    suggested_options=["Include in initial release", "Defer to phase two"],
                )
            )

    for u in payload.unresolved_information:
        prio = Priority.CRITICAL if u.priority == "critical" else (
            Priority.OPTIONAL if u.priority == "optional" else Priority.IMPORTANT
        )
        raw.append(
            RawClarificationQuestion(
                question=f"Please confirm details for {u.field.replace('_', ' ')}",
                priority=prio,
                related_requirement_id=u.id,
                reason=u.reason,
            )
        )

    return _normalize_question_list(raw, valid_ids, payload.contradictions)


def _build_user_prompt(payload: ClarificationAgentInput) -> str:
    open_reqs = [
        r for r in payload.requirements
        if r.classification != AgentRequirementClassification.CONFIRMED
    ]
    lines = ["VERIFIED ITEMS NEEDING CLARIFICATION:"]
    if open_reqs:
        for r in open_reqs:
            lines.append(
                f"- [{r.id}] ({r.classification.value}, category={r.category}) "
                f"{r.requirement} | quote={r.source_quote!r}"
            )
    else:
        lines.append("- None")

    lines.append("\nUNRESOLVED / MISSING INFORMATION:")
    if payload.unresolved_information:
        for u in payload.unresolved_information:
            lines.append(f"- [{u.id}] ({u.priority}) {u.field}: {u.reason}")
    else:
        lines.append("- None")

    lines.append("\nDETECTED CONTRADICTIONS:")
    if payload.contradictions:
        for c in payload.contradictions:
            lines.append(
                f"- [{c.id}] {c.topic}: A={c.statement_a!r} vs B={c.statement_b!r}"
            )
    else:
        lines.append("- None")

    if payload.ambiguities:
        lines.append("\nADDITIONAL AMBIGUITIES:")
        for amb in payload.ambiguities:
            lines.append(f"- {amb}")

    return "\n".join(lines)


class ClarificationAgent(
    BaseAgent[ClarificationAgentInput, ClarificationAgentOutput]
):
    """Prototype Clarification Agent turning verified gaps into prioritized client questions."""

    def __init__(self, llm_adapter: StructuredLLMAdapter) -> None:
        self._llm = llm_adapter

    @property
    def name(self) -> str:
        return "clarification_agent"

    async def run(self, payload: ClarificationAgentInput) -> ClarificationAgentOutput:
        open_reqs = [
            r for r in payload.requirements
            if r.classification != AgentRequirementClassification.CONFIRMED
        ]
        has_gaps = bool(
            open_reqs
            or payload.unresolved_information
            or payload.ambiguities
            or payload.contradictions
        )

        # Skip LLM call entirely when there is nothing to clarify (saves cost & latency)
        if not has_gaps:
            return ClarificationAgentOutput(questions=[], mode="skipped_no_gaps")

        valid_ids: Set[str] = (
            {r.id for r in payload.requirements}
            | {u.id for u in payload.unresolved_information}
            | {c.id for c in payload.contradictions}
        )

        try:
            raw_tuple: Tuple[RawClarificationPayload, str] = (
                await self._llm.generate_structured(
                    system_instruction=CLARIFICATION_AGENT_SYSTEM_PROMPT,
                    user_prompt=_build_user_prompt(payload),
                    response_schema=RawClarificationPayload,
                    temperature=0.0,
                )
            )
            raw_payload, model_used = raw_tuple
            questions = _normalize_question_list(
                raw_payload.questions, valid_ids, payload.contradictions
            )
            return ClarificationAgentOutput(
                questions=questions,
                mode="llm_generated",
                model_used=model_used,
            )
        except (LLMAdapterError, Exception) as exc:
            fallback_questions = _build_deterministic_fallback_questions(
                payload, valid_ids
            )
            reason = exc.message if isinstance(exc, LLMAdapterError) else type(exc).__name__
            return ClarificationAgentOutput(
                questions=fallback_questions,
                mode="deterministic_fallback",
                warning=(
                    f"Clarification Agent LLM call unavailable ({reason}); "
                    "generated deterministic questions directly from verified gaps."
                ),
            )
