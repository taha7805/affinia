"""Integration tests for the FastAPI endpoints (via TestClient).

Health/domains/questions are light (no index build) and run anywhere. The
recommend test is skipped unless a domain index has already been built.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.app import app
from src.config import load_config, resolve_path

client = TestClient(app)


def test_health() -> None:
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "movies" in body["domains"]


def test_domains_list() -> None:
    r = client.get("/api/domains")
    assert r.status_code == 200
    keys = {d["key"] for d in r.json()}
    assert {"movies", "books", "anime", "music"} <= keys
    for d in r.json():
        assert {"key", "name", "icon", "description", "accent"} <= set(d)


def test_questions_shape() -> None:
    r = client.get("/api/domains/boardgames/questions")
    assert r.status_code == 200
    ids = {q["id"] for q in r.json()["questions"]}
    assert {"players", "playtime"} <= ids  # domain-specific, useful questions


def test_unknown_domain_404() -> None:
    assert client.get("/api/domains/nope/questions").status_code == 404


def test_stats_shape() -> None:
    client.get("/api/health")  # generate at least one tracked request
    r = client.get("/api/stats")
    assert r.status_code == 200
    body = r.json()
    assert body["total_requests"] >= 1
    assert {"avg_latency_ms", "requests_per_minute", "most_requested_domains"} <= set(body)


def _index_ready(key: str) -> bool:
    d = resolve_path(load_config("train")["paths"]["models_dir"]) / "domains" / key
    return (d / "faiss.index").exists() and (Path(d) / "embeddings.npy").exists()


@pytest.mark.skipif(not _index_ready("books"), reason="books index not built")
def test_recommend_books() -> None:
    r = client.post(
        "/api/domains/books/recommend",
        json={"answers": {"categories": ["Fantasy"], "mood": "epic fantasy"}, "k": 5},
    )
    assert r.status_code == 200
    recs = r.json()["recommendations"]
    assert 1 <= len(recs) <= 5
    assert {"item_id", "title", "contributions", "reasons"} <= set(recs[0])
