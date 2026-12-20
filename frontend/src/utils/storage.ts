import type { AnalysisResponse, Deliverable, ProjectBrief } from "@/types/api";

const SESSION_KEY = "briefready.active_session.v1";

export interface StoredSession {
  originalAnalysis: AnalysisResponse;
  editedBrief: ProjectBrief;
  deliverables: Deliverable[];
  savedAt: string;
}

export function saveSession(session: StoredSession): void {
  try {
    sessionStorage.setItem(SESSION_KEY, JSON.stringify(session));
  } catch {
    // Ignore storage quota or restricted-mode errors gracefully
  }
}

export function loadSession(): StoredSession | null {
  try {
    const raw = sessionStorage.getItem(SESSION_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as StoredSession;
    if (!parsed?.originalAnalysis?.analysis_id || !parsed?.editedBrief) {
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

export function clearSession(): void {
  try {
    sessionStorage.removeItem(SESSION_KEY);
  } catch {
    // Ignore
  }
}
