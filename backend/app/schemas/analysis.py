"""Complete BriefReady 2.0 analysis response schema and raw LLM structured output schema."""

from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.brief import ProjectBrief
from app.schemas.requirement import (
    ApprovalStatus,
    AuditTrailEntry,
    ClarificationQuestion,
    Contradiction,
    Deliverable,
    DeliverableStatus,
    EvidenceSpan,
    MissingInformation,
    PipelineStageRecord,
    Priority,
    RejectedEvidenceRecord,
    Requirement,
    RequirementCategory,
    RequirementPolarity,
    ScopeBreakdown,
)


class AnalysisSummary(BaseModel):
    """Computed counts derived strictly from validated analysis items."""

    total_extracted_count: int = 0
    confirmed_count: int = 0
    unclear_count: int = 0
    missing_count: int = 0
    contradictions_count: int = 0
    negated_count: int = 0
    conditional_count: int = 0
    deliverables_count: int = 0
    confirmed_deliverables_count: int = 0
    suggested_deliverables_count: int = 0
    optional_deliverables_count: int = 0
    critical_questions_count: int = 0
    total_questions_count: int = 0
    questions_awaiting_answers: int = 0
    warnings_count: int = 0
    rejected_evidence_count: int = 0
    downgraded_evidence_count: int = 0


class AnalysisResponse(BaseModel):
    """Final validated response returned by POST /api/analyze and /api/analyze/clarify."""

    analysis_id: str
    original_request: str
    project_title: str
    project_category: Optional[str] = None
    approval_status: ApprovalStatus = ApprovalStatus.AWAITING_CLARIFICATION
    summary: AnalysisSummary
    confirmed_requirements: List[Requirement] = Field(default_factory=list)
    unclear_requirements: List[Requirement] = Field(default_factory=list)
    missing_information: List[MissingInformation] = Field(default_factory=list)
    contradictions: List[Contradiction] = Field(default_factory=list)
    evidence_spans: List[EvidenceSpan] = Field(default_factory=list)
    questions: List[ClarificationQuestion] = Field(default_factory=list)
    deliverables: List[Deliverable] = Field(default_factory=list)
    scope_breakdown: ScopeBreakdown = Field(default_factory=ScopeBreakdown)
    brief: ProjectBrief
    rejected_evidence: List[RejectedEvidenceRecord] = Field(default_factory=list)
    pipeline_stages: List[PipelineStageRecord] = Field(default_factory=list)
    audit_trail: List[AuditTrailEntry] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    model_used: str = "gemini"
    analyzed_at: str
    input_language_note: str = (
        "Optimized for English input. Multilingual support is planned for a future release."
    )


class ExampleRequestItem(BaseModel):
    """Sample project request returned by GET /api/examples."""

    id: str
    title: str
    category: str
    scenario_tag: Optional[str] = None
    short_description: str
    request_text: str
    is_demo: bool = True


# ---------------------------------------------------------------------------
# Internal LLM structured-output schemas (strictly parsed & then validated)
# ---------------------------------------------------------------------------


class RawConfirmedItem(BaseModel):
    id: str = Field(description="Unique short ID like CONF-01")
    requirement: str = Field(description="Clear statement of the explicitly requested item.")
    category: RequirementCategory = Field(
        default=RequirementCategory.FUNCTIONAL,
        description="Most specific requirement category.",
    )
    source_phrase: str = Field(
        description="EXACT verbatim substring copied from the user's original request."
    )
    explanation: str = Field(
        description="Why this phrase directly confirms the requirement without assumptions."
    )
    polarity: RequirementPolarity = Field(
        default=RequirementPolarity.AFFIRMATIVE,
        description="Use 'negated' if the client explicitly forbids/excludes it; 'conditional' if optional/future/if-budget-permits; otherwise 'affirmative'.",
    )
    priority: Priority = Field(default=Priority.IMPORTANT)
    related_field: str = Field(default="scope")


class RawUnclearItem(BaseModel):
    id: str = Field(description="Unique short ID like UNCL-01")
    requirement: str = Field(description="What aspect of the request is ambiguous or conditional.")
    category: RequirementCategory = Field(default=RequirementCategory.FUNCTIONAL)
    source_phrase: str = Field(
        description="EXACT verbatim substring from the original request that creates ambiguity."
    )
    explanation: str = Field(description="Why this phrase is insufficiently defined.")
    polarity: RequirementPolarity = Field(default=RequirementPolarity.AFFIRMATIVE)
    clarification_needed: str = Field(
        description="Specific decision or measurable criterion required to clarify it."
    )
    suggested_question: str = Field(
        description="Concrete question to ask the client to resolve this ambiguity."
    )
    priority: Priority = Field(default=Priority.IMPORTANT)
    related_field: str = Field(default="scope")


