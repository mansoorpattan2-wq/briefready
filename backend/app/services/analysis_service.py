"""Orchestrates the full BriefReady requirement analysis pipeline."""

from datetime import datetime, timezone
import uuid

from app.schemas.analysis import AnalysisResponse, AnalysisSummary, RawGeminiAnalysis
from app.schemas.brief import TBC
from app.schemas.requirement import DeliverableStatus, Priority
from app.services.brief_service import build_grounded_brief
from app.services.evidence_service import sort_evidence_spans
from app.services.gemini_service import GeminiService
from app.services.question_service import normalize_questions
from app.validators.response_validator import validate_and_normalize_requirements


def build_analysis_response(
    original_request: str,
    raw: RawGeminiAnalysis,
    model_used: str,
) -> AnalysisResponse:
    """
    Deterministically validate, normalize, and assemble an AnalysisResponse
    from raw structured LLM output while keeping `original_request` untouched.
    """
    (
        confirmed,
        unclear,
        missing,
        deliverables,
        evidence_spans,
        req_warnings,
        rejected_count,
    ) = validate_and_normalize_requirements(original_request, raw)

    questions, q_warnings = normalize_questions(
        raw.questions, confirmed, unclear, missing
    )

    all_warnings = [*req_warnings, *q_warnings]
    sorted_spans = sort_evidence_spans(evidence_spans)

    project_title = (raw.project_title or "").strip() or (
        raw.brief.title.strip() if raw.brief and raw.brief.title else ""
    ) or TBC

    brief = build_grounded_brief(
        project_title=project_title,
        draft=raw.brief,
        confirmed=confirmed,
        unclear=unclear,
        missing=missing,
        deliverables=deliverables,
        questions=questions,
    )

    confirmed_del_count = sum(
        1 for d in deliverables if d.status == DeliverableStatus.CONFIRMED
    )
    suggested_del_count = len(deliverables) - confirmed_del_count
    critical_q_count = sum(1 for q in questions if q.priority == Priority.CRITICAL)

    summary = AnalysisSummary(
        confirmed_count=len(confirmed),
        unclear_count=len(unclear),
        missing_count=len(missing),
        deliverables_count=len(deliverables),
        confirmed_deliverables_count=confirmed_del_count,
        suggested_deliverables_count=suggested_del_count,
        critical_questions_count=critical_q_count,
        total_questions_count=len(questions),
        warnings_count=len(all_warnings),
        rejected_evidence_count=rejected_count,
    )

    return AnalysisResponse(
        analysis_id=f"br-{uuid.uuid4().hex[:12]}",
        original_request=original_request,
        project_title=project_title,
        project_category=(raw.project_category or "").strip() or None,
        summary=summary,
        confirmed_requirements=confirmed,
        unclear_requirements=unclear,
        missing_information=missing,
        evidence_spans=sorted_spans,
        questions=questions,
        deliverables=deliverables,
        brief=brief,
        warnings=all_warnings,
        model_used=model_used,
        analyzed_at=datetime.now(timezone.utc).isoformat(),
    )


class AnalysisService:
    """High-level analysis service combining Gemini AI + deterministic validation."""

    def __init__(self, gemini_service: GeminiService) -> None:
        self._gemini = gemini_service

    async def run_analysis(self, original_request: str) -> AnalysisResponse:
        raw, model_used = await self._gemini.analyze_request(original_request)
        return build_analysis_response(original_request, raw, model_used)
