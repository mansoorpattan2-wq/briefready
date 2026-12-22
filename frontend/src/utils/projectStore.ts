import type {
  AnalysisResponse,
  AuditTrailEntry,
  ClarificationQuestion,
  Deliverable,
  ProjectBrief,
  SavedProjectRecord,
} from "@/types/api";

const PROJECTS_KEY = "briefready.projects.v2";
const ACTIVE_ID_KEY = "briefready.active_project_id.v2";

export function loadAllProjects(): SavedProjectRecord[] {
  try {
    const raw = localStorage.getItem(PROJECTS_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as SavedProjectRecord[];
    if (!Array.isArray(parsed)) return [];
    return parsed
      .filter((p) => p && typeof p.id === "string" && p.analysis && p.editedBrief)
      .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
  } catch {
    return [];
  }
}

export function saveAllProjects(projects: SavedProjectRecord[]): void {
  try {
    localStorage.setItem(PROJECTS_KEY, JSON.stringify(projects.slice(0, 50)));
  } catch {
    // Handle storage quota/restricted mode silently
  }
}

export function loadActiveProjectId(): string | null {
  try {
    return localStorage.getItem(ACTIVE_ID_KEY);
  } catch {
    return null;
  }
}

export function saveActiveProjectId(id: string | null): void {
  try {
    if (id) {
      localStorage.setItem(ACTIVE_ID_KEY, id);
    } else {
      localStorage.removeItem(ACTIVE_ID_KEY);
    }
  } catch {
    // Ignore
  }
}

export function clearAllProjects(): void {
  try {
    localStorage.removeItem(PROJECTS_KEY);
    localStorage.removeItem(ACTIVE_ID_KEY);
  } catch {
    // Ignore
  }
}

export function createProjectRecord(
  analysis: AnalysisResponse
): SavedProjectRecord {
  const now = new Date().toISOString();
  return {
    id: analysis.analysis_id,
    title: analysis.project_title,
    category: analysis.project_category || "General",
    createdAt: now,
    updatedAt: now,
    approvalStatus: analysis.approval_status,
    analysis,
    editedBrief: structuredClone(analysis.brief),
    deliverables: structuredClone(analysis.deliverables),
    questions: structuredClone(analysis.questions),
    auditTrail: structuredClone(analysis.audit_trail),
  };
}

export function duplicateProjectRecord(
  source: SavedProjectRecord
): SavedProjectRecord {
  const now = new Date().toISOString();
  const copyId = `br-copy-${Date.now().toString(36)}`;
  const copyAudit: AuditTrailEntry = {
    timestamp: now,
    actor: "user",
    action: "project_duplicated",
    detail: `Duplicated from "${source.title}" (${source.id}).`,
  };
  return {
    ...structuredClone(source),
    id: copyId,
    title: `${source.title} (Copy)`,
    createdAt: now,
    updatedAt: now,
    approvalStatus: "draft",
    editedBrief: {
      ...structuredClone(source.editedBrief),
      title: `${source.editedBrief.title} (Copy)`,
      approval_status: "draft",
      approved_by: null,
      approved_at: null,
    },
    auditTrail: [...source.auditTrail, copyAudit],
  };
}

export function updateProjectSnapshot(
  project: SavedProjectRecord,
  patch: Partial<{
    editedBrief: ProjectBrief;
    deliverables: Deliverable[];
    questions: ClarificationQuestion[];
    auditTrail: AuditTrailEntry[];
  }>
): SavedProjectRecord {
  const nextBrief = patch.editedBrief ?? project.editedBrief;
  return {
    ...project,
    title: nextBrief.title || project.title,
    approvalStatus: nextBrief.approval_status,
    updatedAt: new Date().toISOString(),
    editedBrief: nextBrief,
    deliverables: patch.deliverables ?? project.deliverables,
    questions: patch.questions ?? project.questions,
    auditTrail: patch.auditTrail ?? project.auditTrail,
  };
}
