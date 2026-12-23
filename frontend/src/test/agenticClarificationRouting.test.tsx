import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import App from "@/App";
import * as api from "@/services/api";
import {
  mockBenchmarkReport,
  mockClothingAnalysis,
  mockExamples,
} from "@/test/fixtures";
import type { AgenticRequirementResponse } from "@/types/api";
import { clearAllProjects, loadAllProjects } from "@/utils/projectStore";

vi.mock("@/services/api", async () => {
  const actual = await vi.importActual<typeof import("@/services/api")>(
    "@/services/api"
  );
  return {
    ...actual,
    fetchExamples: vi.fn(),
    fetchBenchmark: vi.fn(),
    fetchAgenticBenchmark: vi.fn(),
    fetchAgenticStatus: vi.fn(),
    fetchHealth: vi.fn(),
    analyzeRequest: vi.fn(),
    reanalyzeWithClarifications: vi.fn(),
    runAgenticAnalysis: vi.fn(),
    runAgenticClarification: vi.fn(),
    downloadBriefPdf: vi.fn(),
    downloadBriefJson: vi.fn(),
  };
});

const ORIGINAL_REQUEST =
  "Build an online platform for a college. Students should register and access courses. Admins should manage the platform. Include payments and reports.";

function buildAgenticInitial(): AgenticRequirementResponse {
  return {
    project_id: "ag-proj-101",
    original_request: ORIGINAL_REQUEST,
    experimental: true,
    workflow_status: "completed",
    architecture: "langgraph_3_agent",
    approval_status: "awaiting_clarification",
    project_metadata: {
      project_title: "CampusConnect",
      project_name: "CampusConnect",
      client_name: "Demo College",
      project_context: "Initial discovery email",
      project_category: "Education",
      input_length_chars: ORIGINAL_REQUEST.length,
      pipeline_mode: "agentic_round2",
      model_used: "gemini-3.5-flash-lite",
      analysis_version: 1,
    },
    requirements: [
      {
        id: "REQ-01",
        requirement: "Students should register and access courses.",
        category: "functional",
        classification: "CONFIRMED",
        source_quote: "Students should register and access courses.",
        source_start: 40,
        source_end: 84,
        polarity: "affirmative",
        confidence_label: "strong_evidence",
        validation_status: "verified_verbatim_and_semantic",
        validation_reason: null,
        is_conditional: false,
        is_deferred: false,
        explanation: "Explicitly stated.",
      },
    ],
    rejected_requirements: [],
    unresolved_information: [
      {
        id: "UNR-01",
        field: "Payment gateway",
        category: "integration",
        reason: "Not specified.",
        priority: "critical",
      },
    ],
    evidence_records: [],
    validation_results: [],
    contradictions: [],
    clarification_questions: [
      {
        id: "Q-01",
        question: "Which payment gateway should be used?",
        priority: "critical",
        related_requirement_id: "REQ-01",
        reason: "Payment integration is underspecified.",
        suggested_options: ["Razorpay"],
        impact_if_unanswered: "Blocks payment implementation.",
        status: "open",
        client_answer: null,
      },
      {
        id: "Q-02",
        question: "What is the expected launch date?",
        priority: "important",
        related_requirement_id: null,
        reason: "No deadline given.",
        suggested_options: [],
        impact_if_unanswered: "Blocks scheduling.",
        status: "open",
        client_answer: null,
      },
      {
        id: "Q-03",
        question: "Are custom report exports required in Phase 1?",
        priority: "important",
        related_requirement_id: null,
        reason: "Report format is missing.",
        suggested_options: [],
        impact_if_unanswered: "Scope ambiguity.",
        status: "open",
        client_answer: null,
      },
      {
        id: "Q-04",
        question: "Is SSO required for student login?",
        priority: "optional",
        related_requirement_id: null,
        reason: "Auth method not specified.",
        suggested_options: [],
        impact_if_unanswered: "Auth scope may change.",
        status: "open",
        client_answer: null,
      },
    ],
    clarification_mode: "llm_plus_deterministic",
    verification_summary: {
      accepted_count: 1,
      downgraded_count: 0,
      rejected_count: 0,
      deduplicated_count: 0,
      contradictions_count: 0,
      evidence_records_count: 1,
    },
    ambiguities: [],
    preliminary_brief: {
      ...mockClothingAnalysis.brief,
      title: "CampusConnect",
      timeline: "To be confirmed",
      budget: "To be confirmed",
      approval_status: "awaiting_clarification",
    },
    agent_execution_trace: [
      {
        node: "requirement_agent",
        agent: "requirement_agent",
        status: "completed",
        started_at: "2026-12-22T12:00:00Z",
        duration_ms: 1200,
        attempt: 1,
        summary: "Extracted 1 requirement.",
      },
    ],
    audit_trail: [
      {
        timestamp: "2026-12-22T12:00:00Z",
        actor: "agentic_workflow",
        action: "agentic_analysis",
        detail: "Initial 3-agent LangGraph run (v1).",
      },
    ],
    errors: [],
    retry_metadata: { max_retries: 1, attempts_by_node: { requirement_agent: 1 } },
    summary: {
      total_validated: 1,
      confirmed_count: 1,
      inferred_count: 0,
      unclear_count: 0,
      conditional_count: 0,
      deferred_count: 0,
      rejected_count: 0,
      unresolved_count: 1,
      contradictions_count: 0,
      questions_count: 4,
      critical_questions_count: 1,
    },
    notice: "Experimental 3-agent output.",
  };
}

