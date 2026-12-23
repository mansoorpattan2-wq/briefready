import { useCallback, useEffect, useState } from "react";

import type {
  AgenticRequirementResponse,
  AnalysisResponse,
  ApprovalStatus,
  AuditTrailEntry,
  ClarificationQuestion,
  Deliverable,
  DeliverableStatus,
  Priority,
  ProjectBrief,
  SavedProjectRecord,
} from "@/types/api";
import { agenticResponseToAnalysis } from "@/utils/agenticAdapter";
import {
  clearAllProjects,
  createProjectRecord,
  duplicateProjectRecord,
  loadActiveProjectId,
  loadAllProjects,
  saveActiveProjectId,
  saveAllProjects,
  updateProjectSnapshot,
} from "@/utils/projectStore";

function appendAudit(
  trail: AuditTrailEntry[],
  action: string,
  detail: string,
  actor = "user"
): AuditTrailEntry[] {
  return [
    ...trail,
    {
      timestamp: new Date().toISOString(),
      actor,
      action,
      detail,
    },
  ];
}

export function useProjectWorkspace() {
  const [projects, setProjects] = useState<SavedProjectRecord[]>(() =>
    loadAllProjects()
  );
  const [activeProjectId, setActiveProjectId] = useState<string | null>(() => {
    const saved = loadActiveProjectId();
    const list = loadAllProjects();
    if (saved && list.some((p) => p.id === saved)) return saved;
    return list[0]?.id ?? null;
  });
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false);

  const activeProject =
    projects.find((p) => p.id === activeProjectId) ?? null;

  useEffect(() => {
    saveAllProjects(projects);
  }, [projects]);

  useEffect(() => {
    saveActiveProjectId(activeProjectId);
  }, [activeProjectId]);

  const mutateActive = useCallback(
    (
      updater: (project: SavedProjectRecord) => SavedProjectRecord,
      markDirty = true
    ) => {
      if (!activeProjectId) return;
      setProjects((prev) =>
        prev.map((p) => (p.id === activeProjectId ? updater(p) : p))
      );
      if (markDirty) setHasUnsavedChanges(true);
    },
    [activeProjectId]
  );

  const addNewAnalysis = useCallback((result: AnalysisResponse) => {
    const record = createProjectRecord(result);
    setProjects((prev) => [record, ...prev]);
    setActiveProjectId(record.id);
    setHasUnsavedChanges(false);
    return record;
  }, []);

  const addNewAgenticAnalysis = useCallback((agRes: AgenticRequirementResponse) => {
    const mapped = agenticResponseToAnalysis(agRes);
    const record: SavedProjectRecord = {
      ...createProjectRecord(mapped),
      clientName: agRes.project_metadata.client_name ?? null,
      projectContext: agRes.project_metadata.project_context ?? null,
      agenticResult: agRes,
    };
    setProjects((prev) => [record, ...prev]);
    setActiveProjectId(record.id);
    setHasUnsavedChanges(false);
    return record;
  }, []);

  const replaceActiveWithAgenticReanalysis = useCallback(
    (agRes: AgenticRequirementResponse) => {
      if (!activeProjectId) {
        return addNewAgenticAnalysis(agRes);
      }
      const mapped = agenticResponseToAnalysis(agRes);
      setProjects((prev) =>
        prev.map((p) => {
          if (p.id !== activeProjectId) return p;
          const seenKeys = new Set<string>();
          const mergedTrail: AuditTrailEntry[] = [];
          for (const entry of [...p.auditTrail, ...agRes.audit_trail]) {
            const key = `${entry.timestamp}|${entry.actor}|${entry.action}|${entry.detail}`;
            if (!seenKeys.has(key)) {
              seenKeys.add(key);
              mergedTrail.push(entry);
            }
          }
          // Preserve immutable original_request from the existing project record.
          const immutableOriginal = p.analysis.original_request;
          const preservedAgentic: AgenticRequirementResponse = {
            ...agRes,
            original_request: immutableOriginal,
            audit_trail: mergedTrail,
          };
          return {
            ...p,
            title: mapped.project_title,
            category: mapped.project_category || p.category,
            clientName:
              agRes.project_metadata.client_name ?? p.clientName ?? null,
            projectContext:
              agRes.project_metadata.project_context ?? p.projectContext ?? null,
            updatedAt: new Date().toISOString(),
            approvalStatus: agRes.approval_status,
            analysis: {
              ...mapped,
              original_request: immutableOriginal,
              audit_trail: mergedTrail,
            },
            editedBrief: structuredClone(mapped.brief),
            deliverables: structuredClone(mapped.deliverables),
            questions: structuredClone(mapped.questions),
            auditTrail: mergedTrail,
            agenticResult: preservedAgentic,
          };
        })
      );
      setHasUnsavedChanges(false);
    },
    [activeProjectId, addNewAgenticAnalysis]
  );

  const replaceActiveWithReanalysis = useCallback(
    (result: AnalysisResponse) => {
      if (!activeProjectId) {
        return addNewAnalysis(result);
      }
      setProjects((prev) =>
        prev.map((p) => {
          if (p.id !== activeProjectId) return p;
          const mergedTrail = [
            ...p.auditTrail,
            ...result.audit_trail,
          ];
          return {
            ...p,
            title: result.project_title,
            category: result.project_category || p.category,
            updatedAt: new Date().toISOString(),
            approvalStatus: result.approval_status,
            analysis: result,
            editedBrief: structuredClone(result.brief),
            deliverables: structuredClone(result.deliverables),
            questions: structuredClone(result.questions),
            auditTrail: mergedTrail,
          };
        })
      );
      setHasUnsavedChanges(false);
    },
    [activeProjectId, addNewAnalysis]
  );

  const selectProject = useCallback((id: string) => {
    setActiveProjectId(id);
    setHasUnsavedChanges(false);
  }, []);

  const duplicateProject = useCallback((id: string) => {
    setProjects((prev) => {
      const target = prev.find((p) => p.id === id);
      if (!target) return prev;
      const copy = duplicateProjectRecord(target);
      setActiveProjectId(copy.id);
      return [copy, ...prev];
    });
  }, []);

  const deleteProject = useCallback(
    (id: string) => {
      setProjects((prev) => {
        const next = prev.filter((p) => p.id !== id);
        if (activeProjectId === id) {
          setActiveProjectId(next[0]?.id ?? null);
        }
        return next;
      });
    },
    [activeProjectId]
  );

  const wipeAllProjects = useCallback(() => {
    clearAllProjects();
    setProjects([]);
    setActiveProjectId(null);
    setHasUnsavedChanges(false);
  }, []);

  // Brief editing & approval workflow
  const updateBrief = useCallback(
    (updater: (prev: ProjectBrief) => ProjectBrief) => {
      mutateActive((p) =>
        updateProjectSnapshot(p, { editedBrief: updater(p.editedBrief) })
      );
    },
    [mutateActive]
  );

  const saveBriefChanges = useCallback(() => {
    mutateActive(
      (p) =>
        updateProjectSnapshot(p, {
          auditTrail: appendAudit(p.auditTrail, "brief_saved", "Saved edited brief in local browser storage."),
        }),
      false
    );
    setHasUnsavedChanges(false);
  }, [mutateActive]);

  const resetToGenerated = useCallback(() => {
    mutateActive(
      (p) =>
        updateProjectSnapshot(p, {
          editedBrief: structuredClone(p.analysis.brief),
          deliverables: structuredClone(p.analysis.deliverables),
          questions: structuredClone(p.analysis.questions),
          auditTrail: appendAudit(p.auditTrail, "reset_to_generated", "Reset brief, checklist, and questions to generated snapshot."),
        }),
      false
    );
    setHasUnsavedChanges(false);
  }, [mutateActive]);

  const setApprovalState = useCallback(
    (nextStatus: ApprovalStatus, reviewerName?: string, note?: string) => {
      const now = new Date().toISOString();
      mutateActive(
        (p) => {
          const isApproved = nextStatus === "approved";
          const nextBrief: ProjectBrief = {
            ...p.editedBrief,
            approval_status: nextStatus,
            reviewer_note: note?.trim() ? note.trim() : p.editedBrief.reviewer_note,
            approved_by: isApproved ? (reviewerName?.trim() || null) : null,
            approved_at: isApproved ? now : null,
          };
          const label = nextStatus.replace(/_/g, " ");
          return updateProjectSnapshot(p, {
            editedBrief: nextBrief,
            auditTrail: appendAudit(
              p.auditTrail,
              "approval_status_changed",
              `Status changed to "${label}"${reviewerName ? ` by ${reviewerName}` : ""}${note ? ` — ${note}` : ""}.`,
              isApproved ? reviewerName?.trim() || "client" : "user"
            ),
          });
        },
        false
      );
      setHasUnsavedChanges(false);
    },
    [mutateActive]
  );

  // Questions CRUD
  const addQuestion = useCallback(
    (
      questionText: string,
      priority: Priority,
      reason: string,
      relatedRequirementId?: string
    ) => {
      mutateActive((p) => {
        const next: ClarificationQuestion = {
          id: `Q-U${Date.now().toString(36).slice(-3).toUpperCase()}`,
          question: questionText.trim().endsWith("?")
            ? questionText.trim()
            : `${questionText.trim()}?`,
          priority,
          related_requirement_id: relatedRequirementId || null,
          reason: reason.trim() || "Added during project review.",
          suggested_options: [],
          impact_if_unanswered: "Requires client confirmation prior to final scope sign-off.",
          status: "open",
          client_answer: null,
        };
        return updateProjectSnapshot(p, {
          questions: [...p.questions, next],
          auditTrail: appendAudit(p.auditTrail, "question_added", `Added question ${next.id}.`),
        });
      });
    },
    [mutateActive]
  );

  const updateQuestion = useCallback(
    (id: string, patch: Partial<ClarificationQuestion>) => {
      mutateActive((p) => ({
        ...updateProjectSnapshot(p, {
          questions: p.questions.map((q) => (q.id === id ? { ...q, ...patch } : q)),
        }),
      }));
    },
    [mutateActive]
  );

  const deleteQuestion = useCallback(
    (id: string) => {
      mutateActive((p) =>
        updateProjectSnapshot(p, {
          questions: p.questions.filter((q) => q.id !== id),
          auditTrail: appendAudit(p.auditTrail, "question_deleted", `Removed question ${id}.`),
        })
      );
    },
    [mutateActive]
  );

  // Deliverables CRUD
  const toggleDeliverableCompleted = useCallback(
    (id: string) => {
      mutateActive((p) =>
        updateProjectSnapshot(p, {
          deliverables: p.deliverables.map((d) =>
            d.id === id ? { ...d, completed: !d.completed } : d
          ),
        })
      );
    },
    [mutateActive]
  );

  const updateDeliverableStatus = useCallback(
    (id: string, status: DeliverableStatus) => {
      mutateActive((p) =>
        updateProjectSnapshot(p, {
          deliverables: p.deliverables.map((d) =>
            d.id === id ? { ...d, status } : d
          ),
        })
      );
    },
    [mutateActive]
  );

  const addDeliverable = useCallback(
    (name: string, description: string, status: DeliverableStatus) => {
      mutateActive((p) => {
        const next: Deliverable = {
          id: `DEL-U${Date.now().toString(36).slice(-3).toUpperCase()}`,
          name: name.trim(),
          description: description.trim() || "Added during scope review.",
          status,
          source_phrase: null,
          completed: false,
        };
        return updateProjectSnapshot(p, {
          deliverables: [...p.deliverables, next],
        });
      });
    },
    [mutateActive]
  );

  const removeDeliverable = useCallback(
    (id: string) => {
      mutateActive((p) =>
        updateProjectSnapshot(p, {
          deliverables: p.deliverables.filter((d) => d.id !== id),
        })
      );
    },
    [mutateActive]
  );

  return {
    projects,
    activeProject,
    activeProjectId,
    hasUnsavedChanges,
    addNewAnalysis,
    addNewAgenticAnalysis,
    replaceActiveWithReanalysis,
    replaceActiveWithAgenticReanalysis,
    selectProject,
    duplicateProject,
    deleteProject,
    wipeAllProjects,
    updateBrief,
    saveBriefChanges,
    resetToGenerated,
    setApprovalState,
    addQuestion,
    updateQuestion,
    deleteQuestion,
    toggleDeliverableCompleted,
    updateDeliverableStatus,
    addDeliverable,
    removeDeliverable,
  };
}
