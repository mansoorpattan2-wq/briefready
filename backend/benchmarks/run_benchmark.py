"""CLI runner for reproducible BriefReady deterministic & live benchmarks."""

import argparse
import asyncio
import json
from pathlib import Path
import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from benchmarks.evaluator import load_benchmark_dataset, run_deterministic_benchmark


async def run_live_sample(limit: int) -> None:
    from app.core.config import get_settings
    from app.services.analysis_service import AnalysisService
    from app.services.gemini_service import GeminiService

    dataset = load_benchmark_dataset()[:limit]
    svc = AnalysisService(GeminiService(get_settings()))
    results = []

    for case in dataset:
        res = await svc.run_analysis(case["request_text"])
        results.append({
            "id": case["id"],
            "category": case["category"],
            "model_used": res.model_used,
            "confirmed": res.summary.confirmed_count,
            "unclear": res.summary.unclear_count,
            "missing": res.summary.missing_count,
            "contradictions": res.summary.contradictions_count,
            "rejected_evidence": res.summary.rejected_evidence_count,
            "downgraded_evidence": res.summary.downgraded_evidence_count,
            "timeline": res.brief.timeline,
            "budget": res.brief.budget,
        })
        print(f"[{case['id']}] {case['category']}: CONF={res.summary.confirmed_count} "
              f"UNCL={res.summary.unclear_count} CON={res.summary.contradictions_count} "
              f"REJ={res.summary.rejected_evidence_count} DOWN={res.summary.downgraded_evidence_count}")

    out_path = Path(__file__).resolve().parent / "latest_live_report.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved live report to {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="BriefReady Benchmark Runner")
    parser.add_argument(
        "--mode",
        choices=("deterministic", "live"),
        default="deterministic",
        help="Run deterministic validator suite (offline) or live Gemini subset.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=6,
        help="Number of cases to run in live mode.",
    )
    args = parser.parse_args()

    if args.mode == "deterministic":
        report = run_deterministic_benchmark()
        out_path = Path(__file__).resolve().parent / "latest_deterministic_report.json"
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Benchmark complete: {report['cases_passed']}/{report['total_cases']} cases passed.")
        print(json.dumps(report["metrics"], indent=2))
        print(f"\nSaved deterministic report to {out_path}")
    else:
        asyncio.run(run_live_sample(args.limit))


if __name__ == "__main__":
    main()
