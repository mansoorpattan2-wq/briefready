"""Compiled LangGraph Stage 2 workflow:

START
  -> requirement_agent
  -> evidence_validation (EvidenceVerificationAgent — deterministic veto)
  -> clarification_agent (ClarificationAgent prototype — skips LLM if zero gaps)
  -> structured_result
  -> END

Future extension points (NOT implemented yet):
- Scope & Risk Agent
- Brief Compiler Agent
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional
import uuid

from langgraph.graph import END, START, StateGraph

from app.agents.clarification_agent import ClarificationAgent
from app.agents.requirement_agent import RequirementAgent
from app.llm.adapter import StructuredLLMAdapter
from app.orchestration.nodes import (
    evidence_validation_node,
    make_clarification_agent_node,
    make_requirement_agent_node,
    structured_result_node,
)
from app.orchestration.routing import route_after_requirement_agent
from app.orchestration.state import (
    AgentRequirementClassification,
    AgenticRequirementResponse,
    BriefReadyGraphState,
    ProjectMetadata,
    RetryMetadata,
)
from app.schemas.requirement import ApprovalStatus, AuditTrailEntry, Priority


def build_stage2_graph(llm_adapter: StructuredLLMAdapter):
    """Compile the Stage 2 LangGraph StateGraph with a provider-independent adapter."""
    req_agent = RequirementAgent(llm_adapter)
    clar_agent = ClarificationAgent(llm_adapter)

    graph = StateGraph(BriefReadyGraphState)
    graph.add_node("requirement_agent", make_requirement_agent_node(req_agent))
    graph.add_node("evidence_validation", evidence_validation_node)
    graph.add_node("clarification_agent", make_clarification_agent_node(clar_agent))
    graph.add_node("structured_result", structured_result_node)

    graph.add_edge(START, "requirement_agent")
    graph.add_conditional_edges(
        "requirement_agent",
        route_after_requirement_agent,
        {
            "requirement_agent": "requirement_agent",
            "evidence_validation": "evidence_validation",
            "structured_result": "structured_result",
        },
    )
    graph.add_edge("evidence_validation", "clarification_agent")
    graph.add_edge("clarification_agent", "structured_result")
    graph.add_edge("structured_result", END)

    return graph.compile()


# Keep Stage 1 alias pointing cleanly to the current compiled graph builder
build_stage1_graph = build_stage2_graph


def _compute_summary(state: BriefReadyGraphState) -> Dict[str, int]:
    reqs = state.get("requirements", [])
    rejected = state.get("rejected_requirements", [])
    unresolved = state.get("unresolved_information", [])
    val_results = state.get("validation_results", [])
    contradictions = state.get("contradictions", [])
    questions = state.get("clarification_questions", [])

    return {
        "total_validated": len(reqs),
        "confirmed_count": sum(1 for r in reqs if r.classification == AgentRequirementClassification.CONFIRMED),
        "inferred_count": sum(1 for r in reqs if r.classification == AgentRequirementClassification.INFERRED),
        "unclear_count": sum(1 for r in reqs if r.classification == AgentRequirementClassification.UNCLEAR),
        "conditional_count": sum(1 for r in reqs if r.classification == AgentRequirementClassification.CONDITIONAL),
        "deferred_count": sum(1 for r in reqs if r.classification == AgentRequirementClassification.DEFERRED),
        "rejected_count": len(rejected),
        "deduplicated_count": sum(1 for v in val_results if v.action == "deduplicated"),
        "downgraded_count": sum(1 for v in val_results if v.action == "downgraded"),
        "unresolved_count": len(unresolved),
        "contradictions_count": len(contradictions),
        "questions_count": len(questions),
        "critical_questions_count": sum(1 for q in questions if q.priority == Priority.CRITICAL),
    }


async def run_requirement_agent_workflow(
    *,
    original_text: str,
    llm_adapter: StructuredLLMAdapter,
    project_id: str | None = None,
    project_name: str | None = None,
    client_name: str | None = None,
    project_context: str | None = None,
    clarification_answers: Optional[List[dict]] = None,
    analysis_version: int = 1,
    previous_audit_trail: Optional[List[AuditTrailEntry]] = None,
    max_retries: int = 1,
) -> AgenticRequirementResponse:
    """Execute the 3-agent LangGraph workflow and return a strictly typed response."""
    pid = project_id or f"br-ag-{uuid.uuid4().hex[:10]}"
    answers = clarification_answers or []
    compiled = build_stage2_graph(llm_adapter)

    audit_trail = list(previous_audit_trail or [])
    audit_trail.append(
        AuditTrailEntry(
            timestamp=datetime.now(timezone.utc).isoformat(),
            actor="system",
            action="agentic_reanalysis" if answers else "agentic_analysis",
            detail=(
                f"v{analysis_version} controlled re-analysis with {len(answers)} clarification response(s)."
                if answers
                else f"v{analysis_version} initial 3-agent LangGraph analysis."
            ),
        )
    )

    initial_state: BriefReadyGraphState = {
        "project_id": pid,
        "original_text": original_text,
        "project_name": project_name,
        "client_name": client_name,
        "project_context": project_context,
        "clarification_answers": answers,
        "analysis_version": analysis_version,
        "project_metadata": ProjectMetadata(
            project_name=project_name,
            client_name=client_name,
            project_context=project_context,
            input_length_chars=len(original_text),
            analysis_version=analysis_version,
        ),
        "requirements": [],
        "rejected_requirements": [],
        "unresolved_information": [],
        "evidence_records": [],
        "validation_results": [],
        "contradictions": [],
        "clarification_questions": [],
        "clarification_mode": "not_run",
        "verification_summary": {},
        "ambiguities": [],
        "scope_analysis": {},
        "agent_execution_trace": [],
        "audit_trail": audit_trail,
        "errors": [],
        "retry_metadata": RetryMetadata(max_retries=max(0, max_retries)),
        "preliminary_brief": None,
        "final_brief": None,
        "approval_status": ApprovalStatus.DRAFT,
        "workflow_status": "pending",
    }

    final_state: BriefReadyGraphState = await compiled.ainvoke(initial_state)

    return AgenticRequirementResponse(
        project_id=pid,
        original_request=original_text,
        experimental=True,
        workflow_status=final_state.get("workflow_status", "failed"),
        approval_status=final_state.get("approval_status", ApprovalStatus.AWAITING_CLARIFICATION),
        project_metadata=final_state.get("project_metadata") or ProjectMetadata(),
        requirements=final_state.get("requirements", []),
        rejected_requirements=final_state.get("rejected_requirements", []),
        unresolved_information=final_state.get("unresolved_information", []),
        evidence_records=final_state.get("evidence_records", []),
        validation_results=final_state.get("validation_results", []),
        contradictions=final_state.get("contradictions", []),
        clarification_questions=final_state.get("clarification_questions", []),
        clarification_mode=final_state.get("clarification_mode", "not_run"),
        verification_summary=final_state.get("verification_summary", {}),
        ambiguities=final_state.get("ambiguities", []),
        preliminary_brief=final_state.get("preliminary_brief"),
        agent_execution_trace=final_state.get("agent_execution_trace", []),
        audit_trail=final_state.get("audit_trail", audit_trail),
        errors=final_state.get("errors", []),
        retry_metadata=final_state.get("retry_metadata") or RetryMetadata(),
        summary=_compute_summary(final_state),
    )
