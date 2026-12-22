"""Dedicated automated tests for BriefReady 2.5 Stage 1 (LangGraph + Requirement Agent).

Covers all 14 required test scenarios using deterministic mocked LLM adapters —
no live Gemini calls are required.
"""

import pytest

from app.agents.clarification_agent import RawClarificationPayload
from app.agents.requirement_agent import (
    RawAgentRequirement,
    RawRequirementAgentPayload,
    RawUnresolvedItem,
)
from app.core.config import get_settings
from app.llm.adapter import (
    LLMAdapterError,
    LLMNotConfiguredError,
    LLMOutputValidationError,
)
from app.main import app
from app.orchestration.graph import run_requirement_agent_workflow
from app.orchestration.state import (
    AgentRequirementClassification,
    QualitativeConfidence,
)
from app.routes.agentic import get_llm_adapter
from app.schemas.requirement import RequirementPolarity


class _MockAdapter:
    """Deterministic fake StructuredLLMAdapter supporting scripted responses & errors."""

    def __init__(self, outcomes):
        # list of RawRequirementAgentPayload or Exception
        self._outcomes = list(outcomes)
        self.calls = 0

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
        if response_schema.__name__ == "RawClarificationPayload":
            return RawClarificationPayload(questions=[]), "mock-clar-model"
        idx = min(self.calls, len(self._outcomes) - 1)
        self.calls += 1
        outcome = self._outcomes[idx]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome, "mock-model"


# 1. Normal project requirement extraction
@pytest.mark.asyncio
async def test_stage1_normal_extraction_and_offsets():
    text = (
        "Build a modern website for my clothing business quickly. "
        "It should have product details and allow customers to contact me."
    )
    adapter = _MockAdapter([
        RawRequirementAgentPayload(
            project_title="Clothing Business Website",
            project_category="Website",
            requirements=[
                RawAgentRequirement(
                    id="R1",
                    requirement="Build a website for the clothing business",
                    category="deliverable",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="website for my clothing business",
                    explanation="Explicit deliverable.",
                ),
                RawAgentRequirement(
                    id="R2",
                    requirement="Display product details",
                    category="functional",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="product details",
                    explanation="Explicitly requested.",
                ),
                RawAgentRequirement(
                    id="R3",
                    requirement="Customer contact capability",
                    category="functional",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="allow customers to contact me",
                    explanation="Explicitly requested.",
                ),
            ],
            unresolved_information=[
                RawUnresolvedItem(id="U1", field="Exact deadline", reason="Not stated.", priority="critical"),
                RawUnresolvedItem(id="U2", field="Budget", reason="Not stated.", priority="important"),
            ],
            ambiguities=["'modern' has no design references", "'quickly' has no target date"],
        )
    ])

    res = await run_requirement_agent_workflow(original_text=text, llm_adapter=adapter)
    assert res.workflow_status == "completed"
    assert res.summary["confirmed_count"] == 3
    assert res.summary["rejected_count"] == 0
    assert res.summary["unresolved_count"] == 2
    assert res.requirements[0].source_start == text.find("website for my clothing business")
    assert res.requirements[0].confidence_label == QualitativeConfidence.STRONG_EVIDENCE
    assert len(res.agent_execution_trace) == 4  # requirement_agent, evidence_validation, clarification_agent, structured_result
    assert all(entry.duration_ms >= 0 for entry in res.agent_execution_trace)


# 2. Empty input never calls the LLM
@pytest.mark.asyncio
async def test_stage1_empty_input_short_circuits_without_llm_call():
    adapter = _MockAdapter([RawRequirementAgentPayload()])
    res = await run_requirement_agent_workflow(original_text="   ", llm_adapter=adapter)
    assert res.workflow_status == "failed"
    assert adapter.calls == 0
    assert res.errors[0].error_code == "empty_input"


# 3. Missing budget & 4. Missing timeline cannot be confirmed without concrete figures/dates
@pytest.mark.asyncio
async def test_stage1_missing_budget_and_timeline_guards():
    text = "Build an affordable booking app and launch it soon."
    adapter = _MockAdapter([
        RawRequirementAgentPayload(
            project_title="Booking App",
            requirements=[
                RawAgentRequirement(
                    id="R1",
                    requirement="Booking app budget is affordable",
                    category="budget",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="affordable booking app",
                ),
                RawAgentRequirement(
                    id="R2",
                    requirement="Launch soon",
                    category="timeline",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="launch it soon",
                ),
            ],
            unresolved_information=[
                RawUnresolvedItem(id="U1", field="Budget range", reason="No monetary figure provided."),
                RawUnresolvedItem(id="U2", field="Exact deadline", reason="No date provided."),
            ],
        )
    ])

    res = await run_requirement_agent_workflow(original_text=text, llm_adapter=adapter)
    assert res.summary["confirmed_count"] == 0
    assert res.summary["unclear_count"] == 2
    assert res.summary["downgraded_count"] == 2
    assert res.summary["unresolved_count"] == 2


