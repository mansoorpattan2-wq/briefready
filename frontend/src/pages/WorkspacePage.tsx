import { useCallback, useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { toast } from "sonner";

import { AnalysisWorkspace } from "@/components/analysis/AnalysisWorkspace";
import { Badge } from "@/components/common/Badge";
import { AnalysisLoadingState } from "@/components/request/AnalysisLoadingState";
import { ClassificationLegend } from "@/components/request/ClassificationLegend";
import { ExampleLibrary } from "@/components/request/ExampleLibrary";
import { RequestInputPanel } from "@/components/request/RequestInputPanel";
import {
  analyzeRequest,
  fetchExamples,
  getApiErrorMessage,
} from "@/services/api";
import type {
  AnalysisResponse,
  Deliverable,
  ExampleRequestItem,
  ProjectBrief,
} from "@/types/api";

const FALLBACK_QUICK_EXAMPLE =
  "Build a modern website for my clothing business quickly. It should have product details and allow customers to contact me.";

interface WorkspacePageProps {
  originalAnalysis: AnalysisResponse | null;
  editedBrief: ProjectBrief | null;
  deliverables: Deliverable[];
  hasUnsavedChanges: boolean;
  onSetNewAnalysis: (result: AnalysisResponse) => void;
  onUpdateBrief: (updater: (prev: ProjectBrief) => ProjectBrief) => void;
  onSaveBrief: () => void;
  onResetBrief: () => void;
  onToggleDeliverableCompleted: (id: string) => void;
  onToggleDeliverableStatus: (id: string) => void;
  onAddDeliverable: (
    name: string,
    description: string,
    status: "confirmed" | "suggested_tbc"
  ) => void;
  onRemoveDeliverable: (id: string) => void;
  onNewAnalysis: () => void;
}

export function WorkspacePage({
  originalAnalysis,
  editedBrief,
  deliverables,
  hasUnsavedChanges,
  onSetNewAnalysis,
  onUpdateBrief,
  onSaveBrief,
  onResetBrief,
  onToggleDeliverableCompleted,
  onToggleDeliverableStatus,
  onAddDeliverable,
  onRemoveDeliverable,
  onNewAnalysis,
}: WorkspacePageProps) {
  const [examples, setExamples] = useState<ExampleRequestItem[]>([]);
  const [selectedExampleText, setSelectedExampleText] = useState<string | null>(
    null
  );
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchExamples()
      .then((data) => {
        if (active) setExamples(data);
      })
      .catch(() => {
        // Silently ignore if backend isn't reachable yet; user can still paste or click Example Request
      });
    return () => {
      active = false;
    };
  }, []);

  const handleLoadQuickExample = useCallback(() => {
    const first = examples[0]?.request_text ?? FALLBACK_QUICK_EXAMPLE;
    setSelectedExampleText(first);
    setErrorMessage(null);
  }, [examples]);

  const handleSelectExample = useCallback((example: ExampleRequestItem) => {
    setSelectedExampleText(example.request_text);
    setErrorMessage(null);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, []);

  const handleConsumeExample = useCallback(() => {
    setSelectedExampleText(null);
  }, []);

  const handleSubmitRequest = useCallback(
    async (text: string) => {
      setIsLoading(true);
      setErrorMessage(null);
      try {
        const result = await analyzeRequest(text);
        onSetNewAnalysis(result);
        toast.success(
          `Analysis complete: ${result.summary.confirmed_count} confirmed, ${result.summary.unclear_count} unclear, ${result.summary.missing_count} missing`
        );
        window.scrollTo({ top: 0, behavior: "smooth" });
      } catch (err) {
        const msg = getApiErrorMessage(err);
        setErrorMessage(msg);
        toast.error(msg);
      } finally {
        setIsLoading(false);
      }
    },
    [onSetNewAnalysis]
  );

  // Active analysis workspace view
  if (originalAnalysis && editedBrief && !isLoading) {
    return (
      <main className="mx-auto w-full max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <AnalysisWorkspace
          analysis={originalAnalysis}
          editedBrief={editedBrief}
          deliverables={deliverables}
          hasUnsavedChanges={hasUnsavedChanges}
          onUpdateBrief={onUpdateBrief}
          onSaveBrief={onSaveBrief}
          onResetBrief={onResetBrief}
          onToggleDeliverableCompleted={onToggleDeliverableCompleted}
          onToggleDeliverableStatus={onToggleDeliverableStatus}
          onAddDeliverable={onAddDeliverable}
          onRemoveDeliverable={onRemoveDeliverable}
          onNewAnalysis={onNewAnalysis}
        />
      </main>
    );
  }

  // Landing / Input view
  return (
    <main className="hero-backdrop flex-1">
      <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 sm:py-12 lg:px-8 space-y-8">
        {/* Hero */}
        <section className="text-center space-y-4">
          <div className="flex justify-center">
            <Badge variant="cyan" className="px-3 py-1 text-xs">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              Evidence-verified requirements intelligence
            </Badge>
          </div>

          <h1 className="mx-auto max-w-3xl text-3xl font-extrabold tracking-tight text-text-primary sm:text-5xl sm:leading-[1.1]">
            Great projects start with clear requirements.
          </h1>

          <p className="mx-auto max-w-2xl text-sm sm:text-base leading-relaxed text-text-secondary">
            Turn vague client requests into structured project briefs, uncover missing
            details, and ask the right questions before development begins.
          </p>
        </section>

        {/* Main Input OR Loading */}
        {isLoading ? (
          <AnalysisLoadingState />
        ) : (
          <RequestInputPanel
            selectedExampleText={selectedExampleText}
            onConsumeExample={handleConsumeExample}
            onLoadQuickExample={handleLoadQuickExample}
            onSubmitRequest={handleSubmitRequest}
            isLoading={isLoading}
            errorMessage={errorMessage}
          />
        )}

        {/* Three-state classification legend */}
        <section aria-label="Three-state classification guide" className="space-y-2.5">
          <div className="flex items-center justify-between gap-2 text-xs text-text-secondary px-0.5">
            <span className="font-semibold text-text-primary">
              Three-state classification system
            </span>
            <span>Understand the request. Expose the gaps. Align before you build.</span>
          </div>
          <ClassificationLegend />
        </section>

        {/* Sample request library */}
        {!isLoading && (
          <ExampleLibrary
            examples={examples}
            onSelect={handleSelectExample}
            disabled={isLoading}
          />
        )}
      </div>
    </main>
  );
}
