"""Stream processing primitives — sliding-window aggregations.

The consumer owns the durable PostGIS rolling-window aggregates. This module
implements a lightweight in-memory sliding-window helper used by the analytics
service for finer-grained metrics (per-state/per-severity bucketing) without
requiring a full Spark Structured Streaming deployment.
"""
from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Any


class SlidingWindowAggregator:
    """In-memory sliding window over (timestamp, dict-event) pairs."""

    def __init__(self, window_seconds: int = 300) -> None:
        self.window_seconds = window_seconds
        self._events: deque[tuple[datetime, dict[str, Any]]] = deque()

    def add(self, ts: datetime, event: dict[str, Any]) -> None:
        self._events.append((ts, event))
        self._evict()

    def _evict(self, now: datetime | None = None) -> None:
        cutoff = (now or datetime.now(timezone.utc)) - timedelta(seconds=self.window_seconds)
        while self._events and self._events[0][0] < cutoff:
            self._events.popleft()

    def metrics(self) -> dict[str, Any]:
        self._evict()
        if not self._events:
            return {"count": 0, "high_severity": 0, "avg_risk": 0.0, "by_state": {}}

        count = len(self._events)
        high = sum(1 for _, e in self._events if (e.get("severity") or 0) >= 3)
        risk_total = sum(float(e.get("risk_score") or 0.0) for _, e in self._events)
        by_state: dict[str, int] = defaultdict(int)
        for _, e in self._events:
            st = e.get("state") or "??"
            by_state[st] += 1
        return {
            "count": count,
            "high_severity": high,
            "avg_risk": risk_total / count if count else 0.0,
            "by_state": dict(by_state),
        }
