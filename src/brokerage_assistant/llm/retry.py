"""Shared retry/backoff wrapper for Gemini API calls (NFR-05).

One place for this so every Gemini call site - query transformation
(Phase 2), generation, and evaluation (Phases 3-4) - retries and fails
gracefully the same way, instead of each reimplementing its own policy.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


class GeminiCallFailed(Exception):
    """Raised when a Gemini call exhausts all configured retries."""


def call_with_retry(fn: Callable[[], T], *, max_retries: int, backoff_seconds: float) -> T:
    """Call fn(), retrying on any exception up to max_retries times with linear backoff.

    Raises GeminiCallFailed (chaining the last underlying error) once retries
    are exhausted, so callers can catch one exception type and fall back.
    """
    last_error: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - deliberately broad: any API/network failure retries
            last_error = exc
            if attempt < max_retries:
                time.sleep(backoff_seconds * (attempt + 1))
    raise GeminiCallFailed(f"Gemini call failed after {max_retries + 1} attempt(s)") from last_error
