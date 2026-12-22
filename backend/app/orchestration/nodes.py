"""LangGraph workflow nodes reusing existing deterministic BriefReady validators."""

import re
import time
from typing import Any, Callable, Dict, List, Set

from app.agents.requirement_agent import RequirementAgent, RequirementAgentInput
from app.llm.adapter import LLMAdapterError
from app.orchestration.state import (
    AgentErrorRecord,
    AgentRequirementClassification,
    AgentRequirementItem,
    BriefReadyGraphState,
    EvidenceRecord,
    QualitativeConfidence,
    RetryMetadata,
    ValidationResultRecord,
)
from app.orchestration.trace import make_trace_entry, utc_now_iso
from app.schemas.requirement import Classification, RequirementPolarity
from app.validators.evidence_validator import validate_source_phrase
from app.validators.response_validator import _dedupe_key
from app.validators.semantic_validator import verify_semantic_consistency

DEFERRED_PATTERN = re.compile(
    r"\b(phase\s*(?:2|two|ii)|v2|version\s*2|later|future\s+(?:release|phase|version)|"
    r"in\s+the\s+future|not\s+necessary\s+initially|defer(?:red)?|post[\s-]launch)\b",
    re.IGNORECASE,
)

MONETARY_PATTERN = re.compile(
    r"(?:\$|€|£|₹|USD|INR|EUR|GBP|\d+\s*(?:k|thousand|lakh|crore)\b)",
    re.IGNORECASE,
)

TIMELINE_CONCRETE_PATTERN = re.compile(
    r"\b(?:\d+|january|february|march|april|may|june|july|august|september|october|november|december|q[1-4]|week|month|year|day)\b",
    re.IGNORECASE,
)


def make_requirement_agent_node(agent: RequirementAgent) -> Callable[[BriefReadyGraphState], Any]:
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

        # Input validation guard inside node (never invokes LLM on blank text)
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
                "errors": [],  # clear transient error on retry success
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


