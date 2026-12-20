import { useState } from "react";
import {
  AlertTriangle,
  CheckSquare,
  FileEdit,
  Layers,
  MessageSquareText,
  ShieldAlert,
} from "lucide-react";
import { toast } from "sonner";

import { AnalysisSummaryBar } from "@/components/analysis/AnalysisSummaryBar";
import { RequirementsPanel } from "@/components/analysis/RequirementsPanel";
import { DeliverablesChecklist } from "@/components/checklist/DeliverablesChecklist";
import { Badge } from "@/components/common/Badge";
import { Card } from "@/components/common/Card";
import { BriefEditor } from "@/components/editor/BriefEditor";
import { OriginalRequestViewer } from "@/components/evidence/OriginalRequestViewer";
import { ExportActionsBar } from "@/components/export/ExportActionsBar";
import { QuestionsPanel } from "@/components/questions/QuestionsPanel";
import { downloadBriefPdf, getApiErrorMessage } from "@/services/api";
import type { AnalysisResponse, Deliverable, ProjectBrief } from "@/types/api";
import { copyToClipboard } from "@/utils/clipboard";
import { cn } from "@/utils/cn";
import {
  formatBriefAsText,
  formatDeliverablesAsText,
  formatQuestionsAsText,
} from "@/utils/formatters";

type WorkspaceTab = "requirements" | "questions" | "checklist" | "brief";

interface AnalysisWorkspaceProps {
  analysis: AnalysisResponse;
  editedBrief: ProjectBrief;
  deliverables: Deliverable[];
  hasUnsavedChanges: boolean;
  onUpdateBrief: (updater: (prev: ProjectBrief) => ProjectBrief) => void;
  onSaveBrief: () => void;
  onResetBrief: () => void;
  onToggleDeliverableCompleted: (id: string) => void;
  onToggleDeliverableStatus: (id: string) => void;
  onAddDeliverable: (
    name: string,
    description: string,
    status: "confirmed" | "suggested_tbc"
  ) => void;
  onRemoveDeliverable: (id: string) => void;
  onNewAnalysis: () => void;
}

