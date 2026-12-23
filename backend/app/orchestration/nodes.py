"""LangGraph workflow nodes orchestrating Requirement, Evidence Verification, and Clarification agents."""

import time
from typing import Any, Callable, Dict

from app.agents.clarification_agent import ClarificationAgent, ClarificationAgentInput
from app.agents.evidence_verification_agent import (
    EvidenceVerificationAgent,
    EvidenceVerificationInput,
)
from app.agents.requirement_agent import RequirementAgent, RequirementAgentInput
from app.llm.adapter import LLMAdapterError
from app.orchestration.state import (
    AgentErrorRecord,
    BriefReadyGraphState,
    RetryMetadata,
)
from app.orchestration.trace import make_trace_entry, utc_now_iso

_evidence_agent = EvidenceVerificationAgent()


def make_requirement_agent_node(
    agent: RequirementAgent,
) -> Callable[[BriefReadyGraphState], Any]:
    """Create the async LangGraph node wrapping RequirementAgent with safe retries & trace."""

    async def requirement_agent_node(state: BriefReadyGraphState) -> Dict[str, Any]:
        started_at = utc_now_iso()
        t0 = time.perf_counter()

        original_text = state.get("original_text", "")
        project_id = state.get("project_id", "unknown")
        trace = list(state.get("agent_execution_trace", []))
        retry_meta = state.get("retry_metadata") or RetryMetadata()
        attempts = dict(retry_meta.attempts_by_node)
        attempt_num = attempts.get("requirement_agent", 0) + 1
        attempts["requirement_agent"] = attempt_num
        next_retry_meta = RetryMetadata(
            max_retries=retry_meta.max_retries,
            attempts_by_node=attempts,
        )

        if not original_text or not original_text.strip():
            err = AgentErrorRecord(
                node="requirement_agent",
                error_code="empty_input",
                message="Project request cannot be empty.",
                retryable=False,
            )
            trace.append(
                make_trace_entry(
                    node="requirement_agent",
                    agent=agent.name,
                    status="failed",
                    started_monotonic=t0,
                    started_at=started_at,
                    attempt=attempt_num,
                    summary="Rejected empty input before calling LLM.",
                    error_code="empty_input",
                )
            )
            return {
                "errors": [err],
                "agent_execution_trace": trace,
                "retry_metadata": next_retry_meta,
                "workflow_status": "failed",
            }

        try:
            output = await agent.run(
                RequirementAgentInput(
                    project_id=project_id,
                    original_text=original_text,
                    project_context=state.get("project_context"),
                    clarification_answers=list(state.get("clarification_answers", [])),
                )
            )
            metadata = output.project_metadata.model_copy(
                update={
                    "project_name": state.get("project_name") or output.project_metadata.project_title,
                    "client_name": state.get("client_name"),
                    "project_context": state.get("project_context"),
                    "analysis_version": state.get("analysis_version", 1),
                }
            )
            trace.append(
                make_trace_entry(
                    node="requirement_agent",
                    agent=agent.name,
                    status="completed",
                    started_monotonic=t0,
                    started_at=started_at,
                    attempt=attempt_num,
                    summary=(
                        f"Extracted {len(output.requirements)} requirement(s) and "
                        f"{len(output.unresolved_information)} unresolved item(s) "
                        f"via {output.model_used}."
                    ),
                )
            )
            return {
                "project_metadata": metadata,
                "requirements": output.requirements,
                "unresolved_information": output.unresolved_information,
                "ambiguities": output.ambiguities,
                "errors": [],
                "agent_execution_trace": trace,
                "retry_metadata": next_retry_meta,
            }
        except LLMAdapterError as exc:
            will_retry = exc.retryable and attempt_num <= retry_meta.max_retries
            err = AgentErrorRecord(
                node="requirement_agent",
                error_code=exc.error_code,
                message=exc.message,
                retryable=exc.retryable,
            )
            trace.append(
                make_trace_entry(
                    node="requirement_agent",
                    agent=agent.name,
                    status="retried" if will_retry else "failed",
                    started_monotonic=t0,
                    started_at=started_at,
                    attempt=attempt_num,
                    summary=(
                        f"Retryable error ({exc.error_code}); scheduling retry."
                        if will_retry
                        else f"Agent failed ({exc.error_code}): {exc.message}"
                    ),
                    error_code=exc.error_code,
                )
            )
            return {
                "errors": [err],
                "agent_execution_trace": trace,
                "retry_metadata": next_retry_meta,
                "workflow_status": "pending" if will_retry else "failed",
            }
        except Exception as exc:
            err = AgentErrorRecord(
                node="requirement_agent",
                error_code="unexpected_agent_error",
                message="Requirement extraction encountered an unexpected error.",
                retryable=False,
            )
            trace.append(
                make_trace_entry(
                    node="requirement_agent",
                    agent=agent.name,
                    status="failed",
                    started_monotonic=t0,
                    started_at=started_at,
                    attempt=attempt_num,
                    summary=f"Unexpected failure ({type(exc).__name__}).",
                    error_code="unexpected_agent_error",
                )
            )
            return {
                "errors": [err],
                "agent_execution_trace": trace,
                "retry_metadata": next_retry_meta,
                "workflow_status": "failed",
            }

    return requirement_agent_node


