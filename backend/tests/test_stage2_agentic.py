"""Unit tests for BriefReady 2.5 Stage 2 (Evidence Verification Agent + Clarification Agent)."""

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
from app.llm.adapter import LLMAdapterError
from app.orchestration.graph import run_requirement_agent_workflow
from app.orchestration.state import AgentRequirementClassification
from app.schemas.requirement import Priority


class _SequencedMockAdapter:
    """Routes scripted outputs by response_schema class name (Requirement vs Clarification)."""

    def __init__(self, req_outcome, clar_outcome=None):
        self._req = req_outcome
        self._clar = clar_outcome
        self.req_calls = 0
        self.clar_calls = 0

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
        name = response_schema.__name__
        if name == "RawRequirementAgentPayload":
            self.req_calls += 1
            if isinstance(self._req, Exception):
                raise self._req
            return self._req, "mock-req-model"
        if name == "RawClarificationPayload":
            self.clar_calls += 1
            if isinstance(self._clar, Exception):
                raise self._clar
            return self._clar, "mock-clar-model"
        raise AssertionError(f"Unexpected schema requested: {name}")


@pytest.mark.asyncio
async def test_stage2_detects_contradiction_and_guarantees_critical_question():
    text = (
        "Build a website with no login system. "
        "Customers should be able to create accounts and log in to view saved items."
    )
    adapter = _SequencedMockAdapter(
        req_outcome=RawRequirementAgentPayload(
            project_title="Community Site",
            requirements=[
                RawAgentRequirement(
                    id="R1",
                    requirement="Build a website",
                    category="deliverable",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="website",
                )
            ],
        ),
        clar_outcome=RawClarificationPayload(
            questions=[
                # Intentionally omit contradiction resolution question to prove agent guarantees it!
                RawClarificationQuestion(
                    question="What hosting provider do you prefer?",
                    priority=Priority.OPTIONAL,
                    related_requirement_id="UNKNOWN",
                    reason="Deployment planning.",
                )
            ]
        ),
    )

    res = await run_requirement_agent_workflow(original_text=text, llm_adapter=adapter)
    assert res.workflow_status == "completed"
    assert res.summary["contradictions_count"] == 1
    assert res.contradictions[0].topic == "User accounts and login"
    assert res.verification_summary["contradictions_count"] == 1
    assert res.clarification_mode == "llm_generated"
    # Critical contradiction question MUST be added and sorted first
    assert res.clarification_questions[0].priority == Priority.CRITICAL
    assert res.clarification_questions[0].related_requirement_id == "CON-01"
    # Invalid ref UNKNOWN must be stripped cleanly
    assert res.clarification_questions[1].related_requirement_id is None
    # Trace contains all 4 nodes
    assert [t.node for t in res.agent_execution_trace] == [
        "requirement_agent",
        "evidence_validation",
        "clarification_agent",
        "structured_result",
    ]


@pytest.mark.asyncio
async def test_stage2_clarification_agent_skips_llm_when_no_gaps_exist():
    text = "Create a 4-page brochure website with Home, About, Services, and Contact pages by June 1, 2027."
    adapter = _SequencedMockAdapter(
        req_outcome=RawRequirementAgentPayload(
            project_title="Brochure Website",
            requirements=[
                RawAgentRequirement(
                    id="R1",
                    requirement="4-page brochure website",
                    category="deliverable",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="4-page brochure website",
                ),
                RawAgentRequirement(
                    id="R2",
                    requirement="Launch by June 1, 2027",
                    category="timeline",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="June 1, 2027",
                ),
            ],
            unresolved_information=[],
            ambiguities=[],
        ),
        clar_outcome=AssertionError("LLM must NOT be called when zero gaps exist"),
    )

    res = await run_requirement_agent_workflow(original_text=text, llm_adapter=adapter)
    assert res.workflow_status == "completed"
    assert adapter.clar_calls == 0
    assert res.clarification_mode == "skipped_no_gaps"
    assert res.clarification_questions == []


@pytest.mark.asyncio
async def test_stage2_clarification_agent_falls_back_deterministically_on_llm_error():
    text = "Build a modern website quickly for my clothing business."
    adapter = _SequencedMockAdapter(
        req_outcome=RawRequirementAgentPayload(
            project_title="Clothing Website",
            requirements=[
                RawAgentRequirement(
                    id="R1",
                    requirement="Website for clothing business",
                    category="deliverable",
                    classification=AgentRequirementClassification.CONFIRMED,
                    source_quote="clothing business",
                ),
                RawAgentRequirement(
                    id="R2",
                    requirement="Modern visual design",
                    category="non_functional",
                    classification=AgentRequirementClassification.CONFIRMED,  # downgraded by EvidenceVerificationAgent!
                    source_quote="modern",
                ),
            ],
            unresolved_information=[
                RawUnresolvedItem(
                    id="UNR-01",
                    field="exact_deadline",
                    reason="No date specified.",
                    priority="critical",
                )
            ],
        ),
        clar_outcome=LLMAdapterError("Rate limit hit.", status_code=429, retryable=True),
    )

    res = await run_requirement_agent_workflow(original_text=text, llm_adapter=adapter)
    assert res.workflow_status == "completed"
    assert res.clarification_mode == "deterministic_fallback"
    assert len(res.clarification_questions) >= 2
    assert res.clarification_questions[0].priority == Priority.CRITICAL
    assert any(t.node == "clarification_agent" and t.status == "warning" for t in res.agent_execution_trace)


def test_stage2_status_endpoint_lists_three_implemented_agents(client):
    res = client.get("/api/agentic/status")
    assert res.status_code == 200
    body = res.json()
    assert body["stage"] == "2.5-round-2"
    assert body["implemented_agents"] == [
        "requirement_agent",
        "evidence_verification_agent",
        "clarification_agent",
    ]
    assert "contradiction_validator" in body["deterministic_validators_connected"]
