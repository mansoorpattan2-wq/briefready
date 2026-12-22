"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    """Typed application settings."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE) if ENV_FILE.exists() else None,
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "BriefReady API"
    app_version: str = "2.0.0"
    app_env: str = Field(default="development")
    log_level: str = Field(default="INFO")

    # Gemini AI configuration
    gemini_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-3.5-flash-lite")
    gemini_fallback_models: str = Field(
        default="gemini-3.8-flash,gemini-3.1-flash-lite"
    )
    gemini_timeout_seconds: int = Field(default=30, ge=5, le=180)
    gemini_max_retries: int = Field(default=2, ge=0, le=4)

    # CORS configuration (comma-separated origins)
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173"
    )

    # Request limits
    max_request_length: int = Field(default=12000, ge=500, le=50000)
    min_request_length: int = Field(default=15, ge=5, le=200)

    # Rate limiting (sliding window per client IP; in-memory MVP guard)
    rate_limit_analyze_per_minute: int = Field(default=15, ge=1, le=300)
    rate_limit_export_per_minute: int = Field(default=30, ge=1, le=300)

    # BriefReady 2.5 experimental LangGraph agentic feature flag (default OFF)
    briefready_agentic_enabled: bool = Field(default=False)
    agentic_max_retries: int = Field(default=1, ge=0, le=3)

    @property
    def gemini_fallback_model_list(self) -> List[str]:
        return [
            m.strip()
            for m in self.gemini_fallback_models.split(",")
            if m.strip()
        ]

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [
            origin.strip().rstrip("/")
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]
        return origins or ["http://localhost:5173"]

    @property
    def gemini_configured(self) -> bool:
        key = self.gemini_api_key.strip()
        return bool(key) and key != "your_gemini_api_key_here"


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
