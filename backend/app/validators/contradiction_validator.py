"""Stage 6: Contradiction verification and deterministic conflict detection."""

import re
from typing import List, Set, Tuple

from app.schemas.analysis import RawContradictionItem
from app.schemas.requirement import (
    Contradiction,
    EvidenceLabel,
    Priority,
)
from app.validators.evidence_validator import validate_source_phrase

# High-signal domain concept pairs for deterministic contradiction detection
# (topic, exclusion regex, inclusion regex, resolution question)
CONFLICT_RULES: List[Tuple[str, str, str, str]] = [
    (
        "User accounts and login",
        r"\b(?:no|without|do\s+not\s+(?:include|add|have|build)|don['\u2019]t\s+(?:include|add|have|build)|skip)\s+(?:a\s+|any\s+)?(?:login|log\s*in|sign[\s-]*in|authentication|user\s+accounts?|accounts?)(?:\s+system|\s+feature|\s+flow)?\b",
        r"\b(?:create\s+accounts?|register|sign\s*up|log\s*in|login\s+(?:to|with|for)|user\s+profiles?|member\s+dashboard|personal\s+accounts?|customers?\s+should\s+be\s+able\s+to\s+create\s+accounts?)\b",
        "Should the application exclude user login/accounts entirely, or allow customers to create accounts and log in?",
    ),
    (
        "Online payment processing",
        r"\b(?:no|without|do\s+not\s+(?:include|add|support)|don['\u2019]t\s+(?:include|add|support))\s+(?:online\s+)?(?:payments?|checkout|stripe|paypal|payment\s+gateway|billing)\b",
        r"\b(?:accept\s+(?:online\s+)?payments?|pay\s+online|checkout\s+with\s+(?:card|stripe|paypal|upi)|complete\s+purchases?\s+online|process\s+payments?|take\s+credit\s+cards?)\b",
        "Should customers complete payments online in this release, or should payment processing be excluded?",
    ),
    (
        "Admin panel / CMS",
        r"\b(?:no|without|do\s+not\s+(?:include|add|build)|don['\u2019]t\s+(?:include|add|build))\s+(?:an?\s+)?(?:admin\s+(?:panel|dashboard|portal)|cms|content\s+management|backend\s+editor)\b",
        r"\b(?:staff\s+(?:can|should)\s+(?:edit|update|manage)|admin\s+(?:can|should)\s+(?:edit|update|manage)|self[\s-]serve\s+(?:content|inventory)|manage\s+(?:products|pages|posts)\s+from\s+a\s+dashboard)\b",
        "Should staff manage content through an admin panel/CMS, or should updates be handled manually without an admin interface?",
    ),
    (
        "Mobile platform support",
        r"\b(?:web\s+only|website\s+only|no\s+mobile\s+app|without\s+(?:a\s+)?mobile\s+app)\b",
        r"\b(?:ios\s+and\s+android\s+app|native\s+mobile\s+app|publish\s+(?:to|on)\s+(?:the\s+)?app\s+store|play\s+store\s+release|download\s+from\s+(?:the\s+)?app\s+store)\b",
        "Is this project strictly a web application, or does it also require a native mobile app for iOS/Android?",
    ),
    (
        "Offline vs real-time connectivity",
        r"\b(?:work\s+(?:fully|completely|entirely)\s+offline|must\s+work\s+offline|no\s+internet\s+required|offline[\s-]only)\b",
        r"\b(?:live\s+real[\s-]time\s+sync|real[\s-]time\s+(?:updates|tracking|chat|sync)|synchroniz(?:e|es|ing)\s+instantly\s+with\s+(?:the\s+)?cloud|instant(?:ly)?\s+(?:cloud\s+)?sync|cloud[\s-]only)\b",
        "Must the system operate completely offline, or does it rely on live instant cloud synchronization?",
    ),
]


def _split_sentences(text: str) -> List[Tuple[str, int, int]]:
    """Split text into sentence spans with exact character offsets."""
    spans: List[Tuple[str, int, int]] = []
    for match in re.finditer(r"[^.!?\n]+(?:[.!?]+|\n|$)", text):
        raw = match.group(0)
        stripped = raw.strip()
        if not stripped:
            continue
        lead = raw.find(stripped)
        start = match.start() + lead
        end = start + len(stripped)
        spans.append((stripped, start, end))
    return spans


