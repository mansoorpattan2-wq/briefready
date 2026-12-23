"""Core requirement, contradiction, question, deliverable, scope, and audit schemas."""

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class Classification(str, Enum):
    """Three-state requirement classification system."""

    CONFIRMED = "confirmed"
    UNCLEAR = "unclear"
    MISSING = "missing"


class EvidenceLabel(str, Enum):
    """Explainable qualitative evidence strength (no uncalibrated probabilities)."""

    STRONG_EVIDENCE = "strong_evidence"
    NEEDS_CLARIFICATION = "needs_clarification"
    INSUFFICIENT_INFORMATION = "insufficient_information"
    CONFLICTING_EVIDENCE = "conflicting_evidence"


class RequirementPolarity(str, Enum):
    """Whether a statement requires, excludes, or conditionally mentions a feature."""

    AFFIRMATIVE = "affirmative"
    NEGATED = "negated"
    CONDITIONAL = "conditional"


class RequirementCategory(str, Enum):
    """Structured software requirements categories."""

    PROJECT_OBJECTIVE = "project_objective"
    TARGET_USERS = "target_users"
    FUNCTIONAL = "functional"
    NON_FUNCTIONAL = "non_functional"
    FEATURES_MODULES = "features_modules"
    UI_UX = "ui_ux"
    TECHNOLOGY = "technology"
    INTEGRATIONS = "integrations"
    DATA = "data"
    SECURITY_PRIVACY = "security_privacy"
    PERFORMANCE = "performance"
    DELIVERABLES = "deliverables"
    TIMELINE = "timeline"
    BUDGET = "budget"
    HOSTING_DEPLOYMENT = "hosting_deployment"
    MAINTENANCE_SUPPORT = "maintenance_support"
    ACCEPTANCE_CRITERIA = "acceptance_criteria"


class Priority(str, Enum):
    """Priority level for questions, requirements, and missing gaps."""

    CRITICAL = "critical"
    IMPORTANT = "important"
    OPTIONAL = "optional"


class DeliverableStatus(str, Enum):
    """Clear separation between agreed deliverables and system suggestions."""

    CONFIRMED = "confirmed"
    TO_BE_CONFIRMED = "to_be_confirmed"
    OPTIONAL_RECOMMENDATION = "optional_recommendation"
    # Backward-compatible aliases kept normalized internally
    SUGGESTED_TBC = "suggested_tbc"
    PENDING_CLARIFICATION = "pending_clarification"


class QuestionStatus(str, Enum):
    """Lifecycle of a client clarification question."""

    OPEN = "open"
    ANSWERED = "answered"
    UNKNOWN = "unknown"
    DEFERRED = "deferred"
    SKIPPED = "skipped"


class ApprovalStatus(str, Enum):
    """Client review and approval workflow states."""

    DRAFT = "draft"
    AWAITING_CLARIFICATION = "awaiting_clarification"
    AWAITING_APPROVAL = "awaiting_approval"
    CHANGES_REQUESTED = "changes_requested"
    APPROVED = "approved"


class Requirement(BaseModel):
    """A confirmed or unclear requirement grounded in the original request."""

    id: str
    requirement: str = Field(..., min_length=1)
    classification: Classification
    category: RequirementCategory = RequirementCategory.FUNCTIONAL
    source_phrase: str = Field(..., description="Exact quote from the original request.")
    source_start: Optional[int] = Field(default=None, ge=0)
    source_end: Optional[int] = Field(default=None, ge=0)
    explanation: str = Field(..., min_length=1)
    priority: Priority = Priority.IMPORTANT
    related_field: str = Field(default="scope")
    polarity: RequirementPolarity = RequirementPolarity.AFFIRMATIVE
    evidence_label: EvidenceLabel = EvidenceLabel.STRONG_EVIDENCE
    validation_status: str = Field(default="verified_verbatim")
    semantic_note: Optional[str] = None
    clarification_needed: Optional[str] = None
    suggested_question: Optional[str] = None
    evidence_valid: bool = True
    is_recommendation: bool = False
    resolved_from_question_id: Optional[str] = None


