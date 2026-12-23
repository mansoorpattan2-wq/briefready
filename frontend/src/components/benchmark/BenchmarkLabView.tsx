import { useEffect, useState } from "react";
import {
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  FlaskConical,
  Loader2,
  RefreshCw,
} from "lucide-react";

import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";
import {
  fetchAgenticBenchmark,
  fetchBenchmark,
  getApiErrorMessage,
} from "@/services/api";
import type { AgenticBenchmarkReport, BenchmarkReport } from "@/types/api";

export function BenchmarkLabView() {
  const [report, setReport] = useState<BenchmarkReport | null>(null);
  const [agenticReport, setAgenticReport] = useState<AgenticBenchmarkReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const [det, ag] = await Promise.all([
        fetchBenchmark(),
        fetchAgenticBenchmark().catch(() => null),
      ]);
      setReport(det);
      setAgenticReport(ag);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  if (loading) {
    return (
      <Card className="p-10 flex items-center justify-center gap-3 text-sm text-text-secondary">
        <Loader2 className="h-5 w-5 animate-spin text-accent-cyan" />
        Running 32-case deterministic validator benchmark...
      </Card>
    );
  }

  if (error || !report) {
    return (
      <Card className="p-6 space-y-3 border-status-missing/35 bg-status-missing/5">
        <p className="text-sm font-semibold text-status-missing">
          Unable to load Benchmark Lab: {error}
        </p>
        <Button size="sm" variant="secondary" onClick={load}>
          <RefreshCw className="h-3.5 w-3.5" />
          Retry
        </Button>
      </Card>
    );
  }

  const m = report.metrics;
  const metricCards = [
    { label: "Evidence Validity Recall", pct: m.evidence_validity_recall_pct, count: m.evidence_validity_counts },
    { label: "Fabricated Quote Rejection", pct: m.unsupported_rejection_rate_pct, count: m.unsupported_rejection_counts },
    { label: "Negation Inversion Guard", pct: m.negation_guard_rate_pct, count: m.negation_guard_counts },
    { label: "Conditional Scope Guard", pct: m.conditional_guard_rate_pct, count: m.conditional_guard_counts },
    { label: "Contradiction Recall", pct: m.contradiction_recall_pct, count: m.contradiction_counts },
    { label: "Duplicate Deduplication", pct: m.duplicate_deduplication_rate_pct, count: m.duplicate_counts },
    { label: "TBC Timeline Guard", pct: m.tbc_timeline_enforcement_pct, count: m.tbc_timeline_counts },
    { label: "TBC Budget Guard", pct: m.tbc_budget_enforcement_pct, count: m.tbc_budget_counts },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <Badge variant="violet">
              <FlaskConical className="h-3 w-3" />
              Reproducible Evaluation Suite
            </Badge>
            <Badge variant="cyan">
              {report.cases_passed} / {report.total_cases} cases passed
            </Badge>
          </div>
          <h1 className="text-2xl font-extrabold text-text-primary">
            Benchmark Lab (32 Labelled Cases)
          </h1>
          <p className="text-sm text-text-secondary mt-1 max-w-3xl">
            Measures BriefReady&apos;s deterministic guardrails directly in real time.
            Distinct from live individual project analyses — zero fabricated ChatGPT or
            competitor numbers are shown here.
          </p>
        </div>

        <Button size="sm" variant="secondary" onClick={load}>
          <RefreshCw className="h-3.5 w-3.5" />
          Re-run Benchmark
        </Button>
      </div>

      {/* Metrics grid */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {metricCards.map((mc) => (
          <Card key={mc.label} className="p-4 space-y-1">
            <p className="text-[11px] font-medium text-text-secondary">{mc.label}</p>
            <p
              className={`text-2xl font-bold tabular-nums ${
                mc.pct === 100
                  ? "text-status-confirmed"
                  : mc.pct >= 80
                    ? "text-status-unclear"
                    : "text-status-missing"
              }`}
            >
              {mc.pct.toFixed(1)}%
            </p>
            <p className="font-mono text-[10px] text-text-secondary">{mc.count}</p>
          </Card>
        ))}
      </div>

      {/* Methodology & Baseline Protocol */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card className="p-5 space-y-2">
          <h2 className="text-sm font-bold text-text-primary flex items-center gap-2">
            <BarChart3 className="h-4 w-4 text-accent-cyan" />
            Evaluation Methodology
          </h2>
          <p className="text-xs leading-relaxed text-text-secondary">
            {report.methodology}
          </p>
        </Card>
        <Card className="p-5 space-y-2">
          <h2 className="text-sm font-bold text-text-primary">
            Live Baseline Comparison Protocol
          </h2>
          <p className="text-xs leading-relaxed text-text-secondary">
            {report.baseline_comparison_protocol}
          </p>
          <p className="text-[11px] italic text-text-secondary/80">
            {report.live_llm_comparison_note}
          </p>
        </Card>
      </div>

      {/* Category breakdown pills */}
      <div className="flex flex-wrap gap-2">
        {Object.entries(report.category_breakdown).map(([cat, count]) => (
          <Badge key={cat} variant="neutral">
            {cat.replace(/_/g, " ")}: {count}
          </Badge>
        ))}
      </div>

      {/* Separate Round 2 Agentic Benchmark Section */}
      {agenticReport && (
        <Card className="p-5 space-y-4 border-accent-violet/35">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-bold text-text-primary">
                Separate Agentic Workflow Benchmark (Round 2 Scenarios A–C + Negation)
              </h2>
              <p className="text-xs text-text-secondary mt-0.5">
                {agenticReport.dataset} · {agenticReport.methodology}
              </p>
            </div>
            <Badge variant="confirmed">
              {agenticReport.cases_passed} / {agenticReport.total_cases} passed
            </Badge>
          </div>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
            {agenticReport.cases.map((ac) => (
              <div
                key={ac.id}
                className="rounded-xl border border-border-subtle bg-bg-secondary/70 p-3 text-xs space-y-1"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono font-bold text-accent-violet">{ac.id}</span>
                  <Badge variant={ac.passed ? "confirmed" : "missing"}>
                    {ac.passed ? "PASS" : "FAIL"}
                  </Badge>
                </div>
                <p className="font-medium text-text-primary">{ac.name}</p>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Case-by-case results table */}
      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-bg-secondary border-b border-border-subtle text-text-secondary uppercase tracking-wider text-[10px]">
              <tr>
                <th className="px-4 py-3">Case</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Title</th>
                <th className="px-4 py-3">Checks</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-subtle/70">
              {report.cases.map((c) => (
                <tr key={c.id} className="hover:bg-bg-elevated/40">
                  <td className="px-4 py-2.5 font-mono font-semibold text-text-primary whitespace-nowrap">
                    {c.id}
                  </td>
                  <td className="px-4 py-2.5 capitalize whitespace-nowrap text-text-secondary">
                    {c.category.replace(/_/g, " ")}
                  </td>
                  <td className="px-4 py-2.5 font-medium text-text-primary">
                    {c.title}
                  </td>
                  <td className="px-4 py-2.5 font-mono whitespace-nowrap text-text-secondary">
                    {c.checks_passed}/{c.checks_total}
                  </td>
                  <td className="px-4 py-2.5 whitespace-nowrap">
                    {c.passed ? (
                      <Badge variant="confirmed">
                        <CheckCircle2 className="h-3 w-3" />
                        PASS
                      </Badge>
                    ) : (
                      <Badge variant="unclear">
                        <AlertTriangle className="h-3 w-3" />
                        PARTIAL
                      </Badge>
                    )}
                  </td>
                  <td className="px-4 py-2.5 text-text-secondary">
                    {c.notes.length > 0 ? c.notes.join("; ") : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
