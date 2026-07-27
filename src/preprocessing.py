"""Phase 2 — Preprocessing.

Turns the raw MovieLens ratings into clean, model-ready train/val/test splits:

1. **Filter** sparse users and items (iteratively, until the k-core is stable).
2. **Re-index** userId / movieId to contiguous 0..N-1 ids (needed by embedding models).
3. **Split** per-user by time (leave-last-n) to avoid leakage.

Everything is config-driven via ``configs/train.yaml``. Outputs land in
``data/processed/`` as parquet. Run directly:

    python -m src.preprocessing
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.config import load_config, resolve_path
from src.data_ingest import download_movielens, load_movies, load_ratings
from src.logger import get_logger

log = get_logger(__name__)


def filter_active(
    ratings: pd.DataFrame, min_user: int, min_item: int, max_iter: int = 10
) -> pd.DataFrame:
    """Keep only users/items above the rating thresholds (iterated k-core).

    Filtering items can push users below their threshold and vice-versa, so we
    repeat until the set stops shrinking (or ``max_iter`` is reached).
    """
    df = ratings
    for i in range(max_iter):
        n_before = len(df)
        user_counts = df["userId"].value_counts()
        keep_users = user_counts[user_counts >= min_user].index
        df = df[df["userId"].isin(keep_users)]

        item_counts = df["movieId"].value_counts()
        keep_items = item_counts[item_counts >= min_item].index
        df = df[df["movieId"].isin(keep_items)]

        log.info(
            "  filter pass %d: %s -> %s rows (%s users, %s movies)",
            i + 1,
            f"{n_before:,}",
            f"{len(df):,}",
            f"{df['userId'].nunique():,}",
            f"{df['movieId'].nunique():,}",
        )
        if len(df) == n_before:
            break
    return df.reset_index(drop=True)


def build_id_maps(ratings: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Add contiguous ``user_idx`` / ``movie_idx`` columns and return the maps."""
    user_codes, user_uniques = pd.factorize(ratings["userId"], sort=True)
    movie_codes, movie_uniques = pd.factorize(ratings["movieId"], sort=True)

    ratings = ratings.copy()
    ratings["user_idx"] = user_codes.astype("int32")
    ratings["movie_idx"] = movie_codes.astype("int32")

    user_map = pd.DataFrame(
        {"userId": user_uniques, "user_idx": range(len(user_uniques))}
    ).astype({"user_idx": "int32"})
    movie_map = pd.DataFrame(
        {"movieId": movie_uniques, "movie_idx": range(len(movie_uniques))}
    ).astype({"movie_idx": "int32"})
    return ratings, user_map, movie_map


def temporal_split(
    ratings: pd.DataFrame, test_n: int, val_n: int, min_history: int
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Per-user leave-last-n split by timestamp.

    For each user the most recent ``test_n`` interactions form the test set and
    the next ``val_n`` form validation; the rest are training. Users with fewer
    than ``min_history`` total interactions contribute only to train (they can't
    be evaluated without leaking their whole history).
    """
    df = ratings.sort_values(["userId", "timestamp"], kind="stable")
    rank_from_end = df.groupby("userId", sort=False).cumcount(ascending=False)
    df = df.assign(_rank=rank_from_end)

    user_len = df.groupby("userId")["rating"].transform("size")
    evaluable = user_len >= min_history

    is_test = evaluable & (df["_rank"] < test_n)
    is_val = evaluable & (df["_rank"] >= test_n) & (df["_rank"] < test_n + val_n)

    test = df[is_test].drop(columns="_rank").reset_index(drop=True)
    val = df[is_val].drop(columns="_rank").reset_index(drop=True)
    train = df[~(is_test | is_val)].drop(columns="_rank").reset_index(drop=True)
    return train, val, test


def run() -> dict[str, Path]:
    """Execute the full preprocessing pipeline and write parquet outputs."""
    cfg = load_config("train")
    dcfg, scfg = cfg["data"], cfg["split"]

    data_dir = download_movielens()
    ratings = load_ratings(data_dir)
    movies = load_movies(data_dir)
    log.info("Raw: %s ratings", f"{len(ratings):,}")

    ratings = filter_active(ratings, dcfg["min_user_ratings"], dcfg["min_item_ratings"])
    ratings, user_map, movie_map = build_id_maps(ratings)

    if scfg["strategy"] != "leave_last_n":
        raise NotImplementedError(f"Unsupported split strategy: {scfg['strategy']!r}")
    train, val, test = temporal_split(
        ratings, scfg["test_n"], scfg["val_n"], scfg["min_history"]
    )
    log.info(
        "Split: train %s | val %s | test %s",
        f"{len(train):,}",
        f"{len(val):,}",
        f"{len(test):,}",
    )

    # Keep only movies that survived filtering, tagged with their contiguous idx.
    movies_kept = movies.merge(movie_map, on="movieId", how="inner")

    out_dir = resolve_path(dcfg["processed_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = {
        "train": out_dir / "train.parquet",
        "val": out_dir / "val.parquet",
        "test": out_dir / "test.parquet",
        "user_map": out_dir / "user_map.parquet",
        "movie_map": out_dir / "movie_map.parquet",
        "movies": out_dir / "movies.parquet",
    }
    for frame, path in [
        (train, outputs["train"]),
        (val, outputs["val"]),
        (test, outputs["test"]),
        (user_map, outputs["user_map"]),
        (movie_map, outputs["movie_map"]),
        (movies_kept, outputs["movies"]),
    ]:
        frame.to_parquet(path, index=False)
        log.info("  wrote %s (%s rows)", path.name, f"{len(frame):,}")

    return outputs


def load_processed() -> dict[str, pd.DataFrame]:
    """Load the parquet splits/maps produced by :func:`run` (for downstream phases)."""
    out_dir = resolve_path(load_config("train")["data"]["processed_dir"])
    names = ["train", "val", "test", "user_map", "movie_map", "movies"]
    frames = {}
    for name in names:
        path = out_dir / f"{name}.parquet"
        if not path.exists():
            raise FileNotFoundError(f"{path} missing — run `python -m src.preprocessing` first.")
        frames[name] = pd.read_parquet(path)
    return frames


if __name__ == "__main__":
    run()
