import { useState } from "react";
import {
  CheckCircle2,
  Copy,
  Download,
  FileJson,
  RotateCcw,
  Save,
  ShieldCheck,
} from "lucide-react";

import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";
import { EditableListSection } from "@/components/editor/EditableListSection";
import {
  APPROVAL_STATUS_TEXT,
  type ApprovalStatus,
  type ProjectBrief,
  TBC_LABEL,
} from "@/types/api";

interface BriefEditorProps {
  brief: ProjectBrief;
  hasUnsavedChanges: boolean;
  onChange: (updater: (prev: ProjectBrief) => ProjectBrief) => void;
  onSave: () => void;
  onReset: () => void;
  onSetApprovalState: (
    nextStatus: ApprovalStatus,
    reviewerName?: string,
    note?: string
  ) => void;
  onCopyBrief: () => void;
  onDownloadPdf: () => void;
  onDownloadJson: () => void;
  isExportingPdf: boolean;
  isExportingJson: boolean;
}

function isTbc(value: string): boolean {
  const normalized = (value || "").trim().toLowerCase();
  return !normalized || normalized === TBC_LABEL.toLowerCase();
}

function approvalBadgeVariant(status: ApprovalStatus) {
  if (status === "approved") return "confirmed" as const;
  if (status === "changes_requested") return "missing" as const;
  if (status === "awaiting_clarification") return "unclear" as const;
  if (status === "awaiting_approval") return "cyan" as const;
  return "neutral" as const;
}

