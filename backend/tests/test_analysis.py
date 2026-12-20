"""Tests for POST /api/analyze covering validation, success, and provider failures."""

from app.main import app
from app.routes.analysis import get_analysis_service
from app.services.analysis_service import AnalysisService, build_analysis_response
from app.services.gemini_service import (
    GeminiOutputError,
    GeminiServiceError,
    GeminiTimeoutError,
)
from tests.conftest import CLOTHING_REQUEST


class _StubAnalysisService:
    def __init__(self, response=None, exc=None):
        self._response = response
        self._exc = exc

    async def run_analysis(self, original_request: str):
        if self._exc:
            raise self._exc
        return self._response


def test_analyze_valid_request(client, clothing_raw_analysis):
    expected = build_analysis_response(
        CLOTHING_REQUEST, clothing_raw_analysis, "gemini-3.8-flash"
    )
    app.dependency_overrides[get_analysis_service] = lambda: _StubAnalysisService(
        response=expected
    )
    try:
        res = client.post("/api/analyze", json={"project_request": CLOTHING_REQUEST})
        assert res.status_code == 200
        data = res.json()
        assert data["original_request"] == CLOTHING_REQUEST
        assert data["project_title"] == "Clothing Business Website"
        assert data["summary"]["confirmed_count"] == 3
        assert data["summary"]["unclear_count"] == 2
        assert data["summary"]["missing_count"] == 4
        assert data["brief"]["timeline"] == "To be confirmed"
        assert len(data["evidence_spans"]) == 5
    finally:
        app.dependency_overrides.clear()


def test_analyze_empty_or_whitespace_request(client):
    assert client.post("/api/analyze", json={"project_request": ""}).status_code == 422
    assert client.post("/api/analyze", json={"project_request": "    "}).status_code == 422


def test_analyze_too_short_request(client):
    res = client.post("/api/analyze", json={"project_request": "Make app"})
    assert res.status_code == 422
    assert "at least" in res.json()["detail"].lower()


def test_analyze_oversized_request(client):
    res = client.post("/api/analyze", json={"project_request": "a" * 12005})
    assert res.status_code == 413
    assert "maximum" in res.json()["detail"].lower()


def test_analyze_provider_failure_safe_message(client):
    app.dependency_overrides[get_analysis_service] = lambda: _StubAnalysisService(
        exc=GeminiServiceError("AI analysis provider encountered an error.", status_code=502)
    )
    try:
        res = client.post("/api/analyze", json={"project_request": CLOTHING_REQUEST})
        assert res.status_code == 502
        assert "traceback" not in res.json()["detail"].lower()
    finally:
        app.dependency_overrides.clear()


def test_analyze_invalid_ai_output_error(client):
    app.dependency_overrides[get_analysis_service] = lambda: _StubAnalysisService(
        exc=GeminiOutputError()
    )
    try:
        res = client.post("/api/analyze", json={"project_request": CLOTHING_REQUEST})
        assert res.status_code == 502
        assert "invalid response" in res.json()["detail"].lower()
    finally:
        app.dependency_overrides.clear()


def test_analyze_timeout_error(client):
    app.dependency_overrides[get_analysis_service] = lambda: _StubAnalysisService(
        exc=GeminiTimeoutError(45)
    )
    try:
        res = client.post("/api/analyze", json={"project_request": CLOTHING_REQUEST})
        assert res.status_code == 504
        assert "timed out" in res.json()["detail"].lower()
    finally:
        app.dependency_overrides.clear()
