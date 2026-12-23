"""Deterministic Evidence Verification Agent for BriefReady 2.5 (Stage 2).

Purely deterministic authority — the LLM can NEVER override a rejection,
downgrade, deduplication, or contradiction detected by this agent.
"""

import re
from typing import Dict, List, Set

from pydantic import BaseModel, Field

from app.agents.base_agent import BaseAgent
from app.orchestration.state import (
    AgentRequirementClassification,
    AgentRequirementItem,
    EvidenceRecord,
    QualitativeConfidence,
    ValidationResultRecord,
)
from app.schemas.requirement import (
    Classification,
    Contradiction,
    RequirementPolarity,
)
from app.validators.contradiction_validator import verify_and_detect_contradictions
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


class EvidenceVerificationInput(BaseModel):
    """Typed input for EvidenceVerificationAgent."""

    original_text: str
    extra_evidence_text: str = ""
    requirements: List[AgentRequirementItem] = Field(default_factory=list)


class EvidenceVerificationOutput(BaseModel):
    """Typed output owned exclusively by EvidenceVerificationAgent."""

    requirements: List[AgentRequirementItem] = Field(default_factory=list)
    rejected_requirements: List[AgentRequirementItem] = Field(default_factory=list)
    evidence_records: List[EvidenceRecord] = Field(default_factory=list)
    validation_results: List[ValidationResultRecord] = Field(default_factory=list)
    contradictions: List[Contradiction] = Field(default_factory=list)
    verification_summary: Dict[str, int] = Field(default_factory=dict)


class EvidenceVerificationAgent(
    BaseAgent[EvidenceVerificationInput, EvidenceVerificationOutput]
):
    """
    Independently verifies requirement provenance, semantic consistency,
    deferred/conditional/negation polarity, budget/timeline grounding, duplicates,
    and deterministic cross-clause contradictions.
    """

    @property
    def name(self) -> str:
        return "evidence_verification_agent"

    async def run(
        self, payload: EvidenceVerificationInput
    ) -> EvidenceVerificationOutput:
        original_text = payload.original_text
        raw_items = payload.requirements

        validated: List[AgentRequirementItem] = []
        rejected: List[AgentRequirementItem] = []
        evidence_records: List[EvidenceRecord] = []
        validation_results: List[ValidationResultRecord] = []
        seen_keys: Set[str] = set()

        for item in raw_items:
            reasons: List[str] = []
            orig_cls = item.classification

            # 1. Duplicate detection
            dedupe = _dedupe_key(item.requirement)
            if dedupe in seen_keys:
                validation_results.append(
                    ValidationResultRecord(
                        requirement_id=item.id,
                        original_classification=orig_cls,
                        final_classification=orig_cls,
                        passed=False,
                        action="deduplicated",
                        reasons=[
                            f"Duplicate of an already extracted requirement: '{item.requirement}'."
                        ],
                    )
                )
                continue

            # 2. Verbatim quote check (always prefers original request; allows explicit client answers on re-analysis)
            match = validate_source_phrase(original_text, item.source_quote)
            in_original = True
            if not match.is_valid and payload.extra_evidence_text.strip():
                answer_match = validate_source_phrase(payload.extra_evidence_text, item.source_quote)
                if answer_match.is_valid:
                    match = answer_match
                    in_original = False
            evidence_records.append(
                EvidenceRecord(
                    requirement_id=item.id,
                    attempted_quote=item.source_quote,
                    verified_quote=match.matched_phrase if match.is_valid else None,
                    start=match.start if (match.is_valid and in_original) else None,
                    end=match.end if (match.is_valid and in_original) else None,
                    is_valid=match.is_valid,
                    reason=(
                        match.reason
                        if in_original
                        else f"Verified from explicit client clarification answer: {match.reason}"
                    ),
                    validator="evidence_validator",
                )
            )

            if not match.is_valid or match.matched_phrase is None:
                rejected.append(
                    item.model_copy(
                        update={
                            "classification": AgentRequirementClassification.UNCLEAR,
                            "confidence_label": QualitativeConfidence.REJECTED_EVIDENCE,
                            "validation_status": "rejected_invalid_evidence",
                            "validation_reason": match.reason,
                            "source_start": None,
                            "source_end": None,
                        }
                    )
                )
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

            # 3. Semantic consistency check (negation, conditional, vague terms)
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

            # 4. Preserve deferred scope
            if DEFERRED_PATTERN.search(match.matched_phrase) or is_def:
                is_def = True
                if final_cls == AgentRequirementClassification.CONFIRMED:
                    final_cls = AgentRequirementClassification.DEFERRED
                    action = "downgraded"
                    reasons.append(
                        "Deferred/future-phase phrasing detected; downgraded from CONFIRMED to DEFERRED."
                    )
                conf_label = QualitativeConfidence.CONDITIONAL_SCOPE

            # 5. Apply semantic downgrades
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

            # 6. Budget & timeline grounding checks
            if (
                final_cls == AgentRequirementClassification.CONFIRMED
                and item.category == "budget"
                and not MONETARY_PATTERN.search(match.matched_phrase)
            ):
                final_cls = AgentRequirementClassification.UNCLEAR
                conf_label = QualitativeConfidence.NEEDS_CLARIFICATION
                action = "downgraded"
                validation_status = "downgraded_ungrounded_budget"
                reasons.append(
                    "Budget quote contains no concrete monetary figure; downgraded to UNCLEAR."
                )

            if (
                final_cls == AgentRequirementClassification.CONFIRMED
                and item.category == "timeline"
                and not TIMELINE_CONCRETE_PATTERN.search(match.matched_phrase)
            ):
                final_cls = AgentRequirementClassification.UNCLEAR
                conf_label = QualitativeConfidence.NEEDS_CLARIFICATION
                action = "downgraded"
                validation_status = "downgraded_ungrounded_timeline"
                reasons.append(
                    "Timeline quote contains no concrete date or duration; downgraded to UNCLEAR."
                )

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
                        "source_start": match.start if in_original else None,
                        "source_end": match.end if in_original else None,
                        "polarity": final_polarity,
                        "confidence_label": conf_label,
                        "validation_status": (
                            validation_status
                            if in_original
                            else "verified_from_client_answer"
                        ),
                        "validation_reason": (
                            "; ".join(reasons)
                            if reasons
                            else (
                                match.reason
                                if in_original
                                else "Verified from explicit client clarification answer."
                            )
                        ),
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

        # 7. Independent deterministic contradiction scan across the original request
        contradictions, _con_warnings = verify_and_detect_contradictions(
            original_text, []
        )

        summary = {
            "accepted_count": sum(1 for v in validation_results if v.action == "accepted"),
            "downgraded_count": sum(1 for v in validation_results if v.action == "downgraded"),
            "rejected_count": len(rejected),
            "deduplicated_count": sum(1 for v in validation_results if v.action == "deduplicated"),
            "contradictions_count": len(contradictions),
            "evidence_records_count": len(evidence_records),
        }

        return EvidenceVerificationOutput(
            requirements=validated,
            rejected_requirements=rejected,
            evidence_records=evidence_records,
            validation_results=validation_results,
            contradictions=contradictions,
            verification_summary=summary,
        )
