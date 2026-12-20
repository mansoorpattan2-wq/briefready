import { useState } from "react";
import { Plus, Trash2 } from "lucide-react";

import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { TBC_LABEL } from "@/types/api";

interface EditableListSectionProps {
  label: string;
  items: string[];
  placeholder?: string;
  description?: string;
  onChange: (nextItems: string[]) => void;
}

export function EditableListSection({
  label,
  items,
  placeholder = "Add an item...",
  description,
  onChange,
}: EditableListSectionProps) {
  const [draft, setDraft] = useState("");

  const handleUpdate = (index: number, value: string) => {
    const next = [...items];
    next[index] = value;
    onChange(next);
  };

  const handleRemove = (index: number) => {
    onChange(items.filter((_, i) => i !== index));
  };

  const handleAdd = () => {
    const trimmed = draft.trim();
    if (!trimmed) return;
    onChange([...items, trimmed]);
    setDraft("");
  };

  const isEmpty = items.length === 0;

  return (
    <div className="space-y-2 rounded-xl border border-border-subtle bg-bg-secondary/50 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <label className="text-xs font-bold uppercase tracking-wider text-text-primary">
            {label}
          </label>
          {description && (
            <p className="text-[11px] text-text-secondary mt-0.5">{description}</p>
          )}
        </div>
        {isEmpty ? (
          <Badge variant="unclear">{TBC_LABEL}</Badge>
        ) : (
          <Badge variant="neutral">{items.length}</Badge>
        )}
      </div>

      {!isEmpty && (
        <ul className="space-y-2">
          {items.map((item, idx) => (
            <li key={idx} className="flex items-center gap-2">
              <input
                type="text"
                value={item}
                aria-label={`${label} item ${idx + 1}`}
                onChange={(e) => handleUpdate(idx, e.target.value)}
                className="flex-1 rounded-lg border border-border-subtle bg-bg-card px-3 py-1.5 text-sm text-text-primary focus:border-accent-cyan/70 focus:outline-none"
              />
              <button
                type="button"
                aria-label={`Remove ${label} item ${idx + 1}`}
                onClick={() => handleRemove(idx)}
                className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-text-secondary hover:text-status-missing hover:bg-status-missing/10 transition-colors"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </li>
          ))}
        </ul>
      )}

      <div className="flex items-center gap-2 pt-1">
        <input
          type="text"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              handleAdd();
            }
          }}
          placeholder={placeholder}
          aria-label={`Add item to ${label}`}
          className="flex-1 rounded-lg border border-dashed border-border-subtle bg-bg-card/60 px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/60 focus:border-accent-cyan/70 focus:outline-none"
        />
        <Button
          type="button"
          variant="secondary"
          size="sm"
          onClick={handleAdd}
          disabled={!draft.trim()}
        >
          <Plus className="h-3.5 w-3.5" />
          Add
        </Button>
      </div>
    </div>
  );
}