function buildAgenticReanalysis(): AgenticRequirementResponse {
  const initial = buildAgenticInitial();
  return {
    ...initial,
    // Even if backend returns an altered string, frontend must keep immutable original_request.
    original_request: ORIGINAL_REQUEST,
    project_metadata: {
      ...initial.project_metadata,
      analysis_version: 2,
    },
    requirements: [
      ...initial.requirements,
      {
        id: "REQ-02",
        requirement: "Integrate Razorpay for student fee payments.",
        category: "integration",
        classification: "CONFIRMED",
        source_quote: "Razorpay",
        source_start: null,
        source_end: null,
        polarity: "affirmative",
        confidence_label: "strong_evidence",
        validation_status: "verified_verbatim_and_semantic",
        validation_reason: null,
        is_conditional: false,
        is_deferred: false,
        explanation: "Resolved from explicit client answer.",
      },
    ],
    clarification_questions: initial.clarification_questions.slice(1),
    summary: {
      ...initial.summary,
      total_validated: 2,
      confirmed_count: 2,
      questions_count: 3,
      critical_questions_count: 0,
    },
    audit_trail: [
      ...initial.audit_trail,
      {
        timestamp: "2026-12-22T12:05:00Z",
        actor: "agentic_workflow",
        action: "agentic_reanalysis",
        detail: "Re-analyzed with 4 client responses (v2).",
      },
    ],
  };
}

async function startAgenticRun(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getAllByRole("button", { name: /new analysis/i })[0]);
  const toggle = await screen.findByRole("checkbox", {
    name: /experimental 3-agent mode/i,
  });
  await waitFor(() => expect(toggle).toBeEnabled());
  await user.click(toggle);
  fireEvent.change(screen.getByLabelText(/project name/i), {
    target: { value: "CampusConnect" },
  });
  fireEvent.change(screen.getByLabelText(/client or organization name/i), {
    target: { value: "Demo College" },
  });
  fireEvent.change(screen.getByLabelText(/optional project context/i), {
    target: { value: "Initial discovery email" },
  });
  fireEvent.change(screen.getByPlaceholderText(/paste your client's project/i), {
    target: { value: ORIGINAL_REQUEST },
  });
  await user.click(screen.getByRole("button", { name: /analyze request/i }));
  await screen.findByRole("heading", { name: /agent intelligence control center/i });
}

