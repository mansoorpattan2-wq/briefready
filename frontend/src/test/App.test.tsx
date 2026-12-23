import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import App from "@/App";
import * as api from "@/services/api";
import {
  mockBenchmarkReport,
  mockClothingAnalysis,
  mockExamples,
} from "@/test/fixtures";
import { clearAllProjects } from "@/utils/projectStore";

vi.mock("@/services/api", async () => {
  const actual = await vi.importActual<typeof import("@/services/api")>(
    "@/services/api"
  );
  return {
    ...actual,
    fetchExamples: vi.fn(),
    fetchBenchmark: vi.fn(),
    fetchHealth: vi.fn(),
    analyzeRequest: vi.fn(),
    reanalyzeWithClarifications: vi.fn(),
    downloadBriefPdf: vi.fn(),
    downloadBriefJson: vi.fn(),
  };
});

describe("BriefReady 2.0 App", () => {
  beforeEach(() => {
    clearAllProjects();
    vi.clearAllMocks();
    vi.mocked(api.fetchExamples).mockResolvedValue(mockExamples);
    vi.mocked(api.fetchBenchmark).mockResolvedValue(mockBenchmarkReport);
    vi.mocked(api.fetchHealth).mockResolvedValue({
      status: "ok",
      service: "BriefReady API",
      version: "2.0.0",
      environment: "test",
      ai_configured: true,
      model: "gemini-3.5-flash-lite",
      pipeline_stages: 9,
    });
  });

  it("renders dashboard with zero fake metrics and 9-section sidebar", async () => {
    render(<App />);
    expect(
      screen.getByRole("heading", {
        name: /great projects start with clear requirements/i,
      })
    ).toBeInTheDocument();
    expect(screen.getByText("Saved Projects")).toBeInTheDocument();
    expect(screen.getByText("No analyzed projects yet")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /evidence explorer/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Benchmark Lab" })).toBeInTheDocument();
  });

  it("validates empty and short requests on New Analysis", async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getAllByRole("button", { name: /new analysis/i })[0]);
    await user.click(screen.getByRole("button", { name: /analyze request/i }));
    expect(await screen.findByText(/please paste a project request/i)).toBeInTheDocument();

    const textarea = screen.getByPlaceholderText(/paste your client's project/i);
    await user.type(textarea, "Short text");
    await user.click(screen.getByRole("button", { name: /analyze request/i }));
    expect(await screen.findByText(/at least 15 characters/i)).toBeInTheDocument();
  });

  it("runs analysis, opens Evidence Explorer with conflicts & rejected log, and saves to History", async () => {
    const user = userEvent.setup();
    vi.mocked(api.analyzeRequest).mockResolvedValue(mockClothingAnalysis);
    render(<App />);

    await user.click(screen.getAllByRole("button", { name: /new analysis/i })[0]);
    await waitFor(() => {
      expect(screen.getByText("Clothing Business Website")).toBeInTheDocument();
    });
    await user.click(screen.getByText("Clothing Business Website"));
    await user.click(screen.getByRole("button", { name: /analyze request/i }));

    expect(
      await screen.findByRole("heading", { name: "Evidence Explorer" })
    ).toBeInTheDocument();
    expect(screen.getByText("CONF-01")).toBeInTheDocument();
    expect(screen.getByText(/contradictions detected/i)).toBeInTheDocument();
    expect(screen.getByText(/rejected & downgraded evidence log/i)).toBeInTheDocument();

    // Check Project History stores real analyzed project
    await user.click(screen.getByRole("button", { name: /project history/i }));
    expect(
      await screen.findByRole("heading", { name: "Clothing Business Website" })
    ).toBeInTheDocument();
  });

  it("supports question answering, scope protection, and guarded client approval workflow", async () => {
    const user = userEvent.setup();
    vi.mocked(api.analyzeRequest).mockResolvedValue(mockClothingAnalysis);
    render(<App />);

    await user.click(screen.getAllByRole("button", { name: /new analysis/i })[0]);
    const textarea = screen.getByPlaceholderText(/paste your client's project/i);
    await user.type(textarea, mockClothingAnalysis.original_request);
    await user.click(screen.getByRole("button", { name: /analyze request/i }));
    await screen.findByRole("heading", { name: "Evidence Explorer" });

    // Answer a question via quick option
    await user.click(screen.getByRole("button", { name: /client questions/i }));
    await user.click(screen.getByRole("button", { name: "Within 2 weeks" }));
    expect(
      screen.getByRole("button", { name: /re-analyze with answers \(1\)/i })
    ).toBeEnabled();

    // Check Deliverables & Scope Protection
    await user.click(screen.getByRole("button", { name: /deliverables & scope/i }));
    expect(screen.getByText(/scope protection summary/i)).toBeInTheDocument();
    expect(screen.getByText("Optional Recommendations")).toBeInTheDocument();

    // Approval guardrail: button disabled until reviewer name AND confirmation checkbox
    await user.click(screen.getByRole("button", { name: /project brief/i }));
    const approveBtn = screen.getByRole("button", { name: /record client approval/i });
    expect(approveBtn).toBeDisabled();
    await user.type(screen.getByLabelText(/reviewer or client name/i), "Asha Rao");
    expect(approveBtn).toBeDisabled();
    await user.click(screen.getByRole("checkbox", { name: /i confirm the client reviewed/i }));
    expect(approveBtn).toBeEnabled();
    await user.click(approveBtn);
    expect(await screen.findByText(/recorded as approved by/i)).toBeInTheDocument();
  }, 15000);

  it("loads real Benchmark Lab metrics from API", async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole("button", { name: "Benchmark Lab" }));
    expect(
      await screen.findByRole("heading", { name: /benchmark lab \(32 labelled cases\)/i })
    ).toBeInTheDocument();
    expect(screen.getByText("31 / 32 cases passed")).toBeInTheDocument();
    expect(screen.getByText("83.3%")).toBeInTheDocument();
  });
});
