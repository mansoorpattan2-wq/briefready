"""Request payload schemas including controlled client-answer re-analysis."""

from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class AnalyzeRequest(BaseModel):
    """Input payload for POST /api/analyze."""

    project_request: str = Field(
        ...,
        min_length=1,
        description="Raw informal project request pasted by the user.",
    )

    @field_validator("project_request")
    @classmethod
    def check_not_blank(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Project request cannot be empty or whitespace only.")
        return value


class AnsweredQuestionInput(BaseModel):
    """Client answer attached to a specific question ID during controlled re-analysis."""

    question_id: str = Field(..., min_length=1, max_length=40)
    question_text: str = Field(..., min_length=1, max_length=1000)
    answer: str = Field(..., min_length=1, max_length=2000)
    related_requirement_id: Optional[str] = None


class ClarifyReanalysisRequest(BaseModel):
    """Input payload for POST /api/analyze/clarify preserving the immutable original request."""

    original_request: str = Field(..., min_length=1, max_length=50000)
    answered_questions: List[AnsweredQuestionInput] = Field(..., min_length=1)
    previous_analysis_id: Optional[str] = None

    @field_validator("original_request")
    @classmethod
    def check_original_not_blank(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Original request cannot be empty.")
        return value
