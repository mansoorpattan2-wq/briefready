"""Google Gemini API integration using the official google-genai Python SDK."""

import asyncio
from typing import Tuple

from google import genai
from google.genai import types
from google.genai.errors import APIError
from pydantic import ValidationError

from app.core.config import Settings
from app.core.logging import get_logger
from app.prompts.requirement_analysis import (
    REQUIREMENT_ANALYSIS_SYSTEM_PROMPT,
    build_analysis_user_prompt,
)
from app.schemas.analysis import RawGeminiAnalysis

logger = get_logger(__name__)


class GeminiServiceError(Exception):
    """Base exception for Gemini service failures (safe for API surfacing)."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class GeminiNotConfiguredError(GeminiServiceError):
    """Raised when GEMINI_API_KEY is missing or placeholder."""

    def __init__(self) -> None:
        super().__init__(
            "AI analysis service is not configured. Set a valid GEMINI_API_KEY on the server.",
            status_code=503,
        )


class GeminiTimeoutError(GeminiServiceError):
    """Raised when the Gemini API call exceeds the configured timeout."""

    def __init__(self, timeout_seconds: int) -> None:
        super().__init__(
            f"AI analysis timed out after {timeout_seconds} seconds. Please try again.",
            status_code=504,
        )


class GeminiOutputError(GeminiServiceError):
    """Raised when the model returns output that fails schema validation."""

    def __init__(self) -> None:
        super().__init__(
            "The AI returned an invalid response structure. Please retry your request.",
            status_code=502,
        )


class GeminiService:
    """Encapsulates structured-output calls to Google Gemini."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _candidate_models(self) -> list[str]:
        primary = self._settings.gemini_model.strip() or "gemini-3.5-flash-lite"
        models = [primary]
        for fallback in self._settings.gemini_fallback_model_list:
            if fallback not in models:
                models.append(fallback)
        return models

    def _call_model_sync(
        self, original_request: str, model_name: str
    ) -> Tuple[RawGeminiAnalysis, str]:
        if not self._settings.gemini_configured:
            raise GeminiNotConfiguredError()

        client = genai.Client(api_key=self._settings.gemini_api_key.strip())

        config = types.GenerateContentConfig(
            system_instruction=REQUIREMENT_ANALYSIS_SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=RawGeminiAnalysis,
            temperature=0.0,
        )

        prompt = build_analysis_user_prompt(original_request)
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=config,
        )

        parsed = getattr(response, "parsed", None)
        if isinstance(parsed, RawGeminiAnalysis):
            return parsed, model_name

        raw_text = getattr(response, "text", None)
        if not raw_text or not raw_text.strip():
            raise GeminiOutputError()

        try:
            validated = RawGeminiAnalysis.model_validate_json(raw_text)
        except ValidationError as exc:
            logger.warning("Gemini output failed Pydantic validation: %s", type(exc).__name__)
            raise GeminiOutputError() from exc

        return validated, model_name

    async def analyze_request(self, original_request: str) -> Tuple[RawGeminiAnalysis, str]:
        """Run structured requirement analysis with timeout and transient-error fallback."""
        if not self._settings.gemini_configured:
            raise GeminiNotConfiguredError()

        timeout = self._settings.gemini_timeout_seconds
        last_error: GeminiServiceError | None = None

        for model_name in self._candidate_models():
            try:
                return await asyncio.wait_for(
                    asyncio.to_thread(
                        self._call_model_sync, original_request, model_name
                    ),
                    timeout=timeout,
                )
            except asyncio.TimeoutError as exc:
                logger.warning("Gemini model=%s timed out after %ss", model_name, timeout)
                last_error = GeminiTimeoutError(timeout)
                continue
            except GeminiOutputError as exc:
                last_error = exc
                continue
            except GeminiServiceError:
                raise
            except APIError as exc:
                code = getattr(exc, "code", None)
                logger.warning("Gemini APIError on model=%s (code=%s)", model_name, code)
                if code == 429:
                    last_error = GeminiServiceError(
                        "AI provider rate limit reached. Please wait a moment and try again.",
                        status_code=429,
                    )
                    continue
                if code in (401, 403):
                    raise GeminiServiceError(
                        "AI provider authentication failed. Verify the server's GEMINI_API_KEY configuration.",
                        status_code=502,
                    ) from exc
                if code == 404:
                    last_error = GeminiServiceError(
                        "Configured Gemini model was not found or is unavailable for this API key.",
                        status_code=502,
                    )
                    continue
                if code in (500, 502, 503, 504):
                    last_error = GeminiServiceError(
                        "AI analysis provider is temporarily busy. Please try again.",
                        status_code=503,
                    )
                    continue
                raise GeminiServiceError(
                    "AI analysis provider encountered an error. Please try again.",
                    status_code=502,
                ) from exc
            except Exception as exc:
                logger.warning("Unexpected Gemini failure on model=%s: %s", model_name, type(exc).__name__)
                raise GeminiServiceError(
                    "Unable to complete AI analysis right now. Please try again.",
                    status_code=502,
                ) from exc

        raise last_error or GeminiServiceError(
            "Unable to complete AI analysis right now. Please try again.",
            status_code=502,
        )
