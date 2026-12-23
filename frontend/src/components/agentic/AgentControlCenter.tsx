import { useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  Bot,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  FileSearch,
  MessageSquareText,
  Search,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";

import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";
import {
  APPROVAL_STATUS_TEXT,
  type AgenticRequirementResponse,
  type AgenticStatusResponse,
  type AgentRequirementItem,
} from "@/types/api";
import { cn } from "@/utils/cn";

type ReqFilter =
  | "ALL"
  | "CONFIRMED"
  | "INFERRED"
  | "UNCLEAR"
  | "CONDITIONAL"
  | "DEFERRED"
  | "UNSUPPORTED";

interface AgentControlCenterProps {
  agenticStatus: AgenticStatusResponse | null;
  agenticResult: AgenticRequirementResponse | null;
  isRunning?: boolean;
  onStartNewAnalysis: () => void;
  onOpenEvidence: () => void;
  onOpenQuestions: () => void;
  onOpenBrief: () => void;
}

function stateBadge(
  status: "waiting" | "running" | "completed" | "warning" | "failed"
) {
  if (status === "completed") return { label: "Completed", variant: "confirmed" as const };
  if (status === "warning") return { label: "Needs attention", variant: "unclear" as const };
  if (status === "failed") return { label: "Failed", variant: "missing" as const };
  if (status === "running") return { label: "Running", variant: "cyan" as const };
  return { label: "Waiting", variant: "neutral" as const };
}

export function AgentControlCenter({
  agenticStatus,
  agenticResult,
  isRunning = false,
  onStartNewAnalysis,
  onOpenEvidence,
  onOpenQuestions,
  onOpenBrief,
}: AgentControlCenterProps) {
  const [reqFilter, setReqFilter] = useState<ReqFilter>("ALL");
  const [query, setQuery] = useState("");
  const [selectedReq, setSelectedReq] = useState<AgentRequirementItem | null>(null);

  const traceByNode = new Map(
    (agenticResult?.agent_execution_trace ?? []).map((t) => [t.node, t])
  );
  const reqTrace = traceByNode.get("requirement_agent");
  const evTrace = traceByNode.get("evidence_validation");
  const clarTrace = traceByNode.get("clarification_agent");

  const resolveState = (
    nodeTrace: typeof reqTrace
  ): "waiting" | "running" | "completed" | "warning" | "failed" => {
    if (isRunning) return "running";
    if (!nodeTrace) return "waiting";
    if (nodeTrace.status === "failed") return "failed";
    if (nodeTrace.status === "warning" || nodeTrace.status === "retried") return "warning";
    return "completed";
  };

  const reqState = resolveState(reqTrace);
  const evState = resolveState(evTrace);
  const clarState = resolveState(clarTrace);
  const briefState: "waiting" | "running" | "completed" | "warning" =
    isRunning
      ? "running"
      : !agenticResult
        ? "waiting"
        : (agenticResult.contradictions.length > 0 || agenticResult.unresolved_information.length > 0)
          ? "warning"
          : "completed";

  const s = agenticResult?.summary ?? {};
  const vs = agenticResult?.verification_summary ?? {};

  // Build filterable Requirement Explorer list
  const combinedItems: Array<{ item: AgentRequirementItem; unsupported: boolean }> =
    agenticResult
      ? [
          ...agenticResult.requirements.map((item) => ({ item, unsupported: false })),
          ...agenticResult.rejected_requirements.map((item) => ({ item, unsupported: true })),
        ]
      : [];

  const filteredItems = combinedItems.filter(({ item, unsupported }) => {
    if (reqFilter === "UNSUPPORTED" && !unsupported) return false;
    if (reqFilter !== "ALL" && reqFilter !== "UNSUPPORTED") {
      if (unsupported || item.classification !== reqFilter) return false;
    }
    const q = query.trim().toLowerCase();
    if (!q) return true;
    return (
      item.id.toLowerCase().includes(q) ||
      item.requirement.toLowerCase().includes(q) ||
      (item.source_quote ?? "").toLowerCase().includes(q) ||
      item.category.toLowerCase().includes(q)
    );
  });

  const renderConnector = (active: boolean, fromColor: string, toColor: string) => (
    <div className="hidden xl:flex items-center justify-center w-8 shrink-0" aria-hidden="true">
      <div
        className={cn(
          "h-0.5 w-full rounded-full transition-colors",
          active ? "" : "bg-border-subtle"
        )}
        style={
          active
            ? { background: `linear-gradient(90deg, ${fromColor}, ${toColor})` }
            : undefined
        }
      />
      <ArrowRight
        className={cn(
          "h-4 w-4 -ml-2 shrink-0",
          active ? "text-accent-cyan" : "text-border-subtle"
        )}
      />
    </div>
  );

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="violet">
              <Bot className="h-3 w-3" />
              3-Agent LangGraph Orchestration
            </Badge>
            <Badge variant={agenticStatus?.enabled ? "confirmed" : "unclear"}>
              {agenticStatus?.enabled
                ? "Experimental Mode Active"
                : "Backend Flag Disabled (Safe Default)"}
            </Badge>
          </div>
          <h1 className="text-2xl font-extrabold text-text-primary">
            Agent Intelligence Control Center
          </h1>
          <p className="text-sm text-text-secondary">
            AI agents interpret. Deterministic validators verify. Humans approve. All
            states and timings below come strictly from actual backend execution traces.
          </p>
        </div>

        <Button size="sm" onClick={onStartNewAnalysis}>
          New Agentic Analysis
        </Button>
      </div>

      {!agenticStatus?.enabled && (
        <div className="flex items-start gap-2.5 rounded-xl border border-status-unclear/35 bg-status-unclear/10 px-4 py-3 text-xs text-text-primary">
          <ShieldAlert className="h-4 w-4 text-status-unclear mt-0.5 shrink-0" />
          <span>
            <strong>Production safety active:</strong> The backend flag{" "}
            <code>BRIEFREADY_AGENTIC_ENABLED</code> is currently <code>false</code>. To
            run live 3-agent LangGraph analyses locally, start the backend with{" "}
            <code>BRIEFREADY_AGENTIC_ENABLED=true</code>. Zero fake agent traces are
            shown while disabled.
          </span>
        </div>
      )}

      {/* Connected 4-Stage Pipeline Board (inspired by multi-agent control center aesthetic) */}
      <section aria-label="Agent execution pipeline" className="rounded-2xl border border-border-subtle bg-bg-secondary/70 p-4 sm:p-5">
        <div className="flex flex-col gap-3 xl:flex-row xl:items-stretch xl:gap-0">
          {/* Card 1: Requirement Agent */}
          <div className="flex-1 rounded-2xl border border-status-confirmed/35 bg-bg-card p-4 shadow-card space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-status-confirmed/15 text-status-confirmed">
                  <Bot className="h-4 w-4" />
                </span>
                <div>
                  <h2 className="text-xs font-bold uppercase tracking-wider text-status-confirmed">
                    Requirement Agent
                  </h2>
                  <p className="text-[11px] text-text-secondary">Extraction &amp; classification</p>
                </div>
              </div>
              <Badge variant={stateBadge(reqState).variant}>{stateBadge(reqState).label}</Badge>
            </div>

            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="rounded-lg bg-bg-secondary p-2.5">
                <span className="text-text-secondary text-[10px]">Extracted</span>
                <p className="text-lg font-bold text-text-primary tabular-nums">
                  {agenticResult ? (s.total_validated ?? 0) + (s.rejected_count ?? 0) : "—"}
                </p>
              </div>
              <div className="rounded-lg bg-bg-secondary p-2.5">
                <span className="text-text-secondary text-[10px]">Duration</span>
                <p className="text-sm font-semibold text-text-primary tabular-nums flex items-center gap-1 mt-1">
                  <Clock className="h-3 w-3 text-accent-cyan" />
                  {reqTrace ? `${Math.round(reqTrace.duration_ms)} ms` : "—"}
                </p>
              </div>
            </div>

            {agenticResult && (
              <div className="flex flex-wrap gap-1.5 text-[10px]">
                <Badge variant="confirmed">{s.confirmed_count ?? 0} conf</Badge>
                <Badge variant="neutral">{s.inferred_count ?? 0} inf</Badge>
                <Badge variant="unclear">{s.unclear_count ?? 0} uncl</Badge>
                <Badge variant="violet">{s.conditional_count ?? 0} cond</Badge>
                <Badge variant="neutral">{s.deferred_count ?? 0} def</Badge>
              </div>
            )}
          </div>

          {renderConnector(Boolean(agenticResult), "#32C98A", "#F5B84B")}

          {/* Card 2: Evidence Verification Agent */}
          <div className="flex-1 rounded-2xl border border-status-unclear/35 bg-bg-card p-4 shadow-card space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-status-unclear/15 text-status-unclear">
                  <ShieldCheck className="h-4 w-4" />
                </span>
                <div>
                  <h2 className="text-xs font-bold uppercase tracking-wider text-status-unclear">
                    Evidence Verifier
                  </h2>
                  <p className="text-[11px] text-text-secondary">Deterministic veto</p>
                </div>
              </div>
              <Badge variant={stateBadge(evState).variant}>{stateBadge(evState).label}</Badge>
            </div>

            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="rounded-lg bg-bg-secondary p-2.5">
                <span className="text-text-secondary text-[10px]">Verified</span>
                <p className="text-lg font-bold text-status-confirmed tabular-nums">
                  {agenticResult ? (s.total_validated ?? 0) : "—"}
                </p>
              </div>
              <div className="rounded-lg bg-bg-secondary p-2.5">
                <span className="text-text-secondary text-[10px]">Rejected</span>
                <p className="text-lg font-bold text-status-missing tabular-nums">
                  {agenticResult ? (vs.rejected_count ?? s.rejected_count ?? 0) : "—"}
                </p>
              </div>
            </div>

            {agenticResult && (
              <div className="flex items-center justify-between text-[11px] text-text-secondary">
                <span>
                  Downgraded: <strong className="text-text-primary">{vs.downgraded_count ?? 0}</strong> · Conflicts:{" "}
                  <strong className="text-status-missing">{vs.contradictions_count ?? 0}</strong>
                </span>
                {evTrace && <span className="tabular-nums">{evTrace.duration_ms.toFixed(1)} ms</span>}
              </div>
            )}
            <button
              type="button"
              onClick={onOpenEvidence}
              className="text-[11px] font-semibold text-accent-cyan hover:underline flex items-center gap-1"
            >
              Inspect Evidence <ArrowRight className="h-3 w-3" />
            </button>
          </div>

          {renderConnector(Boolean(agenticResult), "#F5B84B", "#36D6E7")}

          {/* Card 3: Clarification Agent */}
          <div className="flex-1 rounded-2xl border border-accent-cyan/35 bg-bg-card p-4 shadow-card space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent-cyan/15 text-accent-cyan">
                  <MessageSquareText className="h-4 w-4" />
                </span>
                <div>
                  <h2 className="text-xs font-bold uppercase tracking-wider text-accent-cyan">
                    Clarification Agent
                  </h2>
                  <p className="text-[11px] text-text-secondary">Contextual questions</p>
                </div>
              </div>
              <Badge variant={stateBadge(clarState).variant}>{stateBadge(clarState).label}</Badge>
            </div>

            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="rounded-lg bg-bg-secondary p-2.5">
                <span className="text-text-secondary text-[10px]">Generated</span>
                <p className="text-lg font-bold text-text-primary tabular-nums">
                  {agenticResult ? (s.questions_count ?? 0) : "—"}
                </p>
              </div>
              <div className="rounded-lg bg-bg-secondary p-2.5">
                <span className="text-text-secondary text-[10px]">Ambiguities</span>
                <p className="text-lg font-bold text-status-unclear tabular-nums">
                  {agenticResult ? agenticResult.ambiguities.length + (s.unresolved_count ?? 0) : "—"}
                </p>
              </div>
            </div>

            {agenticResult && (
              <div className="flex items-center justify-between text-[11px] text-text-secondary">
                <span className="truncate">Mode: {agenticResult.clarification_mode}</span>
                {clarTrace && <span className="tabular-nums">{Math.round(clarTrace.duration_ms)} ms</span>}
              </div>
            )}
            <button
              type="button"
              onClick={onOpenQuestions}
              className="text-[11px] font-semibold text-accent-cyan hover:underline flex items-center gap-1"
            >
              Open Questions <ArrowRight className="h-3 w-3" />
            </button>
          </div>

          {renderConnector(Boolean(agenticResult), "#36D6E7", "#8B7CFF")}

          {/* Card 4: Preliminary Brief / Human Review */}
          <div className="flex-1 rounded-2xl border border-accent-violet/35 bg-bg-card p-4 shadow-card space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent-violet/15 text-accent-violet">
                  <ClipboardCheck className="h-4 w-4" />
                </span>
                <div>
                  <h2 className="text-xs font-bold uppercase tracking-wider text-accent-violet">
                    Human Review Gate
                  </h2>
                  <p className="text-[11px] text-text-secondary">Preliminary brief</p>
                </div>
              </div>
              <Badge variant={stateBadge(briefState).variant}>{stateBadge(briefState).label}</Badge>
            </div>

            <div className="rounded-lg bg-bg-secondary p-2.5 text-xs space-y-1">
              <span className="text-[10px] text-text-secondary">Approval Status</span>
              <p className="font-semibold text-text-primary">
                {agenticResult
                  ? APPROVAL_STATUS_TEXT[agenticResult.approval_status]
                  : "Awaiting run"}
              </p>
            </div>

            <p className="text-[11px] text-text-secondary">
              PRELIMINARY / REQUIRES HUMAN REVIEW before development begins.
            </p>
            <button
              type="button"
              onClick={onOpenBrief}
              className="text-[11px] font-semibold text-accent-cyan hover:underline flex items-center gap-1"
            >
              Review Brief <ArrowRight className="h-3 w-3" />
            </button>
          </div>
        </div>
      </section>

      {/* Requirement Explorer */}
      {agenticResult ? (
        <section aria-labelledby="req-explorer-heading" className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 id="req-explorer-heading" className="text-base font-bold text-text-primary flex items-center gap-2">
              <FileSearch className="h-4 w-4 text-accent-cyan" />
              Requirement Explorer (Agentic Output)
            </h2>
            <div className="relative w-full sm:w-72">
              <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-text-secondary" />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search ID, text, quote, category..."
                aria-label="Search extracted requirements"
                className="w-full rounded-xl border border-border-subtle bg-bg-card pl-8 pr-3 py-1.5 text-xs text-text-primary focus:border-accent-cyan/70 focus:outline-none"
              />
            </div>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {(
              [
                "ALL",
                "CONFIRMED",
                "INFERRED",
                "UNCLEAR",
                "CONDITIONAL",
                "DEFERRED",
                "UNSUPPORTED",
              ] as ReqFilter[]
            ).map((f) => (
              <button
                key={f}
                type="button"
                onClick={() => setReqFilter(f)}
                className={cn(
                  "rounded-full border px-3 py-1 text-[11px] font-semibold transition-colors",
                  reqFilter === f
                    ? "bg-accent-cyan/15 text-accent-cyan border-accent-cyan/40"
                    : "bg-bg-card text-text-secondary border-border-subtle hover:text-text-primary"
                )}
              >
                {f}
              </button>
            ))}
          </div>

          {filteredItems.length === 0 ? (
            <Card className="p-6 text-center text-xs text-text-secondary">
              No requirements match the selected filter.
            </Card>
          ) : (
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {filteredItems.map(({ item, unsupported }) => (
                <Card
                  key={`${item.id}-${unsupported ? "rej" : "ok"}`}
                  onClick={() => setSelectedReq(selectedReq?.id === item.id ? null : item)}
                  className={cn(
                    "cursor-pointer p-4 space-y-2 border-l-4 transition-all hover:bg-bg-elevated/60",
                    unsupported
                      ? "border-l-status-missing bg-status-missing/5"
                      : item.classification === "CONFIRMED"
                        ? "border-l-status-confirmed"
                        : item.classification === "UNCLEAR"
                          ? "border-l-status-unclear"
                          : "border-l-accent-violet",
                    selectedReq?.id === item.id && "ring-2 ring-accent-cyan"
                  )}
                >
                  <div className="flex flex-wrap items-center justify-between gap-1.5">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="font-mono text-[11px] font-bold text-text-secondary">
                        {item.id}
                      </span>
                      <Badge
                        variant={
                          unsupported
                            ? "missing"
                            : item.classification === "CONFIRMED"
                              ? "confirmed"
                              : item.classification === "UNCLEAR"
                                ? "unclear"
                                : "violet"
                        }
                      >
                        {unsupported ? "UNSUPPORTED" : item.classification}
                      </Badge>
                    </div>
                    <span className="text-[10px] capitalize text-text-secondary">
                      {item.category.replace(/_/g, " ")}
                    </span>
                  </div>

                  <p className="text-sm font-semibold text-text-primary">{item.requirement}</p>
                  {item.source_quote && (
                    <blockquote className="rounded-lg bg-bg-secondary px-2.5 py-1.5 text-xs italic text-text-primary border border-border-subtle">
                      &ldquo;{item.source_quote}&rdquo;
                      {item.source_start !== null && item.source_start !== undefined && (
                        <span className="ml-2 font-mono text-[10px] not-italic text-text-secondary">
                          [{item.source_start}..{item.source_end}]
                        </span>
                      )}
                    </blockquote>
                  )}
                  <div className="flex items-center justify-between text-[11px] text-text-secondary">
                    <span className="flex items-center gap-1">
                      {unsupported ? (
                        <AlertCircle className="h-3 w-3 text-status-missing" />
                      ) : (
                        <CheckCircle2 className="h-3 w-3 text-status-confirmed" />
                      )}
                      {item.validation_status}
                    </span>
                    <span>{item.confidence_label.replace(/_/g, " ")}</span>
                  </div>
                  {item.validation_reason && (
                    <p className="text-[11px] text-status-unclear">{item.validation_reason}</p>
                  )}
                </Card>
              ))}
            </div>
          )}
        </section>
      ) : (
        <Card className="p-8 text-center space-y-2">
          <p className="text-sm font-semibold text-text-primary">
            No 3-agent LangGraph run yet for the current project
          </p>
          <p className="text-xs text-text-secondary max-w-lg mx-auto">
            Start a new project analysis with Experimental 3-Agent Mode enabled (when
            the backend feature flag is active) to inspect live node execution traces,
            requirement classifications, rejected evidence, and clarification results.
          </p>
        </Card>
      )}
    </div>
  );
}
