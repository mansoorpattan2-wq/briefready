import { useCallback, useEffect, useState } from "react";
import { Toaster, toast } from "sonner";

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
  fetchExamples,
  getApiErrorMessage,
  reanalyzeWithClarifications,
} from "@/services/api";
import type { ExampleRequestItem, PdfExportPayload } from "@/types/api";
import { copyToClipboard } from "@/utils/clipboard";
import { formatBriefAsText } from "@/utils/formatters";

const ANCHOR_DEMO_TEXT =
  "Build a modern website for my clothing business quickly. It should have product details and allow customers to contact me.";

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

  useEffect(() => {
    let mounted = true;
    fetchExamples()
      .then((data) => {
        if (mounted) setExamples(data);
      })
      .catch(() => {
        // Silently degrade if backend isn't reachable yet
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
        const result = await analyzeRequest(text);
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
    [ws]
  );

  const handleReanalyzeWithAnswers = useCallback(async () => {
    if (!ws.activeProject) return;
    const answered = ws.activeProject.questions
      .filter((q) => q.status === "answered" && q.client_answer?.trim())
      .map((q) => ({
        question_id: q.id,
        question_text: q.question,
        answer: q.client_answer!.trim(),
        related_requirement_id: q.related_requirement_id,
      }));
    if (answered.length === 0) return;

    setIsReanalyzing(true);
    try {
      const updated = await reanalyzeWithClarifications(
        ws.activeProject.analysis.original_request,
        answered,
        ws.activeProject.analysis.analysis_id
      );
      ws.replaceActiveWithReanalysis(updated);
      setActiveView("evidence");
      toast.success(
        `Re-analyzed with ${answered.length} client answer(s). Original request preserved.`
      );
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    } finally {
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
              <div>
                <h1 className="text-2xl sm:text-3xl font-extrabold text-text-primary">
                  New Requirement Analysis
                </h1>
                <p className="text-sm text-text-secondary mt-1">
                  Paste an informal client message, email thread, or project brief.
                  BriefReady validates every claim against the verbatim original text.
                </p>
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
