import axios, { AxiosError } from "axios";

import type {
  AnalysisResponse,
  AnsweredQuestionInput,
  BenchmarkReport,
  ExampleRequestItem,
  HealthResponse,
  PdfExportPayload,
} from "@/types/api";
import { extractFilenameFromDisposition } from "@/utils/formatters";

const rawBaseUrl = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "";
export const API_BASE_URL = rawBaseUrl.trim().replace(/\/+$/, "");

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 70000,
  headers: {
    "Content-Type": "application/json",
  },
});

export function getApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const axErr = error as AxiosError<{ detail?: string }>;
    if (axErr.code === "ECONNABORTED") {
      return "The request timed out. Please try again.";
    }
    if (!axErr.response) {
      return "Unable to reach the BriefReady server. Make sure the backend is running.";
    }
    const detail = axErr.response.data?.detail;
    if (typeof detail === "string" && detail.trim()) {
      return detail;
    }
    return `Server error (${axErr.response.status}). Please try again.`;
  }
  if (error instanceof Error && error.message) {
    return error.message;
  }
  return "An unexpected error occurred. Please try again.";
}

export async function fetchHealth(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>("/api/health");
  return data;
}

export async function fetchExamples(): Promise<ExampleRequestItem[]> {
  const { data } = await apiClient.get<ExampleRequestItem[]>("/api/examples");
  return data;
}

export async function fetchBenchmark(): Promise<BenchmarkReport> {
  const { data } = await apiClient.get<BenchmarkReport>("/api/benchmark");
  return data;
}

export async function analyzeRequest(
  projectRequest: string
): Promise<AnalysisResponse> {
  const { data } = await apiClient.post<AnalysisResponse>("/api/analyze", {
    project_request: projectRequest,
  });
  return data;
}

export async function reanalyzeWithClarifications(
  originalRequest: string,
  answeredQuestions: AnsweredQuestionInput[],
  previousAnalysisId?: string
): Promise<AnalysisResponse> {
  const { data } = await apiClient.post<AnalysisResponse>(
    "/api/analyze/clarify",
    {
      original_request: originalRequest,
      answered_questions: answeredQuestions,
      previous_analysis_id: previousAnalysisId ?? null,
    }
  );
  return data;
}

function triggerDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export async function downloadBriefPdf(payload: PdfExportPayload): Promise<string> {
  const response = await apiClient.post<Blob>("/api/export/pdf", payload, {
    responseType: "blob",
  });
  const filename = extractFilenameFromDisposition(
    response.headers["content-disposition"] as string | undefined,
    "briefready-project-brief.pdf"
  );
  triggerDownload(new Blob([response.data], { type: "application/pdf" }), filename);
  return filename;
}

export async function downloadBriefJson(payload: PdfExportPayload): Promise<string> {
  const response = await apiClient.post<Blob>("/api/export/json", payload, {
    responseType: "blob",
  });
  const filename = extractFilenameFromDisposition(
    response.headers["content-disposition"] as string | undefined,
    "briefready-project-brief.json"
  );
  triggerDownload(new Blob([response.data], { type: "application/json" }), filename);
  return filename;
}
