import { ArrowUpRight, FolderKanban } from "lucide-react";

import { Badge } from "@/components/common/Badge";
import type { ExampleRequestItem } from "@/types/api";

interface ExampleLibraryProps {
  examples: ExampleRequestItem[];
  onSelect: (example: ExampleRequestItem) => void;
  disabled?: boolean;
}

export function ExampleLibrary({
  examples,
  onSelect,
  disabled = false,
}: ExampleLibraryProps) {
  if (examples.length === 0) return null;

  return (
    <section aria-labelledby="example-library-heading" className="space-y-3">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <FolderKanban className="h-4 w-4 text-accent-teal" aria-hidden="true" />
          <h2
            id="example-library-heading"
            className="text-sm font-semibold text-text-primary"
          >
            Try a sample project request
          </h2>
        </div>
        <span className="text-xs text-text-secondary">
          {examples.length} real scenarios
        </span>
      </div>

      <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
        {examples.map((example) => (
          <button
            key={example.id}
            type="button"
            disabled={disabled}
            onClick={() => onSelect(example)}
            className="group flex flex-col items-start rounded-xl border border-border-subtle bg-bg-card/80 p-3.5 text-left transition-all duration-150 hover:border-accent-cyan/45 hover:bg-bg-elevated/80 disabled:opacity-50"
          >
            <div className="flex w-full items-center justify-between gap-2 mb-1.5">
              <Badge variant="neutral" className="text-[10px]">
                {example.category}
              </Badge>
              <ArrowUpRight
                className="h-3.5 w-3.5 text-text-secondary opacity-60 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-accent-cyan group-hover:opacity-100"
                aria-hidden="true"
              />
            </div>
            <p className="text-sm font-semibold text-text-primary mb-1">
              {example.title}
            </p>
            <p className="text-xs leading-relaxed text-text-secondary line-clamp-2">
              {example.short_description}
            </p>
          </button>
        ))}
      </div>
    </section>
  );
}
