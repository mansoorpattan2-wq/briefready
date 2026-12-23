# BriefReady 2.5 — Round 2 Final Release Report

**Product:** BriefReady 2.5 — Evidence-Driven Project Requirement Intelligence Platform  
**Repository:** `https://github.com/mansoorpattan2-wq/briefready`  
**Live Deployment:** `https://briefready-indol-seven.vercel.app/`  
**Release Date:** 2026-12-23  
**Release Scope:** Round 2 Only (no Round 3 development included)

---

## 1. Project Overview

BriefReady transforms informal, ambiguous, and incomplete client requests into structured, evidence-grounded, reviewable project briefs. Its core principle is strict provenance separation:

> **AI agents interpret. Deterministic validators verify. Humans approve.**

## 2. Problem Statement

Freelancers, agencies, startup founders, and small engineering teams routinely receive informal requests via email or messaging apps that omit deadlines, budgets, roles, integrations, and acceptance criteria while blending vague adjectives (`modern`, `fast`, `secure`, `mobile-friendly`) with hidden conflicts or conditional Phase 2 features. Naive AI summarizers silently invent missing specifications and present assumptions as confirmed scope.

## 3. Proposed Solution

BriefReady separates every extracted item into explicit classifications (`CONFIRMED`, `INFERRED`, `UNCLEAR`, `CONDITIONAL`, `DEFERRED`, and rejected/unsupported), grounds confirmed claims in verbatim character-offset quotations, rejects fabricated or non-verbatim quotes deterministically, generates contextual clarification questions, supports controlled re-analysis with an immutable original request and append-only audit trail, and produces editable preliminary briefs with PDF and JSON export.

## 4. Existing Limitations Addressed in Round 2

- **Multi-agent orchestration foundation:** Upgraded from a single linear prompt chain to an optional, feature-flagged 3-agent LangGraph workflow alongside the proven 9-stage legacy pipeline.
- **Deterministic evidence authority:** LLM output can never override deterministic quote validation, semantic checks, negation/conditional guards, contradiction detection, or deduplication.
- **Clarification status fidelity:** All four response statuses (`answered`, `unknown`, `deferred`, `skipped`) are preserved end-to-end and routed strictly to `/api/agentic/analyze/clarify` when an agentic project is active.
- **Multi-project workspace isolation:** Agentic results are stored per `SavedProjectRecord` (`active?.agenticResult`), preventing cross-project leakage across navigation or re-analysis.
- **Python 3.12 compatibility:** Fixed forward-reference annotation (`Tuple[T, str]`) in `backend/app/llm/adapter.py` (`b7d0af3`).

## 5. Round 2 Architecture

```text
START
  │
  ▼
Requirement Agent (LLM structured extraction via GeminiStructuredAdapter)
  │
  ▼
Evidence Verification Agent (deterministic validators; LLM cannot override)
  │  • evidence_validator (exact / case-insensitive / whitespace-normalized offsets)
  │  • semantic_validator (negation, conditional, deferred, vague adjectives)
  │  • contradiction_validator (deterministic + verified conflict detection)
  │  • response_validator._dedupe_key (duplicate elimination)
  ▼
Clarification Agent (context-aware questions + deterministic fallback)
  │
  ▼
Structured Result + Preliminary Brief Assembly (PRELIMINARY / REQUIRES HUMAN REVIEW)
  │
  ▼
Human Review Gate (Browser workspace, editable brief, approval guardrails, exports)
```

## 6. Implemented Agents

1. **Requirement Agent** (`backend/app/agents/requirement_agent.py`): Extracts functional, non-functional, user-role, integration, constraint, timeline, budget, conditional, deferred, and unresolved items with verbatim quotes. Never fabricates timelines or budgets.
2. **Evidence Verification Agent** (`backend/app/agents/evidence_verification_agent.py`): Purely deterministic gate enforcing verbatim source checks (with exact `[start..end]` offsets), extra-answer provenance during controlled re-analysis, negation/conditional/deferred preservation, duplicate detection, and contradiction flagging.
3. **Clarification Agent** (`backend/app/agents/clarification_agent.py`): Generates prioritized, non-repetitive clarification questions from actual verified gaps and contradictions, with deterministic fallback if the LLM provider fails or returns invalid output.

