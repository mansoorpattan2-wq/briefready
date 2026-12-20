"""Request payload schemas."""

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
        # Preserve original request formatting and whitespace inside, only reject pure whitespace
        if not value or not value.strip():
            raise ValueError("Project request cannot be empty or whitespace only.")
        return value
