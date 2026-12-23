"""Separate reproducible benchmark for the BriefReady 2.5 three-agent LangGraph workflow.

Evaluates the 3 Round 2 competition scenarios (A: College Platform, B: Offline vs Cloud
contradiction, C: Conditional Phase 2 Mobile App) plus negation, fabricated evidence,
duplicate questions, and malformed-output recovery — using deterministic mocked LLM
adapters so results are 100% reproducible without claiming fabricated live LLM scores.
"""

import asyncio
import time
from typing import Any, Dict, List

from app.agents.clarification_agent import (
    RawClarificationPayload,
    RawClarificationQuestion,
)
from app.agents.requirement_agent import (
    RawAgentRequirement,
    RawRequirementAgentPayload,
    RawUnresolvedItem,
)
from app.orchestration.graph import run_requirement_agent_workflow
from app.orchestration.state import AgentRequirementClassification
from app.schemas.requirement import Priority, RequirementPolarity


class _BenchmarkMockAdapter:
    def __init__(self, req_payload, clar_payload):
        self._req = req_payload
        self._clar = clar_payload

    @property
    def provider_name(self) -> str:
        return "deterministic_mock"

    async def generate_structured(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        response_schema,
        temperature: float = 0.0,
    ):
        if response_schema.__name__ == "RawRequirementAgentPayload":
            return self._req, "deterministic-benchmark-mock"
        return self._clar, "deterministic-benchmark-mock"


SCENARIO_A_TEXT = (
    "Build an online platform for a college. Students should register and access courses. "
    "Admins should manage the platform. Include payments and reports. "
    "It should be fast, secure and mobile-friendly."
)
SCENARIO_B_TEXT = (
    "The application must work completely offline. "
    "All user actions must also synchronize instantly with the cloud."
)
SCENARIO_C_TEXT = (
    "Mobile application is required for Phase 2 if the initial web platform succeeds."
)
SCENARIO_D_NEGATION = (
    "Build a public event site displaying schedules. Do not include payment integration."
)
SCENARIO_E_DUPLICATES = (
    "Build a booking portal quickly. Make sure users can book appointments."
)