export function BriefEditor({
  brief,
  hasUnsavedChanges,
  onChange,
  onSave,
  onReset,
  onSetApprovalState,
  onCopyBrief,
  onDownloadPdf,
  onDownloadJson,
  isExportingPdf,
  isExportingJson,
}: BriefEditorProps) {
  const [reviewerName, setReviewerName] = useState(brief.approved_by ?? "");
  const [reviewNote, setReviewNote] = useState(brief.reviewer_note ?? "");
  const [confirmApproveChecked, setConfirmApproveChecked] = useState(false);

  const handleMarkApproved = () => {
    if (!reviewerName.trim() || !confirmApproveChecked) return;
    onSetApprovalState("approved", reviewerName.trim(), reviewNote.trim());
    setConfirmApproveChecked(false);
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header + Export bar */}
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2 mb-1">
            <h1 className="text-2xl font-extrabold text-text-primary">
              Project Brief &amp; Client Review
            </h1>
            <Badge variant={approvalBadgeVariant(brief.approval_status)}>
              {APPROVAL_STATUS_TEXT[brief.approval_status]}
            </Badge>
            {hasUnsavedChanges ? (
              <Badge variant="unclear">Unsaved edit</Badge>
            ) : (
              <Badge variant="neutral">Saved locally</Badge>
            )}
          </div>
          <p className="text-sm text-text-secondary">
            18-section grounded specification. Unknown timelines and budgets stay
            labeled <strong>&ldquo;To be confirmed&rdquo;</strong> until verified.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button size="sm" onClick={onDownloadPdf} loading={isExportingPdf}>
            <Download className="h-3.5 w-3.5" />
            Export PDF
          </Button>
          <Button
            size="sm"
            variant="secondary"
            onClick={onDownloadJson}
            loading={isExportingJson}
          >
            <FileJson className="h-3.5 w-3.5" />
            Export JSON
          </Button>
          <Button size="sm" variant="secondary" onClick={onCopyBrief}>
            <Copy className="h-3.5 w-3.5" />
            Copy Brief
          </Button>
          <Button size="sm" variant="outline" onClick={onReset}>
            <RotateCcw className="h-3.5 w-3.5" />
            Reset
          </Button>
          <Button size="sm" variant="secondary" onClick={onSave}>
            <Save className="h-3.5 w-3.5" />
            Save
          </Button>
        </div>
      </div>

      {/* Client Approval Workflow Panel */}
      <Card className="p-5 space-y-4 border-accent-cyan/30">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-accent-cyan" />
            <h2 className="text-sm font-bold text-text-primary">
              Scope Review &amp; Approval Workflow (Local Session)
            </h2>
          </div>
          <Badge variant={approvalBadgeVariant(brief.approval_status)}>
            Status: {APPROVAL_STATUS_TEXT[brief.approval_status]}
          </Badge>
        </div>

        <p className="text-xs text-text-secondary">
          A developer-generated brief is <strong>never</strong> automatically marked
          approved. Use this workflow to record explicit client review notes locally
          (no fake cloud sharing links or fake authentication).
        </p>

        {brief.approval_status === "approved" && brief.approved_by && (
          <div className="flex items-start gap-2 rounded-xl border border-status-confirmed/35 bg-status-confirmed/10 px-3.5 py-2.5 text-xs text-status-confirmed">
            <CheckCircle2 className="h-4 w-4 mt-0.5 shrink-0" />
            <span>
              Recorded as approved by <strong>{brief.approved_by}</strong>
              {brief.approved_at &&
                ` on ${new Date(brief.approved_at).toLocaleString()}`}
              {brief.reviewer_note && ` — "${brief.reviewer_note}"`}
            </span>
          </div>
        )}

        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          <input
            type="text"
            value={reviewerName}
            onChange={(e) => setReviewerName(e.target.value)}
            placeholder="Reviewer / client name (required to mark approved)"
            aria-label="Reviewer or client name"
            className="rounded-xl border border-border-subtle bg-bg-secondary px-3 py-2 text-xs text-text-primary placeholder:text-text-secondary/60 focus:border-accent-cyan/70 focus:outline-none"
          />
          <input
            type="text"
            value={reviewNote}
            onChange={(e) => setReviewNote(e.target.value)}
            placeholder="Optional review note or requested changes..."
            aria-label="Review note"
            className="rounded-xl border border-border-subtle bg-bg-secondary px-3 py-2 text-xs text-text-primary placeholder:text-text-secondary/60 focus:border-accent-cyan/70 focus:outline-none"
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3">
          <label className="inline-flex items-center gap-2 text-xs text-text-secondary cursor-pointer">
            <input
              type="checkbox"
              checked={confirmApproveChecked}
              onChange={(e) => setConfirmApproveChecked(e.target.checked)}
              className="rounded border-border-subtle"
            />
            I confirm the client reviewed and accepted the confirmed scope above.
          </label>

          <div className="flex flex-wrap items-center gap-2">
            <Button
              size="sm"
              variant="ghost"
              onClick={() => onSetApprovalState("draft", reviewerName, reviewNote)}
            >
              Mark Draft
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={() =>
                onSetApprovalState("awaiting_clarification", reviewerName, reviewNote)
              }
            >
              Awaiting Clarification
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={() =>
                onSetApprovalState("awaiting_approval", reviewerName, reviewNote)
              }
            >
              Awaiting Approval
            </Button>
            <Button
              size="sm"
              variant="danger"
              onClick={() =>
                onSetApprovalState("changes_requested", reviewerName, reviewNote)
              }
            >
              Changes Requested
            </Button>
            <Button
              size="sm"
              disabled={!reviewerName.trim() || !confirmApproveChecked}
              onClick={handleMarkApproved}
            >
              Record Client Approval
            </Button>
          </div>
        </div>
      </Card>

      {/* Editable Brief Fields */}
      <Card className="p-4 sm:p-6 space-y-5">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div className="space-y-1.5">
            <div className="flex items-center justify-between gap-2">
              <label htmlFor="brief-title" className="text-xs font-bold uppercase tracking-wider text-text-primary">
                1. Project Title
              </label>
              {isTbc(brief.title) && <Badge variant="unclear">{TBC_LABEL}</Badge>}
            </div>
            <input
              id="brief-title"
              type="text"
              value={brief.title}
              onChange={(e) => onChange((prev) => ({ ...prev, title: e.target.value }))}
              className="w-full rounded-xl border border-border-subtle bg-bg-secondary px-3.5 py-2 text-sm text-text-primary focus:border-accent-cyan/70 focus:outline-none"
            />
          </div>

          <div className="space-y-1.5">
            <div className="flex items-center justify-between gap-2">
              <label htmlFor="brief-audience" className="text-xs font-bold uppercase tracking-wider text-text-primary">
                4. Target Audience
              </label>
              {isTbc(brief.target_audience) && <Badge variant="unclear">{TBC_LABEL}</Badge>}
            </div>
            <input
              id="brief-audience"
              type="text"
              value={brief.target_audience}
              onChange={(e) => onChange((prev) => ({ ...prev, target_audience: e.target.value }))}
              className="w-full rounded-xl border border-border-subtle bg-bg-secondary px-3.5 py-2 text-sm text-text-primary focus:border-accent-cyan/70 focus:outline-none"
            />
          </div>

          <div className="space-y-1.5">
            <div className="flex items-center justify-between gap-2">
              <label htmlFor="brief-timeline" className="text-xs font-bold uppercase tracking-wider text-text-primary">
                16. Timeline
              </label>
              {isTbc(brief.timeline) && <Badge variant="unclear">{TBC_LABEL}</Badge>}
            </div>
            <input
              id="brief-timeline"
              type="text"
              value={brief.timeline}
              onChange={(e) => onChange((prev) => ({ ...prev, timeline: e.target.value }))}
              className="w-full rounded-xl border border-border-subtle bg-bg-secondary px-3.5 py-2 text-sm text-text-primary focus:border-accent-cyan/70 focus:outline-none"
            />
          </div>

          <div className="space-y-1.5">
            <div className="flex items-center justify-between gap-2">
              <label htmlFor="brief-budget" className="text-xs font-bold uppercase tracking-wider text-text-primary">
                17. Budget
              </label>
              {isTbc(brief.budget) && <Badge variant="unclear">{TBC_LABEL}</Badge>}
            </div>
            <input
              id="brief-budget"
              type="text"
              value={brief.budget}
              onChange={(e) => onChange((prev) => ({ ...prev, budget: e.target.value }))}
              className="w-full rounded-xl border border-border-subtle bg-bg-secondary px-3.5 py-2 text-sm text-text-primary focus:border-accent-cyan/70 focus:outline-none"
            />
          </div>
        </div>

        <div className="space-y-1.5">
          <div className="flex items-center justify-between gap-2">
            <label htmlFor="brief-exec-summary" className="text-xs font-bold uppercase tracking-wider text-text-primary">
              2. Executive Summary
            </label>
            {isTbc(brief.executive_summary || brief.overview) && <Badge variant="unclear">{TBC_LABEL}</Badge>}
          </div>
          <textarea
            id="brief-exec-summary"
            rows={3}
            value={brief.executive_summary || brief.overview}
            onChange={(e) =>
              onChange((prev) => ({
                ...prev,
                executive_summary: e.target.value,
                overview: e.target.value,
              }))
            }
            className="w-full rounded-xl border border-border-subtle bg-bg-secondary px-3.5 py-2.5 text-sm leading-relaxed text-text-primary focus:border-accent-cyan/70 focus:outline-none"
          />
        </div>

        <div className="space-y-1.5">
          <div className="flex items-center justify-between gap-2">
            <label htmlFor="brief-objective" className="text-xs font-bold uppercase tracking-wider text-text-primary">
              3. Business Objective
            </label>
            {isTbc(brief.business_objective) && <Badge variant="unclear">{TBC_LABEL}</Badge>}
          </div>
          <textarea
            id="brief-objective"
            rows={2}
            value={brief.business_objective}
            onChange={(e) =>
              onChange((prev) => ({ ...prev, business_objective: e.target.value }))
            }
            className="w-full rounded-xl border border-border-subtle bg-bg-secondary px-3.5 py-2.5 text-sm leading-relaxed text-text-primary focus:border-accent-cyan/70 focus:outline-none"
          />
        </div>

        <div className="space-y-1.5">
          <div className="flex items-center justify-between gap-2">
            <label htmlFor="brief-scope" className="text-xs font-bold uppercase tracking-wider text-text-primary">
              5. Confirmed Scope
            </label>
            {isTbc(brief.confirmed_scope || brief.scope) && <Badge variant="unclear">{TBC_LABEL}</Badge>}
          </div>
          <textarea
            id="brief-scope"
            rows={3}
            value={brief.confirmed_scope || brief.scope}
            onChange={(e) =>
              onChange((prev) => ({
                ...prev,
                confirmed_scope: e.target.value,
                scope: e.target.value,
              }))
            }
            className="w-full rounded-xl border border-border-subtle bg-bg-secondary px-3.5 py-2.5 text-sm leading-relaxed text-text-primary focus:border-accent-cyan/70 focus:outline-none"
          />
        </div>

        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <EditableListSection
            label="6. Functional Requirements"
            items={brief.functional_requirements.length ? brief.functional_requirements : brief.confirmed_requirements}
            onChange={(functional_requirements) =>
              onChange((prev) => ({ ...prev, functional_requirements }))
            }
          />
          <EditableListSection
            label="7. Non-Functional Requirements"
            items={brief.non_functional_requirements}
            onChange={(non_functional_requirements) =>
              onChange((prev) => ({ ...prev, non_functional_requirements }))
            }
          />
          <EditableListSection
            label="8. Unclear Requirements"
            items={brief.unclear_requirements_list}
            onChange={(unclear_requirements_list) =>
              onChange((prev) => ({ ...prev, unclear_requirements_list }))
            }
          />
          <EditableListSection
            label="9. Missing Information"
            items={brief.missing_information_list}
            onChange={(missing_information_list) =>
              onChange((prev) => ({ ...prev, missing_information_list }))
            }
          />
          <EditableListSection
            label="10. Client Clarification Questions"
            items={brief.open_questions}
            onChange={(open_questions) =>
              onChange((prev) => ({ ...prev, open_questions }))
            }
          />
          <EditableListSection
            label="11. Confirmed Deliverables"
            items={brief.deliverables}
            onChange={(deliverables) =>
              onChange((prev) => ({ ...prev, deliverables }))
            }
          />
          <EditableListSection
            label="12. Assumptions & Exclusions"
            items={brief.assumptions_and_exclusions}
            onChange={(assumptions_and_exclusions) =>
              onChange((prev) => ({ ...prev, assumptions_and_exclusions }))
            }
          />
          <EditableListSection
            label="13. Dependencies"
            items={brief.dependencies}
            onChange={(dependencies) =>
              onChange((prev) => ({ ...prev, dependencies }))
            }
          />
          <EditableListSection
            label="14. Risks"
            items={brief.risks}
            onChange={(risks) => onChange((prev) => ({ ...prev, risks }))}
          />
          <EditableListSection
            label="15. Acceptance Criteria"
            items={brief.acceptance_criteria}
            onChange={(acceptance_criteria) =>
              onChange((prev) => ({ ...prev, acceptance_criteria }))
            }
          />
        </div>

        <EditableListSection
          label="Constraints & Responsibilities"
          items={[...brief.constraints]}
          placeholder="Add an explicit constraint..."
          onChange={(constraints) =>
            onChange((prev) => ({ ...prev, constraints }))
          }
        />

        <EditableListSection
          label="Items Requiring Confirmation"
          description="Unresolved gaps, conflicts, and suggestions awaiting explicit sign-off."
          items={brief.items_requiring_confirmation}
          onChange={(items_requiring_confirmation) =>
            onChange((prev) => ({ ...prev, items_requiring_confirmation }))
          }
        />
      </Card>
    </div>
  );
}
