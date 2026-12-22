import {
  ArrowRight,
  CheckCircle2,
  FilePlus2,
  FolderClock,
  HelpCircle,
  MessageSquareWarning,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";
import {
  APPROVAL_STATUS_TEXT,
  type SavedProjectRecord,
} from "@/types/api";

interface DashboardViewProps {
  projects: SavedProjectRecord[];
  onStartNewAnalysis: () => void;
  onRunAnchorDemo: () => void;
  onOpenProject: (id: string) => void;
  onOpenBenchmark: () => void;
  onOpenHistory: () => void;
}

export function DashboardView({
  projects,
  onStartNewAnalysis,
  onRunAnchorDemo,
  onOpenProject,
  onOpenBenchmark,
  onOpenHistory,
}: DashboardViewProps) {
  const totalConfirmed = projects.reduce(
    (sum, p) => sum + p.analysis.summary.confirmed_count,
    0
  );
  const totalUnclear = projects.reduce(
    (sum, p) => sum + p.analysis.summary.unclear_count,
    0
  );
  const totalMissing = projects.reduce(
    (sum, p) => sum + p.analysis.summary.missing_count,
    0
  );
  const pendingQuestions = projects.reduce(
    (sum, p) =>
      sum + p.questions.filter((q) => q.status === "open").length,
    0
  );
  const pendingApprovals = projects.filter(
    (p) =>
      p.approvalStatus === "awaiting_approval" ||
      p.approvalStatus === "awaiting_clarification"
  ).length;

  const recentProjects = projects.slice(0, 5);

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Hero Banner */}
      <Card className="p-6 sm:p-8 hero-backdrop border-accent-cyan/25">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-3 max-w-2xl">
            <Badge variant="cyan">
              <ShieldCheck className="h-3 w-3" />
              Evidence-Driven Requirement Intelligence
            </Badge>
            <h1 className="text-2xl sm:text-4xl font-extrabold tracking-tight text-text-primary">
              Great projects start with clear requirements.
            </h1>
            <p className="text-sm leading-relaxed text-text-secondary">
              BriefReady does not just summarize what a client says — it verifies what
              was actually specified, flags ambiguity and contradictions, and keeps
              assumptions out of your confirmed scope.
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5 shrink-0">
            <Button size="lg" onClick={onStartNewAnalysis}>
              <FilePlus2 className="h-4 w-4" />
              New Analysis
            </Button>
            <Button size="lg" variant="secondary" onClick={onRunAnchorDemo}>
              <Sparkles className="h-4 w-4" />
              Try Anchor Demo
            </Button>
          </div>
        </div>
      </Card>

      {/* Real aggregated metrics strictly from actual saved projects */}
      <section aria-label="Workspace metrics" className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        {[
          { label: "Saved Projects", value: projects.length, sub: "In browser storage", tone: "text-text-primary" },
          { label: "Confirmed Reqs", value: totalConfirmed, sub: "Quote-verified", tone: "text-status-confirmed" },
          { label: "Unclear / Missing", value: totalUnclear + totalMissing, sub: `${totalUnclear} unclear · ${totalMissing} missing`, tone: "text-status-unclear" },
          { label: "Open Questions", value: pendingQuestions, sub: "Awaiting answers", tone: "text-status-missing" },
          { label: "Pending Approvals", value: pendingApprovals, sub: "Not yet approved", tone: "text-accent-cyan" },
        ].map((stat) => (
          <Card key={stat.label} className="p-4">
            <p className="text-xs font-medium text-text-secondary">{stat.label}</p>
            <p className={`mt-2 text-2xl font-bold tabular-nums ${stat.tone}`}>
              {stat.value}
            </p>
            <p className="mt-0.5 text-[11px] text-text-secondary">{stat.sub}</p>
          </Card>
        ))}
      </section>

      {/* Recent projects OR onboarding empty state */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <section className="xl:col-span-2 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-bold uppercase tracking-wider text-text-primary flex items-center gap-2">
              <FolderClock className="h-4 w-4 text-accent-cyan" />
              Recent Projects
            </h2>
            {projects.length > 0 && (
              <button
                type="button"
                onClick={onOpenHistory}
                className="text-xs font-medium text-accent-cyan hover:underline"
              >
                View all ({projects.length})
              </button>
            )}
          </div>

          {recentProjects.length === 0 ? (
            <Card className="p-8 text-center space-y-3">
              <p className="text-sm font-semibold text-text-primary">
                No analyzed projects yet
              </p>
              <p className="text-xs text-text-secondary max-w-md mx-auto">
                Start with the classic clothing website demo or paste your own client
                email, WhatsApp note, or project brief to see verified evidence tracing
                in seconds.
              </p>
              <div className="flex justify-center gap-2 pt-2">
                <Button size="sm" onClick={onRunAnchorDemo}>
                  Launch Sample Request
                </Button>
                <Button size="sm" variant="secondary" onClick={onStartNewAnalysis}>
                  Paste Own Request
                </Button>
              </div>
            </Card>
          ) : (
            <div className="space-y-2.5">
              {recentProjects.map((proj) => (
                <Card
                  key={proj.id}
                  onClick={() => onOpenProject(proj.id)}
                  className="cursor-pointer p-4 transition-all hover:border-accent-cyan/45 hover:bg-bg-elevated/60"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-text-primary truncate">
                        {proj.title}
                      </p>
                      <p className="text-[11px] text-text-secondary mt-0.5">
                        {proj.category} · Updated{" "}
                        {new Date(proj.updatedAt).toLocaleDateString()}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge variant="confirmed">
                        {proj.analysis.summary.confirmed_count} conf.
                      </Badge>
                      <Badge variant="unclear">
                        {proj.analysis.summary.unclear_count} unclear
                      </Badge>
                      <Badge variant="missing">
                        {proj.analysis.summary.missing_count} miss.
                      </Badge>
                      <Badge variant="neutral">
                        {APPROVAL_STATUS_TEXT[proj.approvalStatus]}
                      </Badge>
                    </div>
                  </div>
                </Card>
              ))}
            </div>
          )}
        </section>

        {/* Quick 3-state guide + Benchmark CTA */}
        <section className="space-y-3">
          <h2 className="text-sm font-bold uppercase tracking-wider text-text-primary">
            How to Evaluate
          </h2>
          <Card className="p-4 space-y-3">
            <div className="flex items-start gap-2.5">
              <CheckCircle2 className="h-4 w-4 text-status-confirmed mt-0.5 shrink-0" />
              <div className="text-xs">
                <p className="font-semibold text-text-primary">Confirmed</p>
                <p className="text-text-secondary">
                  Explicitly requested with a verified verbatim quote.
                </p>
              </div>
            </div>
            <div className="flex items-start gap-2.5">
              <MessageSquareWarning className="h-4 w-4 text-status-unclear mt-0.5 shrink-0" />
              <div className="text-xs">
                <p className="font-semibold text-text-primary">Unclear</p>
                <p className="text-text-secondary">
                  Subjective, conditional, or conflicting wording flagged for clarity.
                </p>
              </div>
            </div>
            <div className="flex items-start gap-2.5">
              <HelpCircle className="h-4 w-4 text-status-missing mt-0.5 shrink-0" />
              <div className="text-xs">
                <p className="font-semibold text-text-primary">Missing</p>
                <p className="text-text-secondary">
                  Absent decisions kept strictly as &ldquo;To be confirmed&rdquo;.
                </p>
              </div>
            </div>
            <div className="border-t border-border-subtle pt-3">
              <button
                type="button"
                onClick={onOpenBenchmark}
                className="flex w-full items-center justify-between text-xs font-semibold text-accent-cyan hover:underline"
              >
                <span>Open 32-Case Benchmark Lab</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </Card>
        </section>
      </div>
    </div>
  );
}