def _pair_key(a: str, b: str) -> Tuple[str, str]:
    na = " ".join(a.lower().split())
    nb = " ".join(b.lower().split())
    return (na, nb) if na <= nb else (nb, na)


def verify_and_detect_contradictions(
    original_request: str,
    raw_contradictions: List[RawContradictionItem],
) -> Tuple[List[Contradiction], List[str]]:
    """
    Validate AI-detected contradictions against exact verbatim spans in `original_request`
    and run deterministic conflict-pattern checks as an independent safety net.
    """
    warnings: List[str] = []
    verified: List[Contradiction] = []
    seen_pairs: Set[Tuple[str, str]] = set()
    seen_topics: Set[str] = set()

    # 1. Verify AI-detected contradictions
    for item in raw_contradictions:
        match_a = validate_source_phrase(original_request, item.statement_a)
        match_b = validate_source_phrase(original_request, item.statement_b)
        if not match_a.is_valid or not match_b.is_valid:
            warnings.append(
                f"Rejected unverified contradiction '{item.topic}': one or both quotes were not found verbatim."
            )
            continue
        if match_a.matched_phrase is None or match_b.matched_phrase is None:
            continue

        pkey = _pair_key(match_a.matched_phrase, match_b.matched_phrase)
        if pkey in seen_pairs:
            continue
        # Ensure it's not quoting the exact same identical substring twice
        if match_a.start == match_b.start and match_a.end == match_b.end:
            continue

        seen_pairs.add(pkey)
        seen_topics.add(item.topic.strip().lower())
        verified.append(
            Contradiction(
                id=f"CON-{len(verified) + 1:02d}",
                topic=(item.topic or "Conflicting instructions").strip(),
                statement_a=match_a.matched_phrase,
                statement_b=match_b.matched_phrase,
                statement_a_start=match_a.start,
                statement_a_end=match_a.end,
                statement_b_start=match_b.start,
                statement_b_end=match_b.end,
                explanation=(
                    item.explanation or "These two statements appear to conflict."
                ).strip(),
                resolution_question=(
                    item.resolution_question
                    or "Which of these conflicting instructions should take priority?"
                ).strip(),
                severity=item.severity if isinstance(item.severity, Priority) else Priority.CRITICAL,
                evidence_label=EvidenceLabel.CONFLICTING_EVIDENCE,
            )
        )

    # 2. Deterministic conflict detector (safety net when LLM misses a conflict)
    sentences = _split_sentences(original_request)
    for topic, excl_pat, incl_pat, res_q in CONFLICT_RULES:
        if topic.lower() in seen_topics:
            continue
        excl_sent = None
        incl_sent = None
        for sent, s_start, s_end in sentences:
            if excl_sent is None and re.search(excl_pat, sent, re.IGNORECASE):
                excl_sent = (sent, s_start, s_end)
            elif incl_sent is None and re.search(incl_pat, sent, re.IGNORECASE):
                # Avoid false match if the inclusion match itself sits inside a negated clause
                if not re.search(r"\b(?:no|not|without|don['\u2019]t|do\s+not)\b", sent, re.IGNORECASE):
                    incl_sent = (sent, s_start, s_end)
            elif re.search(incl_pat, sent, re.IGNORECASE) and excl_sent is not None:
                if (s_start, s_end) != (excl_sent[1], excl_sent[2]):
                    if not re.search(r"\b(?:no|not|without|don['\u2019]t|do\s+not)\b", sent, re.IGNORECASE):
                        incl_sent = (sent, s_start, s_end)

        if excl_sent and incl_sent and (excl_sent[1], excl_sent[2]) != (incl_sent[1], incl_sent[2]):
            pkey = _pair_key(excl_sent[0], incl_sent[0])
            if pkey in seen_pairs:
                continue
            seen_pairs.add(pkey)
            seen_topics.add(topic.lower())
            verified.append(
                Contradiction(
                    id=f"CON-{len(verified) + 1:02d}",
                    topic=topic,
                    statement_a=excl_sent[0],
                    statement_b=incl_sent[0],
                    statement_a_start=excl_sent[1],
                    statement_a_end=excl_sent[2],
                    statement_b_start=incl_sent[1],
                    statement_b_end=incl_sent[2],
                    explanation=(
                        f"One statement excludes '{topic.lower()}' while another requests functionality requiring it."
                    ),
                    resolution_question=res_q,
                    severity=Priority.CRITICAL,
                    evidence_label=EvidenceLabel.CONFLICTING_EVIDENCE,
                )
            )

    return verified, warnings
