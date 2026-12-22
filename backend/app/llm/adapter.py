"""Provider-independent structured LLM adapter protocol and typed error hierarchy."""

from dataclasses import dataclass
from typing import Protocol, Type, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMAdapterError(Exception):
    """Base provider-independent error surfaced safely without leaking secrets."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 502,
        retryable: bool = False,
        error_code: str = "llm_error",
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.retryable = retryable
        self.error_code = error_code


class LLMNotConfiguredError(LLMAdapterError):
    """Raised when provider credentials are missing or placeholder."""

    def __init__(self, provider: str = "LLM") -> None:
        super().__init__(
            f"{provider} provider is not configured on the server.",
            status_code=503,
            retryable=False,
            error_code="llm_not_configured",
        )


class LLMTimeoutError(LLMAdapterError):
    """Raised when an upstream LLM call exceeds its timeout budget."""

    def __init__(self, timeout_seconds: int) -> None:
        super().__init__(
            f"Model request timed out after {timeout_seconds} seconds.",
            status_code=504,
            retryable=True,
            error_code="llm_timeout",
        )


class LLMOutputValidationError(LLMAdapterError):
    """Raised when structured output fails Pydantic schema validation."""

    def __init__(self, detail: str = "Structured model output failed validation.") -> None:
        super().__init__(
            detail,
            status_code=502,
            retryable=True,
            error_code="llm_invalid_output",
        )


@dataclass(frozen=True)
class StructuredGenerationResult:
    """Typed envelope returned by any StructuredLLMAdapter implementation."""

    data: BaseModel
    provider: str
    model_used: str
    attempts: int = 1


class StructuredLLMAdapter(Protocol):
    """Provider-independent contract implemented by Gemini (and future providers)."""

    @property
    def provider_name(self) -> str:
        """Identifier such as 'gemini', 'openai', or 'anthropic'."""
        ...

    async def generate_structured(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        response_schema: Type[T],
        temperature: float = 0.0,
    ) -> TupleResult:  # type: ignore[name-defined]
        """Generate and validate structured output conforming to `response_schema`."""
        ...


# Re-export alias cleanly so callers get strict generic typing without runtime overhead
TupleResult = tuple[T, str]  # (validated_pydantic_model, model_name_used)
