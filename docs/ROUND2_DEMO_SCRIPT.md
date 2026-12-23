# BriefReady 2.5 — Round 2 Live Demo Script (5–7 Minutes)

> **Presenter Note:** All live outputs depend on the configured Gemini model (`gemini-3.5-flash-lite` primary with fallbacks). The illustrative expectations below describe verified test observations — **always read what appears on screen**, never claim hardcoded outputs.

---

## Minute 0:00–0:45 — The Problem

- Open **Dashboard** (`https://briefready-indol-seven.vercel.app/`).
- Say: *"Freelancers and teams receive vague client messages like 'build a modern college portal with payments and reports quickly.' Standard AI tools summarize politely — and silently invent deadlines, budgets, and scope. BriefReady enforces one rule: **AI agents interpret. Deterministic validators verify. Humans approve.**"*
- Point out the honest empty/live project counters (no fabricated metrics).

## Minute 0:45–1:45 — Submit a Realistic Client Request

- Open **New Analysis**.
- Enter Project Name: `CampusConnect Portal`, Client: `Demo College`.
- Click **Scenario A · College Platform** (or paste):
  > *"Build an online platform for a college. Students should register and access courses. Admins should manage the platform. Include payments and reports. It should be fast, secure and mobile-friendly."*
- Toggle **Experimental 3-Agent Mode** (when `BRIEFREADY_AGENTIC_ENABLED=true` on the active backend; otherwise run the default 9-stage legacy pipeline — both enforce the same deterministic evidence validators).
- Click **Analyze Request**.

## Minute 1:45–2:45 — Agent Control Center & Evidence Verification

- On **Agents (3)** (or **Evidence Explorer** in legacy mode), walk through:
  - **Requirement Agent:** real node status & execution duration (`ms`).
  - **Evidence Verification Agent:** verified quotes with exact `[start..end]` character offsets.
  - **Unsupported Rejection:** highlight any rejected non-verbatim quote (for example, in live testing, Gemini split `"Include payments and reports."` into `"Include payments."` and `"Include reports."` — BriefReady **rejected** both rather than promoting non-verbatim quotes as confirmed).
  - **Ambiguity Guard:** subjective adjectives (`fast`, `secure`, `mobile-friendly`) stay `UNCLEAR`, never silently confirmed.

## Minute 2:45–3:30 — Optional Bonus Scenarios (30 sec each if time allows)

- **Scenario B (Contradiction):** `"The application must work completely offline. All user actions must also synchronize instantly with the cloud."` → Flagged conflict `CON-01` quoting both clauses.
- **Scenario C (Conditional / Phase 2):** `"Mobile application is required for Phase 2 if the initial web platform succeeds."` → Classified `DEFERRED` (not Phase 1 confirmed).

## Minute 3:30–4:45 — Contextual Clarification & Four Statuses

- Open **Client Questions**.
- Demonstrate the four preserved statuses (in agentic mode):
  1. **Answered:** Select quick option or enter `"Use Razorpay for fee payments; launch target August 1, 2027."`
  2. **Unknown:** Mark one question `Unknown` (stale draft text is never leaked as an answer).
  3. **Deferred:** Mark one question `Defer`.
  4. **Skipped:** Mark one question `Skip`.
- Click **Re-Analyze with Responses**.
- Mention duplicate-click protection (`useRef` guard prevents duplicate requests) and immutable original request handling.

## Minute 4:45–5:45 — Updated Brief, Audit Trail & Exports

- Show updated requirement list (`Razorpay` captured from explicit client answer; `budget` still `To be confirmed`).
- Show **analysis version incremented (`v1 → v2`)** and **append-only audit trail** (`agentic_analysis` → `agentic_reanalysis`).
- Open **Project Brief** — show the guarded client approval flow (cannot record approval without reviewer name + explicit confirmation checkbox).
- Demonstrate **PDF** and **JSON** export buttons.

## Minute 5:45–6:30 — Why BriefReady ≠ "Just Use ChatGPT"

- Open **Benchmark Lab**.
- Show **32/32 deterministic guardrail checks** (`evidence validity 66/66`, `unsupported rejection 32/32`, `negation 7/7`, `conditional 6/6`, `contradictions TP=4 FP=0 FN=0 TN=28`, `TBC timeline/budget 29/29`) and the separate **4/4 agentic workflow suite**.
- Close honestly: *"We don't claim AI is hallucination-free. Instead, we pair AI extraction with independent deterministic validation, human approval, and reproducible benchmarks. Data currently persists locally in the browser (`localStorage`), with cloud collaboration planned for Round 3."*