describe("Round 2 Agentic vs Legacy Clarification Routing", () => {
  beforeEach(() => {
    clearAllProjects();
    vi.clearAllMocks();
    vi.mocked(api.fetchExamples).mockResolvedValue(mockExamples);
    vi.mocked(api.fetchBenchmark).mockResolvedValue(mockBenchmarkReport);
    vi.mocked(api.fetchAgenticBenchmark).mockResolvedValue({
      benchmark_type: "agentic_workflow_deterministic_suite",
      dataset: "4 cases",
      methodology: "mocked",
      total_cases: 4,
      cases_passed: 4,
      metrics: {},
      cases: [],
    });
    vi.mocked(api.fetchAgenticStatus).mockResolvedValue({
      enabled: true,
      stage: "2.5-round-2",
      orchestrator: "langgraph",
      implemented_agents: [
        "requirement_agent",
        "evidence_verification_agent",
        "clarification_agent",
      ],
      deterministic_validators_connected: ["evidence_validator"],
      future_agents_planned: [],
    });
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

  it("routes answered, unknown, deferred, and skipped responses to /api/agentic/analyze/clarify and preserves version + audit trail", async () => {
    const user = userEvent.setup();
    vi.mocked(api.runAgenticAnalysis).mockResolvedValue(buildAgenticInitial());
    vi.mocked(api.runAgenticClarification).mockResolvedValue(
      buildAgenticReanalysis()
    );

    render(<App />);
    await startAgenticRun(user);

    await user.click(screen.getByRole("button", { name: /client questions/i }));
    expect(
      await screen.findByRole("heading", { name: /client clarification questions/i })
    ).toBeInTheDocument();

    // Q-01 answered via quick option
    await user.click(screen.getByRole("button", { name: "Razorpay" }));

    // Q-02 marked Unknown (even if draft text existed, payload must send status="unknown", answer=null)
    fireEvent.change(screen.getByLabelText(/client answer for Q-02/i), {
      target: { value: "maybe next month" },
    });
    const unknownButtons = screen.getAllByRole("button", { name: "Unknown" });
    await user.click(unknownButtons[1]);

    // Q-03 marked Deferred
    const deferButtons = screen.getAllByRole("button", { name: "Defer" });
    await user.click(deferButtons[2]);

    // Q-04 marked Skipped
    const skipButtons = screen.getAllByRole("button", { name: "Skip" });
    await user.click(skipButtons[3]);

    const submitBtn = screen.getByRole("button", {
      name: /re-analyze with responses \(4\)/i,
    });
    expect(submitBtn).toBeEnabled();
    await user.click(submitBtn);

    await waitFor(() => {
      expect(api.runAgenticClarification).toHaveBeenCalledTimes(1);
    });
    expect(api.reanalyzeWithClarifications).not.toHaveBeenCalled();

    const sentPayload = vi.mocked(api.runAgenticClarification).mock.calls[0][0];
    expect(sentPayload.project_id).toBe("ag-proj-101");
    expect(sentPayload.original_request).toBe(ORIGINAL_REQUEST);
    expect(sentPayload.project_name).toBe("CampusConnect");
    expect(sentPayload.client_name).toBe("Demo College");
    expect(sentPayload.project_context).toBe("Initial discovery email");
    expect(sentPayload.previous_version).toBe(1);
    expect(sentPayload.previous_audit_trail).toHaveLength(1);
    expect(sentPayload.responses).toEqual([
      {
        question_id: "Q-01",
        question_text: "Which payment gateway should be used?",
        status: "answered",
        answer: "Razorpay",
        related_requirement_id: "REQ-01",
      },
      {
        question_id: "Q-02",
        question_text: "What is the expected launch date?",
        status: "unknown",
        answer: null,
        related_requirement_id: null,
      },
      {
        question_id: "Q-03",
        question_text: "Are custom report exports required in Phase 1?",
        status: "deferred",
        answer: null,
        related_requirement_id: null,
      },
      {
        question_id: "Q-04",
        question_text: "Is SSO required for student login?",
        status: "skipped",
        answer: null,
        related_requirement_id: null,
      },
    ]);

    // Returned analysis updates the interface with REQ-02
    expect(
      await screen.findByText("Integrate Razorpay for student fee payments.")
    ).toBeInTheDocument();

    // Verify stored record preserves immutable original_request, v2, and append-only audit trail
    const saved = loadAllProjects();
    expect(saved).toHaveLength(1);
    expect(saved[0].analysis.original_request).toBe(ORIGINAL_REQUEST);
    expect(saved[0].agenticResult?.original_request).toBe(ORIGINAL_REQUEST);
    expect(saved[0].agenticResult?.project_metadata.analysis_version).toBe(2);
    expect(saved[0].auditTrail.map((e) => e.action)).toEqual([
      "agentic_analysis",
      "agentic_reanalysis",
    ]);
  }, 15000);

  it("enables agentic submission when only non-answer statuses are set and prevents duplicate in-flight submissions", async () => {
    const user = userEvent.setup();
    vi.mocked(api.runAgenticAnalysis).mockResolvedValue(buildAgenticInitial());

    let resolveClarify!: (val: AgenticRequirementResponse) => void;
    vi.mocked(api.runAgenticClarification).mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveClarify = resolve;
        })
    );

    render(<App />);
    await startAgenticRun(user);
    await user.click(screen.getByRole("button", { name: /client questions/i }));

    // Only mark Q-01 unknown (no answered questions at all)
    await user.click(screen.getAllByRole("button", { name: "Unknown" })[0]);
    const submitBtn = screen.getByRole("button", {
      name: /re-analyze with responses \(1\)/i,
    });
    expect(submitBtn).toBeEnabled();

    // Rapid double click triggers only ONE backend call
    await user.dblClick(submitBtn);
    expect(api.runAgenticClarification).toHaveBeenCalledTimes(1);

    resolveClarify(buildAgenticReanalysis());
    expect(
      await screen.findByText("Integrate Razorpay for student fee payments.")
    ).toBeInTheDocument();
  });

  it("keeps errors recoverable so user can retry agentic clarification cleanly", async () => {
    const user = userEvent.setup();
    vi.mocked(api.runAgenticAnalysis).mockResolvedValue(buildAgenticInitial());
    vi.mocked(api.runAgenticClarification)
      .mockRejectedValueOnce(new Error("Temporary server error"))
      .mockResolvedValueOnce(buildAgenticReanalysis());

    render(<App />);
    await startAgenticRun(user);
    await user.click(screen.getByRole("button", { name: /client questions/i }));
    await user.click(screen.getByRole("button", { name: "Razorpay" }));

    // First attempt fails
    await user.click(
      screen.getByRole("button", { name: /re-analyze with responses \(1\)/i })
    );
    await waitFor(() => {
      expect(api.runAgenticClarification).toHaveBeenCalledTimes(1);
    });
    expect(
      await screen.findByRole("button", { name: /re-analyze with responses \(1\)/i })
    ).toBeEnabled();

    // Retry succeeds
    await user.click(
      screen.getByRole("button", { name: /re-analyze with responses \(1\)/i })
    );
    expect(
      await screen.findByText("Integrate Razorpay for student fee payments.")
    ).toBeInTheDocument();
    expect(api.runAgenticClarification).toHaveBeenCalledTimes(2);
  });

  it("keeps legacy mode routed exclusively to /api/analyze/clarify with unchanged behavior", async () => {
    const user = userEvent.setup();
    vi.mocked(api.analyzeRequest).mockResolvedValue(mockClothingAnalysis);
    vi.mocked(api.reanalyzeWithClarifications).mockResolvedValue({
      ...mockClothingAnalysis,
      analysis_id: "legacy-reanalyzed-1",
      audit_trail: [
        {
          timestamp: "2026-12-22T12:10:00Z",
          actor: "system",
          action: "clarification_reanalysis",
          detail: "Legacy re-analysis.",
        },
      ],
    });

    render(<App />);
    await user.click(screen.getAllByRole("button", { name: /new analysis/i })[0]);
    // Do NOT toggle experimental agentic mode
    fireEvent.change(screen.getByPlaceholderText(/paste your client's project/i), {
      target: { value: mockClothingAnalysis.original_request },
    });
    await user.click(screen.getByRole("button", { name: /analyze request/i }));
    await screen.findByRole("heading", { name: "Evidence Explorer" });

    await user.click(screen.getByRole("button", { name: /client questions/i }));

    // Legacy mode keeps button disabled when only Unknown is set (zero answered)
    await user.click(screen.getAllByRole("button", { name: "Unknown" })[0]);
    expect(
      screen.getByRole("button", { name: /re-analyze with answers \(0\)/i })
    ).toBeDisabled();

    // Answer Q-01 via quick option and submit
    await user.click(screen.getByRole("button", { name: "Within 2 weeks" }));
    await user.click(
      screen.getByRole("button", { name: /re-analyze with answers \(1\)/i })
    );

    await waitFor(() => {
      expect(api.reanalyzeWithClarifications).toHaveBeenCalledTimes(1);
    });
    expect(api.runAgenticClarification).not.toHaveBeenCalled();
    expect(
      await screen.findByRole("heading", { name: "Evidence Explorer" })
    ).toBeInTheDocument();
  });

  it("isolates multiple projects so switching and re-analyzing one never leaks into another", async () => {
    const user = userEvent.setup();
    vi.mocked(api.runAgenticAnalysis).mockResolvedValue(buildAgenticInitial());
    vi.mocked(api.runAgenticClarification).mockResolvedValue(
      buildAgenticReanalysis()
    );
    vi.mocked(api.analyzeRequest).mockResolvedValue(mockClothingAnalysis);

    render(<App />);

    // Create Project A (agentic)
    await startAgenticRun(user);

    // Create Project B (legacy)
    await user.click(screen.getAllByRole("button", { name: /new analysis/i })[0]);
    const toggle = await screen.findByRole("checkbox", {
      name: /experimental 3-agent mode/i,
    });
    // Turn off experimental mode so Project B runs legacy
    if ((toggle as HTMLInputElement).checked) {
      await user.click(toggle);
    }
    fireEvent.change(screen.getByPlaceholderText(/paste your client's project/i), {
      target: { value: mockClothingAnalysis.original_request },
    });
    await user.click(screen.getByRole("button", { name: /analyze request/i }));
    await screen.findByRole("heading", { name: "Evidence Explorer" });

    // Switch back to Agents view while legacy Project B is active: must NOT leak Project A's agentic result
    await user.click(screen.getByRole("button", { name: /agents \(3\)/i }));
    expect(
      await screen.findByText(/no 3-agent langgraph run yet for the current project/i)
    ).toBeInTheDocument();

    // Re-open Project A via History and verify its own agentic state + questions
    await user.click(screen.getByRole("button", { name: /project history/i }));
    const openButtons = await screen.findAllByRole("button", { name: "Open" });
    expect(openButtons).toHaveLength(2);
    // Project B is first (more recent); Project A (CampusConnect) is second
    await user.click(openButtons[1]);

    await user.click(screen.getByRole("button", { name: /client questions/i }));
    await user.click(screen.getByRole("button", { name: "Razorpay" }));
    await user.click(
      screen.getByRole("button", { name: /re-analyze with responses \(1\)/i })
    );
    expect(
      await screen.findByText("Integrate Razorpay for student fee payments.")
    ).toBeInTheDocument();

    // Confirm Project B (legacy) stayed untouched
    const saved = loadAllProjects();
    expect(saved).toHaveLength(2);
    const projA = saved.find((p) => p.id === "ag-proj-101");
    const projB = saved.find((p) => p.id === mockClothingAnalysis.analysis_id);
    expect(projA?.agenticResult?.project_metadata.analysis_version).toBe(2);
    expect(projA?.auditTrail.map((e) => e.action)).toEqual([
      "agentic_analysis",
      "agentic_reanalysis",
    ]);
    expect(projB?.agenticResult).toBeUndefined();
    expect(projB?.analysis.original_request).toBe(
      mockClothingAnalysis.original_request
    );
    expect(projB?.auditTrail.map((e) => e.action)).toEqual(
      mockClothingAnalysis.audit_trail.map((e) => e.action)
    );
  }, 15000);
});
