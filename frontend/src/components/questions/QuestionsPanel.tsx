import { useState } from "react";
import {
  CheckCircle2,
  Copy,
  HelpCircle,
  Pencil,
  Plus,
  RefreshCw,
  Trash2,
} from "lucide-react";

import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";
import type { ClarificationQuestion, Priority } from "@/types/api";
import { copyToClipboard } from "@/utils/clipboard";
import { formatQuestionsAsText } from "@/utils/formatters";

interface QuestionsPanelProps {
  questions: ClarificationQuestion[];
  onAddQuestion: (
    questionText: string,
    priority: Priority,
    reason: string
  ) => void;
  onUpdateQuestion: (
    id: string,
    patch: Partial<ClarificationQuestion>
  ) => void;
  onDeleteQuestion: (id: string) => void;
  onReanalyzeWithAnswers: () => Promise<void>;
  isReanalyzing: boolean;
  allowNonAnswerStatuses?: boolean;
  onSelectRelatedId?: (id: string) => void;
}

export function QuestionsPanel({
  questions,
  onAddQuestion,
  onUpdateQuestion,
  onDeleteQuestion,
  onReanalyzeWithAnswers,
  isReanalyzing,
  allowNonAnswerStatuses = false,
  onSelectRelatedId,
}: QuestionsPanelProps) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editDraft, setEditDraft] = useState("");
  const [newText, setNewText] = useState("");
  const [newPriority, setNewPriority] = useState<Priority>("important");
  const [newReason, setNewReason] = useState("");

  const answeredCount = questions.filter(
    (q) => q.status === "answered" && q.client_answer?.trim()
  ).length;
  const submittableCount = allowNonAnswerStatuses
    ? questions.filter(
        (q) =>
          (q.status === "answered" && Boolean(q.client_answer?.trim())) ||
          q.status === "unknown" ||
          q.status === "deferred" ||
          q.status === "skipped"
      ).length
    : answeredCount;
  const unresolvedCount = questions.filter(
    (q) => q.status !== "answered"
  ).length;
  const criticalCount = questions.filter((q) => q.priority === "critical").length;

  const handleAdd = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newText.trim()) return;
    onAddQuestion(newText, newPriority, newReason);
    setNewText("");
    setNewReason("");
  };

  return (
    <div className="space-y-5 animate-fade-in">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <h1 className="text-2xl font-extrabold text-text-primary">
            Client Clarification Questions
          </h1>
          <p className="text-sm text-text-secondary">
            Edit, add, remove, or record client answers — then re-run controlled
            re-analysis while preserving the original request.
          </p>
          <div className="flex flex-wrap items-center gap-2 pt-1">
            <Badge variant="critical">{criticalCount} Critical</Badge>
            <Badge variant="unclear">{unresolvedCount} Unresolved</Badge>
            <Badge variant="confirmed">{answeredCount} Answered</Badge>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            disabled={questions.length === 0}
            onClick={() =>
              copyToClipboard(formatQuestionsAsText(questions), "All questions")
            }
          >
            <Copy className="h-3.5 w-3.5" />
            Copy All
          </Button>
          <Button
            size="sm"
            loading={isReanalyzing}
            disabled={submittableCount === 0 || isReanalyzing}
            onClick={onReanalyzeWithAnswers}
          >
            <RefreshCw className="h-3.5 w-3.5" />
            {allowNonAnswerStatuses
              ? `Re-Analyze with Responses (${submittableCount})`
              : `Re-Analyze with Answers (${answeredCount})`}
          </Button>
        </div>
      </div>

      {questions.length === 0 ? (
        <Card className="p-8 text-center">
          <HelpCircle className="h-8 w-8 mx-auto mb-2 text-text-secondary/60" />
          <p className="text-sm text-text-secondary">
            No clarification questions recorded yet. Add one below if needed.
          </p>
        </Card>
      ) : (
        <div className="space-y-3">
          {questions.map((q) => {
            const isEditing = editingId === q.id;
            const isAnswered = q.status === "answered" && Boolean(q.client_answer?.trim());
            return (
              <Card
                key={q.id}
                className={`p-4 sm:p-5 space-y-3 ${
                  isAnswered ? "border-l-4 border-l-status-confirmed" : ""
                }`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0 flex-1 space-y-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-[11px] font-semibold text-text-secondary">
                        {q.id}
                      </span>
                      <Badge variant={q.priority} className="uppercase">
                        {q.priority}
                      </Badge>
                      <Badge
                        variant={
                          isAnswered
                            ? "confirmed"
                            : q.status === "deferred"
                              ? "violet"
                              : q.status === "unknown"
                                ? "missing"
                                : "neutral"
                        }
                      >
                        {isAnswered ? (
                          <>
                            <CheckCircle2 className="h-3 w-3" />
                            Answered
                          </>
                        ) : (
                          q.status.toUpperCase()
                        )}
                      </Badge>
                      {q.related_requirement_id && (
                        <button
                          type="button"
                          onClick={() => onSelectRelatedId?.(q.related_requirement_id!)}
                          className="rounded-md border border-border-subtle bg-bg-elevated px-2 py-0.5 font-mono text-[10px] font-medium text-accent-cyan hover:border-accent-cyan/50"
                        >
                          Ref: {q.related_requirement_id}
                        </button>
                      )}
                    </div>

                    {isEditing ? (
                      <div className="flex flex-col gap-2 sm:flex-row">
                        <input
                          type="text"
                          value={editDraft}
                          onChange={(e) => setEditDraft(e.target.value)}
                          aria-label={`Edit question ${q.id}`}
                          className="flex-1 rounded-xl border border-border-subtle bg-bg-secondary px-3 py-1.5 text-sm text-text-primary focus:border-accent-cyan/70 focus:outline-none"
                        />
                        <div className="flex gap-1.5">
                          <Button
                            size="sm"
                            onClick={() => {
                              if (editDraft.trim()) {
                                onUpdateQuestion(q.id, { question: editDraft.trim() });
                              }
                              setEditingId(null);
                            }}
                          >
                            Save
                          </Button>
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => setEditingId(null)}
                          >
                            Cancel
                          </Button>
                        </div>
                      </div>
                    ) : (
                      <p className="text-sm sm:text-[15px] font-semibold text-text-primary leading-snug">
                        {q.question}
                      </p>
                    )}

                    <p className="text-xs text-text-secondary">
                      <strong className="text-text-primary">Why ask:</strong> {q.reason}
                    </p>
                    <p className="text-xs text-text-secondary">
                      <strong className="text-status-unclear">Impact if unanswered:</strong>{" "}
                      {q.impact_if_unanswered}
                    </p>

                    {q.suggested_options.length > 0 && (
                      <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
                        <span className="text-[10px] font-semibold uppercase tracking-wide text-text-secondary">
                          Quick options:
                        </span>
                        {q.suggested_options.map((opt) => (
                          <button
                            key={opt}
                            type="button"
                            onClick={() =>
                              onUpdateQuestion(q.id, {
                                client_answer: opt,
                                status: "answered",
                              })
                            }
                            className="rounded-lg border border-border-subtle bg-bg-elevated/70 px-2.5 py-1 text-[11px] text-text-primary hover:border-accent-cyan/50 hover:text-accent-cyan transition-colors"
                          >
                            {opt}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="flex items-center gap-1 shrink-0">
                    <button
                      type="button"
                      aria-label={`Edit question ${q.id}`}
                      onClick={() => {
                        setEditingId(q.id);
                        setEditDraft(q.question);
                      }}
                      className="flex h-8 w-8 items-center justify-center rounded-lg text-text-secondary hover:text-text-primary hover:bg-bg-elevated"
                    >
                      <Pencil className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      aria-label={`Copy question ${q.id}`}
                      onClick={() => copyToClipboard(q.question, `Question ${q.id}`)}
                      className="flex h-8 w-8 items-center justify-center rounded-lg text-text-secondary hover:text-text-primary hover:bg-bg-elevated"
                    >
                      <Copy className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      aria-label={`Delete question ${q.id}`}
                      onClick={() => onDeleteQuestion(q.id)}
                      className="flex h-8 w-8 items-center justify-center rounded-lg text-text-secondary hover:text-status-missing hover:bg-status-missing/10"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>

                {/* Record client answer or mark Unknown / Deferred / Skipped */}
                <div className="flex flex-col gap-2 border-t border-border-subtle/70 pt-3 sm:flex-row sm:items-center">
                  <input
                    type="text"
                    value={q.client_answer ?? ""}
                    onChange={(e) =>
                      onUpdateQuestion(q.id, {
                        client_answer: e.target.value,
                        status: e.target.value.trim() ? "answered" : "open",
                      })
                    }
                    placeholder="Record client's answer here to unlock controlled re-analysis..."
                    aria-label={`Client answer for ${q.id}`}
                    className="flex-1 rounded-xl border border-border-subtle bg-bg-secondary px-3 py-2 text-xs text-text-primary placeholder:text-text-secondary/60 focus:border-accent-cyan/70 focus:outline-none"
                  />
                  <div className="flex flex-wrap gap-1.5">
                    <Button
                      variant={isAnswered ? "secondary" : "outline"}
                      size="sm"
                      onClick={() =>
                        onUpdateQuestion(q.id, {
                          status: isAnswered ? "open" : "answered",
                        })
                      }
                      disabled={!q.client_answer?.trim()}
                    >
                      {isAnswered ? "Re-open" : "Save Answer"}
                    </Button>
                    <Button
                      variant={q.status === "unknown" ? "danger" : "ghost"}
                      size="sm"
                      onClick={() =>
                        onUpdateQuestion(q.id, { status: "unknown" })
                      }
                    >
                      Unknown
                    </Button>
                    <Button
                      variant={q.status === "deferred" ? "secondary" : "ghost"}
                      size="sm"
                      onClick={() =>
                        onUpdateQuestion(q.id, { status: "deferred" })
                      }
                    >
                      Defer
                    </Button>
                    <Button
                      variant={q.status === "skipped" ? "secondary" : "ghost"}
                      size="sm"
                      onClick={() =>
                        onUpdateQuestion(q.id, { status: "skipped" })
                      }
                    >
                      Skip
                    </Button>
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      {/* Add new question */}
      <Card className="p-4">
        <h2 className="text-xs font-bold uppercase tracking-wider text-text-secondary mb-3">
          Add Custom Question
        </h2>
        <form onSubmit={handleAdd} className="grid grid-cols-1 gap-2.5 sm:grid-cols-12">
          <input
            type="text"
            value={newText}
            onChange={(e) => setNewText(e.target.value)}
            placeholder="What needs to be clarified with the client?"
            aria-label="New question text"
            className="sm:col-span-5 rounded-xl border border-border-subtle bg-bg-secondary px-3 py-2 text-sm text-text-primary placeholder:text-text-secondary/60 focus:border-accent-cyan/70 focus:outline-none"
          />
          <input
            type="text"
            value={newReason}
            onChange={(e) => setNewReason(e.target.value)}
            placeholder="Why ask?"
            aria-label="New question reason"
            className="sm:col-span-3 rounded-xl border border-border-subtle bg-bg-secondary px-3 py-2 text-sm text-text-primary placeholder:text-text-secondary/60 focus:border-accent-cyan/70 focus:outline-none"
          />
          <select
            value={newPriority}
            onChange={(e) => setNewPriority(e.target.value as Priority)}
            aria-label="New question priority"
            className="sm:col-span-2 rounded-xl border border-border-subtle bg-bg-secondary px-2.5 py-2 text-xs text-text-primary focus:border-accent-cyan/70 focus:outline-none"
          >
            <option value="critical">Critical</option>
            <option value="important">Important</option>
            <option value="optional">Optional</option>
          </select>
          <Button
            type="submit"
            variant="secondary"
            className="sm:col-span-2"
            disabled={!newText.trim()}
          >
            <Plus className="h-4 w-4" />
            Add
          </Button>
        </form>
      </Card>
    </div>
  );
}
