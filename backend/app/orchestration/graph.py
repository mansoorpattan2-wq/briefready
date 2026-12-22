"""Compiled LangGraph Stage 1 workflow: Requirement Agent + Evidence Validation.

Future extension points (NOT implemented in Stage 1):
1. Evidence Verification Agent
2. Ambiguity & Contradiction Agent
3. Clarification Agent
4. Scope & Risk Agent
5. Brief Compiler Agent
"""

from typing import Dict
import uuid

from langgraph.graph import END, START, StateGraph

from app.agents.requirement_agent import RequirementAgent
from app.llm.adapter import StructuredLLMAdapter
from app.orchestration.nodes import (
    evidence_validation_node,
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
from app.schemas.requirement import ApprovalStatus


def build_stage1_graph(llm_adapter: StructuredLLMAdapter):
    """Compile the Stage 1 LangGraph StateGraph with a provider-independent adapter."""
    agent = RequirementAgent(llm_adapter)

    graph = StateGraph(BriefReadyGraphState)
    graph.add_node("requirement_agent", make_requirement_agent_node(agent))
    graph.add_node("evidence_validation", evidence_validation_node)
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
    graph.add_edge("evidence_validation", "structured_result")
    graph.add_edge("structured_result", END)

    return graph.compile()


def _compute_summary(state: BriefReadyGraphState) -> Dict[str, int]:
    reqs = state.get("requirements", [])
    rejected = state.get("rejected_requirements", [])
    unresolved = state.get("unresolved_information", [])
    val_results = state.get("validation_results", [])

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
    }


async def run_requirement_agent_workflow(
    *,
    original_text: str,
    llm_adapter: StructuredLLMAdapter,
    project_id: str | None = None,
    max_retries: int = 1,
) -> AgenticRequirementResponse:
    """Execute the Stage 1 LangGraph workflow and return a strictly typed response."""
    pid = project_id or f"br-ag-{uuid.uuid4().hex[:10]}"
    compiled = build_stage1_graph(llm_adapter)

    initial_state: BriefReadyGraphState = {
        "project_id": pid,
        "original_text": original_text,
        "project_metadata": ProjectMetadata(input_length_chars=len(original_text)),
        "requirements": [],
        "rejected_requirements": [],
        "unresolved_information": [],
        "evidence_records": [],
        "validation_results": [],
        "ambiguities": [],
        "contradictions": [],
        "clarification_questions": [],
        "scope_analysis": {},
        "agent_execution_trace": [],
        "errors": [],
        "retry_metadata": RetryMetadata(max_retries=max(0, max_retries)),
        "final_brief": None,
        "approval_status": ApprovalStatus.DRAFT,
        "workflow_status": "pending",
    }

    final_state: BriefReadyGraphState = await compiled.ainvoke(initial_state)

    return AgenticRequirementResponse(
        project_id=pid,
        experimental=True,
        workflow_status=final_state.get("workflow_status", "failed"),
        project_metadata=final_state.get("project_metadata") or ProjectMetadata(),
        requirements=final_state.get("requirements", []),
        rejected_requirements=final_state.get("rejected_requirements", []),
        unresolved_information=final_state.get("unresolved_information", []),
        evidence_records=final_state.get("evidence_records", []),
        validation_results=final_state.get("validation_results", []),
        ambiguities=final_state.get("ambiguities", []),
        agent_execution_trace=final_state.get("agent_execution_trace", []),
        errors=final_state.get("errors", []),
        retry_metadata=final_state.get("retry_metadata") or RetryMetadata(),
        summary=_compute_summary(final_state),
    )
