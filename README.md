# BriefReady

**From vague requests to development-ready briefs.**

> Understand the request. Expose the gaps. Align before you build.

- **Live Demo:** https://briefready-indol-seven.vercel.app
- **GitHub Repository:** https://github.com/mansoorpattan2-wq/briefready

BriefReady is an AI-powered project requirements intelligence platform built for **CodeUnited India 2026 — Round 2**. It transforms informal client project requests into structured, evidence-verified, editable project briefs so developers, freelancers, and small teams align on scope before writing a single line of code.

---

## 1. Problem Statement

Freelancers, independent developers, and startup teams frequently receive informal project requests over email, chat, or messaging apps—for example:

> *"Build a modern website for my clothing business quickly. It should have product details and allow customers to contact me."*

These requests leave critical scope decisions unstated: exact deadline, number of pages, meaning of "modern", product image/copy ownership, and contact method. When developers fill in those gaps silently, projects suffer from scope creep, missed deadlines, and rework.

## 2. Solution & Core Differentiator

BriefReady converts raw client text into a structured, reviewable requirements workspace containing:

1. **Verbatim Original Request Viewer** with interactive quote highlighting
2. **Confirmed Requirements** — strictly backed by verified verbatim quotes from the input
3. **Unclear Requirements** — ambiguous wording flagged with explanation & clarification needed
4. **Missing Information** — relevant unstated scope gaps (zero fabricated quotes)
5. **Prioritized Client Clarification Questions** (`Critical`, `Important`, `Optional`) with one-click copy
6. **Deliverables Checklist** clearly separating explicitly requested vs. suggested (`To be confirmed`) items
7. **Editable Project Brief** persisted in the browser session with reset support
8. **Multi-Page PDF Export** generated directly from the user's edited brief

### Central Principle

> **BriefReady never confuses AI-generated assumptions with client-confirmed requirements.**

- **Confirmed** means explicitly stated and quote-verified against the original input.
- **Unclear** means mentioned but insufficiently defined.
- **Missing** means absent and requires clarification.
- Unresolved brief fields explicitly display **`To be confirmed`**.

---

## 3. Key Features

- **Structured Gemini AI Pipeline** using the official `google-genai` Python SDK and Pydantic `response_schema`
- **Deterministic Evidence Validator** rejecting empty, fabricated, or stitched (`...`) source quotes
- **Rule-Based Response Normalization** deduplicating items/questions, validating ID references, downgrading unverified deliverables to `suggested_tbc`, and enforcing `To be confirmed` on ungrounded timelines
- **7 Built-In Sample Scenarios** spanning Website, Mobile App, E-commerce, Dashboard, Automation, AI/ML, and API/Backend
- **Interactive Cross-Reference Highlighting** linking source quotes directly to requirement cards
- **Copy-to-Clipboard Controls** for original request, individual/all questions, deliverables, and complete brief
- **Session Persistence** via `sessionStorage` (no sign-in or cloud database required)
- **Dark & Light Theme Support** with a Linear/Stripe-inspired dark workspace default
- **ReportLab PDF Export** with branding, KPI summary strip, headers, page numbers, sanitized filenames, and full edited brief content

---

## 4. Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, Lucide React, Axios, React Router, React Hook Form, Zod, Sonner |
| Backend | Python, FastAPI, Pydantic v2, Pydantic Settings, Uvicorn, Python dotenv |
| AI | Google Gemini API (`google-genai` SDK, `gemini-3.5-flash-lite` default with fallback) with structured output |
| PDF Export | ReportLab |
| Testing | Pytest + HTTPX (backend), Vitest + React Testing Library (frontend) |
| Deployment | Vercel (frontend), Render (backend) |

---

## 5. Architecture

```mermaid
flowchart LR
    U["User / Judge Browser"] --> FE["React + TypeScript + Vite Frontend"]
    FE -->|POST /api/analyze| API["FastAPI Backend"]
    FE -->|GET /api/examples| API
    FE -->|POST /api/export/pdf| API
    API --> G["GeminiService (google-genai SDK)"]
    G -->|Structured JSON| V["Evidence & Rule-Based Validators"]
    V --> S["Question, Brief & Evidence Services"]
    S -->|Typed AnalysisResponse| FE
    FE -->|Edited Brief State| PDF["ReportLab PDF Service"]
    PDF -->|application/pdf| U
```

---

## 6. Folder Structure

