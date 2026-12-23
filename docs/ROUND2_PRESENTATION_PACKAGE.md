# BriefReady 2.5 — Round 2 Competition Presentation Package

**Live Production URL:** https://briefready-indol-seven.vercel.app  
**GitHub Repository:** https://github.com/mansoorpattan2-wq/briefready

---

## 1. Product Overview
**BriefReady** is an evidence-driven, hybrid multi-agent project requirement intelligence platform. It converts incomplete, ambiguous, or contradictory client requests into verified, clarified, and review-ready preliminary project briefs.

> **Core philosophy:** *AI agents interpret. Deterministic validators verify. Humans approve.*

## 2. Problem Statement
Freelancers, agencies, and startup teams receive informal project requests via email, WhatsApp, and chat. Generic AI summarizers silently invent budgets, timelines, login systems, and payment integrations — causing scope creep, delivery disputes, and expensive rework.

## 3. Proposed Solution
A hybrid three-agent LangGraph pipeline paired with deterministic Python validation guards and human-in-the-loop clarification & approval workflows. No assumption becomes a confirmed requirement without verified verbatim evidence.

## 4. System Architecture Diagram

```mermaid
flowchart TB
    U["Developer / Client Browser\nReact 18 · TypeScript · Tailwind"] --> FE["Vercel Frontend Service (/*)"]
    U --> BE["Vercel Backend Service (/api/*)\nFastAPI · Pydantic v2 · Rate Limiter"]
    BE --> LG["LangGraph 3-Agent Orchestrator\n(BRIEFREADY_AGENTIC_ENABLED)"]
    BE --> LEG["Legacy 9-Stage Pipeline\n(/api/analyze — default live)"]
    LG --> GEM["GeminiStructuredAdapter\n(google-genai · fallback chain)"]
    LG --> DET["Deterministic Validators\n(Evidence · Semantic · Contradiction · Dedupe)"]
    BE --> EXP["ReportLab PDF & JSON Exports"]
```

## 5. Three-Agent Workflow Diagram

```mermaid
flowchart LR
    S(["START"]) --> RA["Requirement Agent\nExtracts A-M items\nCONFIRMED/INFERRED/UNCLEAR/\nCONDITIONAL/DEFERRED"]
    RA --> EVA["Evidence Verification Agent\nVerbatim offsets + negation +\nconditional + contradiction veto"]
    EVA --> CA["Clarification Agent\nContextual prioritized questions;\nskips LLM if 0 gaps;\ndeterministic fallback on outage"]
    CA --> PB["Preliminary Brief\n(PRELIMINARY / REQUIRES\nHUMAN REVIEW)"]
    PB --> HR["Human Review & Approval"]
    HR --> E(["END"])
```

## 6. Technology Stack
- **Frontend:** React 18, TypeScript, Vite 6, Tailwind CSS, Lucide React, Axios, React Hook Form, Zod, Sonner
- **Backend:** Python 3.12 (prod) / 3.14 (local), FastAPI, Pydantic v2, LangGraph 1.3.5, ReportLab
- **AI Provider:** Google Gemini API (`gemini-3.5-flash-lite` primary + fallback `gemini-3.8-flash`, `gemini-3.1-flash-lite`) via provider-independent `StructuredLLMAdapter`
- **Hosting & CI:** Vercel Services (`vercel.json`), optional Render Blueprint (`render.yaml`), GitHub Actions CI (`.github/workflows/ci.yml`)

## 7. Three Committed Round 2 Improvements
1. **Requirement Intelligence Agent** (`requirement_agent.py`): Extracts structured requirements across 13 categories with 5 classifications (`CONFIRMED`, `INFERRED`, `UNCLEAR`, `CONDITIONAL`, `DEFERRED`), verbatim quotes, and source offsets without fabricating budget/timeline.
2. **Evidence Verification Agent** (`evidence_verification_agent.py`): Purely deterministic veto authority reusing verbatim quote validation, semantic negation/conditional/vague checks, deduplication, and contradiction detection.
3. **Context-Aware Clarification Agent** (`clarification_agent.py`): Generates prioritized questions strictly from verified gaps & contradictions, skips LLM calls when zero gaps exist, supports `answered`/`unknown`/`deferred`/`skipped` states, and powers controlled re-analysis (`POST /api/agentic/analyze/clarify`).

