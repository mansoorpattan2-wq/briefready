import { Link } from "react-router-dom";

export function AppFooter() {
  return (
    <footer className="mt-auto border-t border-border-subtle/70 bg-bg-secondary/50">
      <div className="mx-auto flex max-w-7xl flex-col gap-3 px-4 py-6 text-xs text-text-secondary sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
          <span className="font-semibold text-text-primary">BriefReady</span>
          <span aria-hidden="true">&middot;</span>
          <span>From vague requests to development-ready briefs.</span>
        </div>
        <div className="flex flex-wrap items-center gap-4">
          <span>AI analysis requires human review</span>
          <span aria-hidden="true">&middot;</span>
          <Link
            to="/how-it-works"
            className="hover:text-text-primary transition-colors"
          >
            How It Works
          </Link>
          <Link
            to="/about"
            className="hover:text-text-primary transition-colors"
          >
            Product
          </Link>
        </div>
      </div>
    </footer>
  );
}
