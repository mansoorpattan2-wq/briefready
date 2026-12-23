"""Strongly typed shared state & agentic models for BriefReady 2.5 LangGraph workflows."""

from enum import Enum
from typing import Any, Dict, List, Optional
from typing_extensions import TypedDict

from pydantic import BaseModel, Field

from app.schemas.brief import ProjectBrief
from app.schemas.requirement import (
    ApprovalStatus,
    AuditTrailEntry,
    ClarificationQuestion,
    Contradiction,
    RequirementPolarity,
)


class AgentRequirementClassification(str, Enum):
    """Five-state agentic requirement classification defined for BriefReady 2.5."""

    CONFIRMED = "CONFIRMED"
    INFERRED = "INFERRED"
    UNCLEAR = "UNCLEAR"
    CONDITIONAL = "CONDITIONAL"
    DEFERRED = "DEFERRED"


class QualitativeConfidence(str, Enum):
    """Explainable qualitative evidence label (never an uncalibrated percentage)."""

    STRONG_EVIDENCE = "strong_evidence"
    NEEDS_CLARIFICATION = "needs_clarification"
    CONDITIONAL_SCOPE = "conditional_scope"
    INSUFFICIENT_INFORMATION = "insufficient_information"
    REJECTED_EVIDENCE = "rejected_evidence"


class AgentRequirementItem(BaseModel):
    """A single structured requirement extracted by the Requirement Agent."""

    id: str
    requirement: str = Field(..., min_length=1)
    category: str = Field(
        default="functional",
        description=(
            "One of: project_objective, functional, non_functional, technical_constraint, "
            "deliverable, user_role, integration, dependency, timeline, budget, "
            "conditional, deferred, unresolved."
        ),
    )
    classification: AgentRequirementClassification = AgentRequirementClassification.UNCLEAR
    source_quote: Optional[str] = Field(
        default=None,
        description="Exact verbatim phrase from the original request, or null if absent.",
    )
    source_start: Optional[int] = Field(default=None, ge=0)
    source_end: Optional[int] = Field(default=None, ge=0)
    polarity: RequirementPolarity = RequirementPolarity.AFFIRMATIVE
    confidence_label: QualitativeConfidence = QualitativeConfidence.NEEDS_CLARIFICATION
    validation_status: str = Field(default="pending_validation")
    validation_reason: Optional[str] = None
    is_conditional: bool = False
    is_deferred: bool = False
    explanation: str = Field(default="")


class EvidenceRecord(BaseModel):
    """Source-provenance record emitted by deterministic evidence validation."""

    requirement_id: str
    attempted_quote: Optional[str] = None
    verified_quote: Optional[str] = None
    start: Optional[int] = Field(default=None, ge=0)
    end: Optional[int] = Field(default=None, ge=0)
    is_valid: bool
    reason: str
    validator: str = "evidence_validator"


class ValidationResultRecord(BaseModel):
    """Outcome of running verbatim + semantic + deduplication guards on a requirement."""

    requirement_id: str
    original_classification: AgentRequirementClassification
    final_classification: AgentRequirementClassification
    passed: bool
    action: str = Field(description="accepted | downgraded | rejected | deduplicated")
    reasons: List[str] = Field(default_factory=list)


class UnresolvedInformationItem(BaseModel):
    """Explicit gap reported when information is missing rather than guessed."""

    id: str
    field: str
    category: str = "unresolved"
    reason: str
    priority: str = "important"


class ProjectMetadata(BaseModel):
    """Lightweight project-level metadata extracted alongside requirements."""

    project_title: str = "To be confirmed"
    project_name: Optional[str] = None
    client_name: Optional[str] = None
    project_context: Optional[str] = None
    project_category: str = "General"
    input_length_chars: int = 0
    pipeline_mode: str = "agentic_langgraph_v2_5_round2"
    model_used: Optional[str] = None
    analysis_version: int = 1


class AgentExecutionTraceEntry(BaseModel):
    """Immutable execution trace record for each workflow node / agent call."""

    node: str
    agent: str
    status: str  # completed | warning | failed | retried
    started_at: str
    duration_ms: float = 0.0
    attempt: int = 1
    summary: str
    error_code: Optional[str] = None


