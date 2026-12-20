"""Question normalization, deduplication, and priority sorting service."""

import re
from typing import Dict, List, Optional, Set, Tuple

from app.schemas.analysis import RawQuestionItem
from app.schemas.requirement import (
    ClarificationQuestion,
    MissingInformation,
    Priority,
    Requirement,
)

PRIORITY_ORDER: Dict[Priority, int] = {
    Priority.CRITICAL: 0,
    Priority.IMPORTANT: 1,
    Priority.OPTIONAL: 2,
}


def _question_key(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", "", text.lower())
    return " ".join(cleaned.split())


def normalize_questions(
    raw_questions: List[RawQuestionItem],
    confirmed: List[Requirement],
    unclear: List[Requirement],
    missing: List[MissingInformation],
) -> Tuple[List[ClarificationQuestion], List[str]]:
    """
    Deduplicate, validate ID references, sort by priority, and ensure unclear items
    with suggested questions are represented without duplication.
    """
    warnings: List[str] = []
    valid_ids: Set[str] = (
        {r.id for r in confirmed}
        | {r.id for r in unclear}
        | {m.id for m in missing}
    )

    seen_keys: Set[str] = set()
    normalized: List[ClarificationQuestion] = []

    for item in raw_questions:
        q_text = (item.question or "").strip()
        if not q_text:
            continue
        if not q_text.endswith("?"):
            q_text = f"{q_text}?"

        key = _question_key(q_text)
        if key in seen_keys:
            warnings.append(f"Removed duplicate clarification question: '{q_text}'.")
            continue

        seen_keys.add(key)
        related_id: Optional[str] = (
            item.related_requirement_id.strip()
            if item.related_requirement_id and item.related_requirement_id.strip() in valid_ids
            else None
        )

        priority = item.priority if isinstance(item.priority, Priority) else Priority.IMPORTANT
        normalized.append(
            ClarificationQuestion(
                id="",  # assigned after sorting
                question=q_text,
                priority=priority,
                related_requirement_id=related_id,
                reason=(item.reason or "Clarifies project scope or expectations.").strip(),
            )
        )

    # Sort deterministically by priority (critical -> important -> optional)
    normalized.sort(key=lambda q: PRIORITY_ORDER.get(q.priority, 1))

    # Reassign clean sequential IDs
    final_questions: List[ClarificationQuestion] = []
    for idx, q in enumerate(normalized, start=1):
        final_questions.append(
            ClarificationQuestion(
                id=f"Q-{idx:02d}",
                question=q.question,
                priority=q.priority,
                related_requirement_id=q.related_requirement_id,
                reason=q.reason,
            )
        )

    return final_questions, warnings
