import React from "react";

import { cn } from "@/utils/cn";

export function Card({
  className,
  children,
  ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "rounded-2xl border border-border-subtle bg-bg-card shadow-card",
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}
