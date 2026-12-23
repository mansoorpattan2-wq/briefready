import type {
  AgenticRequirementResponse,
  AgentRequirementItem,
  AnalysisResponse,
  EvidenceLabel,
  EvidenceSpan,
  MissingInformation,
  Priority,
  ProjectBrief,
  RejectedEvidenceRecord,
  Requirement,
} from "@/types/api";

function normalizePriority(value?: string | null): Priority {
  const lowered = (value ?? "").toLowerCase();
  if (lowered === "critical") return "critical";
  if (lowered === "optional") return "optional";
  return "important";
}

function mapAgentRequirement(
  item: AgentRequirementItem,
  classification: "confirmed" | "unclear",
  evidenceLabel: EvidenceLabel
): Requirement {
  return {
    id: item.id,
    requirement: item.requirement,
    classification,
    category: item.category,
    source_phrase: item.source_quote ?? "",
    source_start: item.source_start ?? null,
    source_end: item.source_end ?? null,
    explanation: item.explanation,
    priority: "important",
    related_field: item.category,
    polarity: item.polarity,
    evidence_label: evidenceLabel,
    validation_status: item.validation_status,
    semantic_note: item.validation_reason ?? null,
    clarification_needed:
      classification === "unclear" ? item.validation_reason ?? item.explanation : null,
    suggested_question: null,
    evidence_valid: item.validation_status !== "rejected_invalid_evidence",
    is_recommendation: item.classification === "INFERRED",
    resolved_from_question_id: null,
  };
}

function buildFallbackBrief(res: AgenticRequirementResponse): ProjectBrief {
  const confirmed = res.requirements
    .filter((r) => r.classification === "CONFIRMED")
    .map((r) => r.requirement);
  const unclear = res.requirements
    .filter((r) => r.classification !== "CONFIRMED")
    .map((r) => r.requirement);
  const missing = res.unresolved_information.map((u) => u.field);
  return {
    title: res.project_metadata.project_name || res.project_metadata.project_title,
    executive_summary: "Preliminary brief generated from the 3-agent LangGraph workflow. Requires human review.",
    overview: "Preliminary brief generated from the 3-agent LangGraph workflow. Requires human review.",
    business_objective: "To be confirmed",
    objectives: [],
    target_audience: "To be confirmed",
    confirmed_scope: confirmed.length > 0 ? confirmed.join(" ") : "To be confirmed",
    scope: confirmed.length > 0 ? confirmed.join(" ") : "To be confirmed",
    confirmed_requirements: confirmed,
    functional_requirements: confirmed,
    non_functional_requirements: [],
    unclear_requirements_list: unclear,
    missing_information_list: missing,
    features: [],
    deliverables: [],
    assumptions_and_exclusions: [],
    constraints: [],
    timeline: "To be confirmed",
    budget: "To be confirmed",
    responsibilities: [],
    dependencies: [],
    risks: [],
    acceptance_criteria: [],
    open_questions: res.clarification_questions.map((q) => q.question),
    items_requiring_confirmation: [...unclear, ...missing],
    approval_status: res.approval_status,
    reviewer_note: null,
    approved_by: null,
    approved_at: null,
  };
}

/**
 * Maps an actual backend AgenticRequirementResponse into the workspace AnalysisResponse
 * contract without inventing requirements, counts, dates, or budgets.
 */
