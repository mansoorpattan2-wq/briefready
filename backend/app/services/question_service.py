"""Question normalization, contradiction linking, deduplication, and priority sorting."""

import re
from typing import Dict, List, Optional, Set, Tuple

from app.schemas.analysis import RawQuestionItem
from app.schemas.requirement import (
    ClarificationQuestion,
    Contradiction,
    MissingInformation,
    Priority,
    QuestionStatus,
    Requirement,
)

PRIORITY_ORDER: Dict[Priority, int] = {
    Priority.CRITICAL: 0,
    Priority.IMPORTANT: 1,
    Priority.OPTIONAL: 2,
}


def _question_key(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", "", text.lower())
    return " ".join(cleaned.split())


def normalize_questions(
    raw_questions: List[RawQuestionItem],
    confirmed: List[Requirement],
    unclear: List[Requirement],
    missing: List[MissingInformation],
    contradictions: Optional[List[Contradiction]] = None,
) -> Tuple[List[ClarificationQuestion], List[str]]:
    """
    Deduplicate, validate ID references, ensure contradictions have resolution questions,
    preserve suggested answer options and impact notes, and sort deterministically by priority.
    """
    warnings: List[str] = []
    contradiction_list = contradictions or []

    valid_ids: Set[str] = (
        {r.id for r in confirmed}
        | {r.id for r in unclear}
        | {m.id for m in missing}
        | {c.id for c in contradiction_list}
    )

    seen_keys: Set[str] = set()
    normalized: List[ClarificationQuestion] = []

    for item in raw_questions:
        q_text = (item.question or "").strip()
        if not q_text:
            continue
        if not q_text.endswith("?"):
            q_text = f"{q_text}?"

        key = _question_key(q_text)
        if key in seen_keys:
            warnings.append(f"Removed duplicate clarification question: '{q_text}'.")
            continue

        seen_keys.add(key)
        related_id: Optional[str] = (
            item.related_requirement_id.strip()
            if item.related_requirement_id and item.related_requirement_id.strip() in valid_ids
            else None
        )

        priority = item.priority if isinstance(item.priority, Priority) else Priority.IMPORTANT
        options = [opt.strip() for opt in (item.suggested_options or []) if opt and opt.strip()][:5]
        impact = (
            (item.impact_if_unanswered or "").strip()
            or "May lead to assumptions, rework, or scope drift during implementation."
        )

        normalized.append(
            ClarificationQuestion(
                id="",
                question=q_text,
                priority=priority,
                related_requirement_id=related_id,
                reason=(item.reason or "Clarifies project scope or expectations.").strip(),
                suggested_options=options,
                impact_if_unanswered=impact,
                status=QuestionStatus.OPEN,
            )
        )

    # Guarantee every verified contradiction produces a CRITICAL question
    covered_con_ids = {q.related_requirement_id for q in normalized if q.related_requirement_id}
    for con in contradiction_list:
        if con.id in covered_con_ids:
            continue
        q_text = con.resolution_question.strip()
        if not q_text.endswith("?"):
            q_text = f"{q_text}?"
        key = _question_key(q_text)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        normalized.append(
            ClarificationQuestion(
                id="",
                question=q_text,
                priority=Priority.CRITICAL,
                related_requirement_id=con.id,
                reason=f"Resolves conflicting instructions on '{con.topic}'.",
                suggested_options=[],
                impact_if_unanswered="Building on the wrong conflicting instruction can require major rework.",
                status=QuestionStatus.OPEN,
            )
        )

    normalized.sort(key=lambda q: PRIORITY_ORDER.get(q.priority, 1))

    final_questions: List[ClarificationQuestion] = []
    for idx, q in enumerate(normalized, start=1):
        final_questions.append(
            ClarificationQuestion(
                id=f"Q-{idx:02d}",
                question=q.question,
                priority=q.priority,
                related_requirement_id=q.related_requirement_id,
                reason=q.reason,
                suggested_options=q.suggested_options,
                impact_if_unanswered=q.impact_if_unanswered,
                status=q.status,
                client_answer=q.client_answer,
            )
        )

    return final_questions, warnings