class MissingInformation(BaseModel):
    """A relevant gap not stated in the original request."""

    id: str
    field: str = Field(..., min_length=1)
    category: RequirementCategory = RequirementCategory.FUNCTIONAL
    reason: str = Field(..., min_length=1)
    priority: Priority = Priority.IMPORTANT
    related_area: str = Field(default="scope")
    evidence_label: EvidenceLabel = EvidenceLabel.INSUFFICIENT_INFORMATION


class Contradiction(BaseModel):
    """Conflicting client instructions preserved verbatim without silently choosing one."""

    id: str
    topic: str = Field(..., min_length=1)
    statement_a: str = Field(..., min_length=1)
    statement_b: str = Field(..., min_length=1)
    statement_a_start: Optional[int] = Field(default=None, ge=0)
    statement_a_end: Optional[int] = Field(default=None, ge=0)
    statement_b_start: Optional[int] = Field(default=None, ge=0)
    statement_b_end: Optional[int] = Field(default=None, ge=0)
    explanation: str = Field(..., min_length=1)
    resolution_question: str = Field(..., min_length=1)
    severity: Priority = Priority.CRITICAL
    evidence_label: EvidenceLabel = EvidenceLabel.CONFLICTING_EVIDENCE


class ClarificationQuestion(BaseModel):
    """Prioritized, editable question generated from real gaps in the request."""

    id: str
    question: str = Field(..., min_length=1)
    priority: Priority = Priority.IMPORTANT
    related_requirement_id: Optional[str] = None
    reason: str = Field(..., min_length=1)
    suggested_options: List[str] = Field(default_factory=list)
    impact_if_unanswered: str = Field(
        default="May cause assumptions, rework, or scope drift during implementation."
    )
    status: QuestionStatus = QuestionStatus.OPEN
    client_answer: Optional[str] = None


class Deliverable(BaseModel):
    """Checklist item representing an explicitly requested or suggested deliverable."""

    id: str
    name: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    status: DeliverableStatus = DeliverableStatus.TO_BE_CONFIRMED
    related_requirement_id: Optional[str] = None
    source_phrase: Optional[str] = None
    acceptance_criteria: Optional[str] = None
    dependency: Optional[str] = None
    explanation: Optional[str] = None
    completed: bool = False


class ScopeBreakdown(BaseModel):
    """Explicit scope-protection breakdown preventing silent scope creep."""

    explicitly_requested: List[str] = Field(default_factory=list)
    unresolved_work: List[str] = Field(default_factory=list)
    optional_additions: List[str] = Field(default_factory=list)
    potential_scope_expansion: List[str] = Field(default_factory=list)
    out_of_scope: List[str] = Field(default_factory=list)


class RejectedEvidenceRecord(BaseModel):
    """Audit record of an AI item rejected or downgraded by deterministic validators."""

    item_text: str
    attempted_quote: Optional[str] = None
    reason: str
    action: str = Field(description="rejected or downgraded")


class PipelineStageRecord(BaseModel):
    """Trace record proving each stage of the 9-stage intelligence pipeline ran."""

    stage: int
    name: str
    status: str  # completed | warning | skipped
    detail: str


class AuditTrailEntry(BaseModel):
    """Immutable timestamped log of re-analyses, answers, and approval transitions."""

    timestamp: str
    actor: str = "user"
    action: str
    detail: str


class EvidenceSpan(BaseModel):
    """Exact character span in the original request supporting a requirement or conflict."""

    requirement_id: str
    classification: Classification
    start: int = Field(..., ge=0)
    end: int = Field(..., ge=0)
    phrase: str
    evidence_label: EvidenceLabel = EvidenceLabel.STRONG_EVIDENCE
