<div align="center">

<br />

# BriefReady 2.5

### Evidence-Driven, Hybrid Multi-Agent Project Requirement Intelligence Platform

**AI agents interpret. Deterministic validators verify. Humans approve.**

<br />

[![Live Demo](https://img.shields.io/badge/Live_Demo-briefready--indol--seven.vercel.app-36D6E7?style=for-the-badge&logo=vercel&logoColor=0B1020)](https://briefready-indol-seven.vercel.app)
[![GitHub Repo](https://img.shields.io/badge/Source-GitHub-17243A?style=for-the-badge&logo=github&logoColor=F5F7FB)](https://github.com/mansoorpattan2-wq/briefready)
[![CodeUnited India 2026](https://img.shields.io/badge/CodeUnited_India_2026-Round_2_Submission-8B7CFF?style=for-the-badge)](#)

<br />

![React](https://img.shields.io/badge/React_18-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite_6-646CFF?style=flat-square&logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-3--Agent_Workflow-8B7CFF?style=flat-square)
![Python](https://img.shields.io/badge/Python_3.12+-3776AB?style=flat-square&logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/Google_Gemini-google--genai-4285F4?style=flat-square&logo=googlegemini&logoColor=white)
![ReportLab](https://img.shields.io/badge/PDF_%26_JSON_Export-ReportLab-FF7185?style=flat-square)
![CI](https://img.shields.io/badge/CI-GitHub_Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white)

<br />

**[Open Live App](https://briefready-indol-seven.vercel.app)** &nbsp;·&nbsp; **[3-Agent Workflow](#-round-2-three-agent-langgraph-workflow)** &nbsp;·&nbsp; **[Benchmarks](#-reproducible-benchmarks)** &nbsp;·&nbsp; **[API](#-api-endpoints)** &nbsp;·&nbsp; **[Demo Script](docs/ROUND2_DEMO_SCRIPT.md)** &nbsp;·&nbsp; **[Release Report](docs/ROUND2_FINAL_RELEASE_REPORT.md)**

<br />

</div>

---

## Core Principle

> **BriefReady never turns an assumption into a confirmed requirement.**

Most AI tools summarize vague client messages and silently invent deadlines, budgets, roles, and scope. BriefReady pairs **AI interpretation** with **independent deterministic evidence verification** and **guarded human approval** — separating confirmed specifications, ambiguous/conditional wording, conflicting instructions, and absent decisions.

| Classification | Meaning | Qualitative Evidence Label |
| :--- | :--- | :--- |
| ![Confirmed](https://img.shields.io/badge/CONFIRMED-32C98A?style=flat-square) | Explicitly requested or explicitly excluded in verbatim text | **Strong evidence** (exact quote + `[start..end]` offsets + semantic check) |
| ![Unclear](https://img.shields.io/badge/UNCLEAR-F5B84B?style=flat-square) | Mentioned vaguely, conditionally, deferred, or downgraded by guards | **Needs clarification** / **Conflicting evidence** |
| ![Missing](https://img.shields.io/badge/MISSING-FF7185?style=flat-square) | Relevant decision absent from the original request | **Insufficient information** (never fabricates a quote; stays `To be confirmed`) |

*BriefReady uses explainable qualitative evidence labels instead of uncalibrated numeric confidence percentages.*

---

## What's New in BriefReady 2.5 (Round 2)

- **Feature-Flagged 3-Agent LangGraph Workflow** (`BRIEFREADY_AGENTIC_ENABLED`, safely defaulted to `false` in production until cutover verification):
  1. **Requirement Agent** (`requirement_agent.py`) — extracts structured objectives, functional/non-functional items, roles, integrations, conditional/deferred scope, and unresolved gaps without inventing timelines or budgets.
  2. **Evidence Verification Agent** (`evidence_verification_agent.py`) — purely deterministic authority; the LLM can **never** override quote rejection, semantic downgrades, negation/conditional preservation, deduplication, or contradiction detection.
  3. **Clarification Agent** (`clarification_agent.py`) — produces contextual, prioritized, non-repetitive questions with deterministic fallback when the LLM provider fails.
- **Agent Intelligence Control Center (`Agents (3)`)** — displays actual backend node statuses, execution durations (`ms`), requirement counts, rejected claims, and a searchable/filterable Requirement Explorer (`ALL`, `CONFIRMED`, `INFERRED`, `UNCLEAR`, `CONDITIONAL`, `DEFERRED`, `UNSUPPORTED`). Zero simulated progress percentages.
- **Four-Status Clarification & Controlled Re-Analysis** — preserves **`answered`**, **`unknown`**, **`deferred`**, and **`skipped`** explicitly; agentic projects route to `POST /api/agentic/analyze/clarify` (`answer: null` for non-answered statuses so stale draft text never leaks), while legacy projects stay cleanly on `POST /api/analyze/clarify`.
- **Immutable Originals, Versioning & Duplicate Prevention** — `original_request` stays verbatim across revisions, `analysis_version` increments (`v1 → v2`), `audit_trail` is append-only and deduplicated, and a synchronous ref guard blocks duplicate reanalysis submissions.
- **Multi-Project Workspace Isolation** — each `SavedProjectRecord` holds its own `analysis`, `agenticResult`, `questions`, `editedBrief`, and `auditTrail` with zero cross-project leakage when switching or re-analyzing.
- **Complete Legacy BriefReady 2.0 Core Preserved** — 9-stage pipeline, Evidence Explorer, Scope Protection & 3-state Deliverables, 18-section editable Project Brief, guarded Client Approval Workflow, localStorage Project History, ReportLab PDF + structured JSON export, rate limiting, and security headers.

---

## Round 2 Three-Agent LangGraph Workflow

```mermaid
flowchart LR
    S["START"] --> RA["Requirement Agent\n(Gemini Structured Extraction)"]
    RA --> EV["Evidence Verification Agent\n(Deterministic Validators)\nquote · semantic · negation\nconditional · conflict · dedupe"]
    EV --> CA["Clarification Agent\n(Contextual Questions\n+ Deterministic Fallback)"]
    CA --> PB["Preliminary Brief\n(PRELIMINARY / HUMAN REVIEW)"]
    PB --> HR["Human Review Gate\n(answered · unknown · deferred · skipped)"]
```

---

## Architecture

```mermaid
flowchart TB
    subgraph Client["Browser (React 18 + TypeScript + Vite)"]
        NAV["10-Section SaaS Workspace\nDashboard · New Analysis · Agents (3)\nEvidence Explorer · Client Questions\nDeliverables & Scope · Project Brief\nProject History · Benchmark Lab · Settings"]
        LS["localStorage\n(Per-Project Isolation & Audit Trail)"]
        NAV <--> LS
    end

    subgraph Vercel["Vercel Services (Single Origin)"]
        FE["frontend service (/*)"]
        BE["backend service (/api/*)\nFastAPI · Pydantic v2 · Rate Limiter"]
    end

    subgraph Engine["Hybrid Validation & Agentic Core"]
        LG["LangGraph Orchestrator\n(feature-flagged: 3 agents)"]
        P9["Legacy 9-Stage Pipeline\n(default production mode)"]
        VAL["Deterministic Guardrails\nevidence · semantic · contradiction · dedupe"]
        BM["Benchmarks\n32-case deterministic + 4-case agentic"]
        PDF["ReportLab PDF & JSON Export"]
    end

    AI[("Google Gemini API\ngemini-3.5-flash-lite\nfallback: 3.8-flash, 3.1-flash-lite")]

    Client --> FE
    Client --> BE
    BE --> LG
    BE --> P9
    LG --> VAL
    P9 --> VAL
    LG <--> AI
    P9 <--> AI
    BE --> BM
    BE --> PDF
```

---

## Reproducible Benchmarks

Run offline anytime from `backend/`:

```bash
# 32-case deterministic validator benchmark
python -m benchmarks.run_benchmark --mode deterministic

# 4-case agentic LangGraph workflow benchmark (Scenarios A–D)
python -c "import asyncio, json; from benchmarks.agentic_benchmark import run_agentic_benchmark_async; print(json.dumps(asyncio.run(run_agentic_benchmark_async()), indent=2))"
```

### 1. Deterministic Validator Suite (`32 / 32` passed)

| Guardrail Metric | Result | Counts |
| :--- | :---: | :---: |
| Evidence validity recall | **100.0%** | `66 / 66` |
| Fabricated quote rejection rate | **100.0%** | `32 / 32` |
| Negation inversion guard | **100.0%** | `7 / 7` |
| Conditional / phase-2 / undecided guard | **100.0%** | `6 / 6` |
| Deterministic contradiction precision / recall | **100.0% / 100.0%** | `TP=4 FP=0 FN=0 TN=28` |
| Duplicate requirement deduplication | **100.0%** | `2 / 2` |
| TBC timeline enforcement | **100.0%** | `29 / 29` |
| TBC budget enforcement | **100.0%** | `29 / 29` |

### 2. Agentic Workflow Suite (`4 / 4` passed, mocked adapter)

Covers Scenario A (incomplete college platform), Scenario B (offline vs instant cloud sync contradiction), Scenario C (conditional Phase 2 mobile app), and Scenario D (negation preservation): requirement checks `3/3`, evidence grounding `2/2`, unsupported rejection `1/1`, negation `1/1`, conditional `1/1`, contradiction `1/1`, clarification relevance `3/3`, duplicate-question prevention `1/1`.

*Scope note: Neither benchmark fabricates live LLM or ChatGPT/competitor accuracy scores. For live end-to-end Gemini evaluation, run `python -m benchmarks.run_benchmark --mode live --limit 6`.*

---

## Verified Tests & Build

| Suite | Command | Result | Exit Code |
| :--- | :--- | :---: | :---: |
| Backend pytest suite | `backend\.venv\Scripts\pytest.exe backend\tests -v` | **49 / 49 passed** | `0` |
| 32-case deterministic benchmark | `python -m benchmarks.run_benchmark --mode deterministic` | **32 / 32 passed** | `0` |
| 4-case agentic benchmark | `run_agentic_benchmark_async()` | **4 / 4 passed** | `0` |
| Frontend Vitest suite | `npm --prefix frontend test -- --testTimeout=20000` | **10 / 10 passed** | `0` |
| TypeScript strict typecheck | `npm --prefix frontend run typecheck` | **0 errors** | `0` |
| Production frontend build | `npm --prefix frontend run build` | **1683 modules built** | `0` |

---

## API Endpoints

| Method | Endpoint | Description |
| :---: | :--- | :--- |
| `GET` | `/api/health` | Service status, AI readiness, active model, persistence mode, feature flags (zero secrets exposed) |
| `GET` | `/api/examples` | Labelled demo scenarios across project types & edge cases |
| `POST` | `/api/analyze` | Legacy 9-stage analysis pipeline (rate limited) |
| `POST` | `/api/analyze/clarify` | Legacy controlled re-analysis preserving original request & audit trail |
| `GET` | `/api/agentic/status` | Reports `BRIEFREADY_AGENTIC_ENABLED`, stage (`2.5-round-2`), and active agents/validators |
| `POST` | `/api/agentic/analyze/requirements` | Experimental 3-agent LangGraph workflow (returns `503` when flag is disabled) |
| `POST` | `/api/agentic/analyze/clarify` | Controlled 3-agent re-analysis supporting `answered`, `unknown`, `deferred`, and `skipped` |
| `GET` | `/api/benchmark` | Live 32-case deterministic validator benchmark results |
| `GET` | `/api/benchmark/agentic` | Live 4-case agentic workflow benchmark results |
| `POST` | `/api/export/pdf` | Multi-page client-facing ReportLab PDF export |
| `POST` | `/api/export/json` | Structured JSON specification envelope (`schema_version: 2.0.0`) |

---

## Documentation

- **[Round 2 Final Release Report](docs/ROUND2_FINAL_RELEASE_REPORT.md)** — full architecture, verification, security audit, and release checklist.
- **[Round 2 Live Demo Script (5–7 min)](docs/ROUND2_DEMO_SCRIPT.md)** — judge walkthrough script with Scenarios A, B, and C.
- **[Round 2 Presentation Package](docs/ROUND2_PRESENTATION_PACKAGE.md)** — slides/talking points & differentiation summary.
- **[Agentic Architecture — Stage 1](docs/AGENTIC_ARCHITECTURE_STAGE1.md)** & **[Stage 2](docs/AGENTIC_ARCHITECTURE_STAGE2.md)**.

---

## Local Development

```bash
git clone https://github.com/mansoorpattan2-wq/briefready.git
cd briefready

# Backend (http://127.0.0.1:8000, OpenAPI docs at /api/docs)
python -m venv backend/.venv
backend\.venv\Scripts\activate   # macOS/Linux: source backend/.venv/bin/activate
pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
# Set GEMINI_API_KEY in backend/.env
# Optional: set BRIEFREADY_AGENTIC_ENABLED=true locally to test the 3-agent mode
uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000

# Frontend (http://localhost:5173)
cd frontend
npm install
cp .env.example .env
npm run dev
```

---

## Security, Privacy & Current Limitations

- **Server-side keys only:** `GEMINI_API_KEY` stays strictly in backend environment variables (never bundled into frontend assets or committed to Git).
- **Hardening:** Strict Pydantic v2 validation, input length limits, sliding-window rate limiting, CORS allowlist, security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`), generic 500 error responses, safe PDF filenames, and no raw client text or secrets logged.
- **No unsafe HTML:** Zero `dangerouslySetInnerHTML`, `innerHTML`, or `eval`.
- **Persistence honesty:** Projects are stored solely in browser `localStorage` (`data_persistence_mode: "browser_local_storage"`). Cross-device cloud persistence and multi-user authentication are planned for Round 3.
- **Production flag safety:** `BRIEFREADY_AGENTIC_ENABLED` defaults to `false` on production until key rotation confirmation and manual visual acceptance across desktop/tablet/mobile viewports are completed.
- **External AI processing:** Submitted request text is sent from the backend to Google's Gemini API for structured extraction. Avoid submitting secrets or sensitive personal data.

---

<div align="center">

Built by **[Mansooralikhan Pattan](https://github.com/mansoorpattan2-wq)** for **CodeUnited India 2026 — Round 2**.

*BriefReady does not just summarize what a client says. It proves what the client actually specified, exposes what remains uncertain, and guards scope before development begins.*

</div>