class RawMissingItem(BaseModel):
    id: str = Field(description="Unique short ID like MISS-01")
    field: str = Field(description="The missing decision or information item.")
    category: RequirementCategory = Field(default=RequirementCategory.FUNCTIONAL)
    reason: str = Field(
        description="Why this gap matters specifically for this project request."
    )
    priority: Priority = Field(default=Priority.IMPORTANT)
    related_area: str = Field(default="scope")


class RawContradictionItem(BaseModel):
    id: str = Field(description="Unique short ID like CON-01")
    topic: str = Field(description="Short topic of conflict, e.g., User authentication.")
    statement_a: str = Field(description="EXACT verbatim quote of the first conflicting instruction.")
    statement_b: str = Field(description="EXACT verbatim quote of the second conflicting instruction.")
    explanation: str = Field(description="Why these two instructions conflict.")
    resolution_question: str = Field(description="Question asking the client to choose or reconcile.")
    severity: Priority = Field(default=Priority.CRITICAL)


class RawQuestionItem(BaseModel):
    id: str = Field(description="Unique short ID like Q-01")
    question: str = Field(description="Clear, polite, actionable client clarification question.")
    priority: Priority = Field(default=Priority.IMPORTANT)
    related_requirement_id: Optional[str] = Field(
        default=None,
        description="Matching CONF/UNCL/MISS/CON ID if applicable, otherwise null.",
    )
    reason: str = Field(description="Why asking this question reduces risk or ambiguity.")
    suggested_options: List[str] = Field(
        default_factory=list,
        description="2-4 concise possible answer options for the client, or empty list.",
    )
    impact_if_unanswered: str = Field(
        default="May cause assumptions, rework, or scope drift during implementation.",
        description="Concrete delivery impact if this question stays unanswered.",
    )


class RawDeliverableItem(BaseModel):
    id: str = Field(description="Unique short ID like DEL-01")
    name: str = Field(description="Short deliverable title.")
    description: str = Field(description="Concise description of the deliverable.")
    status: DeliverableStatus = Field(
        description="Use 'confirmed' ONLY if explicitly requested with an exact source_phrase; 'to_be_confirmed' for unresolved work; 'optional_recommendation' for system suggestions."
    )
    related_requirement_id: Optional[str] = Field(default=None)
    source_phrase: Optional[str] = Field(
        default=None,
        description="EXACT verbatim substring from original request if status is 'confirmed'; null otherwise.",
    )
    acceptance_criteria: Optional[str] = Field(
        default=None,
        description="Measurable completion criteria grounded in the request, or null if TBC.",
    )
    dependency: Optional[str] = Field(default=None)
    explanation: Optional[str] = Field(
        default=None,
        description="Why this optional/suggested deliverable is helpful to clarify.",
    )


class RawBriefDraft(BaseModel):
    title: str = Field(description="Concise project title grounded in the request.")
    executive_summary: str = Field(
        description="Concise 1-3 sentence executive summary using confirmed facts only."
    )
    business_objective: str = Field(
        description="Explicitly stated business objective, or literally 'To be confirmed'."
    )
    target_audience: str = Field(
        description="Explicitly stated target users/audience, or literally 'To be confirmed'."
    )
    objectives: List[str] = Field(default_factory=list)
    confirmed_scope: str = Field(
        description="Confirmed scope summary only. State 'To be confirmed' where boundaries are unstated."
    )
    features: List[str] = Field(default_factory=list)
    assumptions_and_exclusions: List[str] = Field(
        default_factory=list,
        description="Explicit exclusions stated by the client plus clearly labeled open assumptions needing confirmation.",
    )
    constraints: List[str] = Field(default_factory=list)
    timeline: str = Field(
        description="Explicit concrete timeline/deadline if stated, otherwise literally 'To be confirmed'."
    )
    budget: str = Field(
        description="Explicit budget/range if stated, otherwise literally 'To be confirmed'."
    )
    responsibilities: List[str] = Field(default_factory=list)
    dependencies: List[str] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)
    acceptance_criteria: List[str] = Field(default_factory=list)
    out_of_scope: List[str] = Field(
        default_factory=list,
        description="Features explicitly excluded by negation or deferred to future phases.",
    )
    potential_scope_expansion: List[str] = Field(
        default_factory=list,
        description="Commonly assumed adjacent features NOT requested that could cause scope creep.",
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
    contradictions: List[RawContradictionItem] = Field(default_factory=list)
    questions: List[RawQuestionItem] = Field(default_factory=list)
    deliverables: List[RawDeliverableItem] = Field(default_factory=list)
    brief: RawBriefDraft
