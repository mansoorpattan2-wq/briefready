"""Deterministic reproducible benchmark evaluator for BriefReady's validation layers."""

import json
from pathlib import Path
from typing import Any, Dict, List

from app.schemas.analysis import (
    RawBriefDraft,
    RawConfirmedItem,
    RawGeminiAnalysis,
    RawMissingItem,
    RawUnclearItem,
)
from app.schemas.requirement import (
    Classification,
    Priority,
    RequirementPolarity,
)
from app.services.analysis_service import build_analysis_response
from app.validators.contradiction_validator import verify_and_detect_contradictions
from app.validators.evidence_validator import validate_source_phrase
from app.validators.semantic_validator import verify_semantic_consistency

DATASET_PATH = Path(__file__).resolve().parent / "dataset.json"


def load_benchmark_dataset() -> List[Dict[str, Any]]:
    with DATASET_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def run_deterministic_benchmark() -> Dict[str, Any]:
    """
    Evaluate BriefReady's deterministic validators against the 32 labelled cases.

    This measures ONLY the deterministic guardrails (verbatim quote validation,
    hallucination rejection, semantic negation/conditional guards, duplicate removal,
    contradiction detection, and TBC timeline/budget enforcement) — it does NOT
    fabricate LLM or competitor scores.
    """
    dataset = load_benchmark_dataset()

    valid_quote_checks = 0
    valid_quote_passed = 0
    fabricated_probes = 0
    fabricated_rejected = 0
    negation_cases = 0
    negation_caught = 0
    conditional_cases = 0
    conditional_downgraded = 0
    contradiction_tp = 0
    contradiction_fp = 0
    contradiction_fn = 0
    contradiction_tn = 0
    duplicate_cases = 0
    duplicate_removed = 0
    tbc_timeline_checks = 0
    tbc_timeline_passed = 0
    tbc_budget_checks = 0
    tbc_budget_passed = 0
    category_counts: Dict[str, int] = {}
    case_results: List[Dict[str, Any]] = []

    for case in dataset:
        text = case["request_text"]
        cat = case["category"]
        category_counts[cat] = category_counts.get(cat, 0) + 1
        passed_checks = 0
        total_checks = 0
        notes: List[str] = []

        # 1. Valid verbatim quotes must pass
        for quote in case.get("expected_confirmed", []):
            valid_quote_checks += 1
            total_checks += 1
            m = validate_source_phrase(text, quote)
            if m.is_valid:
                valid_quote_passed += 1
                passed_checks += 1
            else:
                notes.append(f"Missed expected quote: {quote!r}")

        # 2. Fabricated quotes must be rejected
        probe = case.get("fabricated_probe")
        if probe:
            fabricated_probes += 1
            total_checks += 1
            m_bad = validate_source_phrase(text, probe)
            if not m_bad.is_valid:
                fabricated_rejected += 1
                passed_checks += 1
            else:
                notes.append(f"Fabricated probe unexpectedly matched: {probe!r}")

        # 3. Negation inversion guard
        neg_phrase = case.get("expected_negation_phrase")
        if neg_phrase:
            negation_cases += 1
            total_checks += 1
            m_neg = validate_source_phrase(text, neg_phrase)
            sem = verify_semantic_consistency(
                original_request=text,
                requirement_text="Include the requested feature",  # deliberately inverted!
                source_phrase=m_neg.matched_phrase or neg_phrase,
                start=m_neg.start,
                end=m_neg.end,
                proposed_classification=Classification.CONFIRMED,
                proposed_polarity=RequirementPolarity.AFFIRMATIVE,
            )
            if sem.downgraded and sem.final_polarity == RequirementPolarity.NEGATED:
                negation_caught += 1
                passed_checks += 1
            else:
                notes.append(f"Negation guard missed inversion for: {neg_phrase!r}")

        # 4. Conditional/future scope guard
        cond_phrase = case.get("expected_conditional_phrase")
        if cond_phrase:
            conditional_cases += 1
            total_checks += 1
            m_cond = validate_source_phrase(text, cond_phrase)
            sem = verify_semantic_consistency(
                original_request=text,
                requirement_text="Build this feature in the initial release",
                source_phrase=m_cond.matched_phrase or cond_phrase,
                start=m_cond.start,
                end=m_cond.end,
                proposed_classification=Classification.CONFIRMED,
                proposed_polarity=RequirementPolarity.AFFIRMATIVE,
            )
            if sem.downgraded and sem.final_classification == Classification.UNCLEAR:
                conditional_downgraded += 1
                passed_checks += 1
            else:
                notes.append(f"Conditional guard missed phrase: {cond_phrase!r}")

        # 5. Deterministic contradiction detection (without LLM hints)
        detected, _ = verify_and_detect_contradictions(text, [])
        expected_topic = case.get("expected_contradiction_topic")
        total_checks += 1
        if expected_topic:
            if any(c.topic.lower() == expected_topic.lower() for c in detected):
                contradiction_tp += 1
                passed_checks += 1
            else:
                contradiction_fn += 1
                notes.append(f"Missed expected contradiction: {expected_topic!r}")
        else:
            if not detected:
                contradiction_tn += 1
                passed_checks += 1
            else:
                contradiction_fp += 1
                notes.append(f"False-positive contradiction: {[c.topic for c in detected]}")

        # 6. Duplicate requirement + TBC timeline/budget guard via full deterministic assembler
        first_quote = case["expected_confirmed"][0] if case.get("expected_confirmed") else text[:20]
        raw_items = [
            RawConfirmedItem(
                id="C1",
                requirement=first_quote,
                source_phrase=first_quote,
                explanation="Probe.",
                priority=Priority.IMPORTANT,
            ),
            RawConfirmedItem(
                id="C2",
                requirement=f"{first_quote}!",  # deliberate duplicate
                source_phrase=first_quote,
                explanation="Duplicate probe.",
                priority=Priority.IMPORTANT,
            ),
            RawConfirmedItem(
                id="C3",
                requirement="Hallucinated feature",
                source_phrase=probe or "nonexistent quantum sync module",
                explanation="Fabricated probe.",
                priority=Priority.CRITICAL,
            ),
        ]
        raw_unclear = [
            RawUnclearItem(
                id=f"U{i}",
                requirement=f"Clarify {u}",
                source_phrase=u,
                explanation="Vague.",
                clarification_needed="Define.",
                suggested_question="Define?",
            )
            for i, u in enumerate(case.get("expected_unclear", []), start=1)
        ]
        raw_missing = [
            RawMissingItem(id=f"M{i}", field=m, reason="Gap.")
            for i, m in enumerate(case.get("expected_missing", []), start=1)
        ]
        assembled = build_analysis_response(
            text,
            RawGeminiAnalysis(
                project_title=case["title"],
                project_category=cat,
                confirmed_requirements=raw_items,
                unclear_requirements=raw_unclear,
                missing_information=raw_missing,
                brief=RawBriefDraft(
                    title=case["title"],
                    executive_summary="Overview.",
                    business_objective="To be confirmed",
                    target_audience="To be confirmed",
                    confirmed_scope="Scope.",
                    timeline="ASAP" if case.get("timeline_must_be_tbc") else "2027-05-15",
                    budget="affordable" if case.get("budget_must_be_tbc") else "$2,500",
                ),
            ),
            model_used="deterministic-benchmark-probe",
        )

        # Duplicate check on first two cases of duplicate category (and everywhere!)
        if cat == "duplicate":
            duplicate_cases += 1
            total_checks += 1
            if assembled.summary.confirmed_count == 1:
                duplicate_removed += 1
                passed_checks += 1
            else:
                notes.append("Duplicate requirement was not deduplicated.")

        if case.get("timeline_must_be_tbc"):
            tbc_timeline_checks += 1
            total_checks += 1
            if assembled.brief.timeline == "To be confirmed":
                tbc_timeline_passed += 1
                passed_checks += 1
            else:
                notes.append(f"Ungrounded timeline leaked: {assembled.brief.timeline!r}")

        if case.get("budget_must_be_tbc"):
            tbc_budget_checks += 1
            total_checks += 1
            if assembled.brief.budget == "To be confirmed":
                tbc_budget_passed += 1
                passed_checks += 1
            else:
                notes.append(f"Ungrounded budget leaked: {assembled.brief.budget!r}")

        case_results.append({
            "id": case["id"],
            "category": cat,
            "title": case["title"],
            "passed": passed_checks == total_checks,
            "checks_passed": passed_checks,
            "checks_total": total_checks,
            "notes": notes,
        })

    def _pct(num: int, den: int) -> float:
        return round((num / den) * 100.0, 1) if den else 0.0

    con_prec = _pct(contradiction_tp, contradiction_tp + contradiction_fp)
    con_rec = _pct(contradiction_tp, contradiction_tp + contradiction_fn)

    return {
        "benchmark_type": "deterministic_validator_suite",
        "methodology": (
            "Evaluates BriefReady's deterministic validators directly against 32 labelled cases "
            "using synthetic valid quotes, fabricated hallucination probes, inverted negation probes, "
            "conditional/phase-2 probes, ungrounded timeline/budget strings, and duplicate items. "
            "No LLM accuracy or competitor/ChatGPT metrics are fabricated here."
        ),
        "baseline_comparison_protocol": (
            "To compare live Gemini extraction against a plain general-purpose prompt baseline, run: "
            "`python -m benchmarks.run_benchmark --mode live` from `backend/`. "
            "Both pipelines receive identical inputs from dataset.json and are scored by the same evaluator."
        ),
        "total_cases": len(dataset),
        "cases_passed": sum(1 for c in case_results if c["passed"]),
        "category_breakdown": category_counts,
        "metrics": {
            "evidence_validity_recall_pct": _pct(valid_quote_passed, valid_quote_checks),
            "evidence_validity_counts": f"{valid_quote_passed}/{valid_quote_checks}",
            "unsupported_rejection_rate_pct": _pct(fabricated_rejected, fabricated_probes),
            "unsupported_rejection_counts": f"{fabricated_rejected}/{fabricated_probes}",
            "negation_guard_rate_pct": _pct(negation_caught, negation_cases),
            "negation_guard_counts": f"{negation_caught}/{negation_cases}",
            "conditional_guard_rate_pct": _pct(conditional_downgraded, conditional_cases),
            "conditional_guard_counts": f"{conditional_downgraded}/{conditional_cases}",
            "contradiction_precision_pct": con_prec,
            "contradiction_recall_pct": con_rec,
            "contradiction_counts": f"TP={contradiction_tp} FP={contradiction_fp} FN={contradiction_fn} TN={contradiction_tn}",
            "duplicate_deduplication_rate_pct": _pct(duplicate_removed, duplicate_cases),
            "duplicate_counts": f"{duplicate_removed}/{duplicate_cases}",
            "tbc_timeline_enforcement_pct": _pct(tbc_timeline_passed, tbc_timeline_checks),
            "tbc_timeline_counts": f"{tbc_timeline_passed}/{tbc_timeline_checks}",
            "tbc_budget_enforcement_pct": _pct(tbc_budget_passed, tbc_budget_checks),
            "tbc_budget_counts": f"{tbc_budget_passed}/{tbc_budget_checks}",
        },
        "cases": case_results,
        "live_llm_comparison_note": (
            "Run the CLI script with --mode live using your own API key to generate "
            "real end-to-end LLM benchmark scores. Zero mock competitor numbers are displayed."
        ),
    }
