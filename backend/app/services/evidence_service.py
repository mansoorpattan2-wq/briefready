"""Evidence span ordering and traceability utilities (foundation for Round 3)."""

from typing import List

from app.schemas.requirement import EvidenceSpan


def sort_evidence_spans(spans: List[EvidenceSpan]) -> List[EvidenceSpan]:
    """
    Sort evidence spans by start position ascending, longest span first on ties.
    This enables deterministic highlighting in the original request viewer.
    """
    return sorted(spans, key=lambda s: (s.start, -(s.end - s.start), s.requirement_id))
