"""Stage 5: Deterministic semantic consistency verification.

An exact substring quote alone does NOT prove the extracted requirement accurately
reflects the sentence's intent. This module checks:
1. Negation consistency ("do not include payments" must not become affirmative "Include payments").
2. Conditional/future scope detection ("phase two", "if budget permits", "maybe later",
   "optional") must NOT stay classified as confirmed current scope.
3. Vague-term guard ("modern", "quickly", "scalable", "secure", "user-friendly") must NOT
   be classified as confirmed without measurable criteria.
4. Overly terse single-word quote guard for confirmed items.
"""

from dataclasses import dataclass
import re
from typing import Optional

from app.schemas.requirement import (
    Classification,
    EvidenceLabel,
    RequirementPolarity,
)

NEGATION_PATTERNS = re.compile(
    r"\b("
    r"do\s+not|don['\u2019]t|does\s+not|doesn['\u2019]t|did\s+not|didn['\u2019]t|"
    r"no\s+|not\s+include|not\s+need|not\s+needed|not\s+required|not\s+necessary|"
    r"without\s+|exclude\s+|excluding\s+|avoid\s+|never\s+|skip\s+|omit\s+"
    r")\b",
    re.IGNORECASE,
)

REQ_NEGATION_PATTERNS = re.compile(
    r"\b("
    r"no\s+|not\s+|without\s+|exclude|excluded|excluding|omit|omitted|"
    r"must\s+not|should\s+not|do\s+not|don['\u2019]t|avoid|out\s+of\s+scope|forbid|disallow"
    r")\b",
    re.IGNORECASE,
)

CONDITIONAL_PATTERNS = re.compile(
    r"\b("
    r"if\s+(?:the\s+)?budget|budget\s+permits|only\s+if|maybe|perhaps|might|"
    r"possibly|potentially|considered\s+later|in\s+the\s+future|later\s+phase|"
    r"phase\s*(?:2|two|ii)|v2|version\s*2|optional|nice[\s-]to[\s-]have|"
    r"not\s+necessary\s+initially|future\s+(?:release|version|enhancement|phase)|"
    r"if\s+time\s+permits|if\s+needed|if\s+required|depending\s+on|tbd|tbc|"
    r"not\s+decided\s+yet|undecided|haven['\u2019]t\s+decided|whether\s+[^.!?\n]{1,60}\s+is\s+needed|"
    r"potentially\s+add|might\s+want|could\s+add"
    r")\b",
    re.IGNORECASE,
)

VAGUE_ADJECTIVE_ONLY = {
    "modern",
    "quickly",
    "quick",
    "fast",
    "asap",
    "soon",
    "clean",
    "sleek",
    "nice",
    "good",
    "better",
    "best",
    "great",
    "professional",
    "user-friendly",
    "mobile-friendly",
    "intuitive",
    "easy",
    "simple",
    "secure",
    "safe",
    "scalable",
    "reliable",
    "robust",
    "affordable",
    "cheap",
    "budget-friendly",
    "seamless",
    "attractive",
    "beautiful",
    "stunning",
    "motivating",
    "smart",
}


@dataclass(frozen=True)
class SemanticCheckResult:
    """Result of checking requirement text against its quoted evidence context."""

    final_classification: Classification
    final_polarity: RequirementPolarity
    evidence_label: EvidenceLabel
    validation_status: str
    downgraded: bool = False
    semantic_note: Optional[str] = None
    clarification_override: Optional[str] = None


def _extract_context_window(
    original_request: str,
    start: Optional[int],
    end: Optional[int],
    padding: int = 45,
) -> str:
    """Return the surrounding clause/sentence around an evidence span."""
    if start is None or end is None:
        return ""
    left = max(0, start - padding)
    right = min(len(original_request), end + padding)
    # Trim to nearest sentence boundary when convenient so neighboring sentences don't bleed in
    prefix = original_request[left:start]
    for sep in (". ", "! ", "? ", "\n"):
        pos = prefix.rfind(sep)
        if pos != -1:
            prefix = prefix[pos + len(sep) :]
    suffix = original_request[end:right]
    for sep in (". ", "! ", "? ", "\n"):
        pos = suffix.find(sep)
        if pos != -1:
            suffix = suffix[:pos]
    return f"{prefix}{original_request[start:end]}{suffix}"


def _clause_has_negation(text: str) -> bool:
    return bool(NEGATION_PATTERNS.search(text))


def _requirement_acknowledges_negation(req_text: str) -> bool:
    return bool(REQ_NEGATION_PATTERNS.search(req_text))


def _has_conditional_language(text: str) -> bool:
    return bool(CONDITIONAL_PATTERNS.search(text))


def _is_only_vague_term(phrase: str) -> bool:
    cleaned = re.sub(r"[^a-zA-Z0-9\s-]", "", phrase.lower()).strip()
    tokens = cleaned.split()
    if not tokens:
        return False
    if len(tokens) == 1 and cleaned in VAGUE_ADJECTIVE_ONLY:
        return True
    if len(tokens) <= 2 and all(t in VAGUE_ADJECTIVE_ONLY for t in tokens):
        return True
    return False