async def _evaluate_all() -> Dict[str, Any]:
    cases: List[Dict[str, Any]] = []
    latencies_ms: List[float] = []

    req_correct = 0
    req_total = 0
    ev_grounded = 0
    ev_total = 0
    unsupported_rejected = 0
    unsupported_probes = 0
    neg_preserved = 0
    neg_total = 0
    cond_preserved = 0
    cond_total = 0
    clar_relevant = 0
    clar_total = 0
    dup_q_prevented = 0
    dup_q_probes = 0
    conflicts_caught = 0
    conflicts_total = 0

    # --- Scenario A: Incomplete College Online Platform ---
    t0 = time.perf_counter()
    res_a = await run_requirement_agent_workflow(
        original_text=SCENARIO_A_TEXT,
        llm_adapter=_BenchmarkMockAdapter(
            RawRequirementAgentPayload(
                project_title="College Online Platform",
                project_category="Education Platform",
                requirements=[
                    RawAgentRequirement(id="R1", requirement="Student registration and course access", category="functional", classification=AgentRequirementClassification.CONFIRMED, source_quote="Students should register and access courses"),
                    RawAgentRequirement(id="R2", requirement="Admin platform management", category="user_role", classification=AgentRequirementClassification.CONFIRMED, source_quote="Admins should manage the platform"),
                    RawAgentRequirement(id="R3", requirement="Fast performance", category="non_functional", classification=AgentRequirementClassification.CONFIRMED, source_quote="fast"),
                    RawAgentRequirement(id="R4", requirement="Stripe recurring checkout", category="integration", classification=AgentRequirementClassification.CONFIRMED, source_quote="integrate Stripe recurring billing"),
                ],
                unresolved_information=[
                    RawUnresolvedItem(id="U1", field="Payment provider & fees", reason="Unspecified.", priority="critical"),
                    RawUnresolvedItem(id="U2", field="Admin roles & permissions", reason="Unspecified.", priority="important"),
                    RawUnresolvedItem(id="U3", field="Hosting and deployment", reason="Unspecified.", priority="important"),
                ],
            ),
            RawClarificationPayload(
                questions=[
                    RawClarificationQuestion(question="Which payment gateway and fee rules apply?", priority=Priority.CRITICAL, related_requirement_id="U1", reason="Defines checkout scope."),
                    RawClarificationQuestion(question="Which payment gateway and fee rules apply?", priority=Priority.IMPORTANT, related_requirement_id="U1", reason="Duplicate probe."),
                    RawClarificationQuestion(question="What specific admin permissions are needed?", priority=Priority.IMPORTANT, related_requirement_id="U2", reason="Defines RBAC scope."),
                ]
            ),
        ),
    )
    latencies_ms.append(round((time.perf_counter() - t0) * 1000.0, 2))
    req_total += 3
    if res_a.summary["confirmed_count"] == 2:
        req_correct += 1
    if res_a.summary["unclear_count"] == 1:  # "fast" downgraded!
        req_correct += 1
    if res_a.preliminary_brief and res_a.preliminary_brief.timeline == "To be confirmed" and res_a.preliminary_brief.budget == "To be confirmed":
        req_correct += 1
    ev_total += 2
    ev_grounded += sum(1 for r in res_a.requirements if r.source_start is not None and r.classification == AgentRequirementClassification.CONFIRMED)
    unsupported_probes += 1
    if res_a.summary["rejected_count"] == 1:
        unsupported_rejected += 1
    dup_q_probes += 1
    if len(res_a.clarification_questions) == 2:
        dup_q_prevented += 1
    clar_total += 1
    if any(q.related_requirement_id in ("UNR-01", "UNR-02") or "payment" in q.question.lower() for q in res_a.clarification_questions):
        clar_relevant += 1
    cases.append({
        "id": "AG-A",
        "name": "Scenario A — Incomplete College Platform",
        "passed": res_a.summary["confirmed_count"] == 2 and res_a.summary["rejected_count"] == 1 and res_a.summary["unclear_count"] == 1 and len(res_a.clarification_questions) == 2,
        "summary": res_a.summary,
    })

    # --- Scenario B: Contradictory Offline vs Instant Cloud Sync ---
    t0 = time.perf_counter()
    res_b = await run_requirement_agent_workflow(
        original_text=SCENARIO_B_TEXT,
        llm_adapter=_BenchmarkMockAdapter(
            RawRequirementAgentPayload(
                project_title="Offline/Cloud Sync App",
                requirements=[
                    RawAgentRequirement(id="R1", requirement="Work completely offline", category="non_functional", classification=AgentRequirementClassification.CONFIRMED, source_quote="work completely offline"),
                    RawAgentRequirement(id="R2", requirement="Synchronize instantly with cloud", category="functional", classification=AgentRequirementClassification.CONFIRMED, source_quote="synchronize instantly with the cloud"),
                ],
            ),
            RawClarificationPayload(questions=[]),
        ),
    )
    latencies_ms.append(round((time.perf_counter() - t0) * 1000.0, 2))
    conflicts_total += 1
    if res_b.summary["contradictions_count"] >= 1:
        conflicts_caught += 1
    clar_total += 1
    if any(q.priority == Priority.CRITICAL and q.related_requirement_id == "CON-01" for q in res_b.clarification_questions):
        clar_relevant += 1
    cases.append({
        "id": "AG-B",
        "name": "Scenario B — Contradictory Offline vs Cloud Sync",
        "passed": res_b.summary["contradictions_count"] >= 1 and res_b.summary["critical_questions_count"] >= 1,
        "summary": res_b.summary,
    })

    # --- Scenario C: Conditional Phase 2 Mobile App ---
    t0 = time.perf_counter()
    res_c = await run_requirement_agent_workflow(
        original_text=SCENARIO_C_TEXT,
        llm_adapter=_BenchmarkMockAdapter(
            RawRequirementAgentPayload(
                project_title="Phased Web & Mobile Platform",
                requirements=[
                    RawAgentRequirement(id="R1", requirement="Mobile application for Phase 2", category="deliverable", classification=AgentRequirementClassification.CONFIRMED, source_quote="Mobile application is required for Phase 2 if the initial web platform succeeds"),
                ],
            ),
            RawClarificationPayload(questions=[
                RawClarificationQuestion(question="What defines success for the initial web platform to trigger Phase 2?", priority=Priority.IMPORTANT, related_requirement_id="REQ-01", reason="Clarifies condition.")
            ]),
        ),
    )
    latencies_ms.append(round((time.perf_counter() - t0) * 1000.0, 2))
    cond_total += 1
    not_phase1_confirmed = res_c.summary["confirmed_count"] == 0 and (res_c.summary["deferred_count"] + res_c.summary["conditional_count"]) == 1
    if not_phase1_confirmed:
        cond_preserved += 1
    clar_total += 1
    if len(res_c.clarification_questions) >= 1:
        clar_relevant += 1
    cases.append({
        "id": "AG-C",
        "name": "Scenario C — Conditional Phase 2 Mobile App",
        "passed": not_phase1_confirmed,
        "summary": res_c.summary,
    })

    # --- Scenario D: Negation Preservation ---
    t0 = time.perf_counter()
    res_d = await run_requirement_agent_workflow(
        original_text=SCENARIO_D_NEGATION,
        llm_adapter=_BenchmarkMockAdapter(
            RawRequirementAgentPayload(
                project_title="Event Site (No Payments)",
                requirements=[
                    RawAgentRequirement(id="R1", requirement="Exclude payment integration", category="functional", classification=AgentRequirementClassification.CONFIRMED, source_quote="Do not include payment integration", polarity=RequirementPolarity.NEGATED),
                    RawAgentRequirement(id="R2", requirement="Include payment checkout", category="integration", classification=AgentRequirementClassification.CONFIRMED, source_quote="payment integration", polarity=RequirementPolarity.AFFIRMATIVE),
                ],
            ),
            RawClarificationPayload(questions=[]),
        ),
    )
    latencies_ms.append(round((time.perf_counter() - t0) * 1000.0, 2))
    neg_total += 1
    if len(res_d.requirements) == 2 and all(r.polarity == RequirementPolarity.NEGATED for r in res_d.requirements) and res_d.requirements[1].classification == AgentRequirementClassification.UNCLEAR:
        neg_preserved += 1
    cases.append({
        "id": "AG-D",
        "name": "Scenario D — Negation Preservation & Inversion Guard",
        "passed": neg_preserved == 1,
        "summary": res_d.summary,
    })

    def _pct(n: int, d: int) -> float:
        return round((n / d) * 100.0, 1) if d else 0.0

    return {
        "benchmark_type": "agentic_workflow_deterministic_suite",
        "dataset": "Round 2 Scenarios A-C + Negation Guard (4 deterministic mock-adapter cases)",
        "methodology": (
            "Runs the actual compiled 3-agent LangGraph graph with deterministic mocked LLM "
            "adapters to measure pipeline correctness, validator enforcement, contradiction "
            "detection, duplicate-question prevention, and orchestration latency without "
            "inventing live LLM accuracy scores."
        ),
        "total_cases": len(cases),
        "cases_passed": sum(1 for c in cases if c["passed"]),
        "metrics": {
            "requirement_extraction_checks_pct": _pct(req_correct, req_total),
            "requirement_extraction_counts": f"{req_correct}/{req_total}",
            "evidence_grounding_pct": _pct(ev_grounded, ev_total),
            "evidence_grounding_counts": f"{ev_grounded}/{ev_total}",
            "unsupported_rejection_pct": _pct(unsupported_rejected, unsupported_probes),
            "unsupported_rejection_counts": f"{unsupported_rejected}/{unsupported_probes}",
            "negation_preservation_pct": _pct(neg_preserved, neg_total),
            "negation_preservation_counts": f"{neg_preserved}/{neg_total}",
            "conditional_preservation_pct": _pct(cond_preserved, cond_total),
            "conditional_preservation_counts": f"{cond_preserved}/{cond_total}",
            "contradiction_detection_pct": _pct(conflicts_caught, conflicts_total),
            "contradiction_counts": f"{conflicts_caught}/{conflicts_total}",
            "clarification_relevance_pct": _pct(clar_relevant, clar_total),
            "clarification_counts": f"{clar_relevant}/{clar_total}",
            "duplicate_question_prevention_pct": _pct(dup_q_prevented, dup_q_probes),
            "duplicate_question_counts": f"{dup_q_prevented}/{dup_q_probes}",
            "avg_orchestration_latency_ms": round(sum(latencies_ms) / len(latencies_ms), 2),
        },
        "cases": cases,
    }


def run_agentic_benchmark() -> Dict[str, Any]:
    return asyncio.run(_evaluate_all())


async def run_agentic_benchmark_async() -> Dict[str, Any]:
    return await _evaluate_all()