export function agenticResponseToAnalysis(
  res: AgenticRequirementResponse
): AnalysisResponse {
  const confirmedReqs: Requirement[] = res.requirements
    .filter((r) => r.classification === "CONFIRMED")
    .map((r) => mapAgentRequirement(r, "confirmed", "strong_evidence"));

  const unclearReqs: Requirement[] = res.requirements
    .filter((r) => r.classification !== "CONFIRMED")
    .map((r) => mapAgentRequirement(r, "unclear", "needs_clarification"));

  const missingInfo: MissingInformation[] = res.unresolved_information.map((u) => ({
    id: u.id,
    field: u.field,
    category: u.category,
    reason: u.reason,
    priority: normalizePriority(u.priority),
    related_area: u.category,
    evidence_label: "insufficient_information",
  }));

  const evidenceSpans: EvidenceSpan[] = res.requirements
    .filter(
      (r) =>
        r.source_quote &&
        r.source_start !== null &&
        r.source_start !== undefined &&
        r.source_end !== null &&
        r.source_end !== undefined
    )
    .map((r) => ({
      requirement_id: r.id,
      classification: r.classification === "CONFIRMED" ? "confirmed" : "unclear",
      start: r.source_start!,
      end: r.source_end!,
      phrase: r.source_quote!,
      evidence_label:
        r.classification === "CONFIRMED" ? "strong_evidence" : "needs_clarification",
    }));

  const rejectedEvidence: RejectedEvidenceRecord[] = [
    ...res.rejected_requirements.map((r) => ({
      item_text: r.requirement,
      attempted_quote: r.source_quote ?? null,
      reason: r.validation_reason ?? "Evidence quote failed deterministic validation.",
      action: "rejected",
    })),
    ...res.validation_results
      .filter((v) => v.action === "downgraded")
      .map((v) => ({
        item_text: v.requirement_id,
        attempted_quote: null,
        reason: v.reasons.join(" "),
        action: "downgraded",
      })),
  ];

  const brief = res.preliminary_brief ?? buildFallbackBrief(res);
  const title =
    res.project_metadata.project_name ||
    brief.title ||
    res.project_metadata.project_title;

  return {
    analysis_id: res.project_id,
    original_request: res.original_request,
    project_title: title,
    project_category: res.project_metadata.project_category,
    approval_status: res.approval_status,
    summary: {
      total_extracted_count:
        res.summary.total_validated ?? res.requirements.length,
      confirmed_count: confirmedReqs.length,
      unclear_count: unclearReqs.length,
      missing_count: missingInfo.length,
      contradictions_count: res.contradictions.length,
      negated_count: res.requirements.filter((r) => r.polarity === "negated")
        .length,
      conditional_count: res.requirements.filter(
        (r) => r.is_conditional || r.classification === "CONDITIONAL"
      ).length,
      deliverables_count: 0,
      confirmed_deliverables_count: 0,
      suggested_deliverables_count: 0,
      optional_deliverables_count: 0,
      critical_questions_count: res.clarification_questions.filter(
        (q) => q.priority === "critical"
      ).length,
      total_questions_count: res.clarification_questions.length,
      questions_awaiting_answers: res.clarification_questions.filter(
        (q) => q.status !== "answered"
      ).length,
      warnings_count: res.errors.length,
      rejected_evidence_count: res.rejected_requirements.length,
      downgraded_evidence_count: res.summary.downgraded_count ?? 0,
    },
    confirmed_requirements: confirmedReqs,
    unclear_requirements: unclearReqs,
    missing_information: missingInfo,
    contradictions: res.contradictions,
    evidence_spans: evidenceSpans,
    questions: res.clarification_questions,
    deliverables: [],
    scope_breakdown: {
      explicitly_requested: confirmedReqs.map((r) => r.requirement),
      unresolved_work: [
        ...unclearReqs.map((r) => r.requirement),
        ...missingInfo.map((m) => m.field),
      ],
      optional_additions: [],
      potential_scope_expansion: [],
      out_of_scope: res.requirements
        .filter((r) => r.is_deferred || r.classification === "DEFERRED")
        .map((r) => r.requirement),
    },
    brief,
    rejected_evidence: rejectedEvidence,
    pipeline_stages: res.agent_execution_trace.map((t, idx) => ({
      stage: idx + 1,
      name: t.node,
      status: t.status === "warning" ? "warning" : t.status === "completed" ? "completed" : "skipped",
      detail: t.summary,
    })),
    audit_trail: res.audit_trail,
    warnings: res.errors.map((e) => e.message),
    model_used: res.project_metadata.model_used || "langgraph-3-agent",
    analyzed_at:
      res.agent_execution_trace[res.agent_execution_trace.length - 1]?.started_at ||
      new Date().toISOString(),
  };
}
