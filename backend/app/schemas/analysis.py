"""Complete analysis response schema and raw LLM structured output schema."""

from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.brief import ProjectBrief
from app.schemas.requirement import (
    ClarificationQuestion,
    Deliverable,
    DeliverableStatus,
    EvidenceSpan,
    MissingInformation,
    Priority,
    Requirement,
)


class AnalysisSummary(BaseModel):
    """Computed counts derived strictly from validated analysis items."""

    confirmed_count: int = 0
    unclear_count: int = 0
    missing_count: int = 0
    deliverables_count: int = 0
    confirmed_deliverables_count: int = 0
    suggested_deliverables_count: int = 0
    critical_questions_count: int = 0
    total_questions_count: int = 0
    warnings_count: int = 0
    rejected_evidence_count: int = 0


class AnalysisResponse(BaseModel):
    """Final validated response returned by POST /api/analyze."""

    analysis_id: str
    original_request: str
    project_title: str
    project_category: Optional[str] = None
    summary: AnalysisSummary
    confirmed_requirements: List[Requirement] = Field(default_factory=list)
    unclear_requirements: List[Requirement] = Field(default_factory=list)
    missing_information: List[MissingInformation] = Field(default_factory=list)
    evidence_spans: List[EvidenceSpan] = Field(default_factory=list)
    questions: List[ClarificationQuestion] = Field(default_factory=list)
    deliverables: List[Deliverable] = Field(default_factory=list)
    brief: ProjectBrief
    warnings: List[str] = Field(default_factory=list)
    model_used: str = "gemini"
    analyzed_at: str


class ExampleRequestItem(BaseModel):
    """Sample project request returned by GET /api/examples."""

    id: str
    title: str
    category: str
    short_description: str
    request_text: str


# ---------------------------------------------------------------------------
# Internal LLM structured-output schemas (strictly parsed & then validated)
# ---------------------------------------------------------------------------


class RawConfirmedItem(BaseModel):
    id: str = Field(description="Unique short ID like CONF-01")
    requirement: str = Field(description="Clear statement of the explicitly requested item.")
    source_phrase: str = Field(
        description="EXACT verbatim substring copied from the user's original request."
    )
    explanation: str = Field(
        description="Why this phrase directly confirms the requirement without assumptions."
    )
    priority: Priority = Field(default=Priority.IMPORTANT)
    related_field: str = Field(
        default="scope",
        description="Area such as objective, scope, feature, deliverable, constraint, timeline, audience, budget, responsibility, or technical.",
    )
    confidence: Optional[float] = Field(
        default=None,
        description="Optional AI-estimated indicator from 0.0 to 1.0.",
    )


class RawUnclearItem(BaseModel):
    id: str = Field(description="Unique short ID like UNCL-01")
    requirement: str = Field(description="What aspect of the request is ambiguous.")
    source_phrase: str = Field(
        description="EXACT verbatim substring from the original request that creates ambiguity."
    )
    explanation: str = Field(description="Why this phrase is insufficiently defined.")
    clarification_needed: str = Field(
        description="Specific decision or measurable criterion required to clarify it."
    )
    suggested_question: str = Field(
        description="Concrete question to ask the client to resolve this ambiguity."
    )
    priority: Priority = Field(default=Priority.IMPORTANT)
    related_field: str = Field(default="scope")
    confidence: Optional[float] = Field(default=None)


class RawMissingItem(BaseModel):
    id: str = Field(description="Unique short ID like MISS-01")
    field: str = Field(description="The missing decision or information item.")
    reason: str = Field(
        description="Why this gap matters specifically for this project request."
    )
    priority: Priority = Field(default=Priority.IMPORTANT)
    related_area: str = Field(
        default="scope",
        description="Project area such as scope, timeline, content, integrations, budget, deployment, security, or ownership.",
    )


class RawQuestionItem(BaseModel):
    id: str = Field(description="Unique short ID like Q-01")
    question: str = Field(description="Clear, polite, actionable client clarification question.")
    priority: Priority = Field(default=Priority.IMPORTANT)
    related_requirement_id: Optional[str] = Field(
        default=None,
        description="Matching CONF/UNCL/MISS ID if applicable, otherwise null.",
    )
    reason: str = Field(description="Why asking this question reduces risk or ambiguity.")


class RawDeliverableItem(BaseModel):
    id: str = Field(description="Unique short ID like DEL-01")
    name: str = Field(description="Short deliverable title.")
    description: str = Field(description="Concise description of the deliverable.")
    status: DeliverableStatus = Field(
        description="Use 'confirmed' ONLY if explicitly requested in the input with an exact source_phrase; otherwise use 'suggested_tbc'."
    )
    source_phrase: Optional[str] = Field(
        default=None,
        description="EXACT verbatim substring from original request if status is 'confirmed'; null for 'suggested_tbc'.",
    )


class RawBriefDraft(BaseModel):
    title: str = Field(description="Concise project title grounded in the request.")
    overview: str = Field(
        description="Brief 1-3 sentence overview using confirmed facts only. Mention gaps honestly."
    )
    objectives: List[str] = Field(
        default_factory=list,
        description="Explicitly stated business or project objectives only.",
    )
    scope: str = Field(
        description="Confirmed scope summary only. State 'To be confirmed' where boundaries are unstated."
    )
    features: List[str] = Field(
        default_factory=list,
        description="Explicitly mentioned features only. Do NOT add assumed features.",
    )
    constraints: List[str] = Field(
        default_factory=list,
        description="Explicitly stated constraints only (budget, tech, deadlines, etc.).",
    )
    timeline: str = Field(
        description="Explicit timeline/deadline if stated, otherwise literally 'To be confirmed'."
    )
    responsibilities: List[str] = Field(
        default_factory=list,
        description="Explicitly stated responsibilities only. Leave empty if none stated.",
    )
    dependencies: List[str] = Field(
        default_factory=list,
        description="Explicitly stated dependencies only. Leave empty if none stated.",
    )


class RawGeminiAnalysis(BaseModel):
    """Schema passed directly to Google Gen AI response_schema."""

    project_title: str = Field(description="Concise, descriptive project title.")
    project_category: str = Field(
        description="Short category like Website, E-commerce, Mobile App, Dashboard, API/Backend, Automation, AI/ML, or General."
    )
    confirmed_requirements: List[RawConfirmedItem] = Field(default_factory=list)
    unclear_requirements: List[RawUnclearItem] = Field(default_factory=list)
    missing_information: List[RawMissingItem] = Field(default_factory=list)
    questions: List[RawQuestionItem] = Field(default_factory=list)
    deliverables: List[RawDeliverableItem] = Field(default_factory=list)
    brief: RawBriefDraft
