"""Reproducible benchmark endpoint exposing real deterministic evaluation metrics."""

from fastapi import APIRouter

from benchmarks.evaluator import run_deterministic_benchmark

router = APIRouter(prefix="/api", tags=["Benchmark"])


@router.get("/benchmark")
async def get_benchmark_report() -> dict:
    """
    Execute and return real deterministic validator benchmark results across
    all 32 labelled client request cases. Zero mock/fabricated AI scores.
    """
    return run_deterministic_benchmark()
