import {
  CheckCircle2,
  AlertCircle,
  HelpCircle,
  ShieldCheck,
  Quote,
} from "lucide-react";

import { Badge } from "@/components/common/Badge";
import { Card } from "@/components/common/Card";
import type { MissingInformation, Priority, Requirement } from "@/types/api";
import { cn } from "@/utils/cn";

interface RequirementsPanelProps {
  confirmed: Requirement[];
  unclear: Requirement[];
  missing: MissingInformation[];
  activeRequirementId: string | null;
  onSelectRequirementId: (id: string | null) => void;
}

function priorityVariant(priority: Priority) {
  return priority;
}

export function RequirementsPanel({
  confirmed,
  unclear,
  missing,
  activeRequirementId,
  onSelectRequirementId,
}: RequirementsPanelProps) {
  return (
    <div className="grid grid-cols-1 gap-5 xl:grid-cols-3">
      {/* CONFIRMED */}
      <section aria-labelledby="confirmed-heading" className="space-y-3">
        <div className="flex items-center justify-between gap-2">
          <h3
            id="confirmed-heading"
            className="flex items-center gap-2 text-sm font-bold text-status-confirmed uppercase tracking-wider"
          >
            <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
            Confirmed
          </h3>
          <Badge variant="confirmed">{confirmed.length}</Badge>
        </div>

        {confirmed.length === 0 ? (
          <Card className="p-5 text-sm text-text-secondary">
            No explicitly supported requirements were verified in the original request.
          </Card>
        ) : (
          confirmed.map((item) => {
            const isActive = activeRequirementId === item.id;
            return (
              <Card
                key={item.id}
                onClick={() =>
                  onSelectRequirementId(isActive ? null : item.id)
                }
                className={cn(
                  "cursor-pointer p-4 border-l-4 border-l-status-confirmed transition-all hover:bg-bg-elevated/70",
                  isActive && "ring-2 ring-accent-cyan"
                )}
              >
                <div className="flex flex-wrap items-center justify-between gap-1.5 mb-2">
                  <div className="flex items-center gap-1.5">
                    <span className="font-mono text-[11px] font-semibold text-text-secondary">
                      {item.id}
                    </span>
                    <Badge variant={priorityVariant(item.priority)}>
                      {item.priority}
                    </Badge>
                  </div>
                  <span
                    className="inline-flex items-center gap-1 text-[10px] font-medium text-status-confirmed"
                    title="Quote verified verbatim in the original request"
                  >
                    <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                    Verified
                  </span>
                </div>

                <p className="text-sm font-semibold text-text-primary mb-2">
                  {item.requirement}
                </p>

                <blockquote className="mb-2 flex items-start gap-1.5 rounded-lg bg-status-confirmed/10 border border-status-confirmed/20 px-2.5 py-1.5 text-xs italic text-text-primary">
                  <Quote className="h-3 w-3 mt-0.5 shrink-0 text-status-confirmed" />
                  <span>&ldquo;{item.source_phrase}&rdquo;</span>
                </blockquote>

                <p className="text-xs leading-relaxed text-text-secondary">
                  {item.explanation}
                </p>

                <div className="mt-2.5 flex items-center justify-between text-[11px] text-text-secondary">
                  <span className="capitalize">Area: {item.related_field}</span>
                  {item.confidence !== null && item.confidence !== undefined && (
                    <span
                      title="AI-estimated indicator only, not a calibrated probability"
                      className="tabular-nums"
                    >
                      AI est.: {Math.round(item.confidence * 100)}%
                    </span>
                  )}
                </div>
              </Card>
            );
          })
        )}
      </section>

      {/* UNCLEAR */}
      <section aria-labelledby="unclear-heading" className="space-y-3">
        <div className="flex items-center justify-between gap-2">
          <h3
            id="unclear-heading"
            className="flex items-center gap-2 text-sm font-bold text-status-unclear uppercase tracking-wider"
          >
            <AlertCircle className="h-4 w-4" aria-hidden="true" />
            Unclear
          </h3>
          <Badge variant="unclear">{unclear.length}</Badge>
        </div>

        {unclear.length === 0 ? (
          <Card className="p-5 text-sm text-text-secondary">
            No ambiguous phrases were flagged in this request.
          </Card>
        ) : (
          unclear.map((item) => {
            const isActive = activeRequirementId === item.id;
            return (
              <Card
                key={item.id}
                onClick={() =>
                  onSelectRequirementId(isActive ? null : item.id)
                }
                className={cn(
                  "cursor-pointer p-4 border-l-4 border-l-status-unclear transition-all hover:bg-bg-elevated/70",
                  isActive && "ring-2 ring-accent-cyan"
                )}
              >
                <div className="flex flex-wrap items-center justify-between gap-1.5 mb-2">
                  <div className="flex items-center gap-1.5">
                    <span className="font-mono text-[11px] font-semibold text-text-secondary">
                      {item.id}
                    </span>
                    <Badge variant={priorityVariant(item.priority)}>
                      {item.priority}
                    </Badge>
                  </div>
                  <span className="text-[10px] font-medium text-status-unclear">
                    Needs definition
                  </span>
                </div>

                <p className="text-sm font-semibold text-text-primary mb-2">
                  {item.requirement}
                </p>

                <blockquote className="mb-2 flex items-start gap-1.5 rounded-lg bg-status-unclear/10 border border-status-unclear/25 px-2.5 py-1.5 text-xs italic text-text-primary">
                  <Quote className="h-3 w-3 mt-0.5 shrink-0 text-status-unclear" />
                  <span>&ldquo;{item.source_phrase}&rdquo;</span>
                </blockquote>

                <p className="text-xs leading-relaxed text-text-secondary mb-2">
                  {item.explanation}
                </p>

                {item.clarification_needed && (
                  <div className="rounded-lg bg-bg-secondary/80 border border-border-subtle px-2.5 py-2 text-xs">
                    <span className="font-semibold text-text-primary">
                      Needs clarification:{" "}
                    </span>
                    <span className="text-text-secondary">
                      {item.clarification_needed}
                    </span>
                  </div>
                )}

                {item.suggested_question && (
                  <p className="mt-2 text-xs text-accent-cyan">
                    Ask: &ldquo;{item.suggested_question}&rdquo;
                  </p>
                )}
              </Card>
            );
          })
        )}
      </section>

      {/* MISSING */}
      <section aria-labelledby="missing-heading" className="space-y-3">
        <div className="flex items-center justify-between gap-2">
          <h3
            id="missing-heading"
            className="flex items-center gap-2 text-sm font-bold text-status-missing uppercase tracking-wider"
          >
            <HelpCircle className="h-4 w-4" aria-hidden="true" />
            Missing
          </h3>
          <Badge variant="missing">{missing.length}</Badge>
        </div>

        {missing.length === 0 ? (
          <Card className="p-5 text-sm text-text-secondary">
            No critical missing decisions were identified.
          </Card>
        ) : (
          missing.map((item) => (
            <Card
              key={item.id}
              className="p-4 border-l-4 border-l-status-missing"
            >
              <div className="flex flex-wrap items-center justify-between gap-1.5 mb-2">
                <div className="flex items-center gap-1.5">
                  <span className="font-mono text-[11px] font-semibold text-text-secondary">
                    {item.id}
                  </span>
                  <Badge variant={priorityVariant(item.priority)}>
                    {item.priority}
                  </Badge>
                </div>
                <Badge variant="neutral" className="text-[10px] capitalize">
                  {item.related_area}
                </Badge>
              </div>

              <p className="text-sm font-semibold text-text-primary mb-1.5">
                {item.field}
              </p>

              <p className="text-xs leading-relaxed text-text-secondary">
                {item.reason}
              </p>

              <p className="mt-2.5 text-[11px] italic text-text-secondary/80">
                No source quote — absent from original request.
              </p>
            </Card>
          ))
        )}
      </section>
    </div>
  );
}
