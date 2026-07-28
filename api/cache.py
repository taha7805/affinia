"""Recommendation cache with a Redis backend and an in-memory fallback.

Identical onboarding answers return instantly. Redis is used when
``cache.enabled`` is set and reachable; otherwise a bounded in-memory TTL cache
is used. Hit/miss counters feed the ``/api/stats`` monitoring endpoint.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time


class RecCache:
    def __init__(self, cfg: dict, max_items: int = 2000) -> None:
        self.ttl = int(cfg.get("ttl_seconds", 3600))
        self.max_items = max_items
        self._lock = threading.Lock()
        self._hits = 0
        self._misses = 0
        self._mem: dict[str, tuple[float, object]] = {}
        self._redis = None
        self.backend = "memory"

        if cfg.get("enabled"):
            try:
                import redis

                r = redis.Redis(
                    host=cfg.get("host", "localhost"),
                    port=int(cfg.get("port", 6379)),
                    decode_responses=True,
                    socket_connect_timeout=1,
                )
                r.ping()
                self._redis = r
                self.backend = "redis"
            except Exception:
                self._redis = None  # graceful fallback to in-memory

    @staticmethod
    def _key(domain: str, answers: dict, k: int | None) -> str:
        raw = json.dumps({"d": domain, "a": answers, "k": k}, sort_keys=True, default=str)
        return "rec:" + hashlib.sha1(raw.encode()).hexdigest()

    def get(self, domain: str, answers: dict, k: int | None):
        key = self._key(domain, answers, k)
        val = None
        if self._redis is not None:
            raw = self._redis.get(key)
            val = json.loads(raw) if raw else None
        else:
            with self._lock:
                item = self._mem.get(key)
                if item and item[0] > time.time():
                    val = item[1]
                elif item:
                    del self._mem[key]
        with self._lock:
            self._hits += val is not None
            self._misses += val is None
        return val

    def set(self, domain: str, answers: dict, k: int | None, value) -> None:
        key = self._key(domain, answers, k)
        if self._redis is not None:
            self._redis.setex(key, self.ttl, json.dumps(value, default=str))
        else:
            with self._lock:
                if len(self._mem) >= self.max_items:
                    self._mem.pop(next(iter(self._mem)))  # simple FIFO eviction
                self._mem[key] = (time.time() + self.ttl, value)

    def stats(self) -> dict:
        with self._lock:
            total = self._hits + self._misses
            return {
                "backend": self.backend,
                "hits": self._hits,
                "misses": self._misses,
                "hit_ratio": round(self._hits / total, 3) if total else 0.0,
            }
