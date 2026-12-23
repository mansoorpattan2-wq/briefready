export type Classification = "confirmed" | "unclear" | "missing";

export type EvidenceLabel =
  | "strong_evidence"
  | "needs_clarification"
  | "insufficient_information"
  | "conflicting_evidence";

export type RequirementPolarity = "affirmative" | "negated" | "conditional";

export type Priority = "critical" | "important" | "optional";

export type DeliverableStatus =
  | "confirmed"
  | "to_be_confirmed"
  | "optional_recommendation"
  | "suggested_tbc"
  | "pending_clarification";

export type QuestionStatus =
  | "open"
  | "answered"
  | "unknown"
  | "deferred"
  | "skipped";

export type ApprovalStatus =
  | "draft"
  | "awaiting_clarification"
  | "awaiting_approval"
  | "changes_requested"
  | "approved";

export interface Requirement {
  id: string;
  requirement: string;
  classification: Classification;
  category: string;
  source_phrase: string;
  source_start?: number | null;
  source_end?: number | null;
  explanation: string;
  priority: Priority;
  related_field: string;
  polarity: RequirementPolarity;
  evidence_label: EvidenceLabel;
  validation_status: string;
  semantic_note?: string | null;
  clarification_needed?: string | null;
  suggested_question?: string | null;
  evidence_valid: boolean;
  is_recommendation?: boolean;
  resolved_from_question_id?: string | null;
}

export interface MissingInformation {
  id: string;
  field: string;
  category: string;
  reason: string;
  priority: Priority;
  related_area: string;
  evidence_label: EvidenceLabel;
}

export interface Contradiction {
  id: string;
  topic: string;
  statement_a: string;
  statement_b: string;
  statement_a_start?: number | null;
  statement_a_end?: number | null;
  statement_b_start?: number | null;
  statement_b_end?: number | null;
  explanation: string;
  resolution_question: string;
  severity: Priority;
  evidence_label: EvidenceLabel;
}

export interface ClarificationQuestion {
  id: string;
  question: string;
  priority: Priority;
  related_requirement_id?: string | null;
  reason: string;
  suggested_options: string[];
  impact_if_unanswered: string;
  status: QuestionStatus;
  client_answer?: string | null;
}

export interface Deliverable {
  id: string;
  name: string;
  description: string;
  status: DeliverableStatus;
  related_requirement_id?: string | null;
  source_phrase?: string | null;
  acceptance_criteria?: string | null;
  dependency?: string | null;
  explanation?: string | null;
  completed: boolean;
}

export interface ScopeBreakdown {
  explicitly_requested: string[];
  unresolved_work: string[];
  optional_additions: string[];
  potential_scope_expansion: string[];
  out_of_scope: string[];
}

export interface RejectedEvidenceRecord {
  item_text: string;
  attempted_quote?: string | null;
  reason: string;
  action: "rejected" | "downgraded" | string;
}

export interface PipelineStageRecord {
  stage: number;
  name: string;
  status: "completed" | "warning" | "skipped" | string;
  detail: string;
}

export interface AuditTrailEntry {
  timestamp: string;
  actor: string;
  action: string;
  detail: string;
}

export interface EvidenceSpan {
  requirement_id: string;
  classification: Classification;
  start: number;
  end: number;
  phrase: string;
  evidence_label: EvidenceLabel;
}

export interface ProjectBrief {
  title: string;
  executive_summary: string;
  overview: string;
  business_objective: string;
  objectives: string[];
  target_audience: string;
  confirmed_scope: string;
  scope: string;
  confirmed_requirements: string[];
  functional_requirements: string[];
  non_functional_requirements: string[];
  unclear_requirements_list: string[];
  missing_information_list: string[];
  features: string[];
  deliverables: string[];
  assumptions_and_exclusions: string[];
  constraints: string[];
  timeline: string;
  budget: string;
  responsibilities: string[];
  dependencies: string[];
  risks: string[];
  acceptance_criteria: string[];
  open_questions: string[];
  items_requiring_confirmation: string[];
  approval_status: ApprovalStatus;
  reviewer_note?: string | null;
  approved_by?: string | null;
  approved_at?: string | null;
}

