"""Automated Round 2 tests for Scenarios A, B, C, agentic clarify API, and agentic benchmark."""

import pytest

from app.agents.clarification_agent import (
    RawClarificationPayload,
    RawClarificationQuestion,
)
from app.agents.requirement_agent import (
    RawAgentRequirement,
    RawRequirementAgentPayload,
    RawUnresolvedItem,
)
from app.core.config import get_settings
from app.main import app
from app.orchestration.graph import run_requirement_agent_workflow
from app.orchestration.state import AgentRequirementClassification
from app.routes.agentic import get_llm_adapter
from app.schemas.requirement import Priority
from benchmarks.agentic_benchmark import (
    SCENARIO_A_TEXT,
    SCENARIO_B_TEXT,
    SCENARIO_C_TEXT,
)


class _RoutedMockAdapter:
    def __init__(self, req_payload, clar_payload=None):
        self._req = req_payload
        self._clar = clar_payload or RawClarificationPayload(questions=[])

    @property
    def provider_name(self) -> str:
        return "mock"

    async def generate_structured(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        response_schema,
        temperature: float = 0.0,
    ):
        if response_schema.__name__ == "RawRequirementAgentPayload":
            return self._req, "mock-model"
        return self._clar, "mock-model"


@pytest.mark.asyncio
async def test_scenario_a_college_platform_end_to_end():
    res = await run_requirement_agent_workflow(
        original_text=SCENARIO_A_TEXT,
        project_name="CampusConnect Portal",
        client_name="St. Xavier College",
        project_context="Initial discovery email",
        llm_adapter=_RoutedMockAdapter(
            RawRequirementAgentPayload(
                project_title="College Online Platform",
                project_category="Education",
                requirements=[
                    RawAgentRequirement(id="R1", requirement="Student registration and course access", category="functional", classification=AgentRequirementClassification.CONFIRMED, source_quote="Students should register and access courses"),
                    RawAgentRequirement(id="R2", requirement="Admin platform management", category="user_role", classification=AgentRequirementClassification.CONFIRMED, source_quote="Admins should manage the platform"),
                    RawAgentRequirement(id="R3", requirement="Mobile-friendly design", category="non_functional", classification=AgentRequirementClassification.CONFIRMED, source_quote="mobile-friendly"),
                ],
                unresolved_information=[
                    RawUnresolvedItem(id="U1", field="Payment integration details", reason="Gateway and refund rules unspecified.", priority="critical"),
                    RawUnresolvedItem(id="U2", field="Roles and permissions", reason="Admin privileges unspecified.", priority="important"),
                    RawUnresolvedItem(id="U3", field="Hosting and deployment", reason="Cloud target unspecified.", priority="important"),
                ],
            ),
            RawClarificationPayload(
                questions=[
                    RawClarificationQuestion(question="Which payment gateway should be integrated?", priority=Priority.CRITICAL, related_requirement_id="U1", reason="Determines checkout architecture."),
                ]
            ),
        ),
    )
    assert res.workflow_status == "completed"
    assert res.project_metadata.project_name == "CampusConnect Portal"
    assert res.project_metadata.client_name == "St. Xavier College"
    assert res.summary["confirmed_count"] == 2
    assert res.summary["unclear_count"] == 1  # mobile-friendly? wait check: not in single-word vague list unless hyphenated!
    assert res.preliminary_brief is not None
    assert res.preliminary_brief.timeline == "To be confirmed"
    assert res.preliminary_brief.budget == "To be confirmed"
    assert "PRELIMINARY / REQUIRES HUMAN REVIEW" in res.preliminary_brief.executive_summary


