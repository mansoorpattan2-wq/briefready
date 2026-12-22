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
                )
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
                "project_metadata": output.project_metadata,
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

    output = await _evidence_agent.run(
        EvidenceVerificationInput(
            original_text=state.get("original_text", ""),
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


def structured_result_node(state: BriefReadyGraphState) -> Dict[str, Any]:
    """Finalize workflow status cleanly without calling an LLM."""
    started_at = utc_now_iso()
    t0 = time.perf_counter()
    trace = list(state.get("agent_execution_trace", []))
    errors = state.get("errors", [])
    final_status = "failed" if errors else "completed"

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
                f"{len(state.get('clarification_questions', []))} question(s)."
                if final_status == "completed"
                else f"Workflow ended with error: {errors[-1].error_code}"
            ),
        )
    )
    return {
        "workflow_status": final_status,
        "agent_execution_trace": trace,
    }
