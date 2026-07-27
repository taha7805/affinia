"""Precompute every domain's catalog + FAISS index (and the movie Feature Store).

Run once before deploying so the server loads ready artifacts instead of
rebuilding at startup:

    python -m scripts.build_artifacts

The first run downloads the source datasets (large for movies/games/fashion) and
caches embeddings + indexes under ``models/domains/`` and processed data under
``data/``. Subsequent runs are fast.
"""

from __future__ import annotations

from pathlib import Path

from src.config import load_config, resolve_path
from src.domains.registry import get_engine, list_domains
from src.logger import get_logger

log = get_logger("build-artifacts")


def _ensure_movie_feature_store() -> bool:
    """The Movies domain reads the Feature Store; build it if missing."""
    processed = resolve_path(load_config("train")["data"]["processed_dir"])
    if (processed / "movie_features.parquet").exists():
        return True
    try:
        from src import features, preprocessing

        log.info("Movie Feature Store missing — running preprocessing + features…")
        preprocessing.run()
        features.run()
        return True
    except Exception as exc:  # noqa: BLE001 — movies is optional for the rest
        log.warning("Could not build the movie Feature Store (%s). Skipping Movies.", exc)
        return False


def main() -> None:
    movies_ok = _ensure_movie_feature_store()
    for meta in list_domains():
        key = meta["key"]
        if key == "movies" and not movies_ok:
            log.warning("skipping movies (no feature store)")
            continue
        try:
            eng = get_engine(key)
            log.info("✓ %-11s ready — %s items", key, f"{eng.n:,}")
        except Exception as exc:  # noqa: BLE001
            log.error("✗ %-11s failed: %s", key, exc)

    log.info(
        "Artifacts under: %s",
        Path(resolve_path(load_config("train")["paths"]["models_dir"])) / "domains",
    )


if __name__ == "__main__":
    main()
