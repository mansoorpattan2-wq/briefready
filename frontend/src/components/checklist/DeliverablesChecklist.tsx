import { useState } from "react";
import { Check, Copy, Plus, Trash2 } from "lucide-react";

import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";
import type { Deliverable } from "@/types/api";
import { copyToClipboard } from "@/utils/clipboard";
import { cn } from "@/utils/cn";
import { formatDeliverablesAsText } from "@/utils/formatters";

interface DeliverablesChecklistProps {
  deliverables: Deliverable[];
  onToggleCompleted: (id: string) => void;
  onToggleStatus: (id: string) => void;
  onAddDeliverable: (
    name: string,
    description: string,
    status: "confirmed" | "suggested_tbc"
  ) => void;
  onRemoveDeliverable: (id: string) => void;
}

export function DeliverablesChecklist({
  deliverables,
  onToggleCompleted,
  onToggleStatus,
  onAddDeliverable,
  onRemoveDeliverable,
}: DeliverablesChecklistProps) {
  const [newName, setNewName] = useState("");
  const [newDesc, setNewDesc] = useState("");
  const [newStatus, setNewStatus] = useState<"confirmed" | "suggested_tbc">(
    "suggested_tbc"
  );

  const explicitItems = deliverables.filter((d) => d.status === "confirmed");
  const suggestedItems = deliverables.filter((d) => d.status !== "confirmed");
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
    isConfirmedGroup: boolean
  ) => (
    <div className="space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h4 className="text-sm font-bold text-text-primary flex items-center gap-2">
            {title}
            <Badge variant={isConfirmedGroup ? "confirmed" : "unclear"}>
              {items.length}
            </Badge>
          </h4>
          <p className="text-xs text-text-secondary">{subtitle}</p>
        </div>
      </div>

      {items.length === 0 ? (
        <Card className="p-4 text-xs text-text-secondary">
          No items in this category yet.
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
                  <Badge variant={isConfirmedGroup ? "confirmed" : "unclear"}>
                    {isConfirmedGroup ? "Confirmed" : "Suggested · TBC"}
                  </Badge>
                </div>

                <p className="text-xs leading-relaxed text-text-secondary">
                  {item.description}
                </p>

                {item.source_phrase && (
                  <p className="text-[11px] italic text-status-confirmed">
                    Source: &ldquo;{item.source_phrase}&rdquo;
                  </p>
                )}
              </div>

              <div className="flex items-center gap-1 shrink-0">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => onToggleStatus(item.id)}
                  title={
                    isConfirmedGroup
                      ? "Move to Suggested (TBC)"
                      : "Mark as Confirmed by user/client"
                  }
                >
                  {isConfirmedGroup ? "Mark TBC" : "Confirm"}
                </Button>
                <button
                  type="button"
                  aria-label={`Remove deliverable ${item.name}`}
                  onClick={() => onRemoveDeliverable(item.id)}
                  className="flex h-8 w-8 items-center justify-center rounded-lg text-text-secondary hover:text-status-missing hover:bg-status-missing/10 transition-colors"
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

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-bold text-text-primary">
            Deliverables Checklist
          </h3>
          <p className="text-xs text-text-secondary">
            {completedCount} of {deliverables.length} marked complete · Explicitly
            requested deliverables are kept separate from suggestions.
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

      {/* Progress bar */}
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

      {renderGroup(
        "Explicitly Requested Deliverables",
        "Directly supported by the client's original request.",
        explicitItems,
        true
      )}

      {renderGroup(
        "Suggested Deliverables (Requiring Confirmation)",
        "Proposed to clarify scope — remain unconfirmed until you or the client confirm.",
        suggestedItems,
        false
      )}

      {/* Add new deliverable form */}
      <Card className="p-4">
        <h4 className="text-xs font-bold uppercase tracking-wider text-text-secondary mb-3">
          Add Deliverable
        </h4>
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
            placeholder="Short description"
            aria-label="New deliverable description"
            className="sm:col-span-4 rounded-xl border border-border-subtle bg-bg-secondary px-3 py-2 text-sm text-text-primary placeholder:text-text-secondary/60 focus:border-accent-cyan/70 focus:outline-none"
          />
          <select
            value={newStatus}
            onChange={(e) =>
              setNewStatus(e.target.value as "confirmed" | "suggested_tbc")
            }
            aria-label="New deliverable status"
            className="sm:col-span-2 rounded-xl border border-border-subtle bg-bg-secondary px-2.5 py-2 text-xs text-text-primary focus:border-accent-cyan/70 focus:outline-none"
          >
            <option value="suggested_tbc">Suggested (TBC)</option>
            <option value="confirmed">Confirmed</option>
          </select>
          <Button
            type="submit"
            size="md"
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