## 7. Agent Communication & Orchestration

- Orchestrated via **LangGraph** (`backend/app/orchestration/graph.py`, `nodes.py`, `routing.py`, `state.py`, `trace.py`).
- Typed Pydantic v2 shared state (`AgentState`) with node-level error capture, retry metadata, and real execution timing traces (`duration_ms`, `status`, `attempt`).
- Frontend `AgentControlCenter.tsx` displays only real backend execution records — zero simulated progress percentages or fabricated timings.

## 8. Evidence Verification Methodology

Every confirmed or unclear claim passes through:
1. Empty/punctuation-only/ellipsis-stitching rejection.
2. Exact substring match, then case-insensitive match, then whitespace-normalized match retaining original-case slices and character offsets.
3. Semantic consistency check catching negation inversions, conditional/deferred/Phase-2 language, and standalone subjective adjectives (`modern`, `fast`, `secure`, `mobile-friendly`).
4. Cross-clause contradiction detection (e.g., offline-only vs instant cloud sync, no-login vs account creation).
5. Budget and timeline grounding (`To be confirmed` unless explicitly grounded).

## 9. Clarification Workflow

- Users can answer questions, mark them **Unknown**, **Defer**, or **Skip**, edit/add/delete questions, and trigger controlled re-analysis.
- **Agentic mode** routes to `POST /api/agentic/analyze/clarify`, sends all four statuses explicitly (`answer: null` for non-answered statuses so stale draft text never leaks), guards against duplicate in-flight submissions via `useRef`, increments `analysis_version`, keeps `original_request` immutable, and appends to `audit_trail` without duplicates.
- **Legacy mode** continues using `POST /api/analyze/clarify` with unchanged behavior (`Re-Analyze with Answers (N)` enabled only when answered questions exist).

## 10. Legacy Compatibility

- `BRIEFREADY_AGENTIC_ENABLED` defaults to `false` across backend settings and production.
- Existing endpoints (`POST /api/analyze`, `POST /api/analyze/clarify`, `POST /api/export/pdf`, `POST /api/export/json`, `GET /api/examples`, `GET /api/benchmark`, `GET /api/health`) remain fully preserved and regression-tested.

## 11. Technical Stack

- **Frontend:** React 18, TypeScript, Vite 6, Tailwind CSS, Axios, Zod, Lucide React, Sonner, Vitest + React Testing Library.
- **Backend:** Python 3.12 (prod) / 3.14 (local test env), FastAPI, Pydantic v2, LangGraph, `google-genai` (`gemini-3.5-flash-lite` primary; `gemini-3.8-flash`, `gemini-3.1-flash-lite` fallbacks), ReportLab PDF export.
- **Deployment:** Vercel Services single-origin deployment (`vercel.json`) routing `/api/:path*` to FastAPI and `/(.*)` to Vite SPA.

## 12. Testing Results

