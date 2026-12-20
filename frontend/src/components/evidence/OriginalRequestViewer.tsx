import React from "react";
import { Copy, Quote } from "lucide-react";

import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";
import type { EvidenceSpan } from "@/types/api";
import { copyToClipboard } from "@/utils/clipboard";
import { cn } from "@/utils/cn";

interface OriginalRequestViewerProps {
  originalRequest: string;
  evidenceSpans: EvidenceSpan[];
  activeRequirementId: string | null;
  onSelectRequirementId: (id: string | null) => void;
}

interface TextSegment {
  text: string;
  span?: EvidenceSpan;
}

function buildHighlightedSegments(
  text: string,
  spans: EvidenceSpan[]
): TextSegment[] {
  if (!spans.length) return [{ text }];

  // Prioritize active span, then confirmed/unclear sorted left-to-right without overlap
  const sorted = [...spans]
    .filter((s) => s.start >= 0 && s.end <= text.length && s.end > s.start)
    .sort((a, b) => a.start - b.start || b.end - b.start - (a.end - a.start));

  const nonOverlapping: EvidenceSpan[] = [];
  let cursor = 0;
  for (const span of sorted) {
    if (span.start >= cursor) {
      nonOverlapping.push(span);
      cursor = span.end;
    }
  }

  const segments: TextSegment[] = [];
  let pos = 0;
  for (const span of nonOverlapping) {
    if (span.start > pos) {
      segments.push({ text: text.slice(pos, span.start) });
    }
    segments.push({
      text: text.slice(span.start, span.end),
      span,
    });
    pos = span.end;
  }
  if (pos < text.length) {
    segments.push({ text: text.slice(pos) });
  }
  return segments;
}

export function OriginalRequestViewer({
  originalRequest,
  evidenceSpans,
  activeRequirementId,
  onSelectRequirementId,
}: OriginalRequestViewerProps) {
  const segments = React.useMemo(
    () => buildHighlightedSegments(originalRequest, evidenceSpans),
    [originalRequest, evidenceSpans]
  );

  return (
    <Card className="p-4 sm:p-5">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div className="flex items-center gap-2">
          <Quote className="h-4 w-4 text-accent-cyan" aria-hidden="true" />
          <h2 className="text-sm font-semibold text-text-primary">
            Original Request (Verbatim)
          </h2>
          <Badge variant="neutral" className="text-[10px]">
            Immutable source
          </Badge>
        </div>

        <div className="flex items-center gap-2">
          <span className="hidden sm:inline-flex items-center gap-3 text-[11px] text-text-secondary mr-1">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-sm bg-status-confirmed/40 border border-status-confirmed/70" />
              Confirmed quote
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-sm bg-status-unclear/40 border border-status-unclear/70" />
              Unclear quote
            </span>
          </span>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => copyToClipboard(originalRequest, "Original request")}
          >
            <Copy className="h-3.5 w-3.5" />
            Copy
          </Button>
        </div>
      </div>

      <div className="rounded-xl border border-border-subtle bg-bg-secondary/80 p-4 text-sm leading-7 text-text-primary whitespace-pre-wrap">
        {segments.map((segment, idx) => {
          if (!segment.span) {
            return <React.Fragment key={idx}>{segment.text}</React.Fragment>;
          }

          const { span } = segment;
          const isConfirmed = span.classification === "confirmed";
          const isActive = activeRequirementId === span.requirement_id;

          return (
            <mark
              key={`${span.requirement_id}-${idx}`}
              role="button"
              tabIndex={0}
              title={`${span.requirement_id} — Click to highlight`}
              onClick={() =>
                onSelectRequirementId(isActive ? null : span.requirement_id)
              }
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  onSelectRequirementId(isActive ? null : span.requirement_id);
                }
              }}
              className={cn(
                "cursor-pointer rounded px-1 py-0.5 transition-all text-text-primary border-b-2",
                isConfirmed
                  ? "bg-status-confirmed/18 border-status-confirmed/70 hover:bg-status-confirmed/28"
                  : "bg-status-unclear/18 border-status-unclear/70 hover:bg-status-unclear/28",
                isActive &&
                  "ring-2 ring-accent-cyan ring-offset-1 ring-offset-bg-secondary font-medium"
              )}
            >
              {segment.text}
            </mark>
          );
        })}
      </div>

      <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-[11px] text-text-secondary">
        <span>
          {evidenceSpans.length > 0
            ? "Click any highlighted phrase to cross-reference its requirement below."
            : "No verbatim evidence spans mapped."}
        </span>
        {activeRequirementId && (
          <button
            type="button"
            onClick={() => onSelectRequirementId(null)}
            className="text-accent-cyan hover:underline font-medium"
          >
            Clear highlight ({activeRequirementId})
          </button>
        )}
      </div>
    </Card>
  );
}
