"""Deterministic evidence validator ensuring every quote exists in the original request."""

from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass(frozen=True)
class EvidenceMatch:
    """Result of verifying a quoted phrase against the original input."""

    is_valid: bool
    matched_phrase: Optional[str] = None
    start: Optional[int] = None
    end: Optional[int] = None
    reason: str = ""


def _build_normalized_index(text: str) -> Tuple[str, List[int]]:
    """
    Collapse consecutive whitespace into a single space while tracking
    the original character index for every character in the normalized string.
    """
    norm_chars: List[str] = []
    index_map: List[int] = []
    in_space = False

    for idx, ch in enumerate(text):
        if ch.isspace():
            if not in_space and norm_chars:
                norm_chars.append(" ")
                index_map.append(idx)
            in_space = True
        else:
            norm_chars.append(ch)
            index_map.append(idx)
            in_space = False

    # Strip trailing normalized space
    while norm_chars and norm_chars[-1] == " ":
        norm_chars.pop()
        index_map.pop()

    return "".join(norm_chars), index_map


def _normalize_whitespace(text: str) -> str:
    return " ".join(text.split())


def _strip_wrapping_quotes(phrase: str) -> str:
    stripped = phrase.strip()
    pairs = [('"', '"'), ("'", "'"), ("\u201c", "\u201d"), ("\u2018", "\u2019")]
    for left, right in pairs:
        if len(stripped) >= 2 and stripped.startswith(left) and stripped.endswith(right):
            return stripped[1:-1].strip()
    return stripped


def validate_source_phrase(original_request: str, source_phrase: Optional[str]) -> EvidenceMatch:
    """
    Verify that `source_phrase` truly appears in `original_request`.

    Checks in strict order:
    1. Reject empty/whitespace/punctuation-only phrases.
    2. Reject ellipses used to stitch non-contiguous clauses.
    3. Exact verbatim match.
    4. Case-insensitive exact match (returns the original-case slice).
    5. Whitespace-normalized match (returns the original slice spanning matched chars).
    6. Retries steps 3-5 once after stripping wrapping quotation marks if present.
    """
    if not source_phrase or not source_phrase.strip():
        return EvidenceMatch(is_valid=False, reason="Source phrase is empty.")

    raw_candidate = source_phrase.strip()
    if "..." in raw_candidate or "\u2026" in raw_candidate:
        return EvidenceMatch(
            is_valid=False,
            reason="Source phrase contains ellipses combining non-contiguous text.",
        )

    candidates = [raw_candidate]
    unquoted = _strip_wrapping_quotes(raw_candidate)
    if unquoted and unquoted != raw_candidate:
        candidates.append(unquoted)

    norm_original, idx_map = _build_normalized_index(original_request)
    norm_original_lower = norm_original.lower()
    original_lower = original_request.lower()

    for candidate in candidates:
        if not any(ch.isalnum() for ch in candidate):
            continue

        # 1. Exact substring match
        pos = original_request.find(candidate)
        if pos != -1:
            end = pos + len(candidate)
            return EvidenceMatch(
                is_valid=True,
                matched_phrase=original_request[pos:end],
                start=pos,
                end=end,
                reason="Exact verbatim match.",
            )

        # 2. Case-insensitive verbatim match (preserve original casing)
        pos_lower = original_lower.find(candidate.lower())
        if pos_lower != -1:
            end = pos_lower + len(candidate)
            return EvidenceMatch(
                is_valid=True,
                matched_phrase=original_request[pos_lower:end],
                start=pos_lower,
                end=end,
                reason="Case-insensitive verbatim match; original casing retained.",
            )

        # 3. Whitespace-normalized match (case-insensitive)
        norm_candidate = _normalize_whitespace(candidate).lower()
        if not norm_candidate:
            continue

        norm_pos = norm_original_lower.find(norm_candidate)
        if norm_pos != -1:
            norm_end = norm_pos + len(norm_candidate) - 1
            if norm_pos < len(idx_map) and norm_end < len(idx_map):
                orig_start = idx_map[norm_pos]
                orig_end = idx_map[norm_end] + 1
                return EvidenceMatch(
                    is_valid=True,
                    matched_phrase=original_request[orig_start:orig_end],
                    start=orig_start,
                    end=orig_end,
                    reason="Whitespace-normalized match; original phrase retained.",
                )

    return EvidenceMatch(
        is_valid=False,
        reason="Source phrase was not found in the original project request.",
    )
