import {
  APPROVAL_STATUS_TEXT,
  type ClarificationQuestion,
  type Deliverable,
  type ProjectBrief,
  TBC_LABEL,
} from "@/types/api";

function formatList(items: string[]): string {
  const cleaned = items.map((i) => i.trim()).filter(Boolean);
  if (cleaned.length === 0) {
    return `- ${TBC_LABEL}`;
  }
  return cleaned.map((item) => `- ${item}`).join("\n");
}

export function formatBriefAsText(
  brief: ProjectBrief,
  originalRequest: string,
  deliverables?: Deliverable[],
  questions?: ClarificationQuestion[]
): string {
  const sections = [
    `# ${brief.title || TBC_LABEL}`,
    `Approval Status: ${APPROVAL_STATUS_TEXT[brief.approval_status] ?? brief.approval_status}`,
    "",
    "## Original Request (Verbatim)",
    originalRequest,
    "",
    "## Executive Summary",
    brief.executive_summary || brief.overview || TBC_LABEL,
    "",
    "## Business Objective",
    brief.business_objective || TBC_LABEL,
    "",
    "## Target Audience",
    brief.target_audience || TBC_LABEL,
    "",
    "## Confirmed Scope",
    brief.confirmed_scope || brief.scope || TBC_LABEL,
    "",
    "## Functional Requirements (Confirmed)",
    formatList(brief.functional_requirements.length ? brief.functional_requirements : brief.confirmed_requirements),
    "",
    "## Non-Functional Requirements (Confirmed)",
    formatList(brief.non_functional_requirements),
    "",
    "## Timeline",
    brief.timeline || TBC_LABEL,
    "",
    "## Budget",
    brief.budget || TBC_LABEL,
    "",
    "## Assumptions & Exclusions",
    formatList(brief.assumptions_and_exclusions),
    "",
    "## Constraints",
    formatList(brief.constraints),
    "",
    "## Responsibilities",
    formatList(brief.responsibilities),
    "",
    "## Dependencies",
    formatList(brief.dependencies),
    "",
    "## Risks",
    formatList(brief.risks),
    "",
    "## Acceptance Criteria",
    formatList(brief.acceptance_criteria),
    "",
    "## Open Questions",
    formatList(
      questions && questions.length > 0
        ? questions.map(
            (q) =>
              `[${q.priority.toUpperCase()} | ${q.status.toUpperCase()}] ${q.question}${
                q.client_answer ? ` -> Answer: ${q.client_answer}` : ""
              }`
          )
        : brief.open_questions
    ),
    "",
    "## Items Requiring Confirmation",
    formatList(brief.items_requiring_confirmation),
  ];

  if (deliverables && deliverables.length > 0) {
    sections.push("", "## Deliverables Checklist");
    deliverables.forEach((d) => {
      const check = d.completed ? "[x]" : "[ ]";
      const status =
        d.status === "confirmed"
          ? "Confirmed"
          : d.status === "optional_recommendation"
            ? "Optional recommendation"
            : "To be confirmed";
      sections.push(`- ${check} ${d.name} (${status}) — ${d.description}`);
    });
  }

  return sections.join("\n");
}

export function formatQuestionsAsText(questions: ClarificationQuestion[]): string {
  if (questions.length === 0) {
    return "No clarification questions recorded.";
  }
  return questions
    .map(
      (q, idx) =>
        `${idx + 1}. [${q.priority.toUpperCase()} | ${q.status.toUpperCase()}] ${q.question}\n   Reason: ${q.reason}\n   Impact if unanswered: ${q.impact_if_unanswered}${
          q.client_answer ? `\n   Client Answer: ${q.client_answer}` : ""
        }`
    )
    .join("\n\n");
}

export function formatDeliverablesAsText(deliverables: Deliverable[]): string {
  if (deliverables.length === 0) {
    return "No deliverables recorded.";
  }
  const confirmed = deliverables.filter((d) => d.status === "confirmed");
  const tbc = deliverables.filter(
    (d) => d.status === "to_be_confirmed" || d.status === "suggested_tbc" || d.status === "pending_clarification"
  );
  const optional = deliverables.filter((d) => d.status === "optional_recommendation");

  const lines: string[] = [];
  if (confirmed.length > 0) {
    lines.push("Confirmed Deliverables:");
    confirmed.forEach((d) => lines.push(`- [${d.completed ? "x" : " "}] ${d.name} — ${d.description}`));
  }
  if (tbc.length > 0) {
    if (lines.length > 0) lines.push("");
    lines.push("To Be Confirmed Deliverables:");
    tbc.forEach((d) => lines.push(`- [${d.completed ? "x" : " "}] ${d.name} — ${d.description}`));
  }
  if (optional.length > 0) {
    if (lines.length > 0) lines.push("");
    lines.push("Optional Recommendations:");
    optional.forEach((d) => lines.push(`- [${d.completed ? "x" : " "}] ${d.name} — ${d.description}`));
  }
  return lines.join("\n");
}

export function extractFilenameFromDisposition(
  headerValue: string | undefined,
  fallback: string
): string {
  if (!headerValue) return fallback;
  const match = /filename="?([^"]+)"?/i.exec(headerValue);
  return match?.[1] ? match[1] : fallback;
}