## 8. Five-Minute Live Demo Script
- **0:00–0:45 — Opening & Control Center:** Show the **Agent Intelligence Control Center** (`Agents (3)`) and state our core principle: *AI interprets, validators verify, humans approve.*
- **0:45–1:45 — Scenario A (Incomplete College Platform):** Click **Scenario A · College Platform** on New Analysis → run analysis → show extracted requirements, vague terms (`fast`, `mobile-friendly`), missing payment/roles/hosting gaps, and `To be confirmed` budget/timeline.
- **1:45–2:45 — Scenario B (Offline vs. Instant Cloud Conflict):** Run **Scenario B · Offline vs Cloud Conflict** → highlight both conflicting verbatim sentences preserved side-by-side (`CON-01`) and the auto-generated `CRITICAL` resolution question.
- **2:45–3:30 — Scenario C (Conditional Phase 2):** Run **Scenario C · Conditional Phase 2** → show the mobile app is classified `CONDITIONAL`/`DEFERRED`, NOT confirmed Phase 1 deliverable.
- **3:30–4:30 — Clarification → Re-Analysis → Brief & Exports:** Answer/defer/skip questions, run controlled re-analysis, open **Project Brief** showing `PRELIMINARY / REQUIRES HUMAN REVIEW` + guarded approval checkbox, export **PDF** & **JSON**.
- **4:30–5:00 — Benchmark Lab:** Open **Benchmark Lab** to show the unchanged **32/32 deterministic validator suite** AND the separate **4/4 Round 2 agentic workflow suite** (zero fabricated competitor scores).

## 9. Testing & Benchmark Evidence
- **Original 32-Case Deterministic Benchmark:** `32 / 32 passed` (unchanged expectations — `66/66` evidence recall, `32/32` fabricated quotes rejected, `7/7` negation, `6/6` conditional, `TP=4 FP=0 FN=0 TN=28` contradiction, `29/29` TBC timeline/budget).
- **Separate Agentic Workflow Benchmark (`GET /api/benchmark/agentic`):** `4 / 4 passed` (Scenarios A, B, C + Negation guard, deterministic mock adapter — zero invented LLM accuracy claims).
- **Automated Pytest Suite:** Covers legacy pipeline, semantic/contradiction guards, Stage 1 & 2 LangGraph agents, Round 2 Scenarios A–C, agentic clarification re-analysis, rate limiting, and PDF/JSON exports.

## 10. Security & Privacy
- `GEMINI_API_KEY` stays strictly server-side; zero secrets in frontend bundle or Git history.
- Sliding-window per-IP rate limiting + security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
- No `dangerouslySetInnerHTML`; ReportLab XML escaped; sanitized PDF/JSON filenames.
- Experimental flag `BRIEFREADY_AGENTIC_ENABLED=false` protects production until staging verification completes.

## 11. Known Limitations
- Browser `localStorage` persistence only (no cloud DB/cross-device sync yet).
- In-memory rate limiter resets across serverless cold starts.
- Optimized for English input; multilingual rules planned.
- Live LLM responses remain subject to upstream API latency/transient `503` fallback.

## 12. Round 3 Roadmap (Out of Scope for Round 2)
- Dedicated **Scope & Risk Intelligence Agent**
- Dedicated **Advanced Brief Compiler Agent**
- Advanced **Ambiguity & Contradiction Agent**
- **Supabase Postgres** persistence for cloud history, auth, and tokenized shareable approval links
- Multi-model evaluation, continuous requirement change detection, and multi-user governance
