import { useEffect, useState } from "react";
import {
  CheckCircle2,
  Database,
  Lock,
  Moon,
  ShieldCheck,
  Sun,
  Trash2,
} from "lucide-react";

import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";
import { fetchHealth } from "@/services/api";
import type { HealthResponse } from "@/types/api";

interface SettingsHelpViewProps {
  theme: "dark" | "light";
  onToggleTheme: () => void;
  projectCount: number;
  onClearAllProjects: () => void;
}

const DIFFERENTIATORS = [
  "Evidence-backed requirement extraction with exact character spans",
  "Source-to-requirement traceability inside the Evidence Explorer",
  "Three-state classification (Confirmed, Unclear, Missing)",
  "Automated rejection of fabricated or ellipsis-stitched quotes",
  "Semantic verification guarding negations and conditional/phase-2 scope",
  "Deterministic + AI contradiction detection preserving both quotes",
  "Contextual clarification questions with controlled re-analysis",
  "Scope protection separating explicit, TBC, optional, and out-of-scope",
  "Honest client review & approval workflow (never auto-approved)",
  "Reproducible 32-case Benchmark Lab with zero fabricated scores",
];

export function SettingsHelpView({
  theme,
  onToggleTheme,
  projectCount,
  onClearAllProjects,
}: SettingsHelpViewProps) {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [confirmClear, setConfirmClear] = useState(false);

  useEffect(() => {
    fetchHealth()
      .then(setHealth)
      .catch(() => setHealth(null));
  }, []);

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-extrabold text-text-primary">
          Settings, Privacy &amp; Help
        </h1>
        <p className="text-sm text-text-secondary mt-1">
          Transparent system status, data handling disclosures, and how BriefReady
          validates requirements.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* Live System Status */}
        <Card className="p-5 space-y-3">
          <h2 className="text-sm font-bold text-text-primary flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-accent-cyan" />
            Backend &amp; AI Provider Status
          </h2>
          {health ? (
            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-text-secondary">API Status</span>
                <Badge variant="confirmed">Online · v{health.version}</Badge>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-text-secondary">AI Provider Configured</span>
                <Badge variant={health.ai_configured ? "confirmed" : "missing"}>
                  {health.ai_configured ? "Configured (Server-side)" : "Not configured"}
                </Badge>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-text-secondary">Primary Model</span>
                <span className="font-mono text-text-primary">{health.model ?? "—"}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-text-secondary">Pipeline Stages</span>
                <span className="font-semibold text-text-primary">
                  {health.pipeline_stages ?? 9} stages
                </span>
              </div>
            </div>
          ) : (
            <p className="text-xs text-text-secondary">
              Checking backend health endpoint...
            </p>
          )}
        </Card>

        {/* Appearance & Storage */}
        <Card className="p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-text-primary">Appearance</h2>
              <p className="text-xs text-text-secondary">
                Switch between dark and light interface themes.
              </p>
            </div>
            <Button size="sm" variant="secondary" onClick={onToggleTheme}>
              {theme === "dark" ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
              {theme === "dark" ? "Light Mode" : "Dark Mode"}
            </Button>
          </div>

          <div className="border-t border-border-subtle pt-3 flex items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-text-primary flex items-center gap-1.5">
                <Database className="h-3.5 w-3.5 text-accent-teal" />
                Local Project History ({projectCount})
              </h3>
              <p className="text-xs text-text-secondary">
                Clear all locally saved briefs from this browser.
              </p>
            </div>
            {confirmClear ? (
              <div className="flex items-center gap-1.5">
                <Button
                  size="sm"
                  variant="danger"
                  onClick={() => {
                    onClearAllProjects();
                    setConfirmClear(false);
                  }}
                >
                  Confirm
                </Button>
                <Button size="sm" variant="ghost" onClick={() => setConfirmClear(false)}>
                  Cancel
                </Button>
              </div>
            ) : (
              <Button
                size="sm"
                variant="outline"
                disabled={projectCount === 0}
                onClick={() => setConfirmClear(true)}
              >
                <Trash2 className="h-3.5 w-3.5" />
                Clear Data
              </Button>
            )}
          </div>
        </Card>
      </div>

      {/* Privacy & Data Retention */}
      <Card className="p-5 space-y-2.5">
        <h2 className="text-sm font-bold text-text-primary flex items-center gap-2">
          <Lock className="h-4 w-4 text-accent-teal" />
          Privacy, Security &amp; AI Processing Flow
        </h2>
        <ul className="list-disc pl-5 space-y-1.5 text-xs leading-relaxed text-text-secondary">
          <li>
            <strong>Server-side secrets:</strong> Your Gemini API key lives strictly in
            server environment variables and is never sent to the browser.
          </li>
          <li>
            <strong>No cloud database:</strong> Saved briefs, client answers, and
            approval notes remain solely in your browser&apos;s <code>localStorage</code>.
          </li>
          <li>
            <strong>External AI processing:</strong> When you click Analyze Request,
            your project text is sent from the BriefReady backend to Google&apos;s Gemini
            API for structured extraction. Avoid submitting confidential secrets or
            sensitive personal data.
          </li>
          <li>
            <strong>Human review required:</strong> BriefReady is not hallucination-free
            or 100% accurate — deterministic validators reduce unsupported claims, and
            final scope decisions must be approved by humans.
          </li>
          <li>
            <strong>Language note:</strong> Current validation rules are optimized for
            English input. Multilingual support is planned for a future release.
          </li>
        </ul>
      </Card>

      {/* 10 Key Differentiators */}
      <Card className="p-5 space-y-3">
        <h2 className="text-sm font-bold text-text-primary">
          Why BriefReady? — 10 Evidence-Driven Safeguards
        </h2>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          {DIFFERENTIATORS.map((d) => (
            <div key={d} className="flex items-start gap-2 text-xs text-text-secondary">
              <CheckCircle2 className="h-3.5 w-3.5 text-status-confirmed mt-0.5 shrink-0" />
              <span>{d}</span>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
