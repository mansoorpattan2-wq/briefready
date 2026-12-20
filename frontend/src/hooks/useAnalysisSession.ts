import { useCallback, useEffect, useState } from "react";

import type { AnalysisResponse, Deliverable, ProjectBrief } from "@/types/api";
import { clearSession, loadSession, saveSession } from "@/utils/storage";

function cloneBrief(brief: ProjectBrief): ProjectBrief {
  return {
    title: brief.title,
    overview: brief.overview,
    objectives: [...brief.objectives],
    scope: brief.scope,
    confirmed_requirements: [...brief.confirmed_requirements],
    features: [...brief.features],
    deliverables: [...brief.deliverables],
    constraints: [...brief.constraints],
    timeline: brief.timeline,
    responsibilities: [...brief.responsibilities],
    dependencies: [...brief.dependencies],
    open_questions: [...brief.open_questions],
    items_requiring_confirmation: [...brief.items_requiring_confirmation],
  };
}

function cloneDeliverables(items: Deliverable[]): Deliverable[] {
  return items.map((d) => ({ ...d }));
}

export function useAnalysisSession() {
  const [originalAnalysis, setOriginalAnalysis] = useState<AnalysisResponse | null>(
    () => loadSession()?.originalAnalysis ?? null
  );
  const [editedBrief, setEditedBrief] = useState<ProjectBrief | null>(
    () => loadSession()?.editedBrief ?? null
  );
  const [deliverables, setDeliverables] = useState<Deliverable[]>(
    () => loadSession()?.deliverables ?? []
  );
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false);

  const persistCurrent = useCallback(
    (
      analysis: AnalysisResponse,
      brief: ProjectBrief,
      items: Deliverable[]
    ) => {
      saveSession({
        originalAnalysis: analysis,
        editedBrief: brief,
        deliverables: items,
        savedAt: new Date().toISOString(),
      });
    },
    []
  );

  // Auto-persist session changes whenever analysis is active
  useEffect(() => {
    if (originalAnalysis && editedBrief) {
      persistCurrent(originalAnalysis, editedBrief, deliverables);
    }
  }, [originalAnalysis, editedBrief, deliverables, persistCurrent]);

  const setNewAnalysis = useCallback((result: AnalysisResponse) => {
    setOriginalAnalysis(result);
    setEditedBrief(cloneBrief(result.brief));
    setDeliverables(cloneDeliverables(result.deliverables));
    setHasUnsavedChanges(false);
  }, []);

  const updateBrief = useCallback((updater: (prev: ProjectBrief) => ProjectBrief) => {
    setEditedBrief((prev) => {
      if (!prev) return prev;
      return updater(prev);
    });
    setHasUnsavedChanges(true);
  }, []);

  const saveBriefChanges = useCallback(() => {
    if (originalAnalysis && editedBrief) {
      persistCurrent(originalAnalysis, editedBrief, deliverables);
      setHasUnsavedChanges(false);
    }
  }, [originalAnalysis, editedBrief, deliverables, persistCurrent]);

  const resetToGenerated = useCallback(() => {
    if (!originalAnalysis) return;
    setEditedBrief(cloneBrief(originalAnalysis.brief));
    setDeliverables(cloneDeliverables(originalAnalysis.deliverables));
    setHasUnsavedChanges(false);
  }, [originalAnalysis]);

  const toggleDeliverableCompleted = useCallback((id: string) => {
    setDeliverables((prev) =>
      prev.map((item) =>
        item.id === id ? { ...item, completed: !item.completed } : item
      )
    );
    setHasUnsavedChanges(true);
  }, []);

  const toggleDeliverableStatus = useCallback((id: string) => {
    setDeliverables((prev) =>
      prev.map((item) => {
        if (item.id !== id) return item;
        const nextStatus =
          item.status === "confirmed" ? "suggested_tbc" : "confirmed";
        return { ...item, status: nextStatus };
      })
    );
    setHasUnsavedChanges(true);
  }, []);

  const addDeliverable = useCallback(
    (name: string, description: string, status: "confirmed" | "suggested_tbc") => {
      const nextId = `DEL-U${Date.now().toString(36).slice(-4).toUpperCase()}`;
      setDeliverables((prev) => [
        ...prev,
        {
          id: nextId,
          name: name.trim(),
          description: description.trim() || "Added during brief review.",
          status,
          source_phrase: null,
          completed: false,
        },
      ]);
      setHasUnsavedChanges(true);
    },
    []
  );

  const removeDeliverable = useCallback((id: string) => {
    setDeliverables((prev) => prev.filter((item) => item.id !== id));
    setHasUnsavedChanges(true);
  }, []);

  const resetAll = useCallback(() => {
    setOriginalAnalysis(null);
    setEditedBrief(null);
    setDeliverables([]);
    setHasUnsavedChanges(false);
    clearSession();
  }, []);

  return {
    originalAnalysis,
    editedBrief,
    deliverables,
    hasUnsavedChanges,
    setNewAnalysis,
    updateBrief,
    saveBriefChanges,
    resetToGenerated,
    toggleDeliverableCompleted,
    toggleDeliverableStatus,
    addDeliverable,
    removeDeliverable,
    resetAll,
  };
}
