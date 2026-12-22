<div align="center">

<br />

# BriefReady 2.0

### Evidence-Driven Project Requirement Intelligence Platform

**Understand what the client actually specified. Expose contradictions & ambiguity. Align before you build.**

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
![Python](https://img.shields.io/badge/Python_3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/Google_Gemini-google--genai-4285F4?style=flat-square&logo=googlegemini&logoColor=white)
![ReportLab](https://img.shields.io/badge/PDF_%26_JSON_Export-ReportLab-FF7185?style=flat-square)
![CI](https://img.shields.io/badge/CI-GitHub_Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white)

<br />

**[Open Live App](https://briefready-indol-seven.vercel.app)** &nbsp;·&nbsp; **[9-Stage Pipeline](#-9-stage-intelligence-pipeline)** &nbsp;·&nbsp; **[Benchmark Lab](#-reproducible-benchmark-lab)** &nbsp;·&nbsp; **[Architecture](#-architecture)** &nbsp;·&nbsp; **[API](#-api-endpoints)** &nbsp;·&nbsp; **[Local Setup](#-local-development)**

<br />

</div>

---

## Core Principle

> **BriefReady never turns an assumption into a confirmed requirement.**

Most AI summarizers silently fill in missing features, deadlines, and budgets. BriefReady runs every client request through a **9-stage evidence-verified pipeline** that separates confirmed specifications, ambiguous/conditional wording, conflicting instructions, and absent decisions.

| Classification | Meaning | Qualitative Evidence Label |
| :--- | :--- | :--- |
| ![Confirmed](https://img.shields.io/badge/CONFIRMED-32C98A?style=flat-square) | Explicitly requested or explicitly excluded by the client | **Strong evidence** (exact quote + character offsets + semantic check) |
| ![Unclear](https://img.shields.io/badge/UNCLEAR-F5B84B?style=flat-square) | Mentioned vaguely, conditionally, or downgraded by semantic guards | **Needs clarification** / **Conflicting evidence** |
| ![Missing](https://img.shields.io/badge/MISSING-FF7185?style=flat-square) | Relevant decision absent from the original request | **Insufficient information** (never fabricates a quote; fields stay `To be confirmed`) |

*BriefReady uses explainable qualitative evidence labels rather than uncalibrated numeric confidence percentages.*

---

## What's New in BriefReady 2.0

- **9-Stage Reliability Pipeline** with transparent per-stage execution trace inside the UI.
- **Independent Semantic Consistency Verification** (`semantic_validator.py`) catching **negation inversions**, **conditional/phase-two/optional scope**, **"not decided yet" clauses**, and **vague subjective adjectives** (`modern`, `quickly`, `affordable`, `secure`).
- **Contradiction Detection** (`contradiction_validator.py`) combining verified AI conflict detection with an independent deterministic conflict detector (e.g. `"no login system"` vs. `"customers create accounts and log in"`).
- **Evidence Explorer** with immutable original request viewer, clickable highlights, exact `[start..end]` offsets, polarity tags, conflict pairs, and rejected/downgraded guardrail audit log.
- **Interactive Client Clarification Engine** with edit/add/delete, quick-answer options, impact-if-unanswered, client answer recording, and **controlled re-analysis** (`POST /api/analyze/clarify`) preserving the original request + audit trail.
- **Scope Protection & 3-State Deliverables** (`Confirmed`, `To be confirmed`, `Optional recommendation`) with acceptance criteria, dependencies, and dedicated breakdown of potential scope expansion and out-of-scope exclusions.
- **18-Section Editable Project Brief** enforcing `To be confirmed` on ungrounded timelines and budgets, paired with a **guarded Client Approval Workflow** (never auto-approved; requires explicit reviewer name & confirmation checkbox).
- **Local Project History** (`localStorage`) with search, status filtering, duplicate, and confirmed delete (honestly disclosed as browser-local, zero fake cloud sync).
- **Reproducible 32-Case Benchmark Lab** (`backend/benchmarks/` + `GET /api/benchmark` + live UI tab) with zero fabricated ChatGPT or competitor scores.
- **Upgraded Exports & Protection** — client-facing multi-page ReportLab **PDF** + structured **JSON** export (`POST /api/export/json`), in-memory sliding-window **rate limiting**, security headers middleware, and **GitHub Actions CI**.
- **10 Labelled Round 2 Demo Scenarios** including Contradiction, Negation, Conditional Phase-Two, Missing Budget & Date, Ambiguous Scope, and Scope Creep.

---

## 9-Stage Intelligence Pipeline

```mermaid
flowchart LR
    S1["1. Input\nPreservation"] --> S2["2. Gemini\nExtraction"]
    S2 --> S3["3. 17-Category\nClassification"]
    S3 --> S4["4. Verbatim\nEvidence Match"]
    S4 --> S5["5. Semantic\nVerification"]
    S5 --> S6["6. Contradiction\nDetection"]
    S6 --> S7["7. 3-State\nAssignment"]
    S7 --> S8["8. Schema & Scope\nGuardrails"]
    S8 --> S9["9. Brief & Audit\nAssembly"]
```

---

## Architecture

```mermaid
flowchart TB
    subgraph Client["Browser (React 18 + TypeScript + Vite)"]
        NAV["9-Section SaaS Workspace\nDashboard · New Analysis · Evidence Explorer\nQuestions · Deliverables & Scope · Brief\nHistory · Benchmark Lab · Settings"]
        LS["localStorage\n(Project History & Audit Trail)"]
        NAV <--> LS
    end

    subgraph Vercel["Vercel Services (Single Origin)"]
        FE["frontend service (/*)"]
        BE["backend service (/api/*)\nFastAPI · Pydantic v2 · Rate Limiter"]
    end

    subgraph Engine["BriefReady 2.0 Validation Core"]
        GS["GeminiService\n(retries + fallback routing)"]
        EV["evidence_validator.py"]
        SV["semantic_validator.py"]
        CV["contradiction_validator.py"]
        RV["response_validator.py"]
        BM["benchmarks/evaluator.py\n(32 labelled cases)"]
        PDF["pdf_service.py (ReportLab)"]
    end

    AI[("Google Gemini API\ngemini-3.5-flash-lite\nfallback: 3.8-flash")]

    Client --> FE
    Client --> BE
    BE --> GS <--> AI
    GS --> EV --> SV --> CV --> RV --> BE
    BE --> BM
    BE --> PDF
```

---

## Reproducible Benchmark Lab

Run offline anytime from `backend/`:

```bash
python -m benchmarks.run_benchmark --mode deterministic
```

Latest real deterministic validator run (**32 / 32 labelled cases passed**):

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

*Scope note: This benchmark evaluates BriefReady's deterministic validators directly using synthetic probes across 32 labelled cases. It does **not** fabricate LLM or ChatGPT comparison scores. To run live end-to-end Gemini evaluation on identical cases, run `python -m benchmarks.run_benchmark --mode live --limit 6`.*

---

## Verified Tests & Build

| Check | Result |
| :--- | :--- |
| Backend unit, API, semantic, contradiction & rate-limit tests (`pytest`) | **29 / 29 passed** (`0.46s`) |
| 32-case deterministic benchmark (`run_benchmark`) | **32 / 32 passed** |
| Frontend component & workflow tests (`vitest`) | **5 / 5 passed** |
| TypeScript strict typecheck (`tsc --noEmit`) | **0 errors** |

---

## API Endpoints

| Method | Endpoint | Description |
| :---: | :--- | :--- |
| `GET` | `/api/health` | Service status, version (`2.0.0`), AI readiness, enabled safeguards (zero secrets exposed) |
| `GET` | `/api/examples` | 10 labelled Round 2 demo scenarios across project types & edge cases |
| `POST` | `/api/analyze` | Runs the 9-stage pipeline (rate limited, `413`/`422`/`429`/`502`/`504` safe errors) |
| `POST` | `/api/analyze/clarify` | Controlled re-analysis incorporating client answers while preserving verbatim original request |
| `GET` | `/api/benchmark` | Runs and returns real 32-case deterministic validator benchmark metrics |
| `POST` | `/api/export/pdf` | Generates client-facing multi-page ReportLab PDF (18 brief sections + conflicts + audit trail) |
| `POST` | `/api/export/json` | Exports full structured JSON specification envelope (`schema_version: 2.0.0`) |

---

## Local Development

```bash
git clone https://github.com/mansoorpattan2-wq/briefready.git
cd briefready

# Backend (http://127.0.0.1:8000, docs at /api/docs)
python -m venv backend/.venv
backend\.venv\Scripts\activate   # macOS/Linux: source backend/.venv/bin/activate
pip install -r backend/requirements.txt
cp backend/.env.example backend/.env  # Set GEMINI_API_KEY
uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000

# Frontend (http://localhost:5173)
cd frontend
npm install
cp .env.example .env
npm run dev
```

---

## Security & Privacy Notes

- `GEMINI_API_KEY` stays strictly server-side; never bundled into frontend code or committed to Git.
- In-memory sliding-window rate limiting guards `/api/analyze`, `/api/analyze/clarify`, and `/api/export/*`.
- Security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`).
- No untrusted HTML rendering (`dangerouslySetInnerHTML` is never used; ReportLab XML is escaped).
- Brief history lives solely in browser `localStorage` — no external cloud database stores client briefs.
- When you analyze a request, the text is sent from the backend to Google's Gemini API for structured extraction. Avoid submitting secrets or sensitive personal data.

---

<div align="center">

Built by **[Mansooralikhan Pattan](https://github.com/mansoorpattan2-wq)** for **CodeUnited India 2026 — Round 2**.

*BriefReady does not just understand what a client says. It shows what the client actually specified, what remains uncertain, and what must be clarified before development begins.*

</div>
