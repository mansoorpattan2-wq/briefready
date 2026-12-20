import { CheckCircle2, AlertCircle, HelpCircle } from "lucide-react";

const items = [
  {
    label: "Confirmed",
    color: "text-status-confirmed",
    border: "border-status-confirmed/25",
    bg: "bg-status-confirmed/10",
    icon: CheckCircle2,
    description: "Explicitly stated in the request with an exact verified source quote.",
  },
  {
    label: "Unclear",
    color: "text-status-unclear",
    border: "border-status-unclear/25",
    bg: "bg-status-unclear/10",
    icon: AlertCircle,
    description: "Mentioned but too vague to build (e.g., \"modern\", \"quickly\", \"secure\").",
  },
  {
    label: "Missing",
    color: "text-status-missing",
    border: "border-status-missing/25",
    bg: "bg-status-missing/10",
    icon: HelpCircle,
    description: "Relevant scope decisions not mentioned yet. Zero fabricated quotes.",
  },
];

export function ClassificationLegend() {
  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
      {items.map((item) => {
        const Icon = item.icon;
        return (
          <div
            key={item.label}
            className="rounded-xl border border-border-subtle bg-bg-card/80 p-3.5 transition-colors hover:border-border-subtle/90"
          >
            <div className="flex items-center gap-2 mb-1.5">
              <span
                className={`flex h-6 w-6 items-center justify-center rounded-md border ${item.bg} ${item.border} ${item.color}`}
              >
                <Icon className="h-3.5 w-3.5" aria-hidden="true" />
              </span>
              <span className={`text-xs font-bold uppercase tracking-wider ${item.color}`}>
                {item.label}
              </span>
            </div>
            <p className="text-xs leading-relaxed text-text-secondary">
              {item.description}
            </p>
          </div>
        );
      })}
    </div>
  );
}