```text
brief-ready/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app, CORS, exception handlers
│   │   ├── core/                      # Settings & structured logging
│   │   ├── routes/                    # health, examples, analysis, export
│   │   ├── schemas/                   # Strict Pydantic request/response/LLM contracts
│   │   ├── prompts/                   # Reusable system & user prompt templates
│   │   ├── validators/                # Verbatim evidence & rule-based normalization
│   │   └── services/                  # Gemini, analysis, evidence, questions, brief, PDF
│   ├── tests/                         # Pytest suite (mocked AI + validator + PDF tests)
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── common/                # Button, Badge, Card, Skeleton, ErrorBoundary
│   │   │   ├── layout/                # AppHeader, AppFooter
│   │   │   ├── request/               # Input panel, legend, examples, loader
│   │   │   ├── analysis/              # Summary bar, requirements panel, workspace
│   │   │   ├── evidence/              # Verbatim viewer with quote highlights
│   │   │   ├── questions/             # Prioritized questions list
│   │   │   ├── checklist/             # Confirmed vs. TBC deliverables checklist
│   │   │   ├── editor/                # Full brief editor & editable lists
│   │   │   └── export/                # Export actions bar
│   │   ├── pages/                     # Workspace, How It Works, Product
│   │   ├── services/api.ts            # Axios API client
│   │   ├── hooks/                     # Session & theme hooks
│   │   ├── types/api.ts               # Matching TypeScript contracts
│   │   ├── utils/                     # Formatters, clipboard, storage, cn
│   │   └── test/                      # Vitest setup, fixtures, component tests
│   ├── vercel.json
│   └── .env.example
├── render.yaml
├── .gitignore
└── README.md
```

---

## 7. Local Development Setup

### Prerequisites
- Python 3.11+
- Node.js 20+ and npm
- A Google Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)

### Backend Setup

```bash
# From project root
python -m venv backend/.venv

# Windows PowerShell
backend\.venv\Scripts\activate
# macOS / Linux
source backend/.venv/bin/activate

pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
# Edit backend/.env and set GEMINI_API_KEY=<your-key>

uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

Interactive API documentation is available at `http://127.0.0.1:8000/api/docs`.

### Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open `http://localhost:5173`. In local development, Vite proxies `/api/*` requests to `http://127.0.0.1:8000` (or set `VITE_API_BASE_URL` directly).

---

## 8. Environment Variables

### Backend (`backend/.env`)

| Variable | Default | Description |
| --- | --- | --- |
| `GEMINI_API_KEY` | *(required)* | Google Gemini API key (server-side only) |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Primary Gemini model ID for fast structured output |
| `GEMINI_FALLBACK_MODELS` | `gemini-3.8-flash,gemini-3.1-flash-lite` | Comma-separated fallback models on transient 503/429/timeout |
| `GEMINI_TIMEOUT_SECONDS` | `30` | Timeout per upstream AI request attempt |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed frontend origins |
| `MAX_REQUEST_LENGTH` | `12000` | Maximum input characters |
| `MIN_REQUEST_LENGTH` | `15` | Minimum input characters |
| `APP_ENV` | `development` | `development` or `production` |
| `LOG_LEVEL` | `INFO` | Logging level |

### Frontend (`frontend/.env`)

| Variable | Default | Description |
| --- | --- | --- |
| `VITE_API_BASE_URL` | `http://127.0.0.1:8000` | Backend base URL (no trailing slash) |

---

## 9. API Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Service status, version, and whether AI key is configured (never exposes keys) |
| `GET` | `/api/examples` | Returns 7 sample project requests across distinct categories |
| `POST` | `/api/analyze` | Validates input, calls Gemini, runs evidence/rule validation, returns `AnalysisResponse` |
| `POST` | `/api/export/pdf` | Accepts edited brief payload, generates downloadable multi-page PDF |

---

## 10. Running Tests & Build

```bash
# Backend tests (mocked AI provider + evidence validation + PDF export)
backend/.venv/Scripts/pytest backend/tests -v

# Frontend tests
npm --prefix frontend test

# TypeScript check
npm --prefix frontend run typecheck

# Production frontend build
npm --prefix frontend run build
```

---

## 11. Deployment

### Backend — Render
1. Push repository to GitHub (confirm `backend/.env` is **not** committed).
2. In Render, create a **New Web Service** connected to the repo (or deploy via `render.yaml`).
3. Root directory: `backend`
4. Build command: `pip install -r requirements.txt`
5. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
6. Health check path: `/api/health`
7. Set environment variables: `GEMINI_API_KEY`, `GEMINI_MODEL=gemini-3.5-flash-lite`, `GEMINI_FALLBACK_MODELS=gemini-3.8-flash,gemini-3.1-flash-lite`, `APP_ENV=production`, and `CORS_ORIGINS=https://<your-vercel-domain>.vercel.app`.

### Frontend — Vercel
1. Import the repository in Vercel.
2. Root directory: `frontend`
3. Framework preset: `Vite` (uses `npm run build` → `dist`, SPA routing configured via `frontend/vercel.json`).
4. Set `VITE_API_BASE_URL=https://<your-render-backend>.onrender.com`.
5. Deploy and verify `https://<your-vercel-domain>.vercel.app` can reach `/api/health` and run an analysis end-to-end.

---

## 12. Current Limitations

- **No authentication or cloud database** — working analyses live in the user's current browser session (`sessionStorage`) only.
- **AI output still requires human review** — deterministic evidence checks prevent fabricated quotes, but nuanced scope judgment remains a human responsibility.
- **Rate limits & cold starts** — free-tier Gemini quotas or Render sleeping instances may briefly delay the first request.

## 13. Planned Future Improvements (Round 3 Roadmap)

1. **Advanced Evidence Intelligence** — deeper source traceability and contradiction detection across clauses.
2. **Context-Aware Clarification Engine** — project-type-aware question prioritization and dependency trees.
3. **Scope Consistency & Change Detection** — comparing revised client messages against saved briefs to highlight added, modified, or removed requirements.
