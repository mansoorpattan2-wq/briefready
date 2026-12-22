import { useState } from "react";
import { Check, Copy, Plus, Shield, Trash2 } from "lucide-react";

import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";
import type {
  Deliverable,
  DeliverableStatus,
  ScopeBreakdown,
} from "@/types/api";
import { copyToClipboard } from "@/utils/clipboard";
import { cn } from "@/utils/cn";
import { formatDeliverablesAsText } from "@/utils/formatters";

interface DeliverablesChecklistProps {
  deliverables: Deliverable[];
  scopeBreakdown: ScopeBreakdown;
  onToggleCompleted: (id: string) => void;
  onUpdateStatus: (id: string, status: DeliverableStatus) => void;
  onAddDeliverable: (
    name: string,
    description: string,
    status: DeliverableStatus
  ) => void;
  onRemoveDeliverable: (id: string) => void;
}

function normalizeStatus(status: DeliverableStatus): "confirmed" | "to_be_confirmed" | "optional_recommendation" {
  if (status === "confirmed") return "confirmed";
  if (status === "optional_recommendation") return "optional_recommendation";
  return "to_be_confirmed";
}

export function DeliverablesChecklist({
  deliverables,
  scopeBreakdown,
  onToggleCompleted,
  onUpdateStatus,
  onAddDeliverable,
  onRemoveDeliverable,
}: DeliverablesChecklistProps) {
  const [newName, setNewName] = useState("");
  const [newDesc, setNewDesc] = useState("");
  const [newStatus, setNewStatus] = useState<DeliverableStatus>("to_be_confirmed");

  const confirmedItems = deliverables.filter((d) => normalizeStatus(d.status) === "confirmed");
  const tbcItems = deliverables.filter((d) => normalizeStatus(d.status) === "to_be_confirmed");
  const optionalItems = deliverables.filter(
    (d) => normalizeStatus(d.status) === "optional_recommendation"
  );
  const completedCount = deliverables.filter((d) => d.completed).length;

  const handleAdd = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newName.trim()) return;
    onAddDeliverable(newName, newDesc, newStatus);
    setNewName("");
    setNewDesc("");
  };

  const renderGroup = (
    title: string,
    subtitle: string,
    items: Deliverable[],
    badgeVariant: "confirmed" | "unclear" | "violet",
    badgeText: string
  ) => (
    <div className="space-y-2.5">
      <div>
        <h2 className="text-sm font-bold text-text-primary flex items-center gap-2">
          {title}
          <Badge variant={badgeVariant}>{items.length}</Badge>
        </h2>
        <p className="text-xs text-text-secondary">{subtitle}</p>
      </div>

      {items.length === 0 ? (
        <Card className="p-4 text-xs text-text-secondary">
          No items in this category.
        </Card>
      ) : (
        <div className="space-y-2">
          {items.map((item) => (
            <Card
              key={item.id}
              className={cn(
                "flex items-start gap-3 p-4 transition-colors",
                item.completed && "opacity-75"
              )}
            >
              <button
                type="button"
                role="checkbox"
                aria-checked={item.completed}
                aria-label={`Mark "${item.name}" as ${
                  item.completed ? "incomplete" : "complete"
                }`}
                onClick={() => onToggleCompleted(item.id)}
                className={cn(
                  "mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md border transition-colors",
                  item.completed
                    ? "border-accent-cyan bg-accent-cyan text-[#06111e]"
                    : "border-border-subtle bg-bg-secondary hover:border-accent-cyan/60"
                )}
              >
                {item.completed && <Check className="h-3.5 w-3.5" strokeWidth={3} />}
              </button>

              <div className="min-w-0 flex-1 space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={cn(
                      "text-sm font-semibold text-text-primary",
                      item.completed && "line-through text-text-secondary"
                    )}
                  >
                    {item.name}
                  </span>
                  <Badge variant={badgeVariant}>{badgeText}</Badge>
                  {item.related_requirement_id && (
                    <span className="font-mono text-[10px] text-accent-cyan">
                      {item.related_requirement_id}
                    </span>
                  )}
                </div>

                <p className="text-xs leading-relaxed text-text-secondary">
                  {item.description}
                </p>

                {item.source_phrase && (
                  <p className="text-[11px] italic text-status-confirmed">
                    Evidence: &ldquo;{item.source_phrase}&rdquo;
                  </p>
                )}
                {item.acceptance_criteria && (
                  <p className="text-[11px] text-text-secondary">
                    <strong className="text-text-primary">Acceptance criteria:</strong>{" "}
                    {item.acceptance_criteria}
                  </p>
                )}
                {item.dependency && (
                  <p className="text-[11px] text-text-secondary">
                    <strong className="text-text-primary">Dependency:</strong>{" "}
                    {item.dependency}
                  </p>
                )}
                {item.explanation && (
                  <p className="text-[11px] text-accent-violet">
                    {item.explanation}
                  </p>
                )}
              </div>

              <div className="flex flex-col sm:flex-row items-end sm:items-center gap-1.5 shrink-0">
                <select
                  aria-label={`Change status for ${item.name}`}
                  value={normalizeStatus(item.status)}
                  onChange={(e) =>
                    onUpdateStatus(item.id, e.target.value as DeliverableStatus)
                  }
                  className="rounded-lg border border-border-subtle bg-bg-secondary px-2 py-1 text-[11px] text-text-primary focus:border-accent-cyan/70 focus:outline-none"
                >
                  <option value="confirmed">Confirmed</option>
                  <option value="to_be_confirmed">To be confirmed</option>
                  <option value="optional_recommendation">Optional rec.</option>
                </select>
                <button
                  type="button"
                  aria-label={`Remove deliverable ${item.name}`}
                  onClick={() => onRemoveDeliverable(item.id)}
                  className="flex h-8 w-8 items-center justify-center rounded-lg text-text-secondary hover:text-status-missing hover:bg-status-missing/10"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );

  const scopePanels = [
    {
      label: "Explicitly Requested",
      items: scopeBreakdown.explicitly_requested,
      border: "border-t-status-confirmed",
      badge: "confirmed" as const,
    },
    {
      label: "Unresolved Work",
      items: scopeBreakdown.unresolved_work,
      border: "border-t-status-unclear",
      badge: "unclear" as const,
    },
    {
      label: "Optional Additions",
      items: scopeBreakdown.optional_additions,
      border: "border-t-accent-violet",
      badge: "violet" as const,
    },
    {
      label: "Potential Scope Expansion",
      items: scopeBreakdown.potential_scope_expansion,
      border: "border-t-status-missing",
      badge: "missing" as const,
    },
    {
      label: "Explicitly Out of Scope",
      items: scopeBreakdown.out_of_scope,
      border: "border-t-border-subtle",
      badge: "neutral" as const,
    },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-text-primary">
            Deliverables &amp; Scope Protection
          </h1>
          <p className="text-sm text-text-secondary mt-1">
            {completedCount} of {deliverables.length} deliverables complete · System
            suggestions are never presented as agreed client commitments.
          </p>
        </div>

        <Button
          variant="secondary"
          size="sm"
          disabled={deliverables.length === 0}
          onClick={() =>
            copyToClipboard(
              formatDeliverablesAsText(deliverables),
              "Deliverables checklist"
            )
          }
        >
          <Copy className="h-3.5 w-3.5" />
          Copy Deliverables
        </Button>
      </div>

      {/* Completion progress */}
      <div className="h-2 w-full overflow-hidden rounded-full bg-bg-elevated">
        <div
          className="h-full rounded-full bg-gradient-to-r from-accent-cyan to-status-confirmed transition-all duration-300"
          style={{
            width:
              deliverables.length > 0
                ? `${Math.round((completedCount / deliverables.length) * 100)}%`
                : "0%",
          }}
        />
      </div>

      {/* Scope Protection Breakdown */}
      <section aria-labelledby="scope-protection-heading" className="space-y-3">
        <div className="flex items-center gap-2">
          <Shield className="h-4 w-4 text-accent-cyan" />
          <h2 id="scope-protection-heading" className="text-sm font-bold text-text-primary">
            Scope Protection Summary
          </h2>
        </div>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
          {scopePanels.map((panel) => (
            <Card key={panel.label} className={`p-4 border-t-2 ${panel.border} space-y-2`}>
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-bold uppercase tracking-wider text-text-primary">
                  {panel.label}
                </span>
                <Badge variant={panel.badge}>{panel.items.length}</Badge>
              </div>
              {panel.items.length === 0 ? (
                <p className="text-xs text-text-secondary">None identified.</p>
              ) : (
                <ul className="list-disc pl-4 space-y-1 text-xs text-text-secondary">
                  {panel.items.map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              )}
            </Card>
          ))}
        </div>
      </section>

      {renderGroup(
        "Confirmed Deliverables",
        "Explicitly requested by the client with verified evidence.",
        confirmedItems,
        "confirmed",
        "Confirmed"
      )}
      {renderGroup(
        "To Be Confirmed",
        "Unresolved or downgraded deliverables awaiting client confirmation.",
        tbcItems,
        "unclear",
        "To be confirmed"
      )}
      {renderGroup(
        "Optional Recommendations",
        "Helpful suggestions proposed by the system — excluded from agreed scope unless confirmed.",
        optionalItems,
        "violet",
        "Optional rec."
      )}

      {/* Add Deliverable Form */}
      <Card className="p-4">
        <h2 className="text-xs font-bold uppercase tracking-wider text-text-secondary mb-3">
          Add Deliverable
        </h2>
        <form onSubmit={handleAdd} className="grid grid-cols-1 gap-2.5 sm:grid-cols-12">
          <input
            type="text"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            placeholder="Deliverable title"
            aria-label="New deliverable title"
            className="sm:col-span-4 rounded-xl border border-border-subtle bg-bg-secondary px-3 py-2 text-sm text-text-primary placeholder:text-text-secondary/60 focus:border-accent-cyan/70 focus:outline-none"
          />
          <input
            type="text"
            value={newDesc}
            onChange={(e) => setNewDesc(e.target.value)}
            placeholder="Description / acceptance criteria"
            aria-label="New deliverable description"
            className="sm:col-span-4 rounded-xl border border-border-subtle bg-bg-secondary px-3 py-2 text-sm text-text-primary placeholder:text-text-secondary/60 focus:border-accent-cyan/70 focus:outline-none"
          />
          <select
            value={newStatus}
            onChange={(e) => setNewStatus(e.target.value as DeliverableStatus)}
            aria-label="New deliverable status"
            className="sm:col-span-2 rounded-xl border border-border-subtle bg-bg-secondary px-2.5 py-2 text-xs text-text-primary focus:border-accent-cyan/70 focus:outline-none"
          >
            <option value="to_be_confirmed">To be confirmed</option>
            <option value="confirmed">Confirmed</option>
            <option value="optional_recommendation">Optional rec.</option>
          </select>
          <Button
            type="submit"
            variant="secondary"
            className="sm:col-span-2"
            disabled={!newName.trim()}
          >
            <Plus className="h-4 w-4" />
            Add
          </Button>
        </form>
      </Card>
    </div>
  );
}