class AgentErrorRecord(BaseModel):
    """Structured non-sensitive error entry stored in shared state."""

    node: str
    error_code: str
    message: str
    retryable: bool = False


class RetryMetadata(BaseModel):
    """Tracks controlled retry counts across workflow nodes."""

    max_retries: int = 1
    attempts_by_node: Dict[str, int] = Field(default_factory=dict)


class BriefReadyGraphState(TypedDict, total=False):
    """
    LangGraph-compatible shared state spanning current and future BriefReady 2.5 agents.

    Ownership discipline:
    - Requirement Agent writes: `project_metadata`, `requirements`, `unresolved_information`, `ambiguities`
    - Deterministic Validation node writes: `requirements` (validated), `evidence_records`, `validation_results`, `rejected_requirements`
    - Future agents (not yet implemented in Stage 1) own: `contradictions`, `clarification_questions`, `scope_analysis`, `final_brief`, `approval_status`
    """

    project_id: str
    original_text: str
    project_name: Optional[str]
    client_name: Optional[str]
    project_context: Optional[str]
    clarification_answers: List[Dict[str, Any]]
    analysis_version: int
    project_metadata: ProjectMetadata
    requirements: List[AgentRequirementItem]
    rejected_requirements: List[AgentRequirementItem]
    unresolved_information: List[UnresolvedInformationItem]
    evidence_records: List[EvidenceRecord]
    validation_results: List[ValidationResultRecord]
    ambiguities: List[str]
    contradictions: List[Contradiction]
    clarification_questions: List[ClarificationQuestion]
    clarification_mode: str
    verification_summary: Dict[str, int]
    scope_analysis: Dict[str, Any]
    agent_execution_trace: List[AgentExecutionTraceEntry]
    audit_trail: List[AuditTrailEntry]
    errors: List[AgentErrorRecord]
    retry_metadata: RetryMetadata
    preliminary_brief: Optional[ProjectBrief]
    final_brief: Optional[Dict[str, Any]]
    approval_status: ApprovalStatus
    workflow_status: str  # pending | completed | failed


class AgenticRequirementResponse(BaseModel):
    """Public typed API response for the BriefReady 2.5 3-agent LangGraph workflow."""

    project_id: str
    original_request: str = ""
    experimental: bool = True
    workflow_status: str
    architecture: str = "langgraph_hybrid_round2"
    approval_status: ApprovalStatus = ApprovalStatus.AWAITING_CLARIFICATION
    project_metadata: ProjectMetadata
    requirements: List[AgentRequirementItem] = Field(default_factory=list)
    rejected_requirements: List[AgentRequirementItem] = Field(default_factory=list)
    unresolved_information: List[UnresolvedInformationItem] = Field(default_factory=list)
    evidence_records: List[EvidenceRecord] = Field(default_factory=list)
    validation_results: List[ValidationResultRecord] = Field(default_factory=list)
    contradictions: List[Contradiction] = Field(default_factory=list)
    clarification_questions: List[ClarificationQuestion] = Field(default_factory=list)
    clarification_mode: str = "not_run"
    verification_summary: Dict[str, int] = Field(default_factory=dict)
    ambiguities: List[str] = Field(default_factory=list)
    preliminary_brief: Optional[ProjectBrief] = None
    agent_execution_trace: List[AgentExecutionTraceEntry] = Field(default_factory=list)
    audit_trail: List[AuditTrailEntry] = Field(default_factory=list)
    errors: List[AgentErrorRecord] = Field(default_factory=list)
    retry_metadata: RetryMetadata = Field(default_factory=RetryMetadata)
    summary: Dict[str, int] = Field(default_factory=dict)
    notice: str = (
        "PRELIMINARY / REQUIRES HUMAN REVIEW — Generated by BriefReady 2.5 "
        "(Requirement Agent + Evidence Verification Agent + Clarification Agent). "
        "Scope & Brief Compiler agents are reserved for Round 3."
    )
