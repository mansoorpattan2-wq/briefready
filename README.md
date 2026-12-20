<div align="center">

<br />

# BriefReady

### From vague requests to development-ready briefs.

**Understand the request. Expose the gaps. Align before you build.**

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
![ReportLab](https://img.shields.io/badge/PDF_Export-ReportLab-FF7185?style=flat-square)
![Deployed on Vercel](https://img.shields.io/badge/Deployed-Vercel_Services-000000?style=flat-square&logo=vercel&logoColor=white)

<br />

**[Open Live App](https://briefready-indol-seven.vercel.app)** &nbsp;·&nbsp; **[How It Works](#-how-it-works)** &nbsp;·&nbsp; **[Architecture](#-architecture)** &nbsp;·&nbsp; **[Local Setup](#-local-development)** &nbsp;·&nbsp; **[API Reference](#-api-endpoints)** &nbsp;·&nbsp; **[Roadmap](#-round-3-roadmap)**

<br />

</div>

---

## Why BriefReady?

Freelancers, independent developers, and startup teams rarely receive clean specifications. They receive messages like this over email, WhatsApp, or Slack:

> *"Build a modern website for my clothing business quickly. It should have product details and allow customers to contact me."*

Hidden inside those two sentences are unanswered questions that cause **scope creep, missed deadlines, and costly rework**:

| Before BriefReady (Ambiguous Request) | After BriefReady (Structured, Verified Brief) |
| :--- | :--- |
| "Build a **modern** website..." | Flagged **Unclear** (`"modern"`) — design references requested |
| "...for my clothing business **quickly**." | Flagged **Unclear** (`"quickly"`) — brief timeline set to **`To be confirmed`** |
| "It should have **product details**..." | **Confirmed** with exact verbatim quote; asks whether checkout/e-commerce is needed |
| "...and **allow customers to contact me**." | **Confirmed** with exact verbatim quote; flags missing contact method (form, email, phone, chat) |
| *Silent assumptions sneak into the build* | **Zero fabricated requirements** — every unstated gap is listed under **Missing** |

---

## Core Principle

> ### BriefReady never confuses AI-generated assumptions with client-confirmed requirements.

Every extracted item passes through a **deterministic Python evidence validator** before it ever reaches the UI or PDF export.

| State | Meaning | Evidence Rule |
| :--- | :--- | :--- |
| ![Confirmed](https://img.shields.io/badge/CONFIRMED-32C98A?style=flat-square) | Explicitly stated in the client's request | Must include an **exact verified quote** found verbatim in the original input |
| ![Unclear](https://img.shields.io/badge/UNCLEAR-F5B84B?style=flat-square) | Mentioned, but too vague to build safely | Quotes the ambiguous phrase and explains what measurable decision is needed |
| ![Missing](https://img.shields.io/badge/MISSING-FF7185?style=flat-square) | Relevant decision absent from the request | **Never fabricates a quote**; unresolved brief fields read **`To be confirmed`** |

---

## Key Features

- **Immutable Verbatim Viewer** — Preserves the original client message untouched, with clickable quote highlights cross-linked directly to each Confirmed or Unclear card.
- **Structured Gemini Pipeline + Fallback Routing** — Uses the official `google-genai` SDK with strict Pydantic `response_schema`, running `gemini-3.5-flash-lite` (~5–6s typical response) with automatic fallback to `gemini-3.8-flash` and `gemini-3.1-flash-lite` on transient `503`/`429`/timeout errors.
- **Deterministic Guardrails** — Rejects empty, fabricated, or ellipsis-stitched (`...`) source quotes, deduplicates requirements and questions, validates ID references, and downgrades unverified deliverables to `suggested_tbc`.
- **Prioritized Client Questions** — Actionable questions grouped and sorted by `Critical`, `Important`, and `Optional` with one-click individual or bulk copy.
- **Deliverables Checklist** — Cleanly separates **Explicitly Requested** deliverables from **Suggested (To be confirmed)** items; add, remove, confirm/unconfirm, and track completion progress.
- **Editable Project Brief** — Edit titles, overview, scope, objectives, requirements, features, deliverables, constraints, timeline, responsibilities, dependencies, and open questions—saved in `sessionStorage` with one-click reset.
- **Multi-Page PDF Export** — Generates a clean, paginated ReportLab PDF containing the user's **edited** brief, KPI summary strip, verbatim request, evidence tables, checklist, and sanitized filename.
- **7 Built-In Sample Scenarios** — Test instantly with Website, Mobile App, E-commerce, Dashboard, Automation, AI/ML, and API/Backend prompts. No sign-in required.
- **Dark & Light Themes** — Linear/Stripe-inspired dark workspace by default with an accessible light-mode toggle and responsive mobile layout.

---

## How It Works

```mermaid
flowchart LR
    A["1. Paste Raw Request"] --> B["2. Gemini Structured Extraction"]
    B --> C["3. Verbatim Evidence Validator"]
    C --> D["4. Rule-Based Normalization"]
    D --> E["5. Interactive Workspace"]
    E --> F["6. Edit Brief & Checklist"]
    F --> G["7. Copy or Export PDF"]
```

1. **Paste the raw request** — Exact characters preserved inside delimiter guards so untrusted input is analyzed as data, never executed as instructions.
2. **Structured AI analysis** — Gemini returns JSON strictly matching `RawGeminiAnalysis`.
3. **Evidence verification** — Checks exact, case-insensitive, and whitespace-normalized character spans against the original text; rejects unsupported claims and logs guardrail warnings.
4. **Normalize & ground** — Deduplicates items, sorts questions by priority, separates explicit vs. suggested deliverables, and forces `"To be confirmed"` on unstated timelines.
5. **Review, edit & export** — Cross-reference highlighted quotes, copy client questions, customize the brief, and download a formatted multi-page PDF.

---

## Architecture

BriefReady runs as a **unified full-stack Vercel Services deployment** — serving the React SPA on `/*` and the FastAPI Python backend on `/api/*` from a single origin (eliminating CORS friction), with an included `render.yaml` Blueprint if you prefer standalone Render hosting.

```mermaid
flowchart TB
    subgraph Client["Browser (No Sign-In Required)"]
        UI["React 18 + TypeScript + Vite\nTailwind CSS · React Hook Form · Zod"]
        SS["sessionStorage\n(Active Edited Brief)"]
        UI <--> SS
    end

    subgraph Edge["Vercel Services (Single Origin)"]
        FE["frontend service\nStatic Vite SPA (/*)"]
        BE["backend service\nFastAPI + Pydantic v2 (/api/*)"]
    end

    subgraph Pipeline["Requirement Intelligence Pipeline"]
        GS["GeminiService\n(google-genai SDK + fallback)"]
        EV["evidence_validator.py\n(Verbatim span matcher)"]
        RV["response_validator.py\n(Dedupe & TBC guardrails)"]
        PDF["pdf_service.py\n(ReportLab multi-page PDF)"]
    end

    AI[("Google Gemini API\ngemini-3.5-flash-lite\nfallback: 3.8-flash")]

    Client -->|"/* (SPA routes)"| FE
    Client -->|"/api/* (JSON / PDF)"| BE
    BE --> GS
    GS <-->|"Structured Output"| AI
    GS --> EV --> RV --> BE
    BE --> PDF -->|"application/pdf"| Client
```

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, TypeScript, Vite 6, Tailwind CSS, Lucide React, Axios, React Router 6, React Hook Form, Zod, Sonner |
| **Backend** | Python 3.11+, FastAPI, Pydantic v2, Pydantic Settings, Uvicorn, Python dotenv |
| **AI Engine** | Google Gemini API via official `google-genai` SDK (`gemini-3.5-flash-lite` primary + automatic fallback) |
| **PDF Engine** | ReportLab (multi-page flow layout, headers, page numbers, sanitized filenames) |
| **Testing** | Pytest + HTTPX (backend), Vitest + React Testing Library + jsdom (frontend) |
| **Hosting** | Vercel Services (`vercel.json`) — optional Render Blueprint (`render.yaml`) |

---

## Verified Test & Live Results

| Check | Result |
| :--- | :--- |
| Backend unit & API tests (`pytest`) | **18 / 18 passed** (0.43s) |
| Frontend component tests (`vitest`) | **5 / 5 passed** (validation, loading, errors, editing, checklist, clipboard) |
| TypeScript strict check (`tsc --noEmit`) | **0 errors** |
| Production Vite build (`npm run build`) | **Passed** (`dist/` built cleanly in 7.47s) |
| Live production `/api/analyze` (`vercel`) | **200 OK in 5.5s** (`gemini-3.5-flash-lite`, `WARN=0`, `timeline='To be confirmed'`) |
| Live production `/api/export/pdf` (`vercel`) | **200 OK** (9,088-byte valid `%PDF-` document) |
| Multi-category live validation | **6 / 6 categories passed** (Website, Mobile App, E-commerce, Dashboard, Automation, AI/ML) |

---

## Project Structure

```text
briefready/
├── vercel.json                        # Unified Vercel Services config (frontend + backend)
├── render.yaml                        # Optional Render Web Service blueprint
├── README.md
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI entrypoint, CORS, safe exception handlers
│   │   ├── core/                      # Typed env config & structured logging
│   │   ├── routes/                    # health, examples, analysis, export
│   │   ├── schemas/                   # Strict Pydantic request/response/LLM contracts
│   │   ├── prompts/                   # Reusable system & user prompt templates
│   │   ├── validators/                # Verbatim evidence & rule-based normalization
│   │   └── services/                  # Gemini, analysis, evidence, questions, brief, PDF
│   ├── tests/                         # Pytest suite (mocked AI + validators + PDF)
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── components/
    │   │   ├── common/                # Button, Badge, Card, Skeleton, ErrorBoundary
    │   │   ├── layout/                # AppHeader, AppFooter
    │   │   ├── request/               # Input panel, legend, examples, loading stepper
    │   │   ├── analysis/              # KPI summary, 3-state cards, workspace tabs
    │   │   ├── evidence/              # Immutable request viewer w/ quote highlights
    │   │   ├── questions/             # Prioritized questions & clipboard copy
    │   │   ├── checklist/             # Confirmed vs. TBC deliverables checklist
    │   │   ├── editor/                # Full brief editor & editable list sections
    │   │   └── export/                # PDF download & copy actions bar
    │   ├── pages/                     # Workspace, How It Works, Product
    │   ├── services/api.ts            # Axios API client
    │   ├── hooks/                     # Session recovery & theme management
    │   ├── types/api.ts               # Mirror TypeScript API interfaces
    │   ├── utils/                     # Formatters, clipboard, sessionStorage, cn
    │   └── test/                      # Vitest setup, fixtures, component tests
    ├── vercel.json                    # Standalone frontend SPA rewrite config
    └── .env.example
```

---

## Local Development

### Prerequisites
- **Python 3.11+**
- **Node.js 20+** and **npm**
- A **Google Gemini API key** from [Google AI Studio](https://aistudio.google.com/apikey)

### 1. Clone the repository

```bash
git clone https://github.com/mansoorpattan2-wq/briefready.git
cd briefready
```

### 2. Start the Backend

```bash
python -m venv backend/.venv

# Windows PowerShell
backend\.venv\Scripts\activate
# macOS / Linux
source backend/.venv/bin/activate

pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
# Open backend/.env and set GEMINI_API_KEY=<your-key>

uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

Interactive OpenAPI docs: `http://127.0.0.1:8000/api/docs`

### 3. Start the Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api/*` directly to `http://127.0.0.1:8000`.

---

## Environment Variables

<details>
<summary><b>Backend (<code>backend/.env</code>)</b></summary>

| Variable | Default | Description |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | *(required)* | Google Gemini API key (kept strictly server-side) |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Primary Gemini model for fast structured extraction |
| `GEMINI_FALLBACK_MODELS` | `gemini-3.8-flash,gemini-3.1-flash-lite` | Comma-separated fallback models on transient errors |
| `GEMINI_TIMEOUT_SECONDS` | `30` | Timeout in seconds per upstream Gemini call attempt |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed frontend origins |
| `MAX_REQUEST_LENGTH` | `12000` | Maximum allowed project request length (chars) |
| `MIN_REQUEST_LENGTH` | `15` | Minimum required project request length (chars) |
| `APP_ENV` | `development` | `development` or `production` |
| `LOG_LEVEL` | `INFO` | Application logging level |

</details>

<details>
<summary><b>Frontend (<code>frontend/.env</code>)</b></summary>

| Variable | Default | Description |
| :--- | :--- | :--- |
| `VITE_API_BASE_URL` | `""` (relative `/api`) | Leave empty for same-origin Vercel Services or Vite proxy; set to backend URL for split hosting |

</details>

---

## API Endpoints

| Method | Endpoint | Description |
| :---: | :--- | :--- |
| `GET` | `/api/health` | Service status, version, and whether `GEMINI_API_KEY` is configured (no secrets exposed) |
| `GET` | `/api/examples` | Returns 7 sample project requests across distinct categories |
| `POST` | `/api/analyze` | Validates input (`422`/`413`), runs Gemini + evidence/rule validation, returns typed `AnalysisResponse` |
| `POST` | `/api/export/pdf` | Accepts the user's edited brief payload and streams a downloadable multi-page `application/pdf` |

---

## Running Tests & Build

```bash
# Backend test suite (mocked Gemini + validator + PDF tests)
backend/.venv/Scripts/pytest backend/tests -v

# Frontend test suite
npm --prefix frontend test

# TypeScript strict typecheck
npm --prefix frontend run typecheck

# Production frontend build
npm --prefix frontend run build
```

---

## Deployment

### Option A — Unified Vercel Services *(Active Production Setup)*
The repository ships with a root [`vercel.json`](./vercel.json) that deploys both `frontend` (`Vite`) and `backend` (`FastAPI`) under one domain with zero CORS issues:
1. Import this repo in Vercel (or run `vercel deploy --prod`).
2. Add environment variables in Vercel Project Settings → Environment Variables: `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_FALLBACK_MODELS`, `GEMINI_TIMEOUT_SECONDS`, `APP_ENV=production`, `CORS_ORIGINS`.
3. Every push to `main` triggers an automatic production deploy.

### Option B — Split Hosting (Render + Vercel)
- **Backend (Render):** Use the included [`render.yaml`](./render.yaml) Blueprint (`rootDir: backend`, `startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check `/api/health`).
- **Frontend (Vercel):** Set Root Directory to `frontend` and configure `VITE_API_BASE_URL=https://<your-render-service>.onrender.com`.

---

## Current Limitations

- **Session-only persistence** — No accounts or cloud database; edited briefs live in browser `sessionStorage`.
- **Human review required** — Deterministic validators verify quote grounding, not full domain or business judgment.
- **Upstream API variance** — Transient Gemini `503` responses occasionally trigger automatic fallback to `gemini-3.8-flash` (adding ~15–20s).

---

## Round 3 Roadmap

1. **Advanced Evidence Intelligence** — Deeper clause-level traceability and contradiction detection across requirements.
2. **Context-Aware Clarification Engine** — Project-type-aware question prioritization and dependency-based follow-ups.
3. **Scope Consistency & Change Detection** — Comparing updated client messages against saved briefs to surface added, modified, or removed requirements.

---

<div align="center">

Built by **[Mansooralikhan Pattan](https://github.com/mansoorpattan2-wq)** for **CodeUnited India 2026 — Round 2**.

*Great projects start with clear requirements.*

</div>
