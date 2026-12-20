"""Builds a grounded ProjectBrief strictly from validated confirmed facts."""

from typing import List

from app.schemas.analysis import RawBriefDraft
from app.schemas.brief import ProjectBrief, TBC
from app.schemas.requirement import (
    ClarificationQuestion,
    Deliverable,
    DeliverableStatus,
    MissingInformation,
    Requirement,
)


def _clean_list(items: List[str]) -> List[str]:
    seen = set()
    cleaned: List[str] = []
    for item in items:
        text = (item or "").strip()
        if not text:
            continue
        key = text.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(text)
    return cleaned


def _has_explicit_timeline(confirmed: List[Requirement]) -> bool:
    timeline_keywords = ("timeline", "deadline", "date", "schedule", "launch")
    return any(
        any(kw in r.related_field.lower() for kw in timeline_keywords)
        for r in confirmed
    )


def build_grounded_brief(
    project_title: str,
    draft: RawBriefDraft,
    confirmed: List[Requirement],
    unclear: List[Requirement],
    missing: List[MissingInformation],
    deliverables: List[Deliverable],
    questions: List[ClarificationQuestion],
) -> ProjectBrief:
    """
    Construct the editable brief ensuring unresolved fields explicitly read
    'To be confirmed' and suggestions never masquerade as confirmed items.
    """
    title = (draft.title or project_title or TBC).strip()
    overview = (draft.overview or TBC).strip()
    scope = (draft.scope or TBC).strip()

    # Ensure timeline is 'To be confirmed' unless a confirmed requirement explicitly grounds it
    raw_timeline = (draft.timeline or "").strip()
    if raw_timeline and raw_timeline.lower() != TBC.lower() and _has_explicit_timeline(confirmed):
        timeline = raw_timeline
    else:
        timeline = TBC

    confirmed_req_lines = [r.requirement for r in confirmed]
    confirmed_del_lines = [
        d.name for d in deliverables if d.status == DeliverableStatus.CONFIRMED
    ]

    items_requiring_confirmation: List[str] = []
    for u in unclear:
        note = u.clarification_needed or u.explanation
        items_requiring_confirmation.append(f"Clarify \"{u.source_phrase}\": {note}")
    for m in missing:
        items_requiring_confirmation.append(f"Missing — {m.field}: {m.reason}")
    for d in deliverables:
        if d.status != DeliverableStatus.CONFIRMED:
            items_requiring_confirmation.append(
                f"Confirm suggested deliverable: {d.name}"
            )

    return ProjectBrief(
        title=title,
        overview=overview,
        objectives=_clean_list(draft.objectives),
        scope=scope,
        confirmed_requirements=_clean_list(confirmed_req_lines),
        features=_clean_list(draft.features),
        deliverables=_clean_list(confirmed_del_lines),
        constraints=_clean_list(draft.constraints),
        timeline=timeline,
        responsibilities=_clean_list(draft.responsibilities),
        dependencies=_clean_list(draft.dependencies),
        open_questions=[q.question for q in questions],
        items_requiring_confirmation=_clean_list(items_requiring_confirmation),
    )
