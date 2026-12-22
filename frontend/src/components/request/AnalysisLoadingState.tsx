import { useEffect, useState } from "react";
import { Check, Loader2 } from "lucide-react";

import { Card } from "@/components/common/Card";
import { Skeleton } from "@/components/common/Skeleton";

const PIPELINE_STEPS = [
  "Stage 1 · Preserving original input verbatim",
  "Stage 2 · Extracting structured requirements via Gemini",
  "Stage 3 · Categorizing across 17 requirement areas",
  "Stage 4 · Matching verbatim evidence & character spans",
  "Stage 5 · Verifying negation & conditional semantics",
  "Stage 6 · Detecting conflicting client instructions",
  "Stage 7 · Assigning Confirmed / Unclear / Missing labels",
  "Stage 8 · Enforcing timeline, budget & deliverable guards",
  "Stage 9 · Assembling brief, questions & audit trace",
];

export function AnalysisLoadingState({ label }: { label?: string }) {
  const [stepIndex, setStepIndex] = useState(0);

  useEffect(() => {
    const timer = window.setInterval(() => {
      setStepIndex((prev) =>
        prev < PIPELINE_STEPS.length - 1 ? prev + 1 : prev
      );
    }, 950);
    return () => window.clearInterval(timer);
  }, []);

  return (
    <Card className="p-6 sm:p-8 animate-fade-in" role="status" aria-live="polite">
      <div className="flex items-center gap-3 mb-6">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent-cyan/15 border border-accent-cyan/30 text-accent-cyan">
          <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
        </div>
        <div>
          <h2 className="text-base font-bold text-text-primary">
            {label || "Running 9-stage requirement intelligence pipeline..."}
          </h2>
          <p className="text-xs text-text-secondary">
            Every extracted quote is independently verified before entering your brief.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 mb-6">
        {PIPELINE_STEPS.map((step, idx) => {
          const isDone = idx < stepIndex;
          const isActive = idx === stepIndex;
          return (
            <div key={step} className="flex items-center gap-2 text-xs">
              <span
                className={
                  isDone
                    ? "flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-status-confirmed/20 text-status-confirmed"
                    : isActive
                      ? "flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-accent-cyan/20 text-accent-cyan"
                      : "flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-bg-elevated text-text-secondary/50"
                }
              >
                {isDone ? (
                  <Check className="h-2.5 w-2.5" />
                ) : isActive ? (
                  <span className="h-1.5 w-1.5 rounded-full bg-accent-cyan animate-pulse" />
                ) : (
                  <span className="h-1 w-1 rounded-full bg-text-secondary/40" />
                )}
              </span>
              <span
                className={
                  isDone
                    ? "text-text-secondary"
                    : isActive
                      ? "text-text-primary font-semibold"
                      : "text-text-secondary/60"
                }
              >
                {step}
              </span>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
        {Array.from({ length: 5 }).map((_, i) => (
          <Skeleton key={i} className="h-16" />
        ))}
      </div>
    </Card>
  );
}
