"""Unit tests for the in-memory recommendation cache (no Redis)."""

from __future__ import annotations

from api.cache import RecCache


def test_cache_hit_and_miss() -> None:
    c = RecCache({"enabled": False})
    assert c.backend == "memory"
    assert c.get("books", {"categories": ["Fantasy"]}, 5) is None  # miss

    c.set("books", {"categories": ["Fantasy"]}, 5, {"recommendations": [1, 2, 3]})
    hit = c.get("books", {"categories": ["Fantasy"]}, 5)
    assert hit == {"recommendations": [1, 2, 3]}

    s = c.stats()
    assert s["hits"] == 1 and s["misses"] == 1 and s["hit_ratio"] == 0.5


def test_cache_key_is_answer_order_independent() -> None:
    k1 = RecCache._key("m", {"a": 1, "b": 2}, 10)
    k2 = RecCache._key("m", {"b": 2, "a": 1}, 10)
    assert k1 == k2  # sorted keys -> same cache entry
