import { RotateCcw, Save } from "lucide-react";

import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";
import { EditableListSection } from "@/components/editor/EditableListSection";
import { type ProjectBrief, TBC_LABEL } from "@/types/api";

interface BriefEditorProps {
  brief: ProjectBrief;
  hasUnsavedChanges: boolean;
  onChange: (updater: (prev: ProjectBrief) => ProjectBrief) => void;
  onSave: () => void;
  onReset: () => void;
}

function isTbc(value: string): boolean {
  const normalized = value.trim().toLowerCase();
  return !normalized || normalized === TBC_LABEL.toLowerCase();
}

export function BriefEditor({
  brief,
  hasUnsavedChanges,
  onChange,
  onSave,
  onReset,
}: BriefEditorProps) {
  return (
    <Card className="p-4 sm:p-6 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-border-subtle">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-base font-bold text-text-primary">
              Editable Project Brief
            </h3>
            {hasUnsavedChanges ? (
              <Badge variant="unclear">Edited in session</Badge>
            ) : (
              <Badge variant="confirmed">Saved to session</Badge>
            )}
          </div>
          <p className="text-xs text-text-secondary mt-0.5">
            All changes persist in your current browser session and are reflected in
            copied text and PDF export.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={onReset}>
            <RotateCcw className="h-3.5 w-3.5" />
            Reset to Generated
          </Button>
          <Button size="sm" onClick={onSave}>
            <Save className="h-3.5 w-3.5" />
            Save Changes
          </Button>
        </div>
      </div>

      {/* Text fields */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="space-y-1.5">
          <div className="flex items-center justify-between gap-2">
            <label
              htmlFor="brief-title"
              className="text-xs font-bold uppercase tracking-wider text-text-primary"
            >
              Project Title
            </label>
            {isTbc(brief.title) && <Badge variant="unclear">{TBC_LABEL}</Badge>}
          </div>
          <input
            id="brief-title"
            type="text"
            value={brief.title}
            onChange={(e) =>
              onChange((prev) => ({ ...prev, title: e.target.value }))
            }
            className="w-full rounded-xl border border-border-subtle bg-bg-secondary px-3.5 py-2 text-sm text-text-primary focus:border-accent-cyan/70 focus:outline-none"
          />
        </div>

        <div className="space-y-1.5">
          <div className="flex items-center justify-between gap-2">
            <label
              htmlFor="brief-timeline"
              className="text-xs font-bold uppercase tracking-wider text-text-primary"
            >
              Timeline
            </label>
            {isTbc(brief.timeline) && (
              <Badge variant="unclear">{TBC_LABEL}</Badge>
            )}
          </div>
          <input
            id="brief-timeline"
            type="text"
            value={brief.timeline}
            onChange={(e) =>
              onChange((prev) => ({ ...prev, timeline: e.target.value }))
            }
            placeholder={TBC_LABEL}
            className="w-full rounded-xl border border-border-subtle bg-bg-secondary px-3.5 py-2 text-sm text-text-primary focus:border-accent-cyan/70 focus:outline-none"
          />
        </div>
      </div>

      <div className="space-y-1.5">
        <div className="flex items-center justify-between gap-2">
          <label
            htmlFor="brief-overview"
            className="text-xs font-bold uppercase tracking-wider text-text-primary"
          >
            Project Overview
          </label>
          {isTbc(brief.overview) && <Badge variant="unclear">{TBC_LABEL}</Badge>}
        </div>
        <textarea
          id="brief-overview"
          rows={3}
          value={brief.overview}
          onChange={(e) =>
            onChange((prev) => ({ ...prev, overview: e.target.value }))
          }
          className="w-full rounded-xl border border-border-subtle bg-bg-secondary px-3.5 py-2.5 text-sm leading-relaxed text-text-primary focus:border-accent-cyan/70 focus:outline-none"
        />
      </div>

      <div className="space-y-1.5">
        <div className="flex items-center justify-between gap-2">
          <label
            htmlFor="brief-scope"
            className="text-xs font-bold uppercase tracking-wider text-text-primary"
          >
            Project Scope
          </label>
          {isTbc(brief.scope) && <Badge variant="unclear">{TBC_LABEL}</Badge>}
        </div>
        <textarea
          id="brief-scope"
          rows={3}
          value={brief.scope}
          onChange={(e) =>
            onChange((prev) => ({ ...prev, scope: e.target.value }))
          }
          className="w-full rounded-xl border border-border-subtle bg-bg-secondary px-3.5 py-2.5 text-sm leading-relaxed text-text-primary focus:border-accent-cyan/70 focus:outline-none"
        />
      </div>

      {/* List sections */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <EditableListSection
          label="Business Objectives"
          items={brief.objectives}
          placeholder="Add a confirmed business objective..."
          onChange={(objectives) =>
            onChange((prev) => ({ ...prev, objectives }))
          }
        />
        <EditableListSection
          label="Confirmed Requirements"
          items={brief.confirmed_requirements}
          placeholder="Add a confirmed requirement..."
          onChange={(confirmed_requirements) =>
            onChange((prev) => ({ ...prev, confirmed_requirements }))
          }
        />
        <EditableListSection
          label="Features"
          items={brief.features}
          placeholder="Add an explicitly agreed feature..."
          onChange={(features) => onChange((prev) => ({ ...prev, features }))}
        />
        <EditableListSection
          label="Deliverables"
          items={brief.deliverables}
          placeholder="Add a confirmed deliverable..."
          onChange={(deliverables) =>
            onChange((prev) => ({ ...prev, deliverables }))
          }
        />
        <EditableListSection
          label="Constraints"
          items={brief.constraints}
          placeholder="Add a constraint (budget, platform, compliance)..."
          onChange={(constraints) =>
            onChange((prev) => ({ ...prev, constraints }))
          }
        />
        <EditableListSection
          label="Responsibilities"
          items={brief.responsibilities}
          placeholder="Who owns copy, assets, hosting, approvals?"
          onChange={(responsibilities) =>
            onChange((prev) => ({ ...prev, responsibilities }))
          }
        />
        <EditableListSection
          label="Dependencies"
          items={brief.dependencies}
          placeholder="Third-party APIs, accounts, approvals..."
          onChange={(dependencies) =>
            onChange((prev) => ({ ...prev, dependencies }))
          }
        />
        <EditableListSection
          label="Open Questions"
          items={brief.open_questions}
          placeholder="Add a question for the client..."
          onChange={(open_questions) =>
            onChange((prev) => ({ ...prev, open_questions }))
          }
        />
      </div>

      <EditableListSection
        label="Items Requiring Confirmation"
        description="Unresolved ambiguities, missing gaps, and suggested items waiting for client sign-off."
        items={brief.items_requiring_confirmation}
        placeholder="Add an item requiring confirmation..."
        onChange={(items_requiring_confirmation) =>
          onChange((prev) => ({ ...prev, items_requiring_confirmation }))
        }
      />
    </Card>
  );
}
