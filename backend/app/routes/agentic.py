"""Feature-flagged experimental BriefReady 2.5 Stage 1 LangGraph agentic endpoint."""

from fastapi import APIRouter, Depends, HTTPException, Request

from app.core.config import Settings, get_settings
from app.core.rate_limit import rate_limiter
from app.llm.adapter import StructuredLLMAdapter
from app.llm.gemini_adapter import GeminiStructuredAdapter
from app.orchestration.graph import run_requirement_agent_workflow
from app.orchestration.state import AgenticRequirementResponse
from app.schemas.request import AnalyzeRequest

router = APIRouter(prefix="/api/agentic", tags=["Agentic (Experimental)"])


def get_llm_adapter(
    settings: Settings = Depends(get_settings),
) -> StructuredLLMAdapter:
    """Dependency provider for the provider-independent LLM adapter (mockable in tests)."""
    return GeminiStructuredAdapter(settings)


@router.get("/status")
async def get_agentic_status(settings: Settings = Depends(get_settings)) -> dict:
    """Report whether the experimental Stage 1 LangGraph workflow is enabled."""
    return {
        "enabled": settings.briefready_agentic_enabled,
        "stage": "2.5-stage-2",
        "orchestrator": "langgraph",
        "implemented_agents": [
            "requirement_agent",
            "evidence_verification_agent",
            "clarification_agent",
        ],
        "deterministic_validators_connected": [
            "evidence_validator",
            "semantic_validator",
            "contradiction_validator",
            "response_validator._dedupe_key",
        ],
        "future_agents_planned": [
            "scope_risk_agent",
            "brief_compiler_agent",
        ],
    }


@router.post("/analyze/requirements", response_model=AgenticRequirementResponse)
async def run_agentic_requirement_analysis(
    request: Request,
    payload: AnalyzeRequest,
    settings: Settings = Depends(get_settings),
    llm_adapter: StructuredLLMAdapter = Depends(get_llm_adapter),
) -> AgenticRequirementResponse:
    """
    Experimental BriefReady 2.5 Stage 1 endpoint.

    Disabled by default unless `BRIEFREADY_AGENTIC_ENABLED=true`.
    Legacy `/api/analyze` remains 100% unaffected regardless of this flag.
    """
    if not settings.briefready_agentic_enabled:
        raise HTTPException(
            status_code=503,
            detail=(
                "Experimental agentic workflow is disabled. "
                "Set BRIEFREADY_AGENTIC_ENABLED=true on the backend to enable Stage 1."
            ),
        )

    rate_limiter.check(request, "analyze", settings.rate_limit_analyze_per_minute)

    original = payload.project_request
    if len(original.strip()) < settings.min_request_length:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Project request is too short. Please enter at least "
                f"{settings.min_request_length} characters."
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

    result = await run_requirement_agent_workflow(
        original_text=original,
        llm_adapter=llm_adapter,
        max_retries=settings.agentic_max_retries,
    )
    if result.workflow_status == "failed" and result.errors:
        last = result.errors[-1]
        status_map = {
            "llm_not_configured": 503,
            "llm_timeout": 504,
            "rate_limited": 429,
            "empty_input": 422,
        }
        raise HTTPException(
            status_code=status_map.get(last.error_code, 502),
            detail=last.message,
        )
    return result