export interface AnalysisSummary {
  total_extracted_count: number;
  confirmed_count: number;
  unclear_count: number;
  missing_count: number;
  contradictions_count: number;
  negated_count: number;
  conditional_count: number;
  deliverables_count: number;
  confirmed_deliverables_count: number;
  suggested_deliverables_count: number;
  optional_deliverables_count: number;
  critical_questions_count: number;
  total_questions_count: number;
  questions_awaiting_answers: number;
  warnings_count: number;
  rejected_evidence_count: number;
  downgraded_evidence_count: number;
}

export interface AnalysisResponse {
  analysis_id: string;
  original_request: string;
  project_title: string;
  project_category?: string | null;
  approval_status: ApprovalStatus;
  summary: AnalysisSummary;
  confirmed_requirements: Requirement[];
  unclear_requirements: Requirement[];
  missing_information: MissingInformation[];
  contradictions: Contradiction[];
  evidence_spans: EvidenceSpan[];
  questions: ClarificationQuestion[];
  deliverables: Deliverable[];
  scope_breakdown: ScopeBreakdown;
  brief: ProjectBrief;
  rejected_evidence: RejectedEvidenceRecord[];
  pipeline_stages: PipelineStageRecord[];
  audit_trail: AuditTrailEntry[];
  warnings: string[];
  model_used: string;
  analyzed_at: string;
  input_language_note?: string;
}

export interface ExampleRequestItem {
  id: string;
  title: string;
  category: string;
  scenario_tag?: string | null;
  short_description: string;
  request_text: string;
  is_demo?: boolean;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  environment: string;
  ai_configured: boolean;
  model?: string | null;
  pipeline_stages?: number;
  features?: Record<string, boolean>;
  data_persistence_mode?: string;
}

export interface PdfExportPayload {
  project_title: string;
  original_request: string;
  brief: ProjectBrief;
  confirmed_requirements: Requirement[];
  unclear_requirements: Requirement[];
  missing_information: MissingInformation[];
  contradictions: Contradiction[];
  questions: ClarificationQuestion[];
  deliverables: Deliverable[];
  scope_breakdown?: ScopeBreakdown | null;
  audit_trail: AuditTrailEntry[];
  warnings: string[];
  analysis_id?: string | null;
}

export interface AnsweredQuestionInput {
  question_id: string;
  question_text: string;
  answer: string;
  related_requirement_id?: string | null;
}

export interface BenchmarkCaseResult {
  id: string;
  category: string;
  title: string;
  passed: boolean;
  checks_passed: number;
  checks_total: number;
  notes: string[];
}

export interface BenchmarkReport {
  benchmark_type: string;
  methodology: string;
  baseline_comparison_protocol: string;
  total_cases: number;
  cases_passed: number;
  category_breakdown: Record<string, number>;
  metrics: {
    evidence_validity_recall_pct: number;
    evidence_validity_counts: string;
    unsupported_rejection_rate_pct: number;
    unsupported_rejection_counts: string;
    negation_guard_rate_pct: number;
    negation_guard_counts: string;
    conditional_guard_rate_pct: number;
    conditional_guard_counts: string;
    contradiction_precision_pct: number;
    contradiction_recall_pct: number;
    contradiction_counts: string;
    duplicate_deduplication_rate_pct: number;
    duplicate_counts: string;
    tbc_timeline_enforcement_pct: number;
    tbc_timeline_counts: string;
    tbc_budget_enforcement_pct: number;
    tbc_budget_counts: string;
  };
  cases: BenchmarkCaseResult[];
  live_llm_comparison_note: string;
}

export interface SavedProjectRecord {
  id: string;
  title: string;
  category: string;
  clientName?: string | null;
  projectContext?: string | null;
  createdAt: string;
  updatedAt: string;
  approvalStatus: ApprovalStatus;
  analysis: AnalysisResponse;
  editedBrief: ProjectBrief;
  deliverables: Deliverable[];
  questions: ClarificationQuestion[];
  auditTrail: AuditTrailEntry[];
  agenticResult?: AgenticRequirementResponse | null;
}