def verify_semantic_consistency(
    original_request: str,
    requirement_text: str,
    source_phrase: str,
    start: Optional[int],
    end: Optional[int],
    proposed_classification: Classification,
    proposed_polarity: RequirementPolarity,
) -> SemanticCheckResult:
    """
    Independently verify that `requirement_text` is semantically consistent with
    `source_phrase` and its immediate clause in `original_request`.

    Automatically downgrades uncertain/conditional/vague/inverted items from
    CONFIRMED to UNCLEAR rather than risking an ungrounded confirmed requirement.
    """
    clause_context = _extract_context_window(original_request, start, end)
    phrase_or_context = clause_context or source_phrase

    quote_negated = _clause_has_negation(source_phrase)
    # Check immediate pre-quote negation (e.g. "do not include [payment integration]")
    prefix_negated = False
    if start is not None and start > 0:
        immediate_prefix = original_request[max(0, start - 28) : start]
        for sep in (".", "!", "?", ";", "\n", ", and ", " but "):
            idx = immediate_prefix.rfind(sep)
            if idx != -1:
                immediate_prefix = immediate_prefix[idx + len(sep) :]
        prefix_negated = bool(NEGATION_PATTERNS.search(immediate_prefix))

    is_negated_in_source = quote_negated or prefix_negated
    req_is_negated = (
        proposed_polarity == RequirementPolarity.NEGATED
        or _requirement_acknowledges_negation(requirement_text)
    )

    is_conditional_in_source = (
        _has_conditional_language(source_phrase)
        or _has_conditional_language(phrase_or_context)
        or proposed_polarity == RequirementPolarity.CONDITIONAL
    )

    # Guard 1: Conditional / optional / phase-two statement must NEVER be confirmed current scope
    if is_conditional_in_source and proposed_classification == Classification.CONFIRMED:
        return SemanticCheckResult(
            final_classification=Classification.UNCLEAR,
            final_polarity=RequirementPolarity.CONDITIONAL,
            evidence_label=EvidenceLabel.NEEDS_CLARIFICATION,
            validation_status="downgraded_conditional",
            downgraded=True,
            semantic_note=(
                "Source wording uses conditional or future-phase language; "
                "downgraded from Confirmed to Unclear so optional ideas are not treated as committed scope."
            ),
            clarification_override=(
                "Confirm whether this item is required in the initial release or deferred to a future phase."
            ),
        )

    # Guard 2: Negation inversion check
    if is_negated_in_source and not req_is_negated:
        return SemanticCheckResult(
            final_classification=Classification.UNCLEAR,
            final_polarity=RequirementPolarity.NEGATED,
            evidence_label=EvidenceLabel.NEEDS_CLARIFICATION,
            validation_status="downgraded_negation_mismatch",
            downgraded=True,
            semantic_note=(
                "Negation detected in the source context, but the extracted requirement reads affirmatively. "
                "Downgraded to Unclear to prevent building an excluded feature."
            ),
            clarification_override=(
                "Verify whether the client explicitly wants this excluded from scope."
            ),
        )

    # Guard 3: Vague subjective word mistakenly marked confirmed
    if (
        proposed_classification == Classification.CONFIRMED
        and _is_only_vague_term(source_phrase)
    ):
        return SemanticCheckResult(
            final_classification=Classification.UNCLEAR,
            final_polarity=proposed_polarity,
            evidence_label=EvidenceLabel.NEEDS_CLARIFICATION,
            validation_status="downgraded_vague_term",
            downgraded=True,
            semantic_note=(
                f"The quoted phrase \"{source_phrase}\" is a subjective or unmeasured term "
                "without concrete acceptance criteria; downgraded to Unclear."
            ),
            clarification_override=(
                f"Define measurable expectations or reference examples for \"{source_phrase}\"."
            ),
        )

    # Determine final polarity & label
    final_polarity = proposed_polarity
    if is_conditional_in_source:
        final_polarity = RequirementPolarity.CONDITIONAL
    elif is_negated_in_source:
        final_polarity = RequirementPolarity.NEGATED

    if proposed_classification == Classification.CONFIRMED:
        return SemanticCheckResult(
            final_classification=Classification.CONFIRMED,
            final_polarity=final_polarity,
            evidence_label=EvidenceLabel.STRONG_EVIDENCE,
            validation_status="verified_verbatim_and_semantic",
            downgraded=False,
            semantic_note=(
                "Explicit exclusion confirmed verbatim."
                if final_polarity == RequirementPolarity.NEGATED
                else "Quote verified verbatim and semantically aligned."
            ),
        )

    return SemanticCheckResult(
        final_classification=Classification.UNCLEAR,
        final_polarity=final_polarity,
        evidence_label=EvidenceLabel.NEEDS_CLARIFICATION,
        validation_status="verified_quote_needs_clarification",
        downgraded=False,
        semantic_note=(
            "Conditional/future requirement requires scope confirmation."
            if final_polarity == RequirementPolarity.CONDITIONAL
            else None
        ),
    )
