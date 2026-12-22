"""Requirement analysis and controlled clarification re-analysis endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request

from app.core.config import Settings, get_settings
from app.core.rate_limit import rate_limiter
from app.schemas.analysis import AnalysisResponse
from app.schemas.request import AnalyzeRequest, ClarifyReanalysisRequest
from app.services.analysis_service import AnalysisService
from app.services.gemini_service import GeminiService, GeminiServiceError

router = APIRouter(prefix="/api", tags=["Analysis"])


def get_analysis_service(
    settings: Settings = Depends(get_settings),
) -> AnalysisService:
    """Dependency provider for AnalysisService (overridden cleanly in tests)."""
    return AnalysisService(GeminiService(settings))


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_project_request(
    request: Request,
    payload: AnalyzeRequest,
    settings: Settings = Depends(get_settings),
    service: AnalysisService = Depends(get_analysis_service),
) -> AnalysisResponse:
    """Run the 9-stage requirement intelligence pipeline on a raw client request."""
    rate_limiter.check(request, "analyze", settings.rate_limit_analyze_per_minute)

    original = payload.project_request
    trimmed_len = len(original.strip())

    if trimmed_len < settings.min_request_length:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Project request is too short. Please enter at least "
                f"{settings.min_request_length} characters so the analysis is meaningful."
            ),
        )

    if len(original) > settings.max_request_length:
        raise HTTPException(
            status_code=413,
            detail=(
                f"Project request exceeds the maximum limit of "
                f"{settings.max_request_length:,} characters."
            ),
        )

    try:
        return await service.run_analysis(original)
    except GeminiServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/analyze/clarify", response_model=AnalysisResponse)
async def reanalyze_with_clarifications(
    request: Request,
    payload: ClarifyReanalysisRequest,
    settings: Settings = Depends(get_settings),
    service: AnalysisService = Depends(get_analysis_service),
) -> AnalysisResponse:
    """
    Controlled re-analysis incorporating explicit client clarification answers while
    keeping the original request verbatim and recording an audit trail entry.
    """
    rate_limiter.check(request, "analyze", settings.rate_limit_analyze_per_minute)

    if len(payload.original_request) > settings.max_request_length:
        raise HTTPException(
            status_code=413,
            detail=(
                f"Original request exceeds the maximum limit of "
                f"{settings.max_request_length:,} characters."
            ),
        )

    try:
        return await service.run_clarification_reanalysis(
            original_request=payload.original_request,
            answered_questions=payload.answered_questions,
            previous_analysis_id=payload.previous_analysis_id,
        )
    except GeminiServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
