import { useEffect } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Sparkles, Eraser, FileText, AlertTriangle } from "lucide-react";
import { z } from "zod";

import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";

export const MIN_REQUEST_CHARS = 15;
export const MAX_REQUEST_CHARS = 12000;

const requestSchema = z.object({
  projectRequest: z
    .string()
    .refine((val) => val.trim().length > 0, {
      message: "Please paste a project request before analyzing.",
    })
    .refine((val) => val.trim().length >= MIN_REQUEST_CHARS, {
      message: `Please enter at least ${MIN_REQUEST_CHARS} characters for a meaningful analysis.`,
    })
    .refine((val) => val.length <= MAX_REQUEST_CHARS, {
      message: `Request exceeds the maximum length of ${MAX_REQUEST_CHARS.toLocaleString()} characters.`,
    }),
});

type RequestFormValues = z.infer<typeof requestSchema>;

interface RequestInputPanelProps {
  initialValue?: string;
  selectedExampleText?: string | null;
  onConsumeExample?: () => void;
  onLoadQuickExample: () => void;
  onSubmitRequest: (text: string) => Promise<void>;
  isLoading: boolean;
  errorMessage?: string | null;
}

export function RequestInputPanel({
  initialValue = "",
  selectedExampleText,
  onConsumeExample,
  onLoadQuickExample,
  onSubmitRequest,
  isLoading,
  errorMessage,
}: RequestInputPanelProps) {
  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors },
    clearErrors,
  } = useForm<RequestFormValues>({
    resolver: zodResolver(requestSchema),
    defaultValues: { projectRequest: initialValue },
    mode: "onSubmit",
  });

  const value = watch("projectRequest") ?? "";
  const charCount = value.length;
  const isNearLimit = charCount > MAX_REQUEST_CHARS * 0.85;
  const isOverLimit = charCount > MAX_REQUEST_CHARS;

  useEffect(() => {
    if (selectedExampleText !== null && selectedExampleText !== undefined) {
      setValue("projectRequest", selectedExampleText, { shouldValidate: true });
      clearErrors();
      onConsumeExample?.();
    }
  }, [selectedExampleText, setValue, clearErrors, onConsumeExample]);

  const onValidSubmit = async (data: RequestFormValues) => {
    await onSubmitRequest(data.projectRequest);
  };

  const handleClear = () => {
    setValue("projectRequest", "", { shouldValidate: false });
    clearErrors();
  };

  return (
    <Card className="p-4 sm:p-6 shadow-elevated">
      <form onSubmit={handleSubmit(onValidSubmit)} noValidate>
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <label
            htmlFor="project-request-input"
            className="text-sm font-semibold text-text-primary flex items-center gap-2"
          >
            <FileText className="h-4 w-4 text-accent-cyan" aria-hidden="true" />
            Original client project request
          </label>
          <div className="flex items-center gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={onLoadQuickExample}
              disabled={isLoading}
            >
              Example Request
            </Button>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={handleClear}
              disabled={isLoading || charCount === 0}
            >
              <Eraser className="h-3.5 w-3.5" />
              Clear
            </Button>
          </div>
        </div>

        <textarea
          id="project-request-input"
          rows={6}
          disabled={isLoading}
          placeholder="Paste your client's project request here. We'll identify what's confirmed, unclear, and still missing..."
          aria-invalid={Boolean(errors.projectRequest)}
          aria-describedby="request-input-meta request-input-error"
          className="w-full resize-y min-h-[152px] rounded-xl border border-border-subtle bg-bg-secondary/80 px-4 py-3.5 text-sm leading-relaxed text-text-primary placeholder:text-text-secondary/60 transition-colors focus:border-accent-cyan/70 focus:bg-bg-secondary focus:outline-none disabled:opacity-60"
          {...register("projectRequest")}
        />

        <div
          id="request-input-meta"
          className="mt-2.5 flex flex-wrap items-center justify-between gap-3"
        >
          <div className="flex flex-col gap-1">
            {errors.projectRequest ? (
              <p
                id="request-input-error"
                role="alert"
                className="text-xs font-medium text-status-missing flex items-center gap-1.5"
              >
                <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                {errors.projectRequest.message}
              </p>
            ) : (
              <span className="text-xs text-text-secondary">
                Your original wording is preserved verbatim — never altered during analysis.
              </span>
            )}
          </div>

          <div className="flex items-center gap-3 ml-auto">
            <span
              className={`text-xs tabular-nums ${
                isOverLimit
                  ? "text-status-missing font-semibold"
                  : isNearLimit
                    ? "text-status-unclear"
                    : "text-text-secondary"
              }`}
            >
              {charCount.toLocaleString()} / {MAX_REQUEST_CHARS.toLocaleString()} chars
            </span>

            <Button
              type="submit"
              size="lg"
              loading={isLoading}
              disabled={isLoading}
            >
              <Sparkles className="h-4 w-4" aria-hidden="true" />
              {isLoading ? "Analyzing..." : "Analyze Request"}
            </Button>
          </div>
        </div>

        {errorMessage && (
          <div
            role="alert"
            className="mt-4 flex items-start gap-2.5 rounded-xl border border-status-missing/35 bg-status-missing/10 px-4 py-3 text-sm text-status-missing"
          >
            <AlertTriangle className="h-4 w-4 mt-0.5 shrink-0" />
            <span>{errorMessage}</span>
          </div>
        )}
      </form>
    </Card>
  );
}
