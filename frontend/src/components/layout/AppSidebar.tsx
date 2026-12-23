import { useState } from "react";
import {
  BarChart3,
  Bot,
  CheckSquare,
  FileEdit,
  FilePlus2,
  FileSearch,
  FolderClock,
  LayoutDashboard,
  Menu,
  MessageSquareText,
  Moon,
  Settings,
  Sun,
  X,
} from "lucide-react";

import { cn } from "@/utils/cn";

export type AppView =
  | "dashboard"
  | "new-analysis"
  | "agents"
  | "evidence"
  | "questions"
  | "deliverables"
  | "brief"
  | "history"
  | "benchmark"
  | "settings";

interface AppSidebarProps {
  activeView: AppView;
  onSelectView: (view: AppView) => void;
  hasActiveProject: boolean;
  projectCount: number;
  openQuestionsCount: number;
  conflictsCount: number;
  theme: "dark" | "light";
  onToggleTheme: () => void;
}

export function BriefReadyLogo() {
  return (
    <span className="inline-flex items-center gap-2.5 select-none">
      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-accent-cyan/20 to-accent-teal/20 border border-accent-cyan/40 text-accent-cyan">
        <CheckSquare className="h-4 w-4" strokeWidth={2.5} />
      </span>
      <span className="flex flex-col leading-none">
        <span className="font-display text-base font-extrabold tracking-tight text-text-primary">
          Brief<span className="text-accent-cyan">Ready</span>
        </span>
        <span className="text-[9px] font-semibold uppercase tracking-widest text-text-secondary">
          Intelligence 2.5
        </span>
      </span>
    </span>
  );
}

