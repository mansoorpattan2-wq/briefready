"""Rule-based normalization, semantic verification, and evidence audit for analysis payloads."""

import re
from typing import List, Set, Tuple

from app.schemas.analysis import RawGeminiAnalysis
from app.schemas.brief import TBC
from app.schemas.requirement import (
    Classification,
    Deliverable,
    DeliverableStatus,
    EvidenceLabel,
    EvidenceSpan,
    MissingInformation,
    Priority,
    RejectedEvidenceRecord,
    Requirement,
    RequirementCategory,
    RequirementPolarity,
)
from app.validators.evidence_validator import validate_source_phrase
from app.validators.semantic_validator import verify_semantic_consistency


def _dedupe_key(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", "", text.lower())
    return " ".join(cleaned.split())


def _safe_priority(value: object) -> Priority:
    if isinstance(value, Priority):
        return value
    if isinstance(value, str):
        try:
            return Priority(value.strip().lower())
        except ValueError:
            pass
    return Priority.IMPORTANT


def _safe_category(value: object) -> RequirementCategory:
    if isinstance(value, RequirementCategory):
        return value
    if isinstance(value, str):
        try:
            return RequirementCategory(value.strip().lower())
        except ValueError:
            pass
    return RequirementCategory.FUNCTIONAL


def _safe_polarity(value: object) -> RequirementPolarity:
    if isinstance(value, RequirementPolarity):
        return value
    if isinstance(value, str):
        try:
            return RequirementPolarity(value.strip().lower())
        except ValueError:
            pass
    return RequirementPolarity.AFFIRMATIVE


def _safe_deliverable_status(value: object) -> DeliverableStatus:
    if isinstance(value, DeliverableStatus):
        if value in (DeliverableStatus.SUGGESTED_TBC, DeliverableStatus.PENDING_CLARIFICATION):
            return DeliverableStatus.TO_BE_CONFIRMED
        return value
    if isinstance(value, str):
        val = value.strip().lower()
        if val == "confirmed":
            return DeliverableStatus.CONFIRMED
        if val == "optional_recommendation":
            return DeliverableStatus.OPTIONAL_RECOMMENDATION
    return DeliverableStatus.TO_BE_CONFIRMED


def validate_and_normalize_requirements(
    original_request: str,
    raw: RawGeminiAnalysis,
    extra_evidence_corpus: str = "",
) -> Tuple[
    List[Requirement],
    List[Requirement],
    List[MissingInformation],
    List[Deliverable],
    List[EvidenceSpan],
    List[RejectedEvidenceRecord],
    List[str],
    int,
    int,
]:
    """
    Validate all extracted requirements, missing info, and deliverables against
    the original request (+ optional explicit client answer corpus during re-analysis)
    with both verbatim evidence validation and independent semantic verification.

    Returns:
        (
            confirmed, unclear, missing, deliverables, evidence_spans,
            rejected_records, warnings, rejected_count, downgraded_count
        )
    """
    warnings: List[str] = []
    rejected_records: List[RejectedEvidenceRecord] = []
    rejected_count = 0
    downgraded_count = 0
    evidence_spans: List[EvidenceSpan] = []

    match_corpus = (
        f"{original_request}\n{extra_evidence_corpus}"
        if extra_evidence_corpus
        else original_request
    )

    confirmed: List[Requirement] = []
    unclear: List[Requirement] = []
    seen_confirmed: Set[str] = set()
    seen_unclear: Set[str] = set()

    def _validate_phrase(phrase: str):
        # Always attempt match in the original request first so offsets point to original text
        primary = validate_source_phrase(original_request, phrase)
        if primary.is_valid:
            return primary, True
        if extra_evidence_corpus:
            secondary = validate_source_phrase(match_corpus, phrase)
            if secondary.is_valid:
                return secondary, False
        return primary, True

    # --- Confirmed requirements (with Stage 5 semantic check) ---
    for item in raw.confirmed_requirements:
        req_text = (item.requirement or "").strip()
        if not req_text:
            rejected_count += 1
            rejected_records.append(
                RejectedEvidenceRecord(
                    item_text="(empty requirement)",
                    attempted_quote=item.source_phrase,
                    reason="Requirement text was empty.",
                    action="rejected",
                )
            )
            warnings.append("Dropped an empty confirmed requirement returned by the AI.")
            continue

        dedupe = _dedupe_key(req_text)
        if dedupe in seen_confirmed:
            warnings.append(f"Removed duplicate confirmed requirement: '{req_text}'.")
            continue

        match, in_original = _validate_phrase(item.source_phrase)
        if not match.is_valid or match.matched_phrase is None:
            rejected_count += 1
            rejected_records.append(
                RejectedEvidenceRecord(
                    item_text=req_text,
                    attempted_quote=item.source_phrase,
                    reason=match.reason,
                    action="rejected",
                )
            )
            warnings.append(
                f"Rejected unsupported confirmed item '{req_text}': {match.reason}"
            )
            continue

        semantic = verify_semantic_consistency(
            original_request=original_request if in_original else match_corpus,
            requirement_text=req_text,
            source_phrase=match.matched_phrase,
            start=match.start,
            end=match.end,
            proposed_classification=Classification.CONFIRMED,
            proposed_polarity=_safe_polarity(item.polarity),
        )

        if semantic.downgraded or semantic.final_classification == Classification.UNCLEAR:
            if dedupe in seen_unclear:
                continue
            seen_unclear.add(dedupe)
            downgraded_count += 1
            req_id = f"UNCL-{len(unclear) + 1:02d}"
            rejected_records.append(
                RejectedEvidenceRecord(
                    item_text=req_text,
                    attempted_quote=match.matched_phrase,
                    reason=semantic.semantic_note or "Downgraded by semantic verification.",
                    action="downgraded",
                )
            )
            warnings.append(
                f"Downgraded '{req_text}' to Unclear: {semantic.semantic_note}"
            )
            unclear.append(
                Requirement(
                    id=req_id,
                    requirement=req_text,
                    classification=Classification.UNCLEAR,
                    category=_safe_category(item.category),
                    source_phrase=match.matched_phrase,
                    source_start=match.start if in_original else None,
                    source_end=match.end if in_original else None,
                    explanation=(item.explanation or "Requires clarification.").strip(),
                    priority=_safe_priority(item.priority),
                    related_field=(item.related_field or "scope").strip(),
                    polarity=semantic.final_polarity,
                    evidence_label=semantic.evidence_label,
                    validation_status=semantic.validation_status,
                    semantic_note=semantic.semantic_note,
                    clarification_needed=semantic.clarification_override,
                    evidence_valid=True,
                )
            )
            if in_original and match.start is not None and match.end is not None:
                evidence_spans.append(
                    EvidenceSpan(
                        requirement_id=req_id,
                        classification=Classification.UNCLEAR,
                        start=match.start,
                        end=match.end,
                        phrase=match.matched_phrase,
                        evidence_label=semantic.evidence_label,
                    )
                )
            continue

        seen_confirmed.add(dedupe)
        req_id = f"CONF-{len(confirmed) + 1:02d}"
        confirmed.append(
            Requirement(
                id=req_id,
                requirement=req_text,
                classification=Classification.CONFIRMED,
                category=_safe_category(item.category),
                source_phrase=match.matched_phrase,
                source_start=match.start if in_original else None,
                source_end=match.end if in_original else None,
                explanation=(item.explanation or "Explicitly stated in the request.").strip(),
                priority=_safe_priority(item.priority),
                related_field=(item.related_field or "scope").strip(),
                polarity=semantic.final_polarity,
                evidence_label=EvidenceLabel.STRONG_EVIDENCE,
                validation_status=(
                    semantic.validation_status
                    if in_original
                    else "verified_from_client_answer"
                ),
                semantic_note=(
                    semantic.semantic_note
                    if in_original
                    else "Grounded in explicit client clarification answer."
                ),
                evidence_valid=True,
            )
        )
        if in_original and match.start is not None and match.end is not None:
            evidence_spans.append(
                EvidenceSpan(
                    requirement_id=req_id,
                    classification=Classification.CONFIRMED,
                    start=match.start,
                    end=match.end,
                    phrase=match.matched_phrase,
                    evidence_label=EvidenceLabel.STRONG_EVIDENCE,
                )
            )

    # --- Unclear requirements ---
    for item in raw.unclear_requirements:
        req_text = (item.requirement or "").strip()
        if not req_text:
            rejected_count += 1
            warnings.append("Dropped an empty unclear requirement returned by the AI.")
            continue

        dedupe = _dedupe_key(req_text)
        if dedupe in seen_unclear or dedupe in seen_confirmed:
            warnings.append(f"Removed duplicate unclear requirement: '{req_text}'.")
            continue

        match, in_original = _validate_phrase(item.source_phrase)
        if not match.is_valid or match.matched_phrase is None:
            rejected_count += 1
            rejected_records.append(
                RejectedEvidenceRecord(
                    item_text=req_text,
                    attempted_quote=item.source_phrase,
                    reason=match.reason,
                    action="rejected",
                )
            )
            warnings.append(
                f"Rejected unclear item '{req_text}' with invalid source quote: {match.reason}"
            )
            continue

        semantic = verify_semantic_consistency(
            original_request=original_request if in_original else match_corpus,
            requirement_text=req_text,
            source_phrase=match.matched_phrase,
            start=match.start,
            end=match.end,
            proposed_classification=Classification.UNCLEAR,
            proposed_polarity=_safe_polarity(item.polarity),
        )

        seen_unclear.add(dedupe)
        req_id = f"UNCL-{len(unclear) + 1:02d}"
        unclear.append(
            Requirement(
                id=req_id,
                requirement=req_text,
                classification=Classification.UNCLEAR,
                category=_safe_category(item.category),
                source_phrase=match.matched_phrase,
                source_start=match.start if in_original else None,
                source_end=match.end if in_original else None,
                explanation=(
                    item.explanation or "Mentioned without sufficient definition."
                ).strip(),
                priority=_safe_priority(item.priority),
                related_field=(item.related_field or "scope").strip(),
                polarity=semantic.final_polarity,
                evidence_label=EvidenceLabel.NEEDS_CLARIFICATION,
                validation_status=semantic.validation_status,
                semantic_note=semantic.semantic_note,
                clarification_needed=(item.clarification_needed or "").strip() or None,
                suggested_question=(item.suggested_question or "").strip() or None,
                evidence_valid=True,
            )
        )
        if in_original and match.start is not None and match.end is not None:
            evidence_spans.append(
                EvidenceSpan(
                    requirement_id=req_id,
                    classification=Classification.UNCLEAR,
                    start=match.start,
                    end=match.end,
                    phrase=match.matched_phrase,
                    evidence_label=EvidenceLabel.NEEDS_CLARIFICATION,
                )
            )

    # --- Missing information (never fabricates source quotes) ---
    missing: List[MissingInformation] = []
    seen_missing: Set[str] = set()

    for item in raw.missing_information:
        field_name = (item.field or "").strip()
        if not field_name:
            continue
        dedupe = _dedupe_key(field_name)
        if dedupe in seen_missing:
            warnings.append(f"Removed duplicate missing item: '{field_name}'.")
            continue
        seen_missing.add(dedupe)
        missing.append(
            MissingInformation(
                id=f"MISS-{len(missing) + 1:02d}",
                field=field_name,
                category=_safe_category(item.category),
                reason=(item.reason or "Not specified in the original request.").strip(),
                priority=_safe_priority(item.priority),
                related_area=(item.related_area or "scope").strip(),
                evidence_label=EvidenceLabel.INSUFFICIENT_INFORMATION,
            )
        )

    # --- Deliverables (strict 3-state separation) ---
    deliverables: List[Deliverable] = []
    seen_deliverables: Set[str] = set()
    valid_req_ids = {r.id for r in confirmed} | {r.id for r in unclear}

    for item in raw.deliverables:
        name = (item.name or "").strip()
        if not name:
            continue
        dedupe = _dedupe_key(name)
        if dedupe in seen_deliverables:
            warnings.append(f"Removed duplicate deliverable: '{name}'.")
            continue

        status = _safe_deliverable_status(item.status)
        verified_phrase = None
        explanation = (item.explanation or "").strip() or None

        if status == DeliverableStatus.CONFIRMED:
            match, _in_orig = _validate_phrase(item.source_phrase or "")
            if match.is_valid and match.matched_phrase is not None:
                verified_phrase = match.matched_phrase
            else:
                status = DeliverableStatus.TO_BE_CONFIRMED
                downgraded_count += 1
                rejected_records.append(
                    RejectedEvidenceRecord(
                        item_text=f"Deliverable: {name}",
                        attempted_quote=item.source_phrase,
                        reason=match.reason,
                        action="downgraded",
                    )
                )
                warnings.append(
                    f"Downgraded deliverable '{name}' from confirmed to To be confirmed: {match.reason}"
                )
                explanation = explanation or "Source phrase could not be verified verbatim."

        rel_id = (
            item.related_requirement_id.strip()
            if item.related_requirement_id and item.related_requirement_id.strip() in valid_req_ids
            else None
        )

        seen_deliverables.add(dedupe)
        deliverables.append(
            Deliverable(
                id=f"DEL-{len(deliverables) + 1:02d}",
                name=name,
                description=(item.description or TBC).strip(),
                status=status,
                related_requirement_id=rel_id,
                source_phrase=verified_phrase,
                acceptance_criteria=(item.acceptance_criteria or "").strip() or None,
                dependency=(item.dependency or "").strip() or None,
                explanation=explanation,
                completed=False,
            )
        )

    if not (raw.project_title or "").strip():
        warnings.append("AI returned an empty project title; applied default fallback.")

    return (
        confirmed,
        unclear,
        missing,
        deliverables,
        evidence_spans,
        rejected_records,
        warnings,
        rejected_count,
        downgraded_count,
    )
