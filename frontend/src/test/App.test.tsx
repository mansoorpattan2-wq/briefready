import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import App from "@/App";
import * as api from "@/services/api";
import { mockClothingAnalysis, mockExamples } from "@/test/fixtures";
import { clearSession } from "@/utils/storage";

vi.mock("@/services/api", async () => {
  const actual = await vi.importActual<typeof import("@/services/api")>(
    "@/services/api"
  );
  return {
    ...actual,
    fetchExamples: vi.fn(),
    analyzeRequest: vi.fn(),
    downloadBriefPdf: vi.fn(),
  };
});

describe("BriefReady App", () => {
  beforeEach(() => {
    clearSession();
    vi.clearAllMocks();
    vi.mocked(api.fetchExamples).mockResolvedValue(mockExamples);
  });

  it("renders hero heading, input area, and classification legend", async () => {
    render(<App />);
    expect(
      screen.getByRole("heading", {
        name: /great projects start with clear requirements/i,
      })
    ).toBeInTheDocument();
    expect(
      screen.getByPlaceholderText(/paste your client's project request/i)
    ).toBeInTheDocument();
    expect(screen.getByText("Confirmed")).toBeInTheDocument();
    expect(screen.getByText("Unclear")).toBeInTheDocument();
    expect(screen.getByText("Missing")).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("Clothing Business Website")).toBeInTheDocument();
    });
  });

  it("validates empty and short requests before submitting", async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole("button", { name: /analyze request/i }));
    expect(
      await screen.findByText(/please paste a project request/i)
    ).toBeInTheDocument();
    expect(api.analyzeRequest).not.toHaveBeenCalled();

    const textarea = screen.getByPlaceholderText(/paste your client's project/i);
    await user.type(textarea, "Short text");
    await user.click(screen.getByRole("button", { name: /analyze request/i }));
    expect(
      await screen.findByText(/at least 15 characters/i)
    ).toBeInTheDocument();
  });

  it("populates input from example library and analyzes successfully", async () => {
    const user = userEvent.setup();
    let resolveAnalyze!: (value: typeof mockClothingAnalysis) => void;
    vi.mocked(api.analyzeRequest).mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveAnalyze = resolve;
        })
    );

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Clothing Business Website")).toBeInTheDocument();
    });
    await user.click(screen.getByText("Clothing Business Website"));

    const textarea = screen.getByPlaceholderText(/paste your client's project/i);
    expect(textarea).toHaveValue(mockExamples[0].request_text);

    await user.click(screen.getByRole("button", { name: /analyze request/i }));
    // Loading state visible
    expect(
      await screen.findByText(/analyzing project requirements/i)
    ).toBeInTheDocument();

    resolveAnalyze(mockClothingAnalysis);

    // Results screen rendered with three separated categories
    expect(
      await screen.findByRole("heading", { name: "Clothing Business Website" })
    ).toBeInTheDocument();
    expect(screen.getByText("CONF-01")).toBeInTheDocument();
    expect(screen.getByText("UNCL-01")).toBeInTheDocument();
    expect(screen.getByText("MISS-01")).toBeInTheDocument();
  });

  it("displays API error cleanly when analysis fails", async () => {
    const user = userEvent.setup();
    vi.mocked(api.analyzeRequest).mockRejectedValue(
      new Error("AI provider rate limit reached.")
    );

    render(<App />);
    const textarea = screen.getByPlaceholderText(/paste your client's project/i);
    await user.type(
      textarea,
      "Build a dashboard to track monthly regional sales clearly."
    );
    await user.click(screen.getByRole("button", { name: /analyze request/i }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(/ai provider rate limit reached/i);
  });

  it("supports brief editing, checklist toggling, and clipboard actions", async () => {
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText },
      configurable: true,
    });
    Object.defineProperty(window, "isSecureContext", {
      value: true,
      configurable: true,
    });

    vi.mocked(api.analyzeRequest).mockResolvedValue(mockClothingAnalysis);
    render(<App />);

    const textarea = screen.getByPlaceholderText(/paste your client's project/i);
    await user.type(textarea, mockClothingAnalysis.original_request);
    await user.click(screen.getByRole("button", { name: /analyze request/i }));

    expect(
      await screen.findByRole("heading", { name: "Clothing Business Website" })
    ).toBeInTheDocument();

    // Checklist interaction
    await user.click(screen.getByRole("tab", { name: /deliverables/i }));
    const checkbox = screen.getByRole("checkbox", {
      name: /mark "clothing business website" as complete/i,
    });
    expect(checkbox).toHaveAttribute("aria-checked", "false");
    await user.click(checkbox);
    expect(checkbox).toHaveAttribute("aria-checked", "true");

    // Questions clipboard copy
    await user.click(screen.getByRole("tab", { name: /client questions/i }));
    await user.click(screen.getByRole("button", { name: /copy all questions/i }));
    await waitFor(() => {
      expect(writeText).toHaveBeenCalled();
    });
    expect(writeText.mock.calls[0][0]).toContain("What exact deadline");

    // Editable brief update
    await user.click(screen.getByRole("tab", { name: /editable brief/i }));
    const titleInput = screen.getByLabelText(/project title/i);
    await user.clear(titleInput);
    await user.type(titleInput, "Updated Boutique Site");
    expect(
      screen.getByRole("heading", { name: "Updated Boutique Site" })
    ).toBeInTheDocument();

    // Reset reverts to original generated title
    await user.click(
      screen.getByRole("button", { name: /reset to generated/i })
    );
    expect(
      screen.getByRole("heading", { name: "Clothing Business Website" })
    ).toBeInTheDocument();
  });
});