export function AppSidebar({
  activeView,
  onSelectView,
  hasActiveProject,
  projectCount,
  openQuestionsCount,
  conflictsCount,
  theme,
  onToggleTheme,
}: AppSidebarProps) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const primaryItems: Array<{
    id: AppView;
    label: string;
    icon: typeof LayoutDashboard;
    badge?: number | string;
    badgeTone?: "neutral" | "warn" | "danger";
    requiresProject?: boolean;
  }> = [
    { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
    { id: "new-analysis", label: "New Analysis", icon: FilePlus2 },
    {
      id: "agents",
      label: "Agents (3)",
      icon: Bot,
    },
    {
      id: "evidence",
      label: "Evidence Explorer",
      icon: FileSearch,
      badge: conflictsCount > 0 ? conflictsCount : undefined,
      badgeTone: "danger",
      requiresProject: true,
    },
    {
      id: "questions",
      label: "Client Questions",
      icon: MessageSquareText,
      badge: openQuestionsCount > 0 ? openQuestionsCount : undefined,
      badgeTone: "warn",
      requiresProject: true,
    },
    {
      id: "deliverables",
      label: "Deliverables & Scope",
      icon: CheckSquare,
      requiresProject: true,
    },
    {
      id: "brief",
      label: "Project Brief",
      icon: FileEdit,
      requiresProject: true,
    },
  ];

  const secondaryItems: Array<{
    id: AppView;
    label: string;
    icon: typeof FolderClock;
    badge?: number;
  }> = [
    {
      id: "history",
      label: "Project History",
      icon: FolderClock,
      badge: projectCount > 0 ? projectCount : undefined,
    },
    { id: "benchmark", label: "Benchmark Lab", icon: BarChart3 },
    { id: "settings", label: "Settings & Help", icon: Settings },
  ];

  const handleNav = (id: AppView) => {
    onSelectView(id);
    setMobileOpen(false);
  };

  const renderNavList = (items: typeof primaryItems, groupLabel: string) => (
    <div className="space-y-1">
      <p className="px-3 pb-1 text-[10px] font-bold uppercase tracking-widest text-text-secondary/70">
        {groupLabel}
      </p>
      {items.map((item) => {
        const Icon = item.icon;
        const isActive = activeView === item.id;
        const isLocked = item.requiresProject && !hasActiveProject;
        return (
          <button
            key={item.id}
            type="button"
            onClick={() => handleNav(item.id)}
            aria-current={isActive ? "page" : undefined}
            className={cn(
              "flex w-full items-center justify-between gap-2 rounded-xl px-3 py-2 text-sm font-medium transition-colors text-left",
              isActive
                ? "bg-accent-cyan/12 text-accent-cyan border border-accent-cyan/25"
                : "text-text-secondary hover:text-text-primary hover:bg-bg-elevated/70 border border-transparent",
              isLocked && "opacity-60"
            )}
          >
            <span className="flex items-center gap-2.5 min-w-0 truncate">
              <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="truncate">{item.label}</span>
            </span>
            {item.badge !== undefined && (
              <span
                className={cn(
                  "rounded-full px-1.5 py-0.5 text-[10px] font-bold tabular-nums",
                  item.badgeTone === "danger"
                    ? "bg-status-missing/20 text-status-missing"
                    : item.badgeTone === "warn"
                      ? "bg-status-unclear/20 text-status-unclear"
                      : "bg-bg-elevated text-text-secondary"
                )}
              >
                {item.badge}
              </span>
            )}
          </button>
        );
      })}
    </div>
  );

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between p-4 gap-6">
      <div className="space-y-6">
        <div className="flex items-center justify-between px-1">
          <button
            type="button"
            onClick={() => handleNav("dashboard")}
            className="focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-cyan rounded-lg"
            aria-label="BriefReady Dashboard"
          >
            <BriefReadyLogo />
          </button>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="lg:hidden flex h-8 w-8 items-center justify-center rounded-lg text-text-secondary hover:bg-bg-elevated"
            aria-label="Close navigation menu"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav aria-label="Workspace navigation" className="space-y-6">
          {renderNavList(primaryItems, "Workspace")}
          {renderNavList(secondaryItems, "Intelligence & Admin")}
        </nav>
      </div>

      <div className="space-y-3 border-t border-border-subtle/70 pt-4">
        <button
          type="button"
          onClick={onToggleTheme}
          className="flex w-full items-center justify-between rounded-xl border border-border-subtle bg-bg-card px-3 py-2 text-xs font-medium text-text-secondary hover:text-text-primary hover:border-accent-cyan/40 transition-colors"
        >
          <span>{theme === "dark" ? "Dark Mode" : "Light Mode"}</span>
          {theme === "dark" ? (
            <Sun className="h-3.5 w-3.5" />
          ) : (
            <Moon className="h-3.5 w-3.5" />
          )}
        </button>
        <p className="px-1 text-[10px] leading-relaxed text-text-secondary/80">
          Local browser storage only. AI output requires human review.
        </p>
      </div>
    </div>
  );

  return (
    <>
      {/* Mobile top bar */}
      <header className="sticky top-0 z-40 flex h-14 items-center justify-between border-b border-border-subtle/80 bg-bg-primary/90 px-4 backdrop-blur-md lg:hidden">
        <button
          type="button"
          onClick={() => handleNav("dashboard")}
          aria-label="BriefReady Dashboard"
        >
          <BriefReadyLogo />
        </button>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onToggleTheme}
            aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
            className="flex h-9 w-9 items-center justify-center rounded-lg border border-border-subtle bg-bg-card text-text-secondary"
          >
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            aria-label="Open navigation menu"
            className="flex h-9 w-9 items-center justify-center rounded-lg border border-border-subtle bg-bg-card text-text-primary"
          >
            <Menu className="h-4 w-4" />
          </button>
        </div>
      </header>

      {/* Mobile slide-over drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="fixed inset-y-0 left-0 w-72 border-r border-border-subtle bg-bg-secondary shadow-elevated overflow-y-auto">
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Desktop fixed sidebar */}
      <aside className="hidden lg:block lg:w-64 lg:shrink-0 border-r border-border-subtle/80 bg-bg-secondary/60 sticky top-0 h-screen overflow-y-auto">
        {sidebarContent}
      </aside>
    </>
  );
}