async def evidence_validation_node(state: BriefReadyGraphState) -> Dict[str, Any]:
    """Deterministic Evidence Verification Agent node (LLM cannot override)."""
    started_at = utc_now_iso()
    t0 = time.perf_counter()
    trace = list(state.get("agent_execution_trace", []))

    extra_evidence_lines = [
        str(a.get("answer", "")).strip()
        for a in state.get("clarification_answers", [])
        if str(a.get("status", "answered")).lower() == "answered"
        and str(a.get("answer", "")).strip()
    ]
    output = await _evidence_agent.run(
        EvidenceVerificationInput(
            original_text=state.get("original_text", ""),
            extra_evidence_text="\n".join(extra_evidence_lines),
            requirements=list(state.get("requirements", [])),
        )
    )

    has_warnings = bool(output.rejected_requirements or output.contradictions)
    trace.append(
        make_trace_entry(
            node="evidence_validation",
            agent=_evidence_agent.name,
            status="warning" if has_warnings else "completed",
            started_monotonic=t0,
            started_at=started_at,
            summary=(
                f"Verified {len(output.requirements)} req(s), rejected "
                f"{len(output.rejected_requirements)}, downgraded "
                f"{output.verification_summary.get('downgraded_count', 0)}, "
                f"contradictions={len(output.contradictions)}."
            ),
        )
    )
    return {
        "requirements": output.requirements,
        "rejected_requirements": output.rejected_requirements,
        "evidence_records": output.evidence_records,
        "validation_results": output.validation_results,
        "contradictions": output.contradictions,
        "verification_summary": output.verification_summary,
        "agent_execution_trace": trace,
    }


def make_clarification_agent_node(
    agent: ClarificationAgent,
) -> Callable[[BriefReadyGraphState], Any]:
    """Create the async LangGraph node wrapping ClarificationAgent prototype."""

    async def clarification_agent_node(state: BriefReadyGraphState) -> Dict[str, Any]:
        started_at = utc_now_iso()
        t0 = time.perf_counter()
        trace = list(state.get("agent_execution_trace", []))

        output = await agent.run(
            ClarificationAgentInput(
                original_text=state.get("original_text", ""),
                requirements=list(state.get("requirements", [])),
                unresolved_information=list(state.get("unresolved_information", [])),
                ambiguities=list(state.get("ambiguities", [])),
                contradictions=list(state.get("contradictions", [])),
            )
        )

        status = "warning" if output.warning else "completed"
        summary = (
            f"Generated {len(output.questions)} question(s) (mode={output.mode})."
            if not output.warning
            else output.warning
        )
        trace.append(
            make_trace_entry(
                node="clarification_agent",
                agent=agent.name,
                status=status,
                started_monotonic=t0,
                started_at=started_at,
                summary=summary,
            )
        )
        return {
            "clarification_questions": output.questions,
            "clarification_mode": output.mode,
            "agent_execution_trace": trace,
        }

    return clarification_agent_node


