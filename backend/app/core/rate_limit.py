"""Lightweight sliding-window in-memory rate limiter for MVP protection."""

from collections import defaultdict, deque
import threading
import time
from typing import Deque, Dict

from fastapi import HTTPException, Request


class SlidingWindowRateLimiter:
    """Per-client-IP sliding window limiter (safe for single-worker/serverless bursts)."""

    def __init__(self, window_seconds: int = 60) -> None:
        self._window = window_seconds
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _client_key(self, request: Request, scope: str) -> str:
        forwarded = request.headers.get("x-forwarded-for", "")
        ip = forwarded.split(",")[0].strip() if forwarded else (
            request.client.host if request.client else "unknown"
        )
        return f"{scope}:{ip}"

    def check(self, request: Request, scope: str, max_requests: int) -> None:
        now = time.monotonic()
        cutoff = now - self._window
        key = self._client_key(request, scope)

        with self._lock:
            dq = self._buckets[key]
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= max_requests:
                retry_after = max(1, int(self._window - (now - dq[0])))
                raise HTTPException(
                    status_code=429,
                    detail=(
                        f"Rate limit exceeded for {scope}. "
                        f"Please wait {retry_after} seconds and try again."
                    ),
                    headers={"Retry-After": str(retry_after)},
                )
            dq.append(now)

    def reset(self) -> None:
        """Clear all tracked buckets (used by automated tests)."""
        with self._lock:
            self._buckets.clear()


rate_limiter = SlidingWindowRateLimiter(window_seconds=60)
