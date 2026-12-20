import { Copy, HelpCircle } from "lucide-react";

import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";
import type { ClarificationQuestion } from "@/types/api";
import { copyToClipboard } from "@/utils/clipboard";
import { formatQuestionsAsText } from "@/utils/formatters";

interface QuestionsPanelProps {
  questions: ClarificationQuestion[];
  onSelectRelatedId?: (id: string) => void;
}

export function QuestionsPanel({
  questions,
  onSelectRelatedId,
}: QuestionsPanelProps) {
  const criticalCount = questions.filter((q) => q.priority === "critical").length;
  const importantCount = questions.filter((q) => q.priority === "important").length;
  const optionalCount = questions.filter((q) => q.priority === "optional").length;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="text-base font-bold text-text-primary">
            Prioritized Client Questions
          </h3>
          <Badge variant="critical">{criticalCount} Critical</Badge>
          <Badge variant="important">{importantCount} Important</Badge>
          <Badge variant="optional">{optionalCount} Optional</Badge>
        </div>

        <Button
          variant="secondary"
          size="sm"
          disabled={questions.length === 0}
          onClick={() =>
            copyToClipboard(formatQuestionsAsText(questions), "All questions")
          }
        >
          <Copy className="h-3.5 w-3.5" />
          Copy All Questions
        </Button>
      </div>

      {questions.length === 0 ? (
        <Card className="p-8 text-center">
          <HelpCircle className="h-8 w-8 mx-auto mb-2 text-text-secondary/60" />
          <p className="text-sm text-text-secondary">
            No clarification questions were generated for this request.
          </p>
        </Card>
      ) : (
        <div className="space-y-3">
          {questions.map((q) => (
            <Card key={q.id} className="p-4 sm:p-5">
              <div className="flex items-start justify-between gap-3">
                <div className="space-y-2 min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-[11px] font-semibold text-text-secondary">
                      {q.id}
                    </span>
                    <Badge variant={q.priority} className="uppercase">
                      {q.priority}
                    </Badge>
                    {q.related_requirement_id && (
                      <button
                        type="button"
                        onClick={() =>
                          onSelectRelatedId?.(q.related_requirement_id!)
                        }
                        className="rounded-md border border-border-subtle bg-bg-elevated px-2 py-0.5 font-mono text-[10px] font-medium text-accent-cyan hover:border-accent-cyan/50 transition-colors"
                      >
                        Ref: {q.related_requirement_id}
                      </button>
                    )}
                  </div>

                  <p className="text-sm sm:text-[15px] font-semibold text-text-primary leading-snug">
                    {q.question}
                  </p>

                  <p className="text-xs leading-relaxed text-text-secondary">
                    <span className="font-medium text-text-primary">Why ask: </span>
                    {q.reason}
                  </p>
                </div>

                <Button
                  variant="ghost"
                  size="sm"
                  className="shrink-0"
                  aria-label={`Copy question ${q.id}`}
                  onClick={() => copyToClipboard(q.question, `Question ${q.id}`)}
                >
                  <Copy className="h-3.5 w-3.5" />
                  <span className="hidden sm:inline">Copy</span>
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
