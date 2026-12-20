"""Requirement analysis endpoint."""

from fastapi import APIRouter, Depends, HTTPException

from app.core.config import Settings, get_settings
from app.schemas.analysis import AnalysisResponse
from app.schemas.request import AnalyzeRequest
from app.services.analysis_service import AnalysisService
from app.services.gemini_service import GeminiService, GeminiServiceError

router = APIRouter(prefix="/api", tags=["Analysis"])


def get_analysis_service(
    settings: Settings = Depends(get_settings),
) -> AnalysisService:
    """Dependency provider for AnalysisService (easy to override in tests)."""
    return AnalysisService(GeminiService(settings))


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_project_request(
    payload: AnalyzeRequest,
    settings: Settings = Depends(get_settings),
    service: AnalysisService = Depends(get_analysis_service),
) -> AnalysisResponse:
    """
    Analyze an informal project request, validate all quoted evidence,
    and return a strictly typed structured analysis response.
    """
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
