import { FilePlus2, Moon, Sun, CheckSquare } from "lucide-react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";

import { Button } from "@/components/common/Button";
import { cn } from "@/utils/cn";

interface AppHeaderProps {
  theme: "dark" | "light";
  onToggleTheme: () => void;
  hasActiveAnalysis: boolean;
  onNewAnalysis: () => void;
}

export function BriefReadyLogo() {
  return (
    <span className="inline-flex items-center gap-2.5 select-none">
      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-accent-cyan/20 to-accent-teal/20 border border-accent-cyan/40 text-accent-cyan">
        <CheckSquare className="h-4 w-4" strokeWidth={2.5} />
      </span>
      <span className="font-display text-lg font-extrabold tracking-tight text-text-primary">
        Brief<span className="text-accent-cyan">Ready</span>
      </span>
    </span>
  );
}

export function AppHeader({
  theme,
  onToggleTheme,
  hasActiveAnalysis,
  onNewAnalysis,
}: AppHeaderProps) {
  const navigate = useNavigate();
  const location = useLocation();

  const handleNew = () => {
    onNewAnalysis();
    if (location.pathname !== "/") {
      navigate("/");
    }
  };

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    cn(
      "px-3 py-1.5 rounded-lg text-sm font-medium transition-colors whitespace-nowrap",
      isActive
        ? "text-text-primary bg-bg-elevated"
        : "text-text-secondary hover:text-text-primary hover:bg-bg-elevated/60"
    );

  return (
    <header className="sticky top-0 z-40 border-b border-border-subtle/80 bg-bg-primary/85 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-6 min-w-0">
          <NavLink
            to="/"
            className="focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-cyan rounded-lg"
            aria-label="BriefReady Home"
          >
            <BriefReadyLogo />
          </NavLink>

          <nav
            className="hidden md:flex items-center gap-1"
            aria-label="Primary navigation"
          >
            <NavLink to="/" end className={navLinkClass}>
              Workspace
            </NavLink>
            <NavLink to="/how-it-works" className={navLinkClass}>
              How It Works
            </NavLink>
            <NavLink to="/about" className={navLinkClass}>
              Product
            </NavLink>
          </nav>
        </div>

        <div className="flex items-center gap-2">
          {hasActiveAnalysis && (
            <Button
              variant="secondary"
              size="sm"
              onClick={handleNew}
              className="hidden sm:inline-flex"
            >
              <FilePlus2 className="h-3.5 w-3.5" />
              New Analysis
            </Button>
          )}
          {!hasActiveAnalysis && (
            <Button
              variant="ghost"
              size="sm"
              onClick={handleNew}
              className="hidden sm:inline-flex"
            >
              <FilePlus2 className="h-3.5 w-3.5" />
              New Analysis
            </Button>
          )}

          <button
            type="button"
            onClick={onToggleTheme}
            aria-label={
              theme === "dark" ? "Switch to light mode" : "Switch to dark mode"
            }
            className="flex h-9 w-9 items-center justify-center rounded-lg border border-border-subtle bg-bg-card text-text-secondary hover:text-text-primary hover:border-accent-cyan/40 transition-colors"
          >
            {theme === "dark" ? (
              <Sun className="h-4 w-4" />
            ) : (
              <Moon className="h-4 w-4" />
            )}
          </button>
        </div>
      </div>

      {/* Compact mobile nav bar */}
      <nav
        className="flex md:hidden items-center gap-1 border-t border-border-subtle/60 px-4 py-2 overflow-x-auto"
        aria-label="Mobile navigation"
      >
        <NavLink to="/" end className={navLinkClass}>
          Workspace
        </NavLink>
        <NavLink to="/how-it-works" className={navLinkClass}>
          How It Works
        </NavLink>
        <NavLink to="/about" className={navLinkClass}>
          Product
        </NavLink>
        <button
          type="button"
          onClick={handleNew}
          className="ml-auto px-3 py-1.5 rounded-lg text-xs font-medium text-accent-cyan hover:bg-accent-cyan/10 whitespace-nowrap"
        >
          + New
        </button>
      </nav>
    </header>
  );
}
