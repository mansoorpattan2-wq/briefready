import { useState } from "react";
import {
  AlertCircle,
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  HelpCircle,
  Layers,
  Quote,
  ShieldCheck,
  ShieldX,
} from "lucide-react";

import { Badge } from "@/components/common/Badge";
import { Card } from "@/components/common/Card";
import { OriginalRequestViewer } from "@/components/evidence/OriginalRequestViewer";
import {
  type AnalysisResponse,
  EVIDENCE_LABEL_TEXT,
  type Requirement,
} from "@/types/api";
import { cn } from "@/utils/cn";

interface EvidenceExplorerProps {
  analysis: AnalysisResponse;
}

export function EvidenceExplorer({ analysis }: EvidenceExplorerProps) {
  const [activeId, setActiveId] = useState<string | null>(null);
  const [filter, setFilter] = useState<"all" | "confirmed" | "unclear" | "missing">("all");

  const allQuoteReqs: Requirement[] = [
    ...analysis.confirmed_requirements,
    ...analysis.unclear_requirements,
  ];
  const selectedReq = allQuoteReqs.find((r) => r.id === activeId) ?? null;

  const summary = analysis.summary;

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-text-primary">
            Evidence Explorer
          </h1>
          <p className="text-sm text-text-secondary mt-1">
            Full source-to-requirement traceability for{" "}
            <strong className="text-text-primary">{analysis.project_title}</strong>.
            Click any highlighted phrase or requirement to inspect its exact offset and
            semantic check.
          </p>
        </div>
        <Badge variant="violet">Model: {analysis.model_used}</Badge>
      </div>

      {/* Traceability Summary Bar */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 xl:grid-cols-7">
        {[
          { label: "Total Extracted", val: summary.total_extracted_count, tone: "text-text-primary" },
          { label: "Confirmed", val: summary.confirmed_count, tone: "text-status-confirmed" },
          { label: "Unclear", val: summary.unclear_count, tone: "text-status-unclear" },
          { label: "Missing", val: summary.missing_count, tone: "text-status-missing" },
          { label: "Contradictions", val: summary.contradictions_count, tone: summary.contradictions_count ? "text-status-missing" : "text-text-secondary" },
          { label: "Q Awaiting", val: summary.questions_awaiting_answers, tone: "text-status-unclear" },
          { label: "Rejected/Down.", val: summary.rejected_evidence_count + summary.downgraded_evidence_count, tone: "text-accent-violet" },
        ].map((item) => (
          <Card key={item.label} className="p-3.5">
            <p className="text-[11px] font-medium text-text-secondary">{item.label}</p>
            <p className={cn("text-xl font-bold tabular-nums mt-1", item.tone)}>
              {item.val}
            </p>
          </Card>
        ))}
      </div>

      {/* Immutable original request viewer */}
      <OriginalRequestViewer
        originalRequest={analysis.original_request}
        evidenceSpans={analysis.evidence_spans}
        activeRequirementId={activeId}
        onSelectRequirementId={setActiveId}
      />

      {/* Selected requirement inspector */}
      {selectedReq && (
        <Card className="p-4 border-accent-cyan/40 bg-accent-cyan/5">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-xs font-bold text-accent-cyan">
                {selectedReq.id}
              </span>
              <Badge
                variant={selectedReq.classification === "confirmed" ? "confirmed" : "unclear"}
              >
                {selectedReq.classification}
              </Badge>
              <Badge variant="neutral">
                {EVIDENCE_LABEL_TEXT[selectedReq.evidence_label] ?? selectedReq.evidence_label}
              </Badge>
              {selectedReq.polarity !== "affirmative" && (
                <Badge variant={selectedReq.polarity === "negated" ? "violet" : "unclear"}>
                  Polarity: {selectedReq.polarity}
                </Badge>
              )}
              {selectedReq.source_start !== null &&
                selectedReq.source_start !== undefined &&
                selectedReq.source_end !== null &&
                selectedReq.source_end !== undefined && (
                  <span className="font-mono text-[11px] text-text-secondary">
                    Offsets: [{selectedReq.source_start}..{selectedReq.source_end}]
                  </span>
                )}
            </div>
            <button
              type="button"
              onClick={() => setActiveId(null)}
              className="text-xs text-accent-cyan hover:underline"
            >
              Clear selection
            </button>
          </div>
          <p className="text-sm font-semibold text-text-primary mb-1.5">
            {selectedReq.requirement}
          </p>
          <p className="text-xs text-text-secondary">{selectedReq.explanation}</p>
          {selectedReq.semantic_note && (
            <p className="mt-1.5 text-xs text-accent-violet">
              <strong>Semantic check:</strong> {selectedReq.semantic_note}
            </p>
          )}
        </Card>
      )}

      {/* Contradictions Panel */}
      {analysis.contradictions.length > 0 && (
        <section className="space-y-3" aria-labelledby="conflicts-heading">
          <h2
            id="conflicts-heading"
            className="flex items-center gap-2 text-sm font-bold uppercase tracking-wider text-status-missing"
          >
            <AlertOctagon className="h-4 w-4" />
            Contradictions Detected ({analysis.contradictions.length})
          </h2>
          <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
            {analysis.contradictions.map((c) => (
              <Card
                key={c.id}
                className="p-4 border-l-4 border-l-status-missing bg-status-missing/5 space-y-2.5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-xs font-bold text-status-missing">
                    {c.id} · {c.topic}
                  </span>
                  <Badge variant="critical">Conflicting evidence</Badge>
                </div>
                <div className="space-y-1.5 text-xs">
                  <blockquote className="rounded-lg border border-status-missing/25 bg-bg-card px-2.5 py-1.5 italic">
                    <strong>Statement A:</strong> &ldquo;{c.statement_a}&rdquo;
                  </blockquote>
                  <blockquote className="rounded-lg border border-status-missing/25 bg-bg-card px-2.5 py-1.5 italic">
                    <strong>Statement B:</strong> &ldquo;{c.statement_b}&rdquo;
                  </blockquote>
                </div>
                <p className="text-xs text-text-secondary">{c.explanation}</p>
                <p className="text-xs font-medium text-accent-cyan">
                  Resolution question: {c.resolution_question}
                </p>
              </Card>
            ))}
          </div>
        </section>
      )}

      {/* Filter pills for evidence list */}
      <div className="flex flex-wrap items-center gap-2">
        {(
          [
            { id: "all", label: `All (${summary.total_extracted_count})` },
            { id: "confirmed", label: `Confirmed (${summary.confirmed_count})` },
            { id: "unclear", label: `Unclear (${summary.unclear_count})` },
            { id: "missing", label: `Missing (${summary.missing_count})` },
          ] as const
        ).map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setFilter(tab.id)}
            className={cn(
              "rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors border",
              filter === tab.id
                ? "bg-accent-cyan/15 text-accent-cyan border-accent-cyan/40"
                : "bg-bg-card text-text-secondary border-border-subtle hover:text-text-primary"
            )}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Requirement cards */}
      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
        {(filter === "all" || filter === "confirmed") &&
          analysis.confirmed_requirements.map((item) => (
            <Card
              key={item.id}
              onClick={() => setActiveId(activeId === item.id ? null : item.id)}
              className={cn(
                "cursor-pointer p-4 border-l-4 border-l-status-confirmed transition-all hover:bg-bg-elevated/60",
                activeId === item.id && "ring-2 ring-accent-cyan"
              )}
            >
              <div className="flex flex-wrap items-center justify-between gap-1.5 mb-1.5">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="font-mono text-[11px] font-semibold text-text-secondary">
                    {item.id}
                  </span>
                  <Badge variant="confirmed">
                    <CheckCircle2 className="h-3 w-3" />
                    Strong evidence
                  </Badge>
                  {item.polarity !== "affirmative" && (
                    <Badge variant="violet">{item.polarity}</Badge>
                  )}
                </div>
                <span className="text-[10px] capitalize text-text-secondary">
                  {item.category.replace(/_/g, " ")}
                </span>
              </div>
              <p className="text-sm font-semibold text-text-primary mb-2">
                {item.requirement}
              </p>
              <blockquote className="mb-2 flex items-start gap-1.5 rounded-lg bg-status-confirmed/10 border border-status-confirmed/20 px-2.5 py-1.5 text-xs italic">
                <Quote className="h-3 w-3 mt-0.5 shrink-0 text-status-confirmed" />
                <span>&ldquo;{item.source_phrase}&rdquo;</span>
              </blockquote>
              <p className="text-xs text-text-secondary">{item.explanation}</p>
            </Card>
          ))}

        {(filter === "all" || filter === "unclear") &&
          analysis.unclear_requirements.map((item) => (
            <Card
              key={item.id}
              onClick={() => setActiveId(activeId === item.id ? null : item.id)}
              className={cn(
                "cursor-pointer p-4 border-l-4 border-l-status-unclear transition-all hover:bg-bg-elevated/60",
                activeId === item.id && "ring-2 ring-accent-cyan"
              )}
            >
              <div className="flex flex-wrap items-center justify-between gap-1.5 mb-1.5">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="font-mono text-[11px] font-semibold text-text-secondary">
                    {item.id}
                  </span>
                  <Badge variant="unclear">
                    <AlertCircle className="h-3 w-3" />
                    Needs clarification
                  </Badge>
                  {item.polarity !== "affirmative" && (
                    <Badge variant={item.polarity === "negated" ? "violet" : "unclear"}>
                      {item.polarity}
                    </Badge>
                  )}
                </div>
                <span className="text-[10px] capitalize text-text-secondary">
                  {item.category.replace(/_/g, " ")}
                </span>
              </div>
              <p className="text-sm font-semibold text-text-primary mb-2">
                {item.requirement}
              </p>
              <blockquote className="mb-2 flex items-start gap-1.5 rounded-lg bg-status-unclear/10 border border-status-unclear/25 px-2.5 py-1.5 text-xs italic">
                <Quote className="h-3 w-3 mt-0.5 shrink-0 text-status-unclear" />
                <span>&ldquo;{item.source_phrase}&rdquo;</span>
              </blockquote>
              <p className="text-xs text-text-secondary">{item.explanation}</p>
              {item.semantic_note && (
                <p className="mt-1.5 text-[11px] text-accent-violet">
                  Guardrail: {item.semantic_note}
                </p>
              )}
            </Card>
          ))}

        {(filter === "all" || filter === "missing") &&
          analysis.missing_information.map((item) => (
            <Card key={item.id} className="p-4 border-l-4 border-l-status-missing">
              <div className="flex flex-wrap items-center justify-between gap-1.5 mb-1.5">
                <div className="flex items-center gap-1.5">
                  <span className="font-mono text-[11px] font-semibold text-text-secondary">
                    {item.id}
                  </span>
                  <Badge variant="missing">
                    <HelpCircle className="h-3 w-3" />
                    Insufficient information
                  </Badge>
                </div>
                <Badge variant={item.priority}>{item.priority}</Badge>
              </div>
              <p className="text-sm font-semibold text-text-primary mb-1">{item.field}</p>
              <p className="text-xs text-text-secondary">{item.reason}</p>
            </Card>
          ))}
      </div>

      {/* Rejected / Downgraded Audit Log */}
      <Card className="p-5 space-y-3">
        <div className="flex items-center gap-2">
          <ShieldX className="h-4 w-4 text-accent-violet" />
          <h2 className="text-sm font-bold text-text-primary">
            Rejected &amp; Downgraded Evidence Log ({analysis.rejected_evidence.length})
          </h2>
        </div>
        {analysis.rejected_evidence.length === 0 ? (
          <p className="text-xs text-text-secondary flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-status-confirmed" />
            All extracted quotes passed verbatim and semantic verification checks with zero rejections.
          </p>
        ) : (
          <ul className="space-y-2">
            {analysis.rejected_evidence.map((rec, idx) => (
              <li
                key={idx}
                className="rounded-xl border border-status-unclear/25 bg-status-unclear/5 p-3 text-xs space-y-1"
              >
                <div className="flex items-center gap-2">
                  <Badge variant={rec.action === "rejected" ? "missing" : "unclear"}>
                    {rec.action}
                  </Badge>
                  <span className="font-semibold text-text-primary">{rec.item_text}</span>
                </div>
                {rec.attempted_quote && (
                  <p className="italic text-text-secondary">
                    Attempted quote: &ldquo;{rec.attempted_quote}&rdquo;
                  </p>
                )}
                <p className="text-text-secondary">{rec.reason}</p>
              </li>
            ))}
          </ul>
        )}
      </Card>

      {/* 9-Stage Pipeline Trace */}
      {analysis.pipeline_stages.length > 0 && (
        <Card className="p-5 space-y-3">
          <div className="flex items-center gap-2">
            <Layers className="h-4 w-4 text-accent-cyan" />
            <h2 className="text-sm font-bold text-text-primary">
              9-Stage Analysis Pipeline Trace
            </h2>
          </div>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {analysis.pipeline_stages.map((st) => (
              <div
                key={st.stage}
                className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3 text-xs space-y-1"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-[10px] font-bold text-accent-cyan">
                    STAGE {st.stage}
                  </span>
                  {st.status === "warning" ? (
                    <AlertTriangle className="h-3.5 w-3.5 text-status-unclear" />
                  ) : (
                    <CheckCircle2 className="h-3.5 w-3.5 text-status-confirmed" />
                  )}
                </div>
                <p className="font-semibold text-text-primary">{st.name}</p>
                <p className="text-text-secondary leading-relaxed">{st.detail}</p>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
