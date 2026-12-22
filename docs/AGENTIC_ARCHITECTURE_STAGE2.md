# BriefReady 2.5 — Stage 2: Evidence Verification Agent & Clarification Agent Prototype

> **Status:** Experimental LangGraph workflow (gated behind `BRIEFREADY_AGENTIC_ENABLED=false`).  
> **Legacy Pipeline:** Existing `/api/analyze`, frontend UI, PDF/JSON exports, and 32-case benchmark remain unchanged.

## Updated Stage 2 LangGraph Workflow

```mermaid
flowchart LR
    S(["START"]) --> RA["requirement_agent\n(LLM via StructuredLLMAdapter)"]
    RA -->|"retryable & attempts <= max_retries"| RA
    RA -->|"non-retryable error"| SR["structured_result"]
    RA -->|"success"| EVA["evidence_verification_agent\n(Deterministic veto + contradiction scan)"]
    EVA --> CA["clarification_agent\n(Skips LLM if 0 gaps;\ndeterministic fallback on outage)"]
    CA --> SR
    SR --> E(["END"])
```

## Active Agents (3 of 5)

| Agent | Responsibility | Authority |
| :--- | :--- | :--- |
| `requirement_agent` | Extracts structured requirements (A–M), unresolved info, ambiguities via `StructuredLLMAdapter` | Proposal only |
| `evidence_verification_agent` | Runs verbatim quote check, semantic consistency (negation/conditional/vague), deferred/budget/timeline grounding, deduplication, and deterministic contradiction scan | **Final deterministic veto** |
| `clarification_agent` *(prototype)* | Crafts concise, prioritized client questions from verified gaps & contradictions; skips LLM when 0 gaps; falls back deterministically on LLM failure | Questions only (never edits scope or invents answers) |

### Remaining Future Agents (Stage 3)
1. `scope_risk_agent`
2. `brief_compiler_agent`

## Key Stage 2 Guarantees
- **Zero wasted LLM calls:** If all extracted requirements are confirmed with zero unresolved items, ambiguities, or contradictions, `clarification_agent` returns `mode="skipped_no_gaps"` without calling Gemini.
- **Guaranteed conflict resolution questions:** Every contradiction detected by `evidence_verification_agent` automatically receives a `CRITICAL` question linked by `CON-*` ID even if the LLM omits it.
- **Graceful fallback:** On transient LLM outage during clarification generation, `clarification_agent` emits a `warning` trace entry and produces honest deterministic gap-derived questions (`mode="deterministic_fallback"`).
- **Backward compatibility:** Stage 1 API fields remain unchanged; Stage 2 adds `contradictions`, `clarification_questions`, `clarification_mode`, and `verification_summary`.