export function AnalysisWorkspace({
  analysis,
  editedBrief,
  deliverables,
  hasUnsavedChanges,
  onUpdateBrief,
  onSaveBrief,
  onResetBrief,
  onToggleDeliverableCompleted,
  onToggleDeliverableStatus,
  onAddDeliverable,
  onRemoveDeliverable,
  onNewAnalysis,
}: AnalysisWorkspaceProps) {
  const [activeTab, setActiveTab] = useState<WorkspaceTab>("requirements");
  const [activeRequirementId, setActiveRequirementId] = useState<string | null>(
    null
  );
  const [isExportingPdf, setIsExportingPdf] = useState(false);

  const handleDownloadPdf = async () => {
    setIsExportingPdf(true);
    try {
      const filename = await downloadBriefPdf({
        project_title: editedBrief.title || analysis.project_title,
        original_request: analysis.original_request,
        brief: editedBrief,
        confirmed_requirements: analysis.confirmed_requirements,
        unclear_requirements: analysis.unclear_requirements,
        missing_information: analysis.missing_information,
        questions: analysis.questions,
        deliverables,
        warnings: analysis.warnings,
        analysis_id: analysis.analysis_id,
      });
      toast.success(`Downloaded ${filename}`);
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    } finally {
      setIsExportingPdf(false);
    }
  };

  const handleCopyBrief = () => {
    copyToClipboard(
      formatBriefAsText(
        editedBrief,
        analysis.original_request,
        deliverables,
        analysis.questions
      ),
      "Complete brief"
    );
  };

  const handleSave = () => {
    onSaveBrief();
    toast.success("Brief changes saved to current browser session");
  };

  const handleReset = () => {
    onResetBrief();
    toast.success("Brief reset to original generated analysis");
  };

  const tabs: Array<{
    id: WorkspaceTab;
    label: string;
    count?: number;
    icon: typeof Layers;
  }> = [
    {
      id: "requirements",
      label: "Requirements & Gaps",
      count:
        analysis.confirmed_requirements.length +
        analysis.unclear_requirements.length +
        analysis.missing_information.length,
      icon: Layers,
    },
    {
      id: "questions",
      label: "Client Questions",
      count: analysis.questions.length,
      icon: MessageSquareText,
    },
    {
      id: "checklist",
      label: "Deliverables",
      count: deliverables.length,
      icon: CheckSquare,
    },
    {
      id: "brief",
      label: "Editable Brief",
      icon: FileEdit,
    },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Top header & export actions */}
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="space-y-2 min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            {analysis.project_category && (
              <Badge variant="cyan">{analysis.project_category}</Badge>
            )}
            <Badge variant="neutral">ID: {analysis.analysis_id}</Badge>
            <Badge variant="violet">Model: {analysis.model_used}</Badge>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-text-primary">
            {editedBrief.title || analysis.project_title}
          </h1>
          <p className="max-w-3xl text-sm leading-relaxed text-text-secondary">
            {editedBrief.overview}
          </p>
        </div>

        <ExportActionsBar
          onCopyBrief={handleCopyBrief}
          onCopyQuestions={() =>
            copyToClipboard(
              formatQuestionsAsText(analysis.questions),
              "Client questions"
            )
          }
          onCopyDeliverables={() =>
            copyToClipboard(
              formatDeliverablesAsText(deliverables),
              "Deliverables checklist"
            )
          }
          onDownloadPdf={handleDownloadPdf}
          onNewAnalysis={onNewAnalysis}
          isExportingPdf={isExportingPdf}
        />
      </div>

      {/* Human review notice */}
      <div className="flex flex-wrap items-center gap-2.5 rounded-xl border border-accent-violet/25 bg-accent-violet/10 px-4 py-2.5 text-xs text-text-primary">
        <ShieldAlert className="h-4 w-4 text-accent-violet shrink-0" />
        <span>
          <strong>Human review required:</strong> Confirmed items are quote-verified
          against the original request. Suggestions and missing items remain unconfirmed
          until approved by you or your client.
        </span>
      </div>

      {/* Validation warnings (if any unsupported quotes were caught & rejected) */}
      {analysis.warnings.length > 0 && (
        <Card className="p-4 border-status-unclear/35 bg-status-unclear/10">
          <div className="flex items-start gap-2.5">
            <AlertTriangle className="h-4 w-4 text-status-unclear mt-0.5 shrink-0" />
            <div className="space-y-1">
              <p className="text-xs font-bold uppercase tracking-wider text-status-unclear">
                Validation Guardrails Applied ({analysis.warnings.length})
              </p>
              <ul className="list-disc pl-4 space-y-0.5 text-xs text-text-primary">
                {analysis.warnings.map((w, idx) => (
                  <li key={idx}>{w}</li>
                ))}
              </ul>
            </div>
          </div>
        </Card>
      )}

      {/* Summary KPIs */}
      <AnalysisSummaryBar
        summary={{
          ...analysis.summary,
          deliverables_count: deliverables.length,
          confirmed_deliverables_count: deliverables.filter(
            (d) => d.status === "confirmed"
          ).length,
          suggested_deliverables_count: deliverables.filter(
            (d) => d.status !== "confirmed"
          ).length,
        }}
        onJumpToTab={(tab) => setActiveTab(tab)}
      />

      {/* Original request viewer (always accessible with interactive quote highlights) */}
      <OriginalRequestViewer
        originalRequest={analysis.original_request}
        evidenceSpans={analysis.evidence_spans}
        activeRequirementId={activeRequirementId}
        onSelectRequirementId={(id) => {
          setActiveRequirementId(id);
          if (id) setActiveTab("requirements");
        }}
      />

      {/* Workspace Tabs */}
      <div
        role="tablist"
        aria-label="Analysis workspace sections"
        className="flex items-center gap-1.5 overflow-x-auto rounded-2xl border border-border-subtle bg-bg-secondary/70 p-1.5"
      >
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={isActive}
              onClick={() => setActiveTab(tab.id)}
              className={cn(
                "inline-flex items-center gap-2 whitespace-nowrap rounded-xl px-4 py-2 text-sm font-medium transition-all",
                isActive
                  ? "bg-bg-card text-text-primary shadow-sm border border-border-subtle"
                  : "text-text-secondary hover:text-text-primary hover:bg-bg-card/50 border border-transparent"
              )}
            >
              <Icon
                className={cn("h-4 w-4", isActive && "text-accent-cyan")}
                aria-hidden="true"
              />
              {tab.label}
              {tab.count !== undefined && (
                <span
                  className={cn(
                    "rounded-full px-1.5 py-0.5 text-[11px] font-semibold tabular-nums",
                    isActive
                      ? "bg-accent-cyan/15 text-accent-cyan"
                      : "bg-bg-elevated text-text-secondary"
                  )}
                >
                  {tab.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Active tab panel */}
      <div role="tabpanel" className="animate-fade-in">
        {activeTab === "requirements" && (
          <RequirementsPanel
            confirmed={analysis.confirmed_requirements}
            unclear={analysis.unclear_requirements}
            missing={analysis.missing_information}
            activeRequirementId={activeRequirementId}
            onSelectRequirementId={setActiveRequirementId}
          />
        )}

        {activeTab === "questions" && (
          <QuestionsPanel
            questions={analysis.questions}
            onSelectRelatedId={(id) => {
              setActiveRequirementId(id);
              setActiveTab("requirements");
            }}
          />
        )}

        {activeTab === "checklist" && (
          <DeliverablesChecklist
            deliverables={deliverables}
            onToggleCompleted={onToggleDeliverableCompleted}
            onToggleStatus={onToggleDeliverableStatus}
            onAddDeliverable={onAddDeliverable}
            onRemoveDeliverable={onRemoveDeliverable}
          />
        )}

        {activeTab === "brief" && (
          <BriefEditor
            brief={editedBrief}
            hasUnsavedChanges={hasUnsavedChanges}
            onChange={onUpdateBrief}
            onSave={handleSave}
            onReset={handleReset}
          />
        )}
      </div>
    </div>
  );
}
