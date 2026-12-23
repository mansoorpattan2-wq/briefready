"""Feature-flagged BriefReady 2.5 Round 2 three-agent LangGraph API endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from app.core.config import Settings, get_settings
from app.core.rate_limit import rate_limiter
from app.llm.adapter import StructuredLLMAdapter
from app.llm.gemini_adapter import GeminiStructuredAdapter
from app.orchestration.graph import run_requirement_agent_workflow
from app.orchestration.state import AgenticRequirementResponse
from app.schemas.requirement import AuditTrailEntry, QuestionStatus

router = APIRouter(prefix="/api/agentic", tags=["Agentic (Experimental)"])


class AgenticAnalyzeRequest(BaseModel):
    """Project creation + raw request payload for the 3-agent LangGraph workflow."""

    project_request: str = Field(..., min_length=1)
    project_name: Optional[str] = Field(default=None, max_length=160)
    client_name: Optional[str] = Field(default=None, max_length=160)
    project_context: Optional[str] = Field(default=None, max_length=4000)

    @field_validator("project_request")
    @classmethod
    def check_not_blank(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Project request cannot be empty or whitespace only.")
        return value


class AgenticClarificationResponseItem(BaseModel):
    """Single user response to a clarification question (supports answered/unknown/deferred/skipped)."""

    question_id: str = Field(..., min_length=1, max_length=40)
    question_text: str = Field(..., min_length=1, max_length=1000)
    status: QuestionStatus = QuestionStatus.ANSWERED
    answer: Optional[str] = Field(default=None, max_length=2000)
    related_requirement_id: Optional[str] = None

    @field_validator("answer")
    @classmethod
    def trim_answer(cls, value: Optional[str]) -> Optional[str]:
        return value.strip() if value else None


class AgenticClarifyRequest(BaseModel):
    """Controlled re-analysis request preserving immutable original requirements."""

    project_id: Optional[str] = None
    original_request: str = Field(..., min_length=1, max_length=50000)
    project_name: Optional[str] = Field(default=None, max_length=160)
    client_name: Optional[str] = Field(default=None, max_length=160)
    project_context: Optional[str] = Field(default=None, max_length=4000)
    responses: List[AgenticClarificationResponseItem] = Field(..., min_length=1)
    previous_version: int = Field(default=1, ge=1)
    previous_audit_trail: List[AuditTrailEntry] = Field(default_factory=list)


def get_llm_adapter(
    settings: Settings = Depends(get_settings),
) -> StructuredLLMAdapter:
    """Dependency provider for the provider-independent LLM adapter (mockable in tests)."""
    return GeminiStructuredAdapter(settings)


@router.get("/status")
async def get_agentic_status(settings: Settings = Depends(get_settings)) -> dict:
    """Report whether the experimental Round 2 three-agent LangGraph workflow is enabled."""
    return {
        "enabled": settings.briefready_agentic_enabled,
        "stage": "2.5-round-2",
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


def _ensure_enabled(settings: Settings) -> None:
    if not settings.briefready_agentic_enabled:
        raise HTTPException(
            status_code=503,
            detail=(
                "Experimental agentic workflow is disabled. "
                "Set BRIEFREADY_AGENTIC_ENABLED=true on the backend to enable it."
            ),
        )


def _raise_if_failed(result: AgenticRequirementResponse) -> None:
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


@router.post("/analyze/requirements", response_model=AgenticRequirementResponse)
async def run_agentic_requirement_analysis(
    request: Request,
    payload: AgenticAnalyzeRequest,
    settings: Settings = Depends(get_settings),
    llm_adapter: StructuredLLMAdapter = Depends(get_llm_adapter),
) -> AgenticRequirementResponse:
    """Run the 3-agent LangGraph workflow (gated by BRIEFREADY_AGENTIC_ENABLED)."""
    _ensure_enabled(settings)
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
        project_name=payload.project_name,
        client_name=payload.client_name,
        project_context=payload.project_context,
        llm_adapter=llm_adapter,
        max_retries=settings.agentic_max_retries,
    )
    _raise_if_failed(result)
    return result


@router.post("/analyze/clarify", response_model=AgenticRequirementResponse)
async def run_agentic_clarification_reanalysis(
    request: Request,
    payload: AgenticClarifyRequest,
    settings: Settings = Depends(get_settings),
    llm_adapter: StructuredLLMAdapter = Depends(get_llm_adapter),
) -> AgenticRequirementResponse:
    """
    Controlled re-analysis incorporating answered/unknown/deferred/skipped responses
    while keeping the original client text immutable and preserving audit history.
    """
    _ensure_enabled(settings)
    rate_limiter.check(request, "analyze", settings.rate_limit_analyze_per_minute)

    if len(payload.original_request) > settings.max_request_length:
        raise HTTPException(
            status_code=413,
            detail=(
                f"Original request exceeds the maximum limit of "
                f"{settings.max_request_length:,} characters."
            ),
        )

    # Validate that ANSWERED responses actually carry non-empty answer text
    cleaned_answers = []
    for item in payload.responses:
        if item.status == QuestionStatus.ANSWERED and not item.answer:
            raise HTTPException(
                status_code=422,
                detail=f"Question {item.question_id} is marked answered but has no answer text.",
            )
        cleaned_answers.append(item.model_dump(mode="json"))

    result = await run_requirement_agent_workflow(
        original_text=payload.original_request,
        project_id=payload.project_id,
        project_name=payload.project_name,
        client_name=payload.client_name,
        project_context=payload.project_context,
        clarification_answers=cleaned_answers,
        analysis_version=payload.previous_version + 1,
        previous_audit_trail=payload.previous_audit_trail,
        llm_adapter=llm_adapter,
        max_retries=settings.agentic_max_retries,
    )
    _raise_if_failed(result)
    return result