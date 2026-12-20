import { cn } from "@/utils/cn";

export function Skeleton({ className }: { className?: string }) {
  return (
    <div
      className={cn(
        "animate-pulse-soft rounded-xl bg-bg-elevated/80 border border-border-subtle/50",
        className
      )}
      aria-hidden="true"
    />
  );
}
