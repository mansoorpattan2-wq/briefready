"""Reproducible benchmark endpoint exposing real deterministic evaluation metrics."""

from fastapi import APIRouter

from benchmarks.agentic_benchmark import run_agentic_benchmark_async
from benchmarks.evaluator import run_deterministic_benchmark

router = APIRouter(prefix="/api", tags=["Benchmark"])


@router.get("/benchmark")
async def get_benchmark_report() -> dict:
    """
    Execute and return real deterministic validator benchmark results across
    all 32 labelled client request cases. Zero mock/fabricated AI scores.
    """
    return run_deterministic_benchmark()


@router.get("/benchmark/agentic")
async def get_agentic_benchmark_report() -> dict:
    """
    Execute and return the separate BriefReady 2.5 three-agent LangGraph benchmark
    (Round 2 Scenarios A, B, C + Negation guard). Zero fabricated live LLM metrics.
    """
    return await run_agentic_benchmark_async()
