import {
  ArrowRight,
  GitBranch,
  Layers,
  Lock,
  Sparkles,
} from "lucide-react";
import { Link } from "react-router-dom";

import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";

export function AboutPage() {
  return (
    <main className="mx-auto max-w-5xl px-4 py-12 sm:px-6 lg:px-8 space-y-10">
      <section className="space-y-4">
        <Badge variant="violet">About BriefReady</Badge>
        <h1 className="text-3xl sm:text-4xl font-extrabold text-text-primary">
          From vague requests to development-ready briefs.
        </h1>
        <p className="max-w-2xl text-sm sm:text-base leading-relaxed text-text-secondary">
          Built for freelancers, small engineering teams, startup founders, and
          independent developers who receive informal project requests every day.
          BriefReady reduces rework by surfacing assumptions and gaps before a single
          line of code is written.
        </p>
      </section>

      <section className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <Card className="p-6 space-y-2.5">
          <div className="flex items-center gap-2 text-accent-cyan font-bold text-sm">
            <Sparkles className="h-4 w-4" />
            Core Principle
          </div>
          <p className="text-sm leading-relaxed text-text-secondary">
            BriefReady never confuses AI-generated assumptions with client-confirmed
            requirements. Every unresolved field stays visibly labeled{" "}
            <strong className="text-text-primary">&ldquo;To be confirmed&rdquo;</strong>{" "}
            until a human approves it.
          </p>
        </Card>

        <Card className="p-6 space-y-2.5">
          <div className="flex items-center gap-2 text-accent-teal font-bold text-sm">
            <Lock className="h-4 w-4" />
            Privacy &amp; Simplicity
          </div>
          <p className="text-sm leading-relaxed text-text-secondary">
            No sign-in, no user tracking, and no cloud database required for the MVP.
            Your working brief lives in your current browser session, and the Gemini API
            key stays strictly on the backend server.
          </p>
        </Card>

        <Card className="p-6 space-y-2.5">
          <div className="flex items-center gap-2 text-accent-violet font-bold text-sm">
            <Layers className="h-4 w-4" />
            Technology Stack
          </div>
          <p className="text-sm leading-relaxed text-text-secondary">
            React, TypeScript, Vite, Tailwind CSS, FastAPI, Pydantic, official Google
            Gen AI Python SDK, deterministic Python evidence validators, and ReportLab
            multi-page PDF generation.
          </p>
        </Card>

        <Card className="p-6 space-y-2.5">
          <div className="flex items-center gap-2 text-status-unclear font-bold text-sm">
            <GitBranch className="h-4 w-4" />
            Planned Evolution (Roadmap)
          </div>
          <ul className="space-y-1 text-xs leading-relaxed text-text-secondary list-disc pl-4">
            <li>Advanced evidence traceability and contradiction detection</li>
            <li>Project-type-aware clarification and dependency trees</li>
            <li>Scope diffing &amp; change detection across revised requests</li>
          </ul>
          <p className="text-[11px] italic text-text-secondary/80">
            Note: The roadmap items above are planned future enhancements and are not
            included in the current MVP.
          </p>
        </Card>
      </section>

      <div className="flex flex-wrap items-center gap-3">
        <Link to="/">
          <Button>
            Launch Workspace
            <ArrowRight className="h-4 w-4" />
          </Button>
        </Link>
        <Link to="/how-it-works">
          <Button variant="secondary">See How It Works</Button>
        </Link>
      </div>
    </main>
  );
}
