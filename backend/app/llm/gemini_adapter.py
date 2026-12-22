"""Gemini implementation of StructuredLLMAdapter reusing existing config and SDK."""

import asyncio
from typing import List, Optional, Tuple, Type, TypeVar

from google import genai
from google.genai import types
from google.genai.errors import APIError
from pydantic import BaseModel, ValidationError

from app.core.config import Settings
from app.core.logging import get_logger
from app.llm.adapter import (
    LLMAdapterError,
    LLMNotConfiguredError,
    LLMOutputValidationError,
    LLMTimeoutError,
)

logger = get_logger(__name__)
T = TypeVar("T", bound=BaseModel)


class GeminiStructuredAdapter:
    """
    Provider-independent adapter wrapping the official `google-genai` SDK.

    Reuses the repository's existing Gemini credentials, primary/fallback model chain,
    timeout settings, and safe error sanitization without requiring extra credentials.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    @property
    def provider_name(self) -> str:
        return "gemini"

    def _candidate_models(self) -> List[str]:
        primary = self._settings.gemini_model.strip() or "gemini-3.5-flash-lite"
        models = [primary]
        for fallback in self._settings.gemini_fallback_model_list:
            if fallback not in models:
                models.append(fallback)
        return models

    def _call_sync(
        self,
        *,
        model_name: str,
        system_instruction: str,
        user_prompt: str,
        response_schema: Type[T],
        temperature: float,
    ) -> Tuple[T, str]:
        if not self._settings.gemini_configured:
            raise LLMNotConfiguredError("Gemini")

        client = genai.Client(api_key=self._settings.gemini_api_key.strip())
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=response_schema,
            temperature=temperature,
        )

        response = client.models.generate_content(
            model=model_name,
            contents=user_prompt,
            config=config,
        )

        parsed = getattr(response, "parsed", None)
        if isinstance(parsed, response_schema):
            return parsed, model_name

        raw_text = getattr(response, "text", None)
        if not raw_text or not raw_text.strip():
            raise LLMOutputValidationError("Model returned an empty structured response.")

        try:
            validated = response_schema.model_validate_json(raw_text)
        except ValidationError as exc:
            logger.warning(
                "Gemini adapter validation failed on model=%s: %s",
                model_name,
                type(exc).__name__,
            )
            raise LLMOutputValidationError(
                "Model returned structured output that failed schema validation."
            ) from exc

        return validated, model_name

    async def generate_structured(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        response_schema: Type[T],
        temperature: float = 0.0,
    ) -> Tuple[T, str]:
        if not self._settings.gemini_configured:
            raise LLMNotConfiguredError("Gemini")

        timeout = self._settings.gemini_timeout_seconds
        last_error: Optional[LLMAdapterError] = None

        for model_name in self._candidate_models():
            try:
                return await asyncio.wait_for(
                    asyncio.to_thread(
                        self._call_sync,
                        model_name=model_name,
                        system_instruction=system_instruction,
                        user_prompt=user_prompt,
                        response_schema=response_schema,
                        temperature=temperature,
                    ),
                    timeout=timeout,
                )
            except LLMOutputValidationError as exc:
                last_error = exc
                continue
            except asyncio.TimeoutError:
                logger.warning("Gemini adapter timeout on model=%s (%ss)", model_name, timeout)
                last_error = LLMTimeoutError(timeout)
                continue
            except LLMAdapterError:
                raise
            except APIError as exc:
                code = getattr(exc, "code", None)
                logger.warning("Gemini adapter APIError on model=%s (code=%s)", model_name, code)
                if code == 429:
                    last_error = LLMAdapterError(
                        "AI provider rate limit reached. Please retry shortly.",
                        status_code=429,
                        retryable=True,
                        error_code="rate_limited",
                    )
                    continue
                if code in (401, 403):
                    raise LLMAdapterError(
                        "AI provider authentication failed. Verify GEMINI_API_KEY.",
                        status_code=502,
                        retryable=False,
                        error_code="auth_failed",
                    ) from exc
                if code == 404:
                    last_error = LLMAdapterError(
                        "Configured Gemini model is unavailable for this API key.",
                        status_code=502,
                        retryable=False,
                        error_code="model_not_found",
                    )
                    continue
                if code in (500, 502, 503, 504):
                    last_error = LLMAdapterError(
                        "AI provider is temporarily unavailable. Please retry.",
                        status_code=503,
                        retryable=True,
                        error_code="provider_busy",
                    )
                    continue
                raise LLMAdapterError(
                    "AI provider returned an unexpected error.",
                    status_code=502,
                    retryable=False,
                    error_code="provider_error",
                ) from exc
            except Exception as exc:
                logger.warning(
                    "Gemini adapter unexpected error on model=%s: %s",
                    model_name,
                    type(exc).__name__,
                )
                raise LLMAdapterError(
                    "Unable to complete model request right now.",
                    status_code=502,
                    retryable=False,
                    error_code="unexpected_error",
                ) from exc

        raise last_error or LLMAdapterError(
            "Unable to complete model request right now.",
            status_code=502,
            retryable=False,
        )
