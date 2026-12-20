"""Rule-based normalization and validation for complete analysis payloads."""

import re
from typing import List, Set, Tuple

from app.schemas.analysis import RawGeminiAnalysis
from app.schemas.brief import TBC
from app.schemas.requirement import (
    Classification,
    Deliverable,
    DeliverableStatus,
    EvidenceSpan,
    MissingInformation,
    Priority,
    Requirement,
)
from app.validators.evidence_validator import validate_source_phrase


def _dedupe_key(text: str) -> str:
    """Normalize text for duplicate detection."""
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


def _safe_deliverable_status(value: object) -> DeliverableStatus:
    if isinstance(value, DeliverableStatus):
        return value
    if isinstance(value, str):
        try:
            return DeliverableStatus(value.strip().lower())
        except ValueError:
            pass
    return DeliverableStatus.SUGGESTED_TBC


def validate_and_normalize_requirements(
    original_request: str,
    raw: RawGeminiAnalysis,
) -> Tuple[
    List[Requirement],
    List[Requirement],
    List[MissingInformation],
    List[Deliverable],
    List[EvidenceSpan],
    List[str],
    int,
]:
    """
    Validate all extracted requirements, missing info, and deliverables against
    the original request and deterministic rules.

    Returns:
        (confirmed, unclear, missing, deliverables, evidence_spans, warnings, rejected_count)
    """
    warnings: List[str] = []
    rejected_count = 0
    evidence_spans: List[EvidenceSpan] = []

    # --- Confirmed requirements ---
    confirmed: List[Requirement] = []
    seen_confirmed: Set[str] = set()
    conf_idx = 1

    for item in raw.confirmed_requirements:
        req_text = (item.requirement or "").strip()
        if not req_text:
            warnings.append("Dropped an empty confirmed requirement returned by the AI.")
            rejected_count += 1
            continue

        dedupe = _dedupe_key(req_text)
        if dedupe in seen_confirmed:
            warnings.append(f"Removed duplicate confirmed requirement: '{req_text}'.")
            continue

        match = validate_source_phrase(original_request, item.source_phrase)
        if not match.is_valid or match.matched_phrase is None:
            rejected_count += 1
            warnings.append(
                f"Rejected unsupported confirmed item '{req_text}': {match.reason}"
            )
            continue

        seen_confirmed.add(dedupe)
        req_id = f"CONF-{conf_idx:02d}"
        conf_idx += 1

        confidence = item.confidence
        if confidence is not None:
            confidence = max(0.0, min(1.0, float(confidence)))

        confirmed.append(
            Requirement(
                id=req_id,
                requirement=req_text,
                classification=Classification.CONFIRMED,
                source_phrase=match.matched_phrase,
                explanation=(item.explanation or "Explicitly stated in the request.").strip(),
                priority=_safe_priority(item.priority),
                related_field=(item.related_field or "scope").strip(),
                evidence_valid=True,
                confidence=confidence,
            )
        )
        if match.start is not None and match.end is not None:
            evidence_spans.append(
                EvidenceSpan(
                    requirement_id=req_id,
                    classification=Classification.CONFIRMED,
                    start=match.start,
                    end=match.end,
                    phrase=match.matched_phrase,
                )
            )

    # --- Unclear requirements ---
    unclear: List[Requirement] = []
    seen_unclear: Set[str] = set()
    uncl_idx = 1

    for item in raw.unclear_requirements:
        req_text = (item.requirement or "").strip()
        if not req_text:
            warnings.append("Dropped an empty unclear requirement returned by the AI.")
            rejected_count += 1
            continue

        dedupe = _dedupe_key(req_text)
        if dedupe in seen_unclear:
            warnings.append(f"Removed duplicate unclear requirement: '{req_text}'.")
            continue

        match = validate_source_phrase(original_request, item.source_phrase)
        if not match.is_valid or match.matched_phrase is None:
            rejected_count += 1
            warnings.append(
                f"Rejected unclear item '{req_text}' with invalid source quote: {match.reason}"
            )
            continue

        seen_unclear.add(dedupe)
        req_id = f"UNCL-{uncl_idx:02d}"
        uncl_idx += 1

        confidence = item.confidence
        if confidence is not None:
            confidence = max(0.0, min(1.0, float(confidence)))

        unclear.append(
            Requirement(
                id=req_id,
                requirement=req_text,
                classification=Classification.UNCLEAR,
                source_phrase=match.matched_phrase,
                explanation=(
                    item.explanation or "Mentioned without sufficient definition."
                ).strip(),
                priority=_safe_priority(item.priority),
                related_field=(item.related_field or "scope").strip(),
                clarification_needed=(item.clarification_needed or "").strip() or None,
                suggested_question=(item.suggested_question or "").strip() or None,
                evidence_valid=True,
                confidence=confidence,
            )
        )
        if match.start is not None and match.end is not None:
            evidence_spans.append(
                EvidenceSpan(
                    requirement_id=req_id,
                    classification=Classification.UNCLEAR,
                    start=match.start,
                    end=match.end,
                    phrase=match.matched_phrase,
                )
            )

    # --- Missing information (never fabricates source quotes) ---
    missing: List[MissingInformation] = []
    seen_missing: Set[str] = set()
    miss_idx = 1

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
                id=f"MISS-{miss_idx:02d}",
                field=field_name,
                reason=(item.reason or "Not specified in the original request.").strip(),
                priority=_safe_priority(item.priority),
                related_area=(item.related_area or "scope").strip(),
            )
        )
        miss_idx += 1

    # --- Deliverables (strict separation of confirmed vs suggested_tbc) ---
    deliverables: List[Deliverable] = []
    seen_deliverables: Set[str] = set()
    del_idx = 1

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

        if status == DeliverableStatus.CONFIRMED:
            match = validate_source_phrase(original_request, item.source_phrase)
            if match.is_valid and match.matched_phrase is not None:
                verified_phrase = match.matched_phrase
            else:
                # Downgrade unverified confirmed deliverable to suggested_tbc rather than asserting it
                status = DeliverableStatus.SUGGESTED_TBC
                rejected_count += 1
                warnings.append(
                    f"Downgraded deliverable '{name}' from confirmed to suggested (To be confirmed): {match.reason}"
                )

        seen_deliverables.add(dedupe)
        deliverables.append(
            Deliverable(
                id=f"DEL-{del_idx:02d}",
                name=name,
                description=(item.description or TBC).strip(),
                status=status,
                source_phrase=verified_phrase,
                completed=False,
            )
        )
        del_idx += 1

    # Check if project title was empty
    if not (raw.project_title or "").strip():
        warnings.append("AI returned an empty project title; applied default fallback.")

    return (
        confirmed,
        unclear,
        missing,
        deliverables,
        evidence_spans,
        warnings,
        rejected_count,
    )
