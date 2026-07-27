"""Phase 1 — Data ingestion.

Downloads and loads a MovieLens dataset (default ``ml-25m``) into pandas
DataFrames. Everything is config-driven via ``configs/train.yaml`` and the
download is idempotent (an already-extracted dataset is reused).

Run directly to fetch the dataset:

    python -m src.data_ingest
"""

from __future__ import annotations

import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

from src.config import load_config, resolve_path
from src.logger import get_logger

log = get_logger(__name__)

MOVIELENS_URLS: dict[str, str] = {
    "ml-25m": "https://files.grouplens.org/datasets/movielens/ml-25m.zip",
    "ml-1m": "https://files.grouplens.org/datasets/movielens/ml-1m.zip",
    "ml-latest-small": "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip",
}


_last_pct = -1


def _reporthook(count: int, block_size: int, total_size: int) -> None:
    """Log download progress at 10% steps (avoids flooding non-TTY logs)."""
    global _last_pct
    if total_size <= 0:
        return
    pct = min(100, count * block_size * 100 // total_size)
    if pct >= _last_pct + 10 or pct == 100:
        _last_pct = pct - (pct % 10)
        log.info("  downloading… %3d%% (%.0f MB)", pct, total_size / 1e6)


def download_movielens(dataset: str | None = None) -> Path:
    """Ensure the MovieLens dataset is present under ``data/raw`` and return its dir."""
    cfg = load_config("train")["data"]
    dataset = dataset or cfg["dataset"]
    if dataset not in MOVIELENS_URLS:
        raise ValueError(f"Unknown dataset '{dataset}'. Choose from {list(MOVIELENS_URLS)}.")

    raw_dir = resolve_path(cfg["raw_dir"])  # anchored to project root, not cwd
    raw_dir.mkdir(parents=True, exist_ok=True)
    extracted = raw_dir / dataset

    if extracted.exists() and any(extracted.iterdir()):
        log.info("Dataset already present at %s — skipping download.", extracted)
        return extracted

    url = MOVIELENS_URLS[dataset]
    zip_path = raw_dir / f"{dataset}.zip"
    log.info("Downloading %s from %s", dataset, url)
    urllib.request.urlretrieve(url, zip_path, _reporthook)  # noqa: S310 (trusted GroupLens host)
    print()  # newline after progress bar

    log.info("Extracting %s", zip_path.name)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(raw_dir)
    zip_path.unlink(missing_ok=True)

    log.info("Ready at %s", extracted)
    return extracted


def _read_csv(dataset_dir: Path, name: str) -> pd.DataFrame:
    path = dataset_dir / name
    if not path.exists():
        raise FileNotFoundError(f"Expected {path}; run download_movielens() first.")
    return pd.read_csv(path)


def load_ratings(dataset_dir: Path) -> pd.DataFrame:
    """Return ratings with columns [userId, movieId, rating, timestamp]."""
    return _read_csv(dataset_dir, "ratings.csv")


def load_movies(dataset_dir: Path) -> pd.DataFrame:
    """Return movies with columns [movieId, title, genres]."""
    return _read_csv(dataset_dir, "movies.csv")


def load_links(dataset_dir: Path) -> pd.DataFrame:
    """Return links with columns [movieId, imdbId, tmdbId] for TMDB enrichment."""
    return _read_csv(dataset_dir, "links.csv")


def load_tags(dataset_dir: Path) -> pd.DataFrame:
    """Return user-supplied tags with columns [userId, movieId, tag, timestamp]."""
    return _read_csv(dataset_dir, "tags.csv")


if __name__ == "__main__":
    dataset_dir = download_movielens()
    ratings = load_ratings(dataset_dir)
    movies = load_movies(dataset_dir)
    log.info(
        "Loaded %s: %s ratings, %s movies, %s users",
        dataset_dir.name,
        f"{len(ratings):,}",
        f"{movies['movieId'].nunique():,}",
        f"{ratings['userId'].nunique():,}",
    )