| Suite | Command | Result | Exit Code |
|---|---|---|---|
| Backend pytest | `backend\.venv\Scripts\pytest.exe backend\tests -v` | `49 passed, 0 failed` (`145` Python 3.14 `pytest_asyncio` deprecation warnings) | `0` |
| Deterministic benchmark | `python -m benchmarks.run_benchmark --mode deterministic` | `32/32` passed (`evidence 66/66`, `unsupported 32/32`, `negation 7/7`, `conditional 6/6`, `contradiction TP=4 FP=0 FN=0 TN=28`, `duplicates 2/2`, `TBC timeline 29/29`, `TBC budget 29/29`) | `0` |
| Agentic benchmark (mocked adapter) | `run_agentic_benchmark_async()` | `4/4` passed (`req 3/3`, `evidence 2/2`, `unsupported 1/1`, `negation 1/1`, `conditional 1/1`, `contradiction 1/1`, `clarification 3/3`, `duplicates 1/1`) | `0` |
| Frontend typecheck | `npm --prefix frontend run typecheck` | Passed | `0` |
| Frontend Vitest | `npm --prefix frontend test -- --testTimeout=20000` | `10 passed, 0 failed` (`App.test.tsx` 5/5 + `agenticClarificationRouting.test.tsx` 5/5, incl. multi-project isolation; `14.32s`) | `0` |
| Frontend production build | `npm --prefix frontend run build` | `1683` modules built (`index-CQJZyMuv.js`: `505.84 kB` / `147.62 kB` gzip; Vite >500 kB advisory warning) | `0` |

*Neither benchmark fabricates live LLM or competitor/ChatGPT accuracy scores.*

## 13. Security Improvements & Audit Findings

- **Git history & working tree:** Clean — zero secrets in tracked files or commit history; only `.env.example` templates are tracked; `.gitignore` excludes `.env*`.
- **Frontend static audit:** Zero `dangerouslySetInnerHTML`, `innerHTML`, `outerHTML`, `document.write`, `eval(`, `console.log`, `service_role`, `Authorization`, or key strings across `frontend/src/` and `frontend/dist/assets/*.js`.
- **Backend security:** Server-side Gemini key only, strict Pydantic validation, input length limits, sliding-window rate limiting, generic 500 error handler, security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`), strict CORS, safe PDF filename sanitization, no raw client documents or keys logged.
- **Action item:** Rotate the Gemini API key previously shared in chat in Google AI Studio and ensure both `backend/.env` and Vercel `GEMINI_API_KEY` contain only the rotated key.

## 14. Known Limitations

- **Browser `localStorage` persistence only:** No cloud database or cross-device sync in Round 2 (disclosed transparently in UI and `/api/health`).
- **Automated Visual QA blocked:** Chrome remote debugging (`DevToolsActivePort`) was unavailable in the build environment. Manual checklist: capture `1440×900`, `1366×768`, `768×1024`, and `390×844` screenshots across all views (Dashboard, New Analysis, Agents (3), Evidence Explorer, Client Questions, Deliverables & Scope, Project Brief, Project History, Benchmark Lab, Settings & Help) into `docs/qa/round2/`.
- **Coordinated-clause LLM splitting:** When a client writes `"Include payments and reports."`, Gemini can occasionally emit split non-verbatim quotes (`"Include payments."` / `"Include reports."`); the deterministic validator correctly rejects them rather than confirming ungrounded quotes.
- **Upstream Gemini transient latency:** Intermittent 503/timeout responses trigger automatic fallback models, adding latency when primary capacity spikes.

## 15. Deployment Architecture

- Single Vercel project defined in `vercel.json`:
  - `frontend` service: Vite static SPA build (`frontend/`).
  - `backend` service: FastAPI serverless Python entrypoint (`backend/app/main.py`).
- Required server-side env vars: `GEMINI_API_KEY`, `APP_ENV=production`, `BRIEFREADY_AGENTIC_ENABLED` (`false` until verified staging/production smoke test authorizes toggling), optional `GEMINI_MODEL`, `GEMINI_FALLBACK_MODELS`, `CORS_ORIGINS`.

## 16. Round 3 Future Roadmap (Not Yet Implemented)

- Cloud database persistence (e.g., Supabase Postgres) with authenticated multi-user project sharing and server-side review packages.
- Dedicated Scope & Risk Intelligence Agent and Advanced Brief Compiler Agent.
- Advanced contradiction resolution assistance and requirement change/diff detection across client revision emails.
- Live multi-model evaluation suite and prompt optimization against coordinated clauses.
