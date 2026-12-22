"""Builds the 18-section grounded ProjectBrief and ScopeBreakdown."""

import re
from typing import List, Tuple

from app.schemas.analysis import RawBriefDraft
from app.schemas.brief import ProjectBrief, TBC
from app.schemas.requirement import (
    ApprovalStatus,
    ClarificationQuestion,
    Contradiction,
    Deliverable,
    DeliverableStatus,
    MissingInformation,
    Requirement,
    RequirementCategory,
    RequirementPolarity,
    ScopeBreakdown,
)

MONETARY_PATTERN = re.compile(
    r"(?:\$|€|£|₹|USD|INR|EUR|GBP|\d+\s*(?:k|thousand|lakh|crore)\b|\bbudget\s+(?:of|is|:)\s*\d)",
    re.IGNORECASE,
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
    for r in confirmed:
        if r.category == RequirementCategory.TIMELINE:
            return True
        if any(kw in r.related_field.lower() for kw in ("timeline", "deadline", "date", "schedule")):
            # Guard: ensure the source phrase contains a real date/number/timeframe unit
            if re.search(
                r"\b(?:\d+|january|february|march|april|may|june|july|august|september|october|november|december|q[1-4]|week|month|year|day)\b",
                r.source_phrase,
                re.IGNORECASE,
            ):
                return True
    return False


def _has_explicit_budget(confirmed: List[Requirement], original_request: str) -> bool:
    for r in confirmed:
        if r.category == RequirementCategory.BUDGET and MONETARY_PATTERN.search(r.source_phrase):
            return True
        if "budget" in r.related_field.lower() and MONETARY_PATTERN.search(r.source_phrase):
            return True
    return False


def build_grounded_brief_and_scope(
    original_request: str,
    project_title: str,
    draft: RawBriefDraft,
    confirmed: List[Requirement],
    unclear: List[Requirement],
    missing: List[MissingInformation],
    contradictions: List[Contradiction],
    deliverables: List[Deliverable],
    questions: List[ClarificationQuestion],
    approval_status: ApprovalStatus,
) -> Tuple[ProjectBrief, ScopeBreakdown]:
    """
    Construct the 18-section editable brief and scope-protection breakdown,
    guaranteeing unresolved timeline/budget/scope fields stay 'To be confirmed'.
    """
    title = (draft.title or project_title or TBC).strip()
    executive_summary = (draft.executive_summary or TBC).strip()
    confirmed_scope = (draft.confirmed_scope or TBC).strip()
    business_objective = (draft.business_objective or TBC).strip()
    target_audience = (draft.target_audience or TBC).strip()

    # Enforce TBC on timeline unless explicitly supported with a concrete date/duration
    raw_timeline = (draft.timeline or "").strip()
    if (
        raw_timeline
        and raw_timeline.lower() != TBC.lower()
        and _has_explicit_timeline(confirmed)
    ):
        timeline = raw_timeline
    else:
        timeline = TBC

    # Enforce TBC on budget unless explicitly supported with a concrete figure
    raw_budget = (draft.budget or "").strip()
    if (
        raw_budget
        and raw_budget.lower() != TBC.lower()
        and _has_explicit_budget(confirmed, original_request)
    ):
        budget = raw_budget
    else:
        budget = TBC

    affirmative_confirmed = [
        r for r in confirmed if r.polarity != RequirementPolarity.NEGATED
    ]
    negated_confirmed = [
        r for r in confirmed if r.polarity == RequirementPolarity.NEGATED
    ]

    non_func_categories = {
        RequirementCategory.NON_FUNCTIONAL,
        RequirementCategory.SECURITY_PRIVACY,
        RequirementCategory.PERFORMANCE,
        RequirementCategory.HOSTING_DEPLOYMENT,
        RequirementCategory.MAINTENANCE_SUPPORT,
    }
    functional_reqs = [
        r.requirement
        for r in affirmative_confirmed
        if r.category not in non_func_categories
    ]
    non_functional_reqs = [
        r.requirement
        for r in affirmative_confirmed
        if r.category in non_func_categories
    ]

    confirmed_del_lines = [
        d.name for d in deliverables if d.status == DeliverableStatus.CONFIRMED
    ]
    unresolved_del_lines = [
        d.name
        for d in deliverables
        if d.status in (DeliverableStatus.TO_BE_CONFIRMED, DeliverableStatus.SUGGESTED_TBC)
    ]
    optional_del_lines = [
        d.name
        for d in deliverables
        if d.status == DeliverableStatus.OPTIONAL_RECOMMENDATION
    ]

    out_of_scope = _clean_list([
        *draft.out_of_scope,
        *[f"Excluded by client: {r.requirement}" for r in negated_confirmed],
    ])

    unresolved_work = _clean_list([
        *[f"{u.requirement} (\"{u.source_phrase}\")" for u in unclear],
        *[f"Missing: {m.field}" for m in missing],
        *[f"Conflict: {c.topic}" for c in contradictions],
        *unresolved_del_lines,
    ])

    items_requiring_confirmation = _clean_list([
        *[
            f"Conflict — {c.topic}: {c.resolution_question}"
            for c in contradictions
        ],
        *[
            f"Clarify \"{u.source_phrase}\": {u.clarification_needed or u.explanation}"
            for u in unclear
        ],
        *[f"Missing — {m.field}: {m.reason}" for m in missing],
        *[
            f"Confirm deliverable: {d.name}"
            for d in deliverables
            if d.status != DeliverableStatus.CONFIRMED
        ],
    ])

    scope_breakdown = ScopeBreakdown(
        explicitly_requested=_clean_list(
            [r.requirement for r in affirmative_confirmed] + confirmed_del_lines
        ),
        unresolved_work=unresolved_work,
        optional_additions=_clean_list(
            optional_del_lines
            + [
                f"{u.requirement} (conditional/future)"
                for u in unclear
                if u.polarity == RequirementPolarity.CONDITIONAL
            ]
        ),
        potential_scope_expansion=_clean_list(draft.potential_scope_expansion),
        out_of_scope=out_of_scope,
    )

    brief = ProjectBrief(
        title=title,
        executive_summary=executive_summary,
        overview=executive_summary,
        business_objective=business_objective,
        objectives=_clean_list(draft.objectives),
        target_audience=target_audience,
        confirmed_scope=confirmed_scope,
        scope=confirmed_scope,
        confirmed_requirements=_clean_list([r.requirement for r in confirmed]),
        functional_requirements=_clean_list(functional_reqs),
        non_functional_requirements=_clean_list(non_functional_reqs),
        unclear_requirements_list=_clean_list(
            [f"{u.requirement} — \"{u.source_phrase}\"" for u in unclear]
        ),
        missing_information_list=_clean_list([f"{m.field}: {m.reason}" for m in missing]),
        features=_clean_list(draft.features),
        deliverables=_clean_list(confirmed_del_lines),
        assumptions_and_exclusions=_clean_list(
            [*draft.assumptions_and_exclusions, *out_of_scope]
        ),
        constraints=_clean_list(draft.constraints),
        timeline=timeline,
        budget=budget,
        responsibilities=_clean_list(draft.responsibilities),
        dependencies=_clean_list(draft.dependencies),
        risks=_clean_list(draft.risks),
        acceptance_criteria=_clean_list(draft.acceptance_criteria),
        open_questions=[q.question for q in questions],
        items_requiring_confirmation=items_requiring_confirmation,
        approval_status=approval_status,
    )

    return brief, scope_breakdown
