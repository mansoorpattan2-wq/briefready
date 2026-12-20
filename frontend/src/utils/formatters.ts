import {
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
    "",
    "## Original Request (Verbatim)",
    originalRequest,
    "",
    "## Project Overview",
    brief.overview || TBC_LABEL,
    "",
    "## Business Objectives",
    formatList(brief.objectives),
    "",
    "## Project Scope",
    brief.scope || TBC_LABEL,
    "",
    "## Confirmed Requirements",
    formatList(brief.confirmed_requirements),
    "",
    "## Features",
    formatList(brief.features),
    "",
    "## Confirmed Deliverables",
    formatList(brief.deliverables),
    "",
    "## Constraints",
    formatList(brief.constraints),
    "",
    "## Timeline",
    brief.timeline || TBC_LABEL,
    "",
    "## Responsibilities",
    formatList(brief.responsibilities),
    "",
    "## Dependencies",
    formatList(brief.dependencies),
    "",
    "## Open Questions",
    formatList(
      questions && questions.length > 0
        ? questions.map((q) => `[${q.priority.toUpperCase()}] ${q.question}`)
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
      const status = d.status === "confirmed" ? "Confirmed" : "Suggested (TBC)";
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
        `${idx + 1}. [${q.priority.toUpperCase()}] ${q.question}\n   Reason: ${q.reason}`
    )
    .join("\n\n");
}

export function formatDeliverablesAsText(deliverables: Deliverable[]): string {
  if (deliverables.length === 0) {
    return "No deliverables recorded.";
  }
  const confirmed = deliverables.filter((d) => d.status === "confirmed");
  const suggested = deliverables.filter((d) => d.status !== "confirmed");

  const lines: string[] = [];
  if (confirmed.length > 0) {
    lines.push("Explicitly Requested Deliverables:");
    confirmed.forEach((d) => {
      lines.push(`- [${d.completed ? "x" : " "}] ${d.name} — ${d.description}`);
    });
  }
  if (suggested.length > 0) {
    if (lines.length > 0) lines.push("");
    lines.push("Suggested Deliverables (To be confirmed):");
    suggested.forEach((d) => {
      lines.push(`- [${d.completed ? "x" : " "}] ${d.name} — ${d.description}`);
    });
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
