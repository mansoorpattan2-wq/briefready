"""Core requirement, missing info, question, and deliverable schemas."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Classification(str, Enum):
    """Three-state requirement classification system."""

    CONFIRMED = "confirmed"
    UNCLEAR = "unclear"
    MISSING = "missing"


class Priority(str, Enum):
    """Priority level for questions, requirements, and missing gaps."""

    CRITICAL = "critical"
    IMPORTANT = "important"
    OPTIONAL = "optional"


class DeliverableStatus(str, Enum):
    """Whether a deliverable is explicitly requested or suggested."""

    CONFIRMED = "confirmed"
    SUGGESTED_TBC = "suggested_tbc"
    PENDING_CLARIFICATION = "pending_clarification"


class Requirement(BaseModel):
    """A confirmed or unclear requirement grounded in the original request."""

    id: str
    requirement: str = Field(..., min_length=1)
    classification: Classification
    source_phrase: str = Field(..., description="Exact quote from the original request.")
    explanation: str = Field(..., min_length=1)
    priority: Priority = Priority.IMPORTANT
    related_field: str = Field(default="scope")
    clarification_needed: Optional[str] = None
    suggested_question: Optional[str] = None
    evidence_valid: bool = True
    confidence: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="AI-estimated confidence indicator (not a calibrated probability).",
    )


class MissingInformation(BaseModel):
    """A relevant gap not stated in the original request."""

    id: str
    field: str = Field(..., min_length=1)
    reason: str = Field(..., min_length=1)
    priority: Priority = Priority.IMPORTANT
    related_area: str = Field(default="scope")


class ClarificationQuestion(BaseModel):
    """Prioritized question to send back to the client."""

    id: str
    question: str = Field(..., min_length=1)
    priority: Priority = Priority.IMPORTANT
    related_requirement_id: Optional[str] = None
    reason: str = Field(..., min_length=1)


class Deliverable(BaseModel):
    """Checklist item representing an explicitly requested or suggested deliverable."""

    id: str
    name: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    status: DeliverableStatus = DeliverableStatus.SUGGESTED_TBC
    source_phrase: Optional[str] = None
    completed: bool = False


class EvidenceSpan(BaseModel):
    """Exact character span in the original request supporting a requirement."""

    requirement_id: str
    classification: Classification
    start: int = Field(..., ge=0)
    end: int = Field(..., ge=0)
    phrase: str
