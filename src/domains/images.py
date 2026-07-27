"""Keyless cover-image enrichment for domains whose catalogs lack images.

Providers:
- ``itunes_song`` — Apple iTunes Search API album art (keyless, per item)
- ``anilist``     — AniList GraphQL anime covers (keyless, one batched request)
- ``tmdb``        — TMDB movie posters (needs TMDB_API_KEY; else no-op → gradient)

Only the final top-k items missing an ``image_url`` are resolved, results are
cached to disk, and enrichment is best-effort — any failure falls back to the
gradient card and never blocks a response.
"""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

from src.config import load_config, resolve_path
from src.logger import get_logger

log = get_logger(__name__)

_TIMEOUT = 8
_HEADERS = {"User-Agent": "Affinia/1.0 (recommendation demo)"}


def _http_json(url: str, data: bytes | None = None, headers: dict | None = None) -> dict | None:
    try:
        req = urllib.request.Request(url, data=data, headers={**_HEADERS, **(headers or {})})
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as r:  # noqa: S310
            return json.loads(r.read().decode("utf-8", "ignore"))
    except Exception:
        return None


# ── iTunes (music) ───────────────────────────────────────────────────────────
def _itunes_song(item: dict) -> str:
    term = f"{item['title']} {item.get('subtitle', '')}".strip()
    q = urllib.parse.urlencode({"term": term, "entity": "song", "limit": 1, "country": "US"})
    data = _http_json(f"https://itunes.apple.com/search?{q}")
    if not data or not data.get("results"):
        return ""
    art = data["results"][0].get("artworkUrl100", "")
    return art.replace("100x100bb", "600x600bb") if art else ""


# ── AniList (anime) — one batched GraphQL request for all ids ─────────────────
_ANILIST_QUERY = (
    "query($ids:[Int]){Page(perPage:50){media(idMal_in:$ids,type:ANIME)"
    "{idMal coverImage{large}}}}"
)


def _anilist_batch(items: list[dict]) -> dict[str, str]:
    ids = [int(it["item_id"]) for it in items]
    body = json.dumps({"query": _ANILIST_QUERY, "variables": {"ids": ids}}).encode()
    data = _http_json(
        "https://graphql.anilist.co", data=body, headers={"Content-Type": "application/json"}
    )
    out: dict[str, str] = {}
    if data and data.get("data", {}).get("Page", {}).get("media"):
        for m in data["data"]["Page"]["media"]:
            out[str(m["idMal"])] = (m.get("coverImage") or {}).get("large") or ""
    return out


# ── TMDB (movies) — key-gated ────────────────────────────────────────────────
@lru_cache(maxsize=1)
def _movielens_tmdb_map() -> dict[int, int]:
    import pandas as pd

    path = resolve_path(load_config("train")["data"]["raw_dir"]) / "ml-25m" / "links.csv"
    if not path.exists():
        return {}
    links = pd.read_csv(path, usecols=["movieId", "tmdbId"]).dropna()
    return dict(zip(links["movieId"].astype(int), links["tmdbId"].astype(int)))


def _tmdb(item: dict) -> str:
    key = os.getenv("TMDB_API_KEY")
    if not key:
        return ""
    tmdb_id = _movielens_tmdb_map().get(int(item["item_id"]))
    if not tmdb_id:
        return ""
    data = _http_json(f"https://api.themoviedb.org/3/movie/{tmdb_id}?api_key={key}")
    poster = (data or {}).get("poster_path")
    return f"https://image.tmdb.org/t/p/w500{poster}" if poster else ""


# ── cache + dispatch ─────────────────────────────────────────────────────────
def _cache_path(domain_key: str) -> Path:
    d = resolve_path(load_config("train")["data"]["processed_dir"])
    d.mkdir(parents=True, exist_ok=True)
    return d / f"img_cache_{domain_key}.json"


def resolve(provider: str, domain_key: str, items: list[dict], workers: int = 5) -> None:
    """Fill missing ``image_url`` on ``items`` in place (cached, best-effort)."""
    if provider == "tmdb" and not os.getenv("TMDB_API_KEY"):
        return  # movies stay on the gradient card until a key is provided

    path = _cache_path(domain_key)
    cache: dict[str, str] = {}
    if path.exists():
        try:
            cache = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            cache = {}

    todo = [it for it in items if not it.get("image_url")]
    misses = [it for it in todo if str(it["item_id"]) not in cache]

    if misses:
        if provider == "anilist":
            cache.update({k: v for k, v in _anilist_batch(misses).items()})
            for it in misses:  # record misses that AniList didn't return
                cache.setdefault(str(it["item_id"]), "")
        else:
            fn = _itunes_song if provider == "itunes_song" else _tmdb
            with ThreadPoolExecutor(max_workers=workers) as ex:
                for it, url in zip(misses, ex.map(fn, misses)):
                    cache[str(it["item_id"])] = url or ""
        try:
            path.write_text(json.dumps(cache), encoding="utf-8")
        except Exception:
            pass

    for it in todo:
        it["image_url"] = cache.get(str(it["item_id"]), "")
