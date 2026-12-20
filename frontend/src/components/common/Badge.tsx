import React from "react";

import { cn } from "@/utils/cn";

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?:
    | "neutral"
    | "confirmed"
    | "unclear"
    | "missing"
    | "cyan"
    | "violet"
    | "critical"
    | "important"
    | "optional";
}

const variantClasses: Record<NonNullable<BadgeProps["variant"]>, string> = {
  neutral:
    "bg-bg-elevated text-text-secondary border-border-subtle",
  confirmed:
    "bg-status-confirmed/15 text-status-confirmed border-status-confirmed/35",
  unclear:
    "bg-status-unclear/15 text-status-unclear border-status-unclear/35",
  missing:
    "bg-status-missing/15 text-status-missing border-status-missing/35",
  cyan:
    "bg-accent-cyan/15 text-accent-cyan border-accent-cyan/35",
  violet:
    "bg-accent-violet/15 text-accent-violet border-accent-violet/35",
  critical:
    "bg-status-missing/15 text-status-missing border-status-missing/35",
  important:
    "bg-status-unclear/15 text-status-unclear border-status-unclear/35",
  optional:
    "bg-bg-elevated text-text-secondary border-border-subtle",
};

export function Badge({
  className,
  variant = "neutral",
  children,
  ...props
}: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide leading-tight whitespace-nowrap",
        variantClasses[variant],
        className
      )}
      {...props}
    >
      {children}
    </span>
  );
}
