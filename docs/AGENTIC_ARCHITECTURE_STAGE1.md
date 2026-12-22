# BriefReady 2.5 — Stage 1: Hybrid Agentic Architecture

> **Status:** Experimental foundation (gated behind `BRIEFREADY_AGENTIC_ENABLED=false`).  
> **Legacy Pipeline:** Existing `/api/analyze` (9-stage pipeline), PDF/JSON export, Evidence Explorer, Clarification Workflow, and 32-case Benchmark remain 100% intact and default.

## Design Principle

1. **AI agents interpret** unstructured client requests.
2. **Deterministic validators verify** verbatim evidence, negation, conditional/deferred scope, and duplicates. The LLM can **never** override a validator rejection or downgrade.
3. **Humans review and approve** all final decisions.

---

## Stage 1 LangGraph Workflow

```mermaid
flowchart LR
    S(["START"]) --> RA["requirement_agent\n(GeminiStructuredAdapter)"]
    RA -->|"retryable & attempts <= max_retries"| RA
    RA -->|"non-retryable error"| SR["structured_result"]
    RA -->|"success"| EV["evidence_validation\n(reuses existing validators)"]
    EV --> SR
    SR --> E(["END"])
```

Only the **Requirement Agent** + **Deterministic Evidence Validation** node are implemented in Stage 1.

### Planned Future Extension Points (Not Implemented in Stage 1)
1. Evidence Verification Agent
2. Ambiguity & Contradiction Agent
3. Clarification Agent
4. Scope & Risk Agent
5. Brief Compiler Agent

---

## Module Structure

```text
backend/app/
├── llm/
│   ├── adapter.py             # Provider-independent StructuredLLMAdapter Protocol
│   └── gemini_adapter.py      # Reuses existing Gemini API key, model chain & timeouts
├── agents/
│   ├── base_agent.py          # Typed BaseAgent abstract class
│   └── requirement_agent.py   # A–M requirement extraction (CONFIRMED/INFERRED/UNCLEAR/CONDITIONAL/DEFERRED)
├── orchestration/
│   ├── state.py               # Strongly typed BriefReadyGraphState (TypedDict) + Pydantic v2 models
│   ├── trace.py               # Node timing & execution trace helpers
│   ├── routing.py             # Controlled retry & error routing
│   ├── nodes.py               # Requirement Agent node + Deterministic Evidence Validation node
│   └── graph.py               # Compiled LangGraph StateGraph + summary calculator
└── routes/
    └── agentic.py             # Feature-flagged /api/agentic/* endpoints
```

---

## Shared State (`BriefReadyGraphState`)

Every field has a clear single-owner responsibility:

| Field | Owner |
| :--- | :--- |
| `project_id`, `original_text` | Workflow caller (immutable) |
| `project_metadata`, `requirements`, `unresolved_information`, `ambiguities` | `requirement_agent` |
| `requirements` (validated), `rejected_requirements`, `evidence_records`, `validation_results` | `evidence_validation` |
| `agent_execution_trace`, `errors`, `retry_metadata`, `workflow_status` | Orchestrator / nodes |
| `contradictions`, `clarification_questions`, `scope_analysis`, `final_brief`, `approval_status` | Reserved for future Stage 2+ agents |

---

## Evidence Validation Integration

`evidence_validation_node` reuses the repository's existing validators **without modifying or weakening them**:

- `app.validators.evidence_validator.validate_source_phrase` — exact/case/whitespace quote verification + character offsets; rejects fabricated & ellipsis-stitched quotes.
- `app.validators.semantic_validator.verify_semantic_consistency` — detects negation inversions, conditional/undecided language, and vague subjective terms.
- `app.validators.response_validator._dedupe_key` — removes duplicate extracted requirements while recording `action="deduplicated"`.

Additional Stage 1 deterministic guards preserve `DEFERRED` wording (`phase two`, `later`, `future release`, `v2`, `not necessary initially`) and downgrade ungrounded `budget`/`timeline` quotes lacking concrete numbers or dates.

---

## Configuration & Feature Flag

Add to `backend/.env`:

```dotenv
BRIEFREADY_AGENTIC_ENABLED=false   # Set true to enable /api/agentic/analyze/requirements
AGENTIC_MAX_RETRIES=1              # Controlled node-level retries on transient LLM errors
```

No OpenAI or Anthropic credentials are required; `GeminiStructuredAdapter` reuses your existing `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_FALLBACK_MODELS`, and `GEMINI_TIMEOUT_SECONDS`.

### API Endpoints

| Method | Path | Behavior |
| :---: | :--- | :--- |
| `GET` | `/api/agentic/status` | Always available; reports flag status, active agents, and planned extension points |
| `POST` | `/api/agentic/analyze/requirements` | Returns `503` when flag is `false`; runs the compiled LangGraph workflow when `true` |
| `POST` | `/api/analyze` | **Unchanged** legacy 9-stage pipeline |

---

## Running Tests

```bash
# All backend tests (includes Stage 1 Requirement Agent & LangGraph tests)
backend/.venv/Scripts/pytest.exe backend/tests -v

# Existing 32-case deterministic benchmark (unchanged)
cd backend && .venv/Scripts/python.exe -m benchmarks.run_benchmark --mode deterministic
```

---

## Known Limitations

- Experimental Stage 1 extracts and validates requirements only; it does not yet run contradiction detection, clarification question generation, scope protection, or brief compilation agents (use `/api/analyze` for the full end-to-end brief).
- Frontend UI integration is intentionally deferred so unrelated components remain untouched and stable.
- Requires `langgraph` installed in the backend Python environment.