export type AgentRequirementClassification =
  | "CONFIRMED"
  | "INFERRED"
  | "UNCLEAR"
  | "CONDITIONAL"
  | "DEFERRED";

export interface AgentRequirementItem {
  id: string;
  requirement: string;
  category: string;
  classification: AgentRequirementClassification;
  source_quote?: string | null;
  source_start?: number | null;
  source_end?: number | null;
  polarity: RequirementPolarity;
  confidence_label: string;
  validation_status: string;
  validation_reason?: string | null;
  is_conditional: boolean;
  is_deferred: boolean;
  explanation: string;
}

export interface AgentEvidenceRecord {
  requirement_id: string;
  attempted_quote?: string | null;
  verified_quote?: string | null;
  start?: number | null;
  end?: number | null;
  is_valid: boolean;
  reason: string;
  validator: string;
}

export interface AgentValidationResult {
  requirement_id: string;
  original_classification: AgentRequirementClassification;
  final_classification: AgentRequirementClassification;
  passed: boolean;
  action: string;
  reasons: string[];
}

export interface AgentUnresolvedItem {
  id: string;
  field: string;
  category: string;
  reason: string;
  priority: string;
}

export interface AgentExecutionTraceEntry {
  node: string;
  agent: string;
  status: "completed" | "warning" | "failed" | "retried" | string;
  started_at: string;
  duration_ms: number;
  attempt: number;
  summary: string;
  error_code?: string | null;
}

export interface AgenticStatusResponse {
  enabled: boolean;
  stage: string;
  orchestrator: string;
  implemented_agents: string[];
  deterministic_validators_connected: string[];
  future_agents_planned: string[];
}

export interface AgenticRequirementResponse {
  project_id: string;
  original_request: string;
  experimental: boolean;
  workflow_status: string;
  architecture: string;
  approval_status: ApprovalStatus;
  project_metadata: {
    project_title: string;
    project_name?: string | null;
    client_name?: string | null;
    project_context?: string | null;
    project_category: string;
    input_length_chars: number;
    pipeline_mode: string;
    model_used?: string | null;
    analysis_version: number;
  };
  requirements: AgentRequirementItem[];
  rejected_requirements: AgentRequirementItem[];
  unresolved_information: AgentUnresolvedItem[];
  evidence_records: AgentEvidenceRecord[];
  validation_results: AgentValidationResult[];
  contradictions: Contradiction[];
  clarification_questions: ClarificationQuestion[];
  clarification_mode: string;
  verification_summary: Record<string, number>;
  ambiguities: string[];
  preliminary_brief?: ProjectBrief | null;
  agent_execution_trace: AgentExecutionTraceEntry[];
  audit_trail: AuditTrailEntry[];
  errors: Array<{ node: string; error_code: string; message: string; retryable: boolean }>;
  retry_metadata: { max_retries: number; attempts_by_node: Record<string, number> };
  summary: Record<string, number>;
  notice: string;
}

export interface AgenticBenchmarkReport {
  benchmark_type: string;
  dataset: string;
  methodology: string;
  total_cases: number;
  cases_passed: number;
  metrics: Record<string, number | string>;
  cases: Array<{ id: string; name: string; passed: boolean; summary: Record<string, number> }>;
}

export const TBC_LABEL = "To be confirmed";

export const EVIDENCE_LABEL_TEXT: Record<EvidenceLabel, string> = {
  strong_evidence: "Strong evidence",
  needs_clarification: "Needs clarification",
  insufficient_information: "Insufficient information",
  conflicting_evidence: "Conflicting evidence",
};

export const APPROVAL_STATUS_TEXT: Record<ApprovalStatus, string> = {
  draft: "Draft",
  awaiting_clarification: "Awaiting clarification",
  awaiting_approval: "Awaiting approval",
  changes_requested: "Changes requested",
  approved: "Approved",
};