def _assemble_preliminary_brief(state: BriefReadyGraphState):
    """Deterministically build a preliminary ProjectBrief strictly from verified agent state."""
    from app.orchestration.state import AgentRequirementClassification
    from app.schemas.brief import ProjectBrief, TBC
    from app.schemas.requirement import ApprovalStatus

    reqs = state.get("requirements", [])
    rejected = state.get("rejected_requirements", [])
    unresolved = state.get("unresolved_information", [])
    contradictions = state.get("contradictions", [])
    questions = state.get("clarification_questions", [])
    meta = state.get("project_metadata")

    title = (
        state.get("project_name")
        or (meta.project_title if meta else None)
        or TBC
    )
    confirmed = [r for r in reqs if r.classification == AgentRequirementClassification.CONFIRMED]
    inferred = [r for r in reqs if r.classification == AgentRequirementClassification.INFERRED]
    unclear = [r for r in reqs if r.classification == AgentRequirementClassification.UNCLEAR]
    conditional = [r for r in reqs if r.classification == AgentRequirementClassification.CONDITIONAL]
    deferred = [r for r in reqs if r.classification == AgentRequirementClassification.DEFERRED]

    objectives = [r.requirement for r in confirmed if r.category == "project_objective"]
    functional = [r.requirement for r in confirmed if r.category in ("functional", "user_role", "integration")]
    non_functional = [r.requirement for r in confirmed if r.category == "non_functional"]
    constraints = [r.requirement for r in confirmed if r.category == "technical_constraint"]
    deliverables = [r.requirement for r in confirmed if r.category == "deliverable"]
    dependencies = [r.requirement for r in confirmed if r.category == "dependency"]

    timeline_items = [r.source_quote or r.requirement for r in confirmed if r.category == "timeline"]
    budget_items = [r.source_quote or r.requirement for r in confirmed if r.category == "budget"]
    timeline = timeline_items[0] if timeline_items else TBC
    budget = budget_items[0] if budget_items else TBC

    risks = [
        *[f"Conflict — {c.topic}: {c.explanation}" for c in contradictions],
        *[f"Rejected unsupported claim: {r.requirement}" for r in rejected],
    ]
    assumptions = [
        *[f"Inferred (needs approval): {r.requirement}" for r in inferred],
        *[f"Conditional (not committed): {r.requirement}" for r in conditional],
        *[f"Deferred / future phase: {r.requirement}" for r in deferred],
    ]
    summary_text = (
        f"PRELIMINARY / REQUIRES HUMAN REVIEW — Extracted {len(confirmed)} confirmed, "
        f"{len(inferred)} inferred, {len(unclear)} unclear, {len(conditional)} conditional, "
        f"and {len(deferred)} deferred requirement(s), with {len(contradictions)} conflict(s) "
        f"and {len(unresolved)} unresolved gap(s)."
    )

    has_open_items = bool(unclear or unresolved or contradictions or any(q.status.value == "open" for q in questions))
    approval_status = (
        ApprovalStatus.AWAITING_CLARIFICATION
        if has_open_items
        else ApprovalStatus.AWAITING_APPROVAL
    )

    return (
        ProjectBrief(
            title=title,
            executive_summary=summary_text,
            overview=summary_text,
            business_objective=objectives[0] if objectives else TBC,
            objectives=objectives,
            target_audience=TBC,
            confirmed_scope=(
                f"{len(confirmed)} verified requirement(s) grounded in source evidence. "
                "Conditional, deferred, inferred, and unclear items require human confirmation."
            ),
            scope=f"{len(confirmed)} verified requirement(s); unresolved items marked To be confirmed.",
            confirmed_requirements=[r.requirement for r in confirmed],
            functional_requirements=functional,
            non_functional_requirements=non_functional,
            unclear_requirements_list=[f"{r.requirement} — \"{r.source_quote}\"" for r in unclear],
            missing_information_list=[f"{u.field}: {u.reason}" for u in unresolved],
            features=functional,
            deliverables=deliverables,
            assumptions_and_exclusions=assumptions,
            constraints=constraints,
            timeline=timeline,
            budget=budget,
            responsibilities=[],
            dependencies=dependencies,
            risks=risks,
            acceptance_criteria=[],
            open_questions=[q.question for q in questions],
            items_requiring_confirmation=[
                *[f"Conflict — {c.topic}: {c.resolution_question}" for c in contradictions],
                *[f"Clarify: {r.requirement}" for r in unclear],
                *[f"Missing — {u.field}: {u.reason}" for u in unresolved],
                *[f"Conditional/deferred: {r.requirement}" for r in [*conditional, *deferred]],
            ],
            approval_status=approval_status,
        ),
        approval_status,
    )


def structured_result_node(state: BriefReadyGraphState) -> Dict[str, Any]:
    """Finalize preliminary brief, approval status, and trace without calling an LLM."""
    started_at = utc_now_iso()
    t0 = time.perf_counter()
    trace = list(state.get("agent_execution_trace", []))
    errors = state.get("errors", [])
    final_status = "failed" if errors else "completed"

    preliminary_brief = None
    approval_status = state.get("approval_status")
    if final_status == "completed":
        preliminary_brief, approval_status = _assemble_preliminary_brief(state)

    trace.append(
        make_trace_entry(
            node="structured_result",
            agent="orchestrator",
            status=final_status,
            started_monotonic=t0,
            started_at=started_at,
            summary=(
                f"Workflow completed: {len(state.get('requirements', []))} validated req(s), "
                f"{len(state.get('contradictions', []))} conflict(s), "
                f"{len(state.get('clarification_questions', []))} question(s), preliminary brief ready."
                if final_status == "completed"
                else f"Workflow ended with error: {errors[-1].error_code}"
            ),
        )
    )
    return {
        "workflow_status": final_status,
        "preliminary_brief": preliminary_brief,
        "approval_status": approval_status,
        "agent_execution_trace": trace,
    }
