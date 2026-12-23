import { useCallback, useEffect, useRef, useState } from "react";
import { Toaster, toast } from "sonner";

import { AgentControlCenter } from "@/components/agentic/AgentControlCenter";
import { BenchmarkLabView } from "@/components/benchmark/BenchmarkLabView";
import { DeliverablesChecklist } from "@/components/checklist/DeliverablesChecklist";
import { ErrorBoundary } from "@/components/common/ErrorBoundary";
import { Card } from "@/components/common/Card";
import { Button } from "@/components/common/Button";
import { DashboardView } from "@/components/dashboard/DashboardView";
import { BriefEditor } from "@/components/editor/BriefEditor";
import { EvidenceExplorer } from "@/components/evidence/EvidenceExplorer";
import { ProjectHistoryView } from "@/components/history/ProjectHistoryView";
import { AppSidebar, type AppView } from "@/components/layout/AppSidebar";
import { QuestionsPanel } from "@/components/questions/QuestionsPanel";
import { AnalysisLoadingState } from "@/components/request/AnalysisLoadingState";
import { ClassificationLegend } from "@/components/request/ClassificationLegend";
import { ExampleLibrary } from "@/components/request/ExampleLibrary";
import { RequestInputPanel } from "@/components/request/RequestInputPanel";
import { SettingsHelpView } from "@/components/settings/SettingsHelpView";
import { useProjectWorkspace } from "@/hooks/useProjectWorkspace";
import { useTheme } from "@/hooks/useTheme";
import {
  analyzeRequest,
  downloadBriefJson,
  downloadBriefPdf,
  fetchAgenticStatus,
  fetchExamples,
  getApiErrorMessage,
  reanalyzeWithClarifications,
  runAgenticAnalysis,
  runAgenticClarification,
} from "@/services/api";
import type {
  AgenticStatusResponse,
  ExampleRequestItem,
  PdfExportPayload,
} from "@/types/api";
import { copyToClipboard } from "@/utils/clipboard";
import { formatBriefAsText } from "@/utils/formatters";

const ANCHOR_DEMO_TEXT =
  "Build a modern website for my clothing business quickly. It should have product details and allow customers to contact me.";

const ROUND2_SCENARIOS = [
  {
    id: "scenario-a",
    label: "Scenario A · College Platform",
    name: "CampusConnect Portal",
    client: "Demo College",
    text: "Build an online platform for a college. Students should register and access courses. Admins should manage the platform. Include payments and reports. It should be fast, secure and mobile-friendly.",
  },
  {
    id: "scenario-b",
    label: "Scenario B · Offline vs Cloud Conflict",
    name: "FieldSync Conflict Demo",
    client: "Demo Operations",
    text: "The application must work completely offline. All user actions must also synchronize instantly with the cloud.",
  },
  {
    id: "scenario-c",
    label: "Scenario C · Conditional Phase 2",
    name: "Phased Web & Mobile App",
    client: "Demo Startup",
    text: "Mobile application is required for Phase 2 if the initial web platform succeeds.",
  },
];

function NoProjectPrompt({ onStartNew }: { onStartNew: () => void }) {
  return (
    <Card className="p-8 text-center space-y-3 animate-fade-in">
      <h1 className="text-lg font-bold text-text-primary">No active project selected</h1>
      <p className="text-sm text-text-secondary max-w-md mx-auto">
        Run a new requirement analysis or open a saved project from Project History to
        inspect evidence, questions, deliverables, and the editable brief.
      </p>
      <Button onClick={onStartNew}>Start New Analysis</Button>
    </Card>
  );
}

