import {
  CheckCircle2,
  AlertCircle,
  HelpCircle,
  ListChecks,
  MessageSquareWarning,
} from "lucide-react";

import type { AnalysisSummary } from "@/types/api";
import { cn } from "@/utils/cn";

interface AnalysisSummaryBarProps {
  summary: AnalysisSummary;
  onJumpToTab?: (tab: "requirements" | "questions" | "checklist") => void;
}

export function AnalysisSummaryBar({
  summary,
  onJumpToTab,
}: AnalysisSummaryBarProps) {
  const stats = [
    {
      label: "Confirmed",
      value: summary.confirmed_count,
      sub: "Verified quotes",
      icon: CheckCircle2,
      color: "text-status-confirmed",
      border: "border-status-confirmed/25",
      tab: "requirements" as const,
    },
    {
      label: "Unclear",
      value: summary.unclear_count,
      sub: "Need definition",
      icon: AlertCircle,
      color: "text-status-unclear",
      border: "border-status-unclear/25",
      tab: "requirements" as const,
    },
    {
      label: "Missing",
      value: summary.missing_count,
      sub: "Unstated gaps",
      icon: HelpCircle,
      color: "text-status-missing",
      border: "border-status-missing/25",
      tab: "requirements" as const,
    },
    {
      label: "Deliverables",
      value: summary.deliverables_count,
      sub: `${summary.confirmed_deliverables_count} explicit · ${summary.suggested_deliverables_count} TBC`,
      icon: ListChecks,
      color: "text-accent-cyan",
      border: "border-accent-cyan/25",
      tab: "checklist" as const,
    },
    {
      label: "Critical Qs",
      value: summary.critical_questions_count,
      sub: `of ${summary.total_questions_count} total questions`,
      icon: MessageSquareWarning,
      color:
        summary.critical_questions_count > 0
          ? "text-status-missing"
          : "text-accent-teal",
      border:
        summary.critical_questions_count > 0
          ? "border-status-missing/25"
          : "border-accent-teal/25",
      tab: "questions" as const,
    },
  ];

  return (
    <div
      className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5"
      aria-label="Analysis summary counts"
    >
      {stats.map((stat) => {
        const Icon = stat.icon;
        return (
          <button
            key={stat.label}
            type="button"
            onClick={() => onJumpToTab?.(stat.tab)}
            className={cn(
              "flex flex-col items-start rounded-2xl border bg-bg-card p-4 text-left shadow-card transition-all hover:bg-bg-elevated/80 hover:border-accent-cyan/40",
              stat.border
            )}
          >
            <div className="flex w-full items-center justify-between gap-2 mb-2">
              <span className="text-xs font-medium text-text-secondary">
                {stat.label}
              </span>
              <Icon className={cn("h-4 w-4", stat.color)} aria-hidden="true" />
            </div>
            <span className={cn("text-2xl font-bold tabular-nums", stat.color)}>
              {stat.value}
            </span>
            <span className="mt-0.5 text-[11px] text-text-secondary">
              {stat.sub}
            </span>
          </button>
        );
      })}
    </div>
  );
}