def evidence_validation_node(state: BriefReadyGraphState) -> Dict[str, Any]:
    """
    Deterministic validation node reusing existing:
    - `evidence_validator.validate_source_phrase`
    - `semantic_validator.verify_semantic_consistency`
    - `response_validator._dedupe_key`

    The LLM can NEVER override a deterministic rejection or downgrade.
    """
    started_at = utc_now_iso()
    t0 = time.perf_counter()

    original_text = state.get("original_text", "")
    raw_items: List[AgentRequirementItem] = list(state.get("requirements", []))
    trace = list(state.get("agent_execution_trace", []))

    validated: List[AgentRequirementItem] = []
    rejected: List[AgentRequirementItem] = []
    evidence_records: List[EvidenceRecord] = []
    validation_results: List[ValidationResultRecord] = []
    seen_keys: Set[str] = set()

    for item in raw_items:
        reasons: List[str] = []
        orig_cls = item.classification

        # 1. Duplicate requirement detection
        dedupe = _dedupe_key(item.requirement)
        if dedupe in seen_keys:
            validation_results.append(
                ValidationResultRecord(
                    requirement_id=item.id,
                    original_classification=orig_cls,
                    final_classification=orig_cls,
                    passed=False,
                    action="deduplicated",
                    reasons=[f"Duplicate of an already extracted requirement: '{item.requirement}'."],
                )
            )
            continue

        # 2. Verbatim quote check (LLM cannot confirm without a verified quote)
        match = validate_source_phrase(original_text, item.source_quote)
        evidence_records.append(
            EvidenceRecord(
                requirement_id=item.id,
                attempted_quote=item.source_quote,
                verified_quote=match.matched_phrase if match.is_valid else None,
                start=match.start if match.is_valid else None,
                end=match.end if match.is_valid else None,
                is_valid=match.is_valid,
                reason=match.reason,
                validator="evidence_validator",
            )
        )

        if not match.is_valid or match.matched_phrase is None:
            rejected_item = item.model_copy(
                update={
                    "classification": AgentRequirementClassification.UNCLEAR,
                    "confidence_label": QualitativeConfidence.REJECTED_EVIDENCE,
                    "validation_status": "rejected_invalid_evidence",
                    "validation_reason": match.reason,
                    "source_start": None,
                    "source_end": None,
                }
            )
            rejected.append(rejected_item)
            validation_results.append(
                ValidationResultRecord(
                    requirement_id=item.id,
                    original_classification=orig_cls,
                    final_classification=orig_cls,
                    passed=False,
                    action="rejected",
                    reasons=[match.reason],
                )
            )
            continue

        # 3. Map into existing semantic_validator Classification for shared checks
        proposed_cls = (
            Classification.CONFIRMED
            if orig_cls == AgentRequirementClassification.CONFIRMED
            else Classification.UNCLEAR
        )
        sem = verify_semantic_consistency(
            original_request=original_text,
            requirement_text=item.requirement,
            source_phrase=match.matched_phrase,
            start=match.start,
            end=match.end,
            proposed_classification=proposed_cls,
            proposed_polarity=item.polarity,
        )

        final_cls = orig_cls
        final_polarity = sem.final_polarity
        is_cond = item.is_conditional
        is_def = item.is_deferred
        action = "accepted"
        validation_status = "verified_verbatim_and_semantic"
        conf_label = item.confidence_label

        # Enforce deferred preservation
        if DEFERRED_PATTERN.search(match.matched_phrase) or is_def:
            is_def = True
            if final_cls == AgentRequirementClassification.CONFIRMED:
                final_cls = AgentRequirementClassification.DEFERRED
                action = "downgraded"
                reasons.append("Deferred/future-phase phrasing detected; downgraded from CONFIRMED to DEFERRED.")
            conf_label = QualitativeConfidence.CONDITIONAL_SCOPE

        # Enforce conditional/negation/vague semantic downgrades
        if sem.downgraded:
            action = "downgraded"
            if sem.final_polarity == RequirementPolarity.CONDITIONAL:
                is_cond = True
                if not is_def:
                    final_cls = AgentRequirementClassification.CONDITIONAL
                conf_label = QualitativeConfidence.CONDITIONAL_SCOPE
            else:
                final_cls = AgentRequirementClassification.UNCLEAR
                conf_label = QualitativeConfidence.NEEDS_CLARIFICATION
            if sem.semantic_note:
                reasons.append(sem.semantic_note)
            validation_status = sem.validation_status

        # Guard: budget/timeline MUST have concrete numbers/dates to be CONFIRMED
        if (
            final_cls == AgentRequirementClassification.CONFIRMED
            and item.category == "budget"
            and not MONETARY_PATTERN.search(match.matched_phrase)
        ):
            final_cls = AgentRequirementClassification.UNCLEAR
            conf_label = QualitativeConfidence.NEEDS_CLARIFICATION
            action = "downgraded"
            validation_status = "downgraded_ungrounded_budget"
            reasons.append("Budget quote contains no concrete monetary figure; downgraded to UNCLEAR.")

        if (
            final_cls == AgentRequirementClassification.CONFIRMED
            and item.category == "timeline"
            and not TIMELINE_CONCRETE_PATTERN.search(match.matched_phrase)
        ):
            final_cls = AgentRequirementClassification.UNCLEAR
            conf_label = QualitativeConfidence.NEEDS_CLARIFICATION
            action = "downgraded"
            validation_status = "downgraded_ungrounded_timeline"
            reasons.append("Timeline quote contains no concrete date or duration; downgraded to UNCLEAR.")

        if action == "accepted":
            if final_cls == AgentRequirementClassification.CONFIRMED:
                conf_label = QualitativeConfidence.STRONG_EVIDENCE
            elif final_cls in (
                AgentRequirementClassification.CONDITIONAL,
                AgentRequirementClassification.DEFERRED,
            ):
                conf_label = QualitativeConfidence.CONDITIONAL_SCOPE
            elif final_cls == AgentRequirementClassification.INFERRED:
                conf_label = QualitativeConfidence.INSUFFICIENT_INFORMATION
            else:
                conf_label = QualitativeConfidence.NEEDS_CLARIFICATION

        seen_keys.add(dedupe)
        validated.append(
            item.model_copy(
                update={
                    "classification": final_cls,
                    "source_quote": match.matched_phrase,
                    "source_start": match.start,
                    "source_end": match.end,
                    "polarity": final_polarity,
                    "confidence_label": conf_label,
                    "validation_status": validation_status,
                    "validation_reason": "; ".join(reasons) if reasons else match.reason,
                    "is_conditional": is_cond,
                    "is_deferred": is_def,
                }
            )
        )
        validation_results.append(
            ValidationResultRecord(
                requirement_id=item.id,
                original_classification=orig_cls,
                final_classification=final_cls,
                passed=True,
                action=action,
                reasons=reasons or [match.reason],
            )
        )

    status = "warning" if rejected else "completed"
    trace.append(
        make_trace_entry(
            node="evidence_validation",
            agent="deterministic_evidence_validator",
            status=status,
            started_monotonic=t0,
            started_at=started_at,
            summary=(
                f"Verified {len(validated)} requirement(s), rejected {len(rejected)} "
                f"invalid quote(s), checked {len(evidence_records)} evidence record(s)."
            ),
        )
    )

    return {
        "requirements": validated,
        "rejected_requirements": rejected,
        "evidence_records": evidence_records,
        "validation_results": validation_results,
        "agent_execution_trace": trace,
    }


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
                "Workflow completed with validated requirement output."
                if final_status == "completed"
                else f"Workflow ended with error: {errors[-1].error_code}"
            ),
        )
    )
    return {
        "workflow_status": final_status,
        "agent_execution_trace": trace,
    }
