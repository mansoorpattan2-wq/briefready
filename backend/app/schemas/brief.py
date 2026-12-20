"""Editable project brief schema and PDF export payload schema."""

from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.requirement import (
    ClarificationQuestion,
    Deliverable,
    MissingInformation,
    Requirement,
)

TBC = "To be confirmed"


class ProjectBrief(BaseModel):
    """Structured, editable brief strictly grounded in confirmed requirements."""

    title: str = Field(default=TBC)
    overview: str = Field(default=TBC)
    objectives: List[str] = Field(default_factory=list)
    scope: str = Field(default=TBC)
    confirmed_requirements: List[str] = Field(default_factory=list)
    features: List[str] = Field(default_factory=list)
    deliverables: List[str] = Field(default_factory=list)
    constraints: List[str] = Field(default_factory=list)
    timeline: str = Field(default=TBC)
    responsibilities: List[str] = Field(default_factory=list)
    dependencies: List[str] = Field(default_factory=list)
    open_questions: List[str] = Field(default_factory=list)
    items_requiring_confirmation: List[str] = Field(default_factory=list)


class PdfExportRequest(BaseModel):
    """Payload accepted by POST /api/export/pdf (contains user-edited content)."""

    project_title: str = Field(..., min_length=1, max_length=200)
    original_request: str = Field(..., min_length=1, max_length=50000)
    brief: ProjectBrief
    confirmed_requirements: List[Requirement] = Field(default_factory=list)
    unclear_requirements: List[Requirement] = Field(default_factory=list)
    missing_information: List[MissingInformation] = Field(default_factory=list)
    questions: List[ClarificationQuestion] = Field(default_factory=list)
    deliverables: List[Deliverable] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    analysis_id: Optional[str] = None
