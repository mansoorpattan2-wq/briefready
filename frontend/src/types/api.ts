export type Classification = "confirmed" | "unclear" | "missing";

export type Priority = "critical" | "important" | "optional";

export type DeliverableStatus =
  | "confirmed"
  | "suggested_tbc"
  | "pending_clarification";

export interface Requirement {
  id: string;
  requirement: string;
  classification: Classification;
  source_phrase: string;
  explanation: string;
  priority: Priority;
  related_field: string;
  clarification_needed?: string | null;
  suggested_question?: string | null;
  evidence_valid: boolean;
  confidence?: number | null;
}

export interface MissingInformation {
  id: string;
  field: string;
  reason: string;
  priority: Priority;
  related_area: string;
}

export interface ClarificationQuestion {
  id: string;
  question: string;
  priority: Priority;
  related_requirement_id?: string | null;
  reason: string;
}

export interface Deliverable {
  id: string;
  name: string;
  description: string;
  status: DeliverableStatus;
  source_phrase?: string | null;
  completed: boolean;
}

export interface EvidenceSpan {
  requirement_id: string;
  classification: Classification;
  start: number;
  end: number;
  phrase: string;
}

export interface ProjectBrief {
  title: string;
  overview: string;
  objectives: string[];
  scope: string;
  confirmed_requirements: string[];
  features: string[];
  deliverables: string[];
  constraints: string[];
  timeline: string;
  responsibilities: string[];
  dependencies: string[];
  open_questions: string[];
  items_requiring_confirmation: string[];
}

export interface AnalysisSummary {
  confirmed_count: number;
  unclear_count: number;
  missing_count: number;
  deliverables_count: number;
  confirmed_deliverables_count: number;
  suggested_deliverables_count: number;
  critical_questions_count: number;
  total_questions_count: number;
  warnings_count: number;
  rejected_evidence_count: number;
}

export interface AnalysisResponse {
  analysis_id: string;
  original_request: string;
  project_title: string;
  project_category?: string | null;
  summary: AnalysisSummary;
  confirmed_requirements: Requirement[];
  unclear_requirements: Requirement[];
  missing_information: MissingInformation[];
  evidence_spans: EvidenceSpan[];
  questions: ClarificationQuestion[];
  deliverables: Deliverable[];
  brief: ProjectBrief;
  warnings: string[];
  model_used: string;
  analyzed_at: string;
}

export interface ExampleRequestItem {
  id: string;
  title: string;
  category: string;
  short_description: string;
  request_text: string;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  environment: string;
  ai_configured: boolean;
  model?: string | null;
}

export interface PdfExportPayload {
  project_title: string;
  original_request: string;
  brief: ProjectBrief;
  confirmed_requirements: Requirement[];
  unclear_requirements: Requirement[];
  missing_information: MissingInformation[];
  questions: ClarificationQuestion[];
  deliverables: Deliverable[];
  warnings: string[];
  analysis_id?: string | null;
}

export const TBC_LABEL = "To be confirmed";
