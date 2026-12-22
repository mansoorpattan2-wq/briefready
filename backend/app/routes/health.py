"""Health check endpoint exposing safe operational readiness metadata."""

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings

router = APIRouter(prefix="/api", tags=["Health"])


@router.get("/health")
async def health_check(settings: Settings = Depends(get_settings)) -> dict:
    """Return API status without exposing secrets."""
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
        "ai_configured": settings.gemini_configured,
        "model": settings.gemini_model if settings.gemini_configured else None,
        "pipeline_stages": 9,
        "features": {
            "evidence_validation": True,
            "semantic_verification": True,
            "contradiction_detection": True,
            "clarification_reanalysis": True,
            "benchmark_lab": True,
            "pdf_export": True,
            "json_export": True,
            "rate_limiting": True,
            "agentic_stage1_experimental": settings.briefready_agentic_enabled,
        },
        "data_persistence_mode": "browser_local_storage",
    }
