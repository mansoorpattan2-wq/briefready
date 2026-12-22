"""Execution trace and timing utilities for LangGraph nodes and agents."""

from datetime import datetime, timezone
import time

from app.orchestration.state import AgentExecutionTraceEntry


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def make_trace_entry(
    *,
    node: str,
    agent: str,
    status: str,
    started_monotonic: float,
    started_at: str,
    summary: str,
    attempt: int = 1,
    error_code: str | None = None,
) -> AgentExecutionTraceEntry:
    duration_ms = round((time.perf_counter() - started_monotonic) * 1000.0, 2)
    return AgentExecutionTraceEntry(
        node=node,
        agent=agent,
        status=status,
        started_at=started_at,
        duration_ms=duration_ms,
        attempt=attempt,
        summary=summary,
        error_code=error_code,
    )
