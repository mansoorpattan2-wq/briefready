import { useEffect, useState } from "react";
import { Check, Loader2 } from "lucide-react";

import { Card } from "@/components/common/Card";
import { Skeleton } from "@/components/common/Skeleton";

const ANALYSIS_STEPS = [
  "Parsing project request verbatim",
  "Extracting confirmed, unclear, and missing items",
  "Verifying source quotes against original text",
  "Prioritizing client clarification questions",
  "Building grounded brief & checklist",
];

export function AnalysisLoadingState() {
  const [stepIndex, setStepIndex] = useState(0);

  useEffect(() => {
    const timer = window.setInterval(() => {
      setStepIndex((prev) =>
        prev < ANALYSIS_STEPS.length - 1 ? prev + 1 : prev
      );
    }, 1800);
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
            Analyzing project requirements...
          </h2>
          <p className="text-xs text-text-secondary">
            Running structured AI extraction and deterministic evidence validation.
          </p>
        </div>
      </div>

      <div className="space-y-2.5 mb-6">
        {ANALYSIS_STEPS.map((step, idx) => {
          const isDone = idx < stepIndex;
          const isActive = idx === stepIndex;
          return (
            <div key={step} className="flex items-center gap-2.5 text-sm">
              <span
                className={
                  isDone
                    ? "flex h-5 w-5 items-center justify-center rounded-full bg-status-confirmed/20 text-status-confirmed"
                    : isActive
                      ? "flex h-5 w-5 items-center justify-center rounded-full bg-accent-cyan/20 text-accent-cyan"
                      : "flex h-5 w-5 items-center justify-center rounded-full bg-bg-elevated text-text-secondary/50"
                }
              >
                {isDone ? (
                  <Check className="h-3 w-3" />
                ) : isActive ? (
                  <span className="h-2 w-2 rounded-full bg-accent-cyan animate-pulse" />
                ) : (
                  <span className="h-1.5 w-1.5 rounded-full bg-text-secondary/40" />
                )}
              </span>
              <span
                className={
                  isDone
                    ? "text-text-secondary"
                    : isActive
                      ? "text-text-primary font-medium"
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
