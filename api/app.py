"""FastAPI backend for the multi-domain recommendation platform.

Serves the Next.js UI:
    GET  /api/health
    GET  /api/domains                      -> domain cards
    GET  /api/domains/{key}/questions      -> onboarding questions
    POST /api/domains/{key}/recommend      -> recommendations for the answers

Run:  uvicorn api.app:app --reload
"""

from __future__ import annotations

import time

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from api.cache import RecCache
from api.monitoring import Monitor
from src.config import load_config, resolve_path
from src.domains.registry import get_domain, get_engine, list_domains
from src.logger import get_logger

log = get_logger("api")
_cfg = load_config("api")
monitor = Monitor()
cache = RecCache(_cfg.get("cache", {}))

app = FastAPI(
    title=_cfg["server"]["title"],
    version=_cfg["server"]["version"],
    description="Multi-domain onboarding recommender (movies, books, music, …).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # dev; tighten for production deploy
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve locally-extracted images (e.g. Fashion product photos) as /api/static/...
_fashion_imgs = resolve_path(load_config("train")["data"]["raw_dir"]) / "fashion" / "images"
_fashion_imgs.mkdir(parents=True, exist_ok=True)
app.mount("/api/static/fashion", StaticFiles(directory=str(_fashion_imgs)), name="fashion")


@app.middleware("http")
async def _track_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - start) * 1000
    path = request.url.path
    parts = path.split("/")
    domain = parts[3] if path.endswith("/recommend") and len(parts) > 3 else None
    monitor.record(request.method, path, ms, domain)
    return response


class RecommendRequest(BaseModel):
    answers: dict = Field(default_factory=dict, description="Onboarding answers by question id")
    k: int | None = Field(default=None, ge=1, le=50)


@app.on_event("startup")
def _warm_engines() -> None:
    """Pre-load each domain's index in a background thread so the first real
    request never races a cold load (which surfaced as transient 500s)."""
    import threading

    def warm() -> None:
        for meta in list_domains():
            try:
                get_engine(meta["key"])
                log.info("warmed engine: %s", meta["key"])
            except Exception as exc:  # best-effort; a bad domain shouldn't stop the API
                log.warning("failed to warm %s: %s", meta["key"], exc)

    threading.Thread(target=warm, daemon=True).start()


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "domains": [d["key"] for d in list_domains()]}


@app.get("/api/stats")
def stats() -> dict:
    """Live request metrics (count, latency, throughput, top domains, cache)."""
    return {**monitor.stats(), "cache": cache.stats()}


@app.get("/api/domains")
def domains() -> list[dict]:
    return list_domains()


@app.get("/api/domains/{key}/questions")
def questions(key: str) -> dict:
    try:
        domain = get_domain(key)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "domain": domain.meta(),
        "questions": [q.to_dict() for q in domain.onboarding_questions()],
    }


@app.post("/api/domains/{key}/recommend")
def recommend(key: str, req: RecommendRequest) -> dict:
    try:
        engine = get_engine(key)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    cached = cache.get(key, req.answers, req.k)
    if cached is not None:
        return cached

    profile = engine.build_profile(req.answers)
    recs = engine.recommend(profile, req.k)
    log.info("recommend[%s]: %s answers -> %s items", key, list(req.answers), len(recs))
    response = {
        "domain": engine.domain.meta(),
        "profile": {
            "categories": profile.categories,
            "text": profile.text,
            "era": list(profile.era) if profile.era else None,
            "popularity_pref": profile.popularity_pref,
        },
        "recommendations": recs,
    }
    cache.set(key, req.answers, req.k, response)
    return response