# 5. Negated requirements (preserves exclusion AND catches polarity inversion)
@pytest.mark.asyncio
async def test_stage1_negated_requirements_preserved_and_inversion_caught():
    text = "Build an event registration site. Do not include payment integration."
    adapter = _MockAdapter([
        RawRequirementAgentPayload(
            project_title="Event Registration Site",
            requirements=[
                RawAgentRequirement(
                    id="R1",
                    requirement="Exclude payment integration",
                    category="functional",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="Do not include payment integration",
                    polarity=RequirementPolarity.NEGATED,
                ),
                RawAgentRequirement(
                    id="R2",
                    requirement="Include online payment checkout",  # flipped!
                    category="integration",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="payment integration",
                    polarity=RequirementPolarity.AFFIRMATIVE,
                ),
            ],
        )
    ])

    res = await run_requirement_agent_workflow(original_text=text, llm_adapter=adapter)
    by_id = {r.id: r for r in res.requirements}
    assert by_id["REQ-01"].classification == AgentRequirementClassification.CONFIRMED
    assert by_id["REQ-01"].polarity == RequirementPolarity.NEGATED
    # Second item MUST be downgraded to UNCLEAR with negated polarity preserved
    assert by_id["REQ-02"].classification == AgentRequirementClassification.UNCLEAR
    assert by_id["REQ-02"].polarity == RequirementPolarity.NEGATED


# 6. Conditional & 7. Deferred requirements
@pytest.mark.asyncio
async def test_stage1_conditional_and_deferred_scope():
    text = (
        "Build an inventory tracker web app. "
        "Add barcode scanning if budget permits. "
        "Payment integration may be considered later in phase two."
    )
    adapter = _MockAdapter([
        RawRequirementAgentPayload(
            project_title="Inventory Tracker",
            requirements=[
                RawAgentRequirement(
                    id="R1",
                    requirement="Inventory tracker web app",
                    category="deliverable",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="inventory tracker web app",
                ),
                RawAgentRequirement(
                    id="R2",
                    requirement="Add barcode scanning if budget permits",
                    category="conditional",
                    classification=AgentRequirementClassification.CONFIRMED,  # agent wrongly confirmed!
                    source_quote="Add barcode scanning if budget permits",
                ),
                RawAgentRequirement(
                    id="R3",
                    requirement="Payment integration in phase two",
                    category="deferred",
                    classification=AgentRequirementClassification.CONFIRMED,  # agent wrongly confirmed!
                    source_quote="Payment integration may be considered later in phase two",
                ),
            ],
        )
    ])

    res = await run_requirement_agent_workflow(original_text=text, llm_adapter=adapter)
    assert res.summary["confirmed_count"] == 1
    assert res.summary["conditional_count"] == 1
    assert res.summary["deferred_count"] == 1


# 8. Ambiguous requirements
@pytest.mark.asyncio
async def test_stage1_ambiguous_subjective_term_downgraded():
    text = "Build a modern dashboard for internal sales."
    adapter = _MockAdapter([
        RawRequirementAgentPayload(
            requirements=[
                RawAgentRequirement(
                    id="R1",
                    requirement="Modern visual design",
                    category="non_functional",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="modern",
                )
            ]
        )
    ])
    res = await run_requirement_agent_workflow(original_text=text, llm_adapter=adapter)
    assert res.summary["confirmed_count"] == 0
    assert res.summary["unclear_count"] == 1
    assert res.requirements[0].confidence_label == QualitativeConfidence.NEEDS_CLARIFICATION


# 9. Duplicate requirements deduplicated
@pytest.mark.asyncio
async def test_stage1_duplicate_requirements_removed():
    text = "Build a website with product details."
    adapter = _MockAdapter([
        RawRequirementAgentPayload(
            requirements=[
                RawAgentRequirement(
                    id="R1",
                    requirement="Product details",
                    source_quote="product details",
                    classification=AgentRequirementClassification.CONFIRMED,
                ),
                RawAgentRequirement(
                    id="R2",
                    requirement="Product details!",
                    source_quote="product details",
                    classification=AgentRequirementClassification.CONFIRMED,
                ),
            ]
        )
    ])
    res = await run_requirement_agent_workflow(original_text=text, llm_adapter=adapter)
    assert len(res.requirements) == 1
    assert res.summary["deduplicated_count"] == 1


