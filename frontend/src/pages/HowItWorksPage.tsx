import {
  CheckCircle2,
  ClipboardCheck,
  FileDown,
  FileSearch,
  HelpCircle,
  ShieldCheck,
  AlertCircle,
  ArrowRight,
} from "lucide-react";
import { Link } from "react-router-dom";

import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";

const pipeline = [
  {
    step: "01",
    title: "Paste the raw client request",
    description:
      "Drop in an informal email, WhatsApp message, or Slack note exactly as you received it. BriefReady keeps your original wording immutable.",
    icon: FileSearch,
  },
  {
    step: "02",
    title: "Structured AI extraction",
    description:
      "Google Gemini analyzes the request using a strict JSON schema, separating explicit statements, ambiguous terms, and relevant missing decisions.",
    icon: AlertCircle,
  },
  {
    step: "03",
    title: "Deterministic evidence validation",
    description:
      "A Python validator checks every quoted phrase against the original input. Fabricated quotes or unsupported assumptions are rejected automatically.",
    icon: ShieldCheck,
  },
  {
    step: "04",
    title: "Clarify, edit & export",
    description:
      "Copy prioritized client questions, track explicitly requested vs. suggested deliverables, edit your grounded brief, and download a formatted PDF.",
    icon: FileDown,
  },
];

export function HowItWorksPage() {
  return (
    <main className="mx-auto max-w-5xl px-4 py-12 sm:px-6 lg:px-8 space-y-12">
      <section className="space-y-4">
        <Badge variant="cyan">How BriefReady Works</Badge>
        <h1 className="text-3xl sm:text-4xl font-extrabold text-text-primary">
          AI extraction backed by deterministic truth checks.
        </h1>
        <p className="max-w-2xl text-sm sm:text-base leading-relaxed text-text-secondary">
          Most AI summarizers quietly fill in missing details with confident guesses.
          BriefReady does the opposite: it separates verified facts from ambiguity and
          refuses to present suggestions as client-confirmed requirements.
        </p>
      </section>

      <section className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {pipeline.map((item) => {
          const Icon = item.icon;
          return (
            <Card key={item.step} className="p-6 space-y-3">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs font-bold text-accent-cyan">
                  STEP {item.step}
                </span>
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-accent-cyan/10 border border-accent-cyan/25 text-accent-cyan">
                  <Icon className="h-4 w-4" aria-hidden="true" />
                </span>
              </div>
              <h2 className="text-lg font-bold text-text-primary">{item.title}</h2>
              <p className="text-sm leading-relaxed text-text-secondary">
                {item.description}
              </p>
            </Card>
          );
        })}
      </section>

      <section className="space-y-4">
        <h2 className="text-xl font-bold text-text-primary">
          The Three-State Classification Rule
        </h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <Card className="p-5 border-t-4 border-t-status-confirmed space-y-2">
            <div className="flex items-center gap-2 text-status-confirmed font-bold text-sm">
              <CheckCircle2 className="h-4 w-4" />
              Confirmed
            </div>
            <p className="text-xs leading-relaxed text-text-secondary">
              Explicitly stated in the original request. Every confirmed item must carry
              a verbatim quote verified by the backend evidence validator.
            </p>
          </Card>

          <Card className="p-5 border-t-4 border-t-status-unclear space-y-2">
            <div className="flex items-center gap-2 text-status-unclear font-bold text-sm">
              <AlertCircle className="h-4 w-4" />
              Unclear
            </div>
            <p className="text-xs leading-relaxed text-text-secondary">
              Mentioned without measurable criteria — like &ldquo;modern&rdquo;,
              &ldquo;quickly&rdquo;, &ldquo;user-friendly&rdquo;, or
              &ldquo;secure&rdquo;. Flagged with what needs clarification.
            </p>
          </Card>

          <Card className="p-5 border-t-4 border-t-status-missing space-y-2">
            <div className="flex items-center gap-2 text-status-missing font-bold text-sm">
              <HelpCircle className="h-4 w-4" />
              Missing
            </div>
            <p className="text-xs leading-relaxed text-text-secondary">
              Absent from the request but needed to scope, price, or schedule work
              safely. Never fabricates a source quote and marks fields as &ldquo;To be
              confirmed&rdquo;.
            </p>
          </Card>
        </div>
      </section>

      <Card className="p-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-1">
          <h3 className="text-base font-bold text-text-primary flex items-center gap-2">
            <ClipboardCheck className="h-4 w-4 text-accent-teal" />
            Ready to test with a real client request?
          </h3>
          <p className="text-xs text-text-secondary">
            No account or sign-in required. Try one of 7 built-in sample scenarios or
            paste your own.
          </p>
        </div>
        <Link to="/">
          <Button>
            Open Workspace
            <ArrowRight className="h-4 w-4" />
          </Button>
        </Link>
      </Card>
    </main>
  );
}
