"""Lightweight in-memory request monitoring for the API.

Tracks request counts, latency (avg / p95), throughput and the most-requested
domains — surfaced at ``GET /api/stats`` and on the dashboard. No external
dependencies; a rolling window keeps memory bounded.
"""

from __future__ import annotations

import threading
import time
from collections import Counter, deque


class Monitor:
    def __init__(self, window: int = 1000) -> None:
        self._lock = threading.Lock()
        self._start = time.time()
        self._total = 0
        self._by_endpoint: Counter[str] = Counter()
        self._domain_recs: Counter[str] = Counter()
        self._latencies: deque[float] = deque(maxlen=window)

    def record(self, method: str, path: str, ms: float, domain: str | None = None) -> None:
        with self._lock:
            self._total += 1
            self._by_endpoint[f"{method} {path}"] += 1
            self._latencies.append(ms)
            if domain:
                self._domain_recs[domain] += 1

    def stats(self) -> dict:
        with self._lock:
            lat = sorted(self._latencies)
            n = len(lat)
            avg = sum(lat) / n if n else 0.0
            p95 = lat[min(int(0.95 * n), n - 1)] if n else 0.0
            uptime = max(time.time() - self._start, 1e-9)
            return {
                "uptime_seconds": round(uptime),
                "total_requests": self._total,
                "requests_per_minute": round(self._total / (uptime / 60), 2),
                "avg_latency_ms": round(avg, 1),
                "p95_latency_ms": round(p95, 1),
                "most_requested_domains": self._domain_recs.most_common(5),
                "by_endpoint": dict(self._by_endpoint),
            }