@pytest.mark.asyncio
async def test_scenario_b_offline_vs_instant_cloud_sync_conflict():
    res = await run_requirement_agent_workflow(
        original_text=SCENARIO_B_TEXT,
        llm_adapter=_RoutedMockAdapter(
            RawRequirementAgentPayload(
                project_title="Field Sync App",
                requirements=[
                    RawAgentRequirement(id="R1", requirement="Work completely offline", category="non_functional", classification=AgentRequirementClassification.CONFIRMED, source_quote="work completely offline"),
                    RawAgentRequirement(id="R2", requirement="Synchronize instantly with cloud", category="functional", classification=AgentRequirementClassification.CONFIRMED, source_quote="synchronize instantly with the cloud"),
                ],
            )
        ),
    )
    assert res.summary["contradictions_count"] >= 1
    assert any("offline" in c.topic.lower() for c in res.contradictions)
    assert res.clarification_questions[0].priority == Priority.CRITICAL
    assert res.clarification_questions[0].related_requirement_id == "CON-01"


@pytest.mark.asyncio
async def test_scenario_c_conditional_phase2_mobile_app_not_confirmed():
    res = await run_requirement_agent_workflow(
        original_text=SCENARIO_C_TEXT,
        llm_adapter=_RoutedMockAdapter(
            RawRequirementAgentPayload(
                project_title="Phased Platform",
                requirements=[
                    RawAgentRequirement(
                        id="R1",
                        requirement="Mobile application for Phase 2",
                        category="deliverable",
                        classification=AgentRequirementClassification.CONFIRMED,
                        source_quote="Mobile application is required for Phase 2 if the initial web platform succeeds",
                    )
                ],
            )
        ),
    )
    assert res.summary["confirmed_count"] == 0
    assert (res.summary["deferred_count"] + res.summary["conditional_count"]) == 1
    assert res.preliminary_brief is not None
    assert res.preliminary_brief.deliverables == []


def test_agentic_clarify_endpoint_and_validation(client):
    enabled_settings = get_settings().model_copy(update={"briefready_agentic_enabled": True})
    mock_adapter = _RoutedMockAdapter(
        RawRequirementAgentPayload(
            project_title="College Platform",
            requirements=[
                RawAgentRequirement(
                    id="R1",
                    requirement="Use Stripe for fee payments",
                    category="integration",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="Use Stripe for fee payments",
                )
            ],
        )
    )
    app.dependency_overrides[get_settings] = lambda: enabled_settings
    app.dependency_overrides[get_llm_adapter] = lambda: mock_adapter
    try:
        # Reject ANSWERED without answer text
        bad = client.post(
            "/api/agentic/analyze/clarify",
            json={
                "original_request": SCENARIO_A_TEXT,
                "responses": [
                    {"question_id": "Q-01", "question_text": "Payment provider?", "status": "answered", "answer": ""}
                ],
            },
        )
        assert bad.status_code == 422

        # Valid controlled re-analysis supports answered + deferred + unknown + skipped
        ok = client.post(
            "/api/agentic/analyze/clarify",
            json={
                "project_id": "br-ag-test01",
                "original_request": SCENARIO_A_TEXT,
                "project_name": "CampusConnect",
                "responses": [
                    {"question_id": "Q-01", "question_text": "Payment provider?", "status": "answered", "answer": "Use Stripe for fee payments"},
                    {"question_id": "Q-02", "question_text": "Budget?", "status": "unknown"},
                    {"question_id": "Q-03", "question_text": "Mobile app?", "status": "deferred"},
                    {"question_id": "Q-04", "question_text": "Theme color?", "status": "skipped"},
                ],
                "previous_version": 1,
            },
        )
        assert ok.status_code == 200
        body = ok.json()
        assert body["original_request"] == SCENARIO_A_TEXT
        assert body["project_metadata"]["analysis_version"] == 2
        assert body["summary"]["confirmed_count"] == 1
        assert body["requirements"][0]["validation_status"] == "verified_from_client_answer"
        assert len(body["audit_trail"]) == 1
    finally:
        app.dependency_overrides.clear()


def test_agentic_benchmark_endpoint_returns_real_results(client):
    res = client.get("/api/benchmark/agentic")
    assert res.status_code == 200
    data = res.json()
    assert data["total_cases"] == 4
    assert data["cases_passed"] == 4
    assert data["metrics"]["unsupported_rejection_pct"] == 100.0
    assert data["metrics"]["contradiction_detection_pct"] == 100.0
    assert data["metrics"]["conditional_preservation_pct"] == 100.0