function BriefReadyShell() {
  const { theme, toggleTheme } = useTheme();
  const ws = useProjectWorkspace();

  const [activeView, setActiveView] = useState<AppView>("dashboard");
  const [examples, setExamples] = useState<ExampleRequestItem[]>([]);
  const [selectedExampleText, setSelectedExampleText] = useState<string | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isReanalyzing, setIsReanalyzing] = useState(false);
  const [isExportingPdf, setIsExportingPdf] = useState(false);
  const [isExportingJson, setIsExportingJson] = useState(false);
  const [analyzeError, setAnalyzeError] = useState<string | null>(null);
  const [projectName, setProjectName] = useState("");
  const [clientName, setClientName] = useState("");
  const [projectContext, setProjectContext] = useState("");
  const [agenticStatus, setAgenticStatus] = useState<AgenticStatusResponse | null>(null);
  const [useExperimentalAgentic, setUseExperimentalAgentic] = useState(false);
  const reanalyzeInFlightRef = useRef(false);

  useEffect(() => {
    let mounted = true;
    fetchExamples()
      .then((data) => {
        if (mounted) setExamples(data);
      })
      .catch(() => {
        // Silently degrade if backend isn't reachable yet
      });
    fetchAgenticStatus()
      .then((status) => {
        if (mounted) setAgenticStatus(status);
      })
      .catch(() => {
        // Keep agenticStatus null safely
      });
    return () => {
      mounted = false;
    };
  }, []);

  const buildExportPayload = useCallback((): PdfExportPayload | null => {
    if (!ws.activeProject) return null;
    const p = ws.activeProject;
    return {
      project_title: p.editedBrief.title || p.title,
      original_request: p.analysis.original_request,
      brief: p.editedBrief,
      confirmed_requirements: p.analysis.confirmed_requirements,
      unclear_requirements: p.analysis.unclear_requirements,
      missing_information: p.analysis.missing_information,
      contradictions: p.analysis.contradictions,
      questions: p.questions,
      deliverables: p.deliverables,
      scope_breakdown: p.analysis.scope_breakdown,
      audit_trail: p.auditTrail,
      warnings: p.analysis.warnings,
      analysis_id: p.analysis.analysis_id,
    };
  }, [ws.activeProject]);

  const handleAnalyzeSubmit = useCallback(
    async (text: string) => {
      setIsAnalyzing(true);
      setAnalyzeError(null);
      try {
        if (useExperimentalAgentic && agenticStatus?.enabled) {
          const agRes = await runAgenticAnalysis({
            project_request: text,
            project_name: projectName.trim() || undefined,
            client_name: clientName.trim() || undefined,
            project_context: projectContext.trim() || undefined,
          });
          ws.addNewAgenticAnalysis(agRes);
          setActiveView("agents");
          toast.success(
            `3-Agent run complete: ${agRes.summary.confirmed_count ?? 0} confirmed, ${agRes.summary.rejected_count ?? 0} rejected, ${agRes.summary.questions_count ?? 0} questions`
          );
          window.scrollTo({ top: 0, behavior: "smooth" });
          return;
        }
        const result = await analyzeRequest(text);
        if (projectName.trim()) {
          result.project_title = projectName.trim();
          result.brief.title = projectName.trim();
        }
        ws.addNewAnalysis(result);
        setActiveView("evidence");
        toast.success(
          `Analyzed: ${result.summary.confirmed_count} confirmed, ${result.summary.unclear_count} unclear, ${result.summary.missing_count} missing` +
            (result.summary.contradictions_count > 0
              ? `, ${result.summary.contradictions_count} conflict(s)`
              : "")
        );
        window.scrollTo({ top: 0, behavior: "smooth" });
      } catch (err) {
        const msg = getApiErrorMessage(err);
        setAnalyzeError(msg);
        toast.error(msg);
      } finally {
        setIsAnalyzing(false);
      }
    },
    [ws, useExperimentalAgentic, agenticStatus, projectName, clientName, projectContext]
  );

  const handleReanalyzeWithAnswers = useCallback(async () => {
    if (!ws.activeProject || reanalyzeInFlightRef.current) return;

    const activeProject = ws.activeProject;
    const activeAgentic = activeProject.agenticResult;

    if (activeAgentic) {
      const responses = activeProject.questions
        .filter(
          (q) =>
            (q.status === "answered" && Boolean(q.client_answer?.trim())) ||
            q.status === "unknown" ||
            q.status === "deferred" ||
            q.status === "skipped"
        )
        .map((q) => ({
          question_id: q.id,
          question_text: q.question,
          status: q.status,
          answer:
            q.status === "answered" ? q.client_answer!.trim() : null,
          related_requirement_id: q.related_requirement_id ?? null,
        }));

      if (responses.length === 0) return;

      reanalyzeInFlightRef.current = true;
      setIsReanalyzing(true);
      try {
        const updated = await runAgenticClarification({
          project_id: activeAgentic.project_id,
          original_request: activeProject.analysis.original_request,
          project_name:
            activeAgentic.project_metadata.project_name ?? undefined,
          client_name:
            activeAgentic.project_metadata.client_name ??
            activeProject.clientName ??
            undefined,
          project_context:
            activeAgentic.project_metadata.project_context ??
            activeProject.projectContext ??
            undefined,
          responses,
          previous_version: activeAgentic.project_metadata.analysis_version,
          previous_audit_trail:
            activeProject.auditTrail.length >= activeAgentic.audit_trail.length
              ? activeProject.auditTrail
              : activeAgentic.audit_trail,
        });
        ws.replaceActiveWithAgenticReanalysis(updated);
        setActiveView("agents");
        toast.success(
          `3-Agent re-analysis complete (v${updated.project_metadata.analysis_version}) with ${responses.length} response(s). Original request preserved.`
        );
      } catch (err) {
        toast.error(getApiErrorMessage(err));
      } finally {
        reanalyzeInFlightRef.current = false;
        setIsReanalyzing(false);
      }
      return;
    }

    const answered = activeProject.questions
      .filter((q) => q.status === "answered" && q.client_answer?.trim())
      .map((q) => ({
        question_id: q.id,
        question_text: q.question,
        answer: q.client_answer!.trim(),
        related_requirement_id: q.related_requirement_id,
      }));
    if (answered.length === 0) return;

    reanalyzeInFlightRef.current = true;
    setIsReanalyzing(true);
    try {
      const updated = await reanalyzeWithClarifications(
        activeProject.analysis.original_request,
        answered,
        activeProject.analysis.analysis_id
      );
      ws.replaceActiveWithReanalysis(updated);
      setActiveView("evidence");
      toast.success(
        `Re-analyzed with ${answered.length} client answer(s). Original request preserved.`
      );
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    } finally {
      reanalyzeInFlightRef.current = false;
      setIsReanalyzing(false);
    }
  }, [ws]);

  const handleDownloadPdf = async () => {
    const payload = buildExportPayload();
    if (!payload) return;
    setIsExportingPdf(true);
    try {
      const filename = await downloadBriefPdf(payload);
      toast.success(`Downloaded ${filename}`);
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    } finally {
      setIsExportingPdf(false);
    }
  };

  const handleDownloadJson = async () => {
    const payload = buildExportPayload();
    if (!payload) return;
    setIsExportingJson(true);
    try {
      const filename = await downloadBriefJson(payload);
      toast.success(`Downloaded ${filename}`);
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    } finally {
      setIsExportingJson(false);
    }
  };

  const handleRunAnchorDemo = () => {
    setSelectedExampleText(examples[0]?.request_text ?? ANCHOR_DEMO_TEXT);
    setAnalyzeError(null);
    setActiveView("new-analysis");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const active = ws.activeProject;
  const openQuestionsCount = active
    ? active.questions.filter((q) => q.status === "open").length
    : 0;
  const conflictsCount = active ? active.analysis.contradictions.length : 0;

  return (
    <div className="flex min-h-screen flex-col lg:flex-row bg-bg-primary text-text-primary transition-colors duration-150">
      <AppSidebar
        activeView={activeView}
        onSelectView={(v) => {
          setActiveView(v);
          window.scrollTo({ top: 0, behavior: "smooth" });
        }}
        hasActiveProject={Boolean(active)}
        projectCount={ws.projects.length}
        openQuestionsCount={openQuestionsCount}
        conflictsCount={conflictsCount}
        theme={theme}
        onToggleTheme={toggleTheme}
      />

      <main className="flex-1 min-w-0 px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
        <div className="mx-auto max-w-6xl">
          {activeView === "dashboard" && (
            <DashboardView
              projects={ws.projects}
              onStartNewAnalysis={() => setActiveView("new-analysis")}
              onRunAnchorDemo={handleRunAnchorDemo}
              onOpenProject={(id) => {
                ws.selectProject(id);
                setActiveView("evidence");
              }}
              onOpenBenchmark={() => setActiveView("benchmark")}
              onOpenHistory={() => setActiveView("history")}
            />
          )}

          {activeView === "new-analysis" && (
            <div className="space-y-6 animate-fade-in">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <h1 className="text-2xl sm:text-3xl font-extrabold text-text-primary">
                    New Project Analysis
                  </h1>
                  <p className="text-sm text-text-secondary mt-1">
                    Create a project, paste informal client requirements, and validate every
                    claim against the verbatim original text.
                  </p>
                </div>
                <label className="inline-flex items-center gap-2 rounded-xl border border-border-subtle bg-bg-card px-3 py-2 text-xs text-text-secondary">
                  <input
                    type="checkbox"
                    checked={useExperimentalAgentic && Boolean(agenticStatus?.enabled)}
                    disabled={!agenticStatus?.enabled}
                    onChange={(e) => setUseExperimentalAgentic(e.target.checked)}
                    className="rounded border-border-subtle"
                  />
                  <span>
                    Experimental 3-Agent Mode{" "}
                    {agenticStatus?.enabled ? "(Ready)" : "(Flag Off on Server)"}
                  </span>
                </label>
              </div>

              {/* Project Metadata (Optional) */}
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <input
                  type="text"
                  value={projectName}
                  onChange={(e) => setProjectName(e.target.value)}
                  placeholder="Project name (optional)"
                  aria-label="Project name"
                  className="rounded-xl border border-border-subtle bg-bg-card px-3.5 py-2 text-sm text-text-primary placeholder:text-text-secondary/60 focus:border-accent-cyan/70 focus:outline-none"
                />
                <input
                  type="text"
                  value={clientName}
                  onChange={(e) => setClientName(e.target.value)}
                  placeholder="Client / organization (optional)"
                  aria-label="Client or organization name"
                  className="rounded-xl border border-border-subtle bg-bg-card px-3.5 py-2 text-sm text-text-primary placeholder:text-text-secondary/60 focus:border-accent-cyan/70 focus:outline-none"
                />
                <input
                  type="text"
                  value={projectContext}
                  onChange={(e) => setProjectContext(e.target.value)}
                  placeholder="Optional project context (e.g., discovery call)"
                  aria-label="Optional project context"
                  className="rounded-xl border border-border-subtle bg-bg-card px-3.5 py-2 text-sm text-text-primary placeholder:text-text-secondary/60 focus:border-accent-cyan/70 focus:outline-none"
                />
              </div>

              {/* Round 2 Demo Scenarios quick bar */}
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-text-secondary">
                  Round 2 Demo Scenarios:
                </span>
                {ROUND2_SCENARIOS.map((sc) => (
                  <button
                    key={sc.id}
                    type="button"
                    onClick={() => {
                      setProjectName(sc.name);
                      setClientName(sc.client);
                      setSelectedExampleText(sc.text);
                      setAnalyzeError(null);
                    }}
                    className="rounded-lg border border-accent-violet/35 bg-accent-violet/10 px-2.5 py-1 text-[11px] font-semibold text-accent-violet hover:bg-accent-violet/20 transition-colors"
                  >
                    {sc.label}
                  </button>
                ))}
              </div>

              {isAnalyzing ? (
                <AnalysisLoadingState />
              ) : (
                <RequestInputPanel
                  selectedExampleText={selectedExampleText}
                  onConsumeExample={() => setSelectedExampleText(null)}
                  onLoadQuickExample={() => {
                    setSelectedExampleText(examples[0]?.request_text ?? ANCHOR_DEMO_TEXT);
                    setAnalyzeError(null);
                  }}
                  onSubmitRequest={handleAnalyzeSubmit}
                  isLoading={isAnalyzing}
                  errorMessage={analyzeError}
                />
              )}

              <ClassificationLegend />

              {!isAnalyzing && (
                <ExampleLibrary
                  examples={examples}
                  onSelect={(ex) => {
                    setSelectedExampleText(ex.request_text);
                    setAnalyzeError(null);
                    window.scrollTo({ top: 0, behavior: "smooth" });
                  }}
                  disabled={isAnalyzing}
                />
              )}
            </div>
          )}

          {activeView === "agents" && (
            <AgentControlCenter
              agenticStatus={agenticStatus}
              agenticResult={active?.agenticResult ?? null}
              isRunning={isAnalyzing}
              onStartNewAnalysis={() => setActiveView("new-analysis")}
              onOpenEvidence={() => setActiveView("evidence")}
              onOpenQuestions={() => setActiveView("questions")}
              onOpenBrief={() => setActiveView("brief")}
            />
          )}

          {activeView === "evidence" &&
            (active ? (
              <EvidenceExplorer analysis={active.analysis} />
            ) : (
              <NoProjectPrompt onStartNew={() => setActiveView("new-analysis")} />
            ))}

          {activeView === "questions" &&
            (active ? (
              isReanalyzing ? (
                <AnalysisLoadingState label="Re-analyzing with explicit client answers..." />
              ) : (
                <QuestionsPanel
                  questions={active.questions}
                  allowNonAnswerStatuses={Boolean(active.agenticResult)}
                  onAddQuestion={(text, priority, reason) => {
                    ws.addQuestion(text, priority, reason);
                    toast.success("Question added");
                  }}
                  onUpdateQuestion={ws.updateQuestion}
                  onDeleteQuestion={(id) => {
                    ws.deleteQuestion(id);
                    toast.success("Question removed");
                  }}
                  onReanalyzeWithAnswers={handleReanalyzeWithAnswers}
                  isReanalyzing={isReanalyzing}
                  onSelectRelatedId={() => setActiveView("evidence")}
                />
              )
            ) : (
              <NoProjectPrompt onStartNew={() => setActiveView("new-analysis")} />
            ))}

          {activeView === "deliverables" &&
            (active ? (
              <DeliverablesChecklist
                deliverables={active.deliverables}
                scopeBreakdown={active.analysis.scope_breakdown}
                onToggleCompleted={ws.toggleDeliverableCompleted}
                onUpdateStatus={ws.updateDeliverableStatus}
                onAddDeliverable={(name, desc, status) => {
                  ws.addDeliverable(name, desc, status);
                  toast.success("Deliverable added");
                }}
                onRemoveDeliverable={ws.removeDeliverable}
              />
            ) : (
              <NoProjectPrompt onStartNew={() => setActiveView("new-analysis")} />
            ))}

          {activeView === "brief" &&
            (active ? (
              <BriefEditor
                brief={active.editedBrief}
                hasUnsavedChanges={ws.hasUnsavedChanges}
                onChange={ws.updateBrief}
                onSave={() => {
                  ws.saveBriefChanges();
                  toast.success("Brief saved to local browser storage");
                }}
                onReset={() => {
                  ws.resetToGenerated();
                  toast.success("Reset to original generated analysis");
                }}
                onSetApprovalState={(status, name, note) => {
                  ws.setApprovalState(status, name, note);
                  toast.success(`Approval status set to ${status.replace(/_/g, " ")}`);
                }}
                onCopyBrief={() =>
                  copyToClipboard(
                    formatBriefAsText(
                      active.editedBrief,
                      active.analysis.original_request,
                      active.deliverables,
                      active.questions
                    ),
                    "Complete project brief"
                  )
                }
                onDownloadPdf={handleDownloadPdf}
                onDownloadJson={handleDownloadJson}
                isExportingPdf={isExportingPdf}
                isExportingJson={isExportingJson}
              />
            ) : (
              <NoProjectPrompt onStartNew={() => setActiveView("new-analysis")} />
            ))}

          {activeView === "history" && (
            <ProjectHistoryView
              projects={ws.projects}
              activeProjectId={ws.activeProjectId}
              onOpenProject={(id) => {
                ws.selectProject(id);
                setActiveView("evidence");
              }}
              onDuplicateProject={(id) => {
                ws.duplicateProject(id);
                toast.success("Project duplicated");
              }}
              onDeleteProject={(id) => {
                ws.deleteProject(id);
                toast.success("Project deleted");
              }}
              onStartNew={() => setActiveView("new-analysis")}
            />
          )}

          {activeView === "benchmark" && <BenchmarkLabView />}

          {activeView === "settings" && (
            <SettingsHelpView
              theme={theme}
              onToggleTheme={toggleTheme}
              projectCount={ws.projects.length}
              onClearAllProjects={() => {
                ws.wipeAllProjects();
                toast.success("All local projects cleared");
              }}
            />
          )}
        </div>
      </main>

      <Toaster position="bottom-right" theme={theme} richColors />
    </div>
  );
}

export function App() {
  return (
    <ErrorBoundary>
      <BriefReadyShell />
    </ErrorBoundary>
  );
}

export default App;
