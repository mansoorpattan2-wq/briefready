"""Conditional routing functions for BriefReady 2.5 LangGraph workflows."""

from typing import Literal

from app.orchestration.state import BriefReadyGraphState


def route_after_requirement_agent(
    state: BriefReadyGraphState,
) -> Literal["requirement_agent", "evidence_validation", "structured_result"]:
    """
    Decide next node after Requirement Agent runs:
    - Retry Requirement Agent if the last error is retryable and retries remain.
    - Short-circuit to structured_result if a non-retryable error occurred.
    - Otherwise proceed to deterministic Evidence Validation.
    """
    errors = state.get("errors", [])
    retry_meta = state.get("retry_metadata")
    attempts = (
        retry_meta.attempts_by_node.get("requirement_agent", 0)
        if retry_meta
        else 0
    )
    max_retries = retry_meta.max_retries if retry_meta else 0

    if errors:
        last = errors[-1]
        if last.node == "requirement_agent" and last.retryable and attempts <= max_retries:
            return "requirement_agent"
        return "structured_result"

    return "evidence_validation"