# 10. Fabricated source quotation rejected (LLM cannot override validator)
@pytest.mark.asyncio
async def test_stage1_fabricated_quote_rejected():
    text = "Build a portfolio website for a photographer."
    adapter = _MockAdapter([
        RawRequirementAgentPayload(
            requirements=[
                RawAgentRequirement(
                    id="R1",
                    requirement="Stripe subscription billing",
                    category="integration",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="integrate Stripe recurring billing",
                )
            ]
        )
    ])
    res = await run_requirement_agent_workflow(original_text=text, llm_adapter=adapter)
    assert len(res.requirements) == 0
    assert res.summary["rejected_count"] == 1
    assert res.rejected_requirements[0].confidence_label == QualitativeConfidence.REJECTED_EVIDENCE
    assert "not found" in (res.rejected_requirements[0].validation_reason or "").lower()


# 11. Invalid structured LLM output & 13. Controlled retry behaviour
@pytest.mark.asyncio
async def test_stage1_controlled_retry_succeeds_after_invalid_output():
    text = "Build a website for a bakery with cake photos."
    adapter = _MockAdapter([
        LLMOutputValidationError("Malformed JSON returned."),
        RawRequirementAgentPayload(
            project_title="Bakery Website",
            requirements=[
                RawAgentRequirement(
                    id="R1",
                    requirement="Display cake photos",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="cake photos",
                )
            ],
        ),
    ])
    res = await run_requirement_agent_workflow(
        original_text=text,
        llm_adapter=adapter,
        max_retries=1,
    )
    assert adapter.calls == 2
    assert res.workflow_status == "completed"
    assert res.summary["confirmed_count"] == 1
    assert res.retry_metadata.attempts_by_node["requirement_agent"] == 2
    assert any(t.status == "retried" for t in res.agent_execution_trace)


# 12. Gemini API unavailable (non-retryable error short-circuits immediately)
@pytest.mark.asyncio
async def test_stage1_provider_unavailable_fails_safely_without_retry():
    adapter = _MockAdapter([LLMNotConfiguredError("Gemini")])
    res = await run_requirement_agent_workflow(
        original_text="Build a website for my shop.",
        llm_adapter=adapter,
        max_retries=2,
    )
    assert adapter.calls == 1  # non-retryable must NOT retry!
    assert res.workflow_status == "failed"
    assert res.errors[0].error_code == "llm_not_configured"


# 14. Legacy API compatibility + feature flag gating
def test_stage1_feature_flag_gating_and_status(client):
    # Status endpoint always reachable and reports flag clearly
    st = client.get("/api/agentic/status")
    assert st.status_code == 200
    assert st.json()["enabled"] is False
    assert "requirement_agent" in st.json()["implemented_agents"]

    # Endpoint returns 503 when flag is OFF (default)
    disabled = client.post(
        "/api/agentic/analyze/requirements",
        json={"project_request": "Build a modern website for my clothing business quickly."},
    )
    assert disabled.status_code == 503

    # Legacy /api/health still reports v2.0.0 compatibility
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["pipeline_stages"] == 9
    assert health.json()["features"]["agentic_stage1_experimental"] is False

    # Enable flag via dependency override and confirm endpoint works cleanly
    enabled_settings = get_settings().model_copy(
        update={"briefready_agentic_enabled": True}
    )
    mock_adapter = _MockAdapter([
        RawRequirementAgentPayload(
            project_title="Clothing Site",
            requirements=[
                RawAgentRequirement(
                    id="R1",
                    requirement="Clothing website",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="website for my clothing business",
                )
            ],
        )
    ])
    app.dependency_overrides[get_settings] = lambda: enabled_settings
    app.dependency_overrides[get_llm_adapter] = lambda: mock_adapter
    try:
        res = client.post(
            "/api/agentic/analyze/requirements",
            json={"project_request": "Build a modern website for my clothing business quickly."},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["experimental"] is True
        assert body["workflow_status"] == "completed"
        assert body["summary"]["confirmed_count"] == 1
    finally:
        app.dependency_overrides.clear()
