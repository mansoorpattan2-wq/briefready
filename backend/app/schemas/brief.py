"""Upgraded 18-section editable project brief schema and export payloads."""

from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.requirement import (
    ApprovalStatus,
    AuditTrailEntry,
    ClarificationQuestion,
    Contradiction,
    Deliverable,
    MissingInformation,
    Requirement,
    ScopeBreakdown,
)

TBC = "To be confirmed"


class ProjectBrief(BaseModel):
    """Structured, editable brief strictly grounded in validated confirmed facts."""

    title: str = Field(default=TBC)
    executive_summary: str = Field(default=TBC)
    # Keep `overview` synchronized with `executive_summary` for backward compatibility
    overview: str = Field(default=TBC)
    business_objective: str = Field(default=TBC)
    objectives: List[str] = Field(default_factory=list)
    target_audience: str = Field(default=TBC)
    confirmed_scope: str = Field(default=TBC)
    scope: str = Field(default=TBC)
    confirmed_requirements: List[str] = Field(default_factory=list)
    functional_requirements: List[str] = Field(default_factory=list)
    non_functional_requirements: List[str] = Field(default_factory=list)
    unclear_requirements_list: List[str] = Field(default_factory=list)
    missing_information_list: List[str] = Field(default_factory=list)
    features: List[str] = Field(default_factory=list)
    deliverables: List[str] = Field(default_factory=list)
    assumptions_and_exclusions: List[str] = Field(default_factory=list)
    constraints: List[str] = Field(default_factory=list)
    timeline: str = Field(default=TBC)
    budget: str = Field(default=TBC)
    responsibilities: List[str] = Field(default_factory=list)
    dependencies: List[str] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)
    acceptance_criteria: List[str] = Field(default_factory=list)
    open_questions: List[str] = Field(default_factory=list)
    items_requiring_confirmation: List[str] = Field(default_factory=list)
    approval_status: ApprovalStatus = ApprovalStatus.DRAFT
    reviewer_note: Optional[str] = None
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None


class PdfExportRequest(BaseModel):
    """Payload accepted by POST /api/export/pdf and POST /api/export/json."""

    project_title: str = Field(..., min_length=1, max_length=200)
    original_request: str = Field(..., min_length=1, max_length=50000)
    brief: ProjectBrief
    confirmed_requirements: List[Requirement] = Field(default_factory=list)
    unclear_requirements: List[Requirement] = Field(default_factory=list)
    missing_information: List[MissingInformation] = Field(default_factory=list)
    contradictions: List[Contradiction] = Field(default_factory=list)
    questions: List[ClarificationQuestion] = Field(default_factory=list)
    deliverables: List[Deliverable] = Field(default_factory=list)
    scope_breakdown: Optional[ScopeBreakdown] = None
    audit_trail: List[AuditTrailEntry] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    analysis_id: Optional[str] = None
