"""Phase 3 — Feature Store.

Builds reusable **movie** and **user** feature tables from the processed splits.
Kept separate from preprocessing so features can be recomputed independently and
consumed by every downstream layer (content, retrieval, ranking, explainability).

- :func:`build_movie_features` — genre multi-hot, popularity, age/freshness, and a
  ``content_text`` field (title + genres + top community tags) for embeddings.
- :func:`build_user_features` — activity, rating stats, and a genre-affinity vector
  (also the basis for user cold-start "favourite genres" and the ranker's
  ``genre_match`` feature).

Popularity/affinity are computed from **train only** to avoid leakage. Run:

    python -m src.features
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse

from src.config import load_config, resolve_path
from src.data_ingest import download_movielens
from src.logger import get_logger
from src.preprocessing import load_processed

log = get_logger(__name__)

_YEAR_RE = re.compile(r"\((\d{4})\)\s*$")
_NO_GENRE = "(no genres listed)"


def _parse_year(title: str) -> float:
    """Extract the release year embedded in a MovieLens title, else NaN."""
    m = _YEAR_RE.search(str(title))
    return float(m.group(1)) if m else np.nan


def _clean_title(title: str) -> str:
    """Drop the trailing '(year)' so the embedding text is cleaner."""
    return _YEAR_RE.sub("", str(title)).strip()


def _genre_list(movies: pd.DataFrame) -> list[str]:
    """Sorted set of real genres present in the catalogue (excludes the sentinel)."""
    seen: set[str] = set()
    for g in movies["genres"]:
        seen.update(str(g).split("|"))
    seen.discard(_NO_GENRE)
    return sorted(seen)


def _genre_multihot(movies: pd.DataFrame, genres: list[str]) -> pd.DataFrame:
    """Return a movie_idx-indexed multi-hot genre matrix (int8 columns)."""
    idx = {g: i for i, g in enumerate(genres)}
    mat = np.zeros((len(movies), len(genres)), dtype=np.int8)
    for row, gstr in enumerate(movies["genres"]):
        for g in str(gstr).split("|"):
            if g in idx:
                mat[row, idx[g]] = 1
    cols = [f"genre_{g}" for g in genres]
    out = pd.DataFrame(mat, columns=cols)
    out.insert(0, "movie_idx", movies["movie_idx"].to_numpy())
    return out


def _top_tags_per_movie(movie_map: pd.DataFrame, top_n: int) -> pd.Series:
    """Most-frequent community tags per movie_idx as a single space-joined string."""
    data_dir = download_movielens()
    tags_path = data_dir / "tags.csv"
    if not tags_path.exists():
        return pd.Series(dtype="object")

    tags = pd.read_csv(tags_path, usecols=["movieId", "tag"]).dropna()
    tags = tags.merge(movie_map, on="movieId", how="inner")
    counts = (
        tags.groupby(["movie_idx", "tag"]).size().rename("n").reset_index()
    )
    counts = counts.sort_values(["movie_idx", "n"], ascending=[True, False])
    top = counts.groupby("movie_idx").head(top_n)
    return top.groupby("movie_idx")["tag"].apply(lambda s: " ".join(map(str, s)))


def build_movie_features(frames: dict[str, pd.DataFrame], top_tags: int = 10) -> pd.DataFrame:
    """Movie feature table: genres, popularity, age/freshness, content_text."""
    movies = frames["movies"].copy()
    train = frames["train"]
    genres = _genre_list(movies)

    movies["year"] = movies["title"].map(_parse_year)
    ref_year = float(np.nanmax(movies["year"]))
    min_year = float(np.nanmin(movies["year"]))
    movies["movie_age"] = (ref_year - movies["year"]).fillna(0.0)
    span = max(ref_year - min_year, 1.0)
    movies["freshness"] = ((movies["year"] - min_year) / span).fillna(0.0)

    # Popularity from TRAIN ONLY (no leakage).
    pop = train.groupby("movie_idx")["rating"].agg(pop_count="size", pop_mean="mean")
    pop["pop_log"] = np.log1p(pop["pop_count"])

    multihot = _genre_multihot(movies, genres)
    tag_text = _top_tags_per_movie(frames["movie_map"], top_tags)

    feats = (
        movies[["movie_idx", "movieId", "title", "year", "movie_age", "freshness", "genres"]]
        .merge(multihot, on="movie_idx", how="left")
        .merge(pop, on="movie_idx", how="left")
    )
    feats[["pop_count", "pop_mean", "pop_log"]] = feats[
        ["pop_count", "pop_mean", "pop_log"]
    ].fillna(0.0)

    # content_text drives the semantic embeddings in Phase 4.
    clean = feats["title"].map(_clean_title)
    genre_words = feats["genres"].str.replace("|", " ", regex=False).replace(_NO_GENRE, "")
    tags_joined = feats["movie_idx"].map(tag_text).fillna("")
    feats["content_text"] = (
        clean + " | genres: " + genre_words + " | tags: " + tags_joined
    ).str.strip()

    feats = feats.drop(columns="genres")
    log.info(
        "Movie features: %s movies, %s genres, tag-enriched=%s",
        f"{len(feats):,}",
        len(genres),
        (tags_joined != "").sum(),
    )
    return feats


def build_user_features(frames: dict[str, pd.DataFrame], genres: list[str]) -> pd.DataFrame:
    """User feature table: activity, rating stats, and genre-affinity vector."""
    train = frames["train"]
    movies = frames["movies"]
    n_users = len(frames["user_map"])
    n_movies = len(frames["movie_map"])

    stats = train.groupby("user_idx")["rating"].agg(
        n_ratings="size", mean_rating="mean", std_rating="std"
    )
    stats["std_rating"] = stats["std_rating"].fillna(0.0)

    # Genre affinity via sparse matmul: R (users x movies) @ G (movies x genres).
    genre_cols = [f"genre_{g}" for g in genres]
    multihot = _genre_multihot(movies, genres).set_index("movie_idx")
    genre_mat = np.zeros((n_movies, len(genres)), dtype=np.float32)
    genre_mat[multihot.index.to_numpy()] = multihot[genre_cols].to_numpy()

    r = sparse.csr_matrix(
        (np.ones(len(train), dtype=np.float32), (train["user_idx"], train["movie_idx"])),
        shape=(n_users, n_movies),
    )
    affinity = r @ genre_mat  # (n_users, n_genres) dense
    row_sums = np.asarray(r.sum(axis=1)).ravel()
    row_sums[row_sums == 0] = 1.0
    affinity = affinity / row_sums[:, None]  # normalize to genre fractions

    aff = pd.DataFrame(affinity, columns=[f"aff_{g}" for g in genres])
    aff.insert(0, "user_idx", np.arange(n_users))

    feats = aff.merge(stats, on="user_idx", how="left")
    feats[["n_ratings", "mean_rating", "std_rating"]] = feats[
        ["n_ratings", "mean_rating", "std_rating"]
    ].fillna(0.0)
    log.info("User features: %s users, %s affinity dims", f"{len(feats):,}", len(genres))
    return feats


def run() -> dict[str, Path]:
    """Build and persist movie/user feature tables + the canonical genre list."""
    cfg = load_config("train")
    frames = load_processed()
    genres = _genre_list(frames["movies"])

    top_tags = load_config("model").get("content", {}).get("top_tags", 10)
    movie_features = build_movie_features(frames, top_tags=top_tags)
    user_features = build_user_features(frames, genres)

    out_dir = resolve_path(cfg["data"]["processed_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = {
        "movie_features": out_dir / "movie_features.parquet",
        "user_features": out_dir / "user_features.parquet",
        "genres": out_dir / "genres.json",
    }
    movie_features.to_parquet(outputs["movie_features"], index=False)
    user_features.to_parquet(outputs["user_features"], index=False)
    outputs["genres"].write_text(json.dumps(genres, indent=2), encoding="utf-8")
    for name, path in outputs.items():
        log.info("  wrote %s", path.name)
    return outputs


def load_features() -> dict[str, pd.DataFrame | list[str]]:
    """Load the feature tables + genre list produced by :func:`run`."""
    out_dir = resolve_path(load_config("train")["data"]["processed_dir"])
    paths = {
        "movie_features": out_dir / "movie_features.parquet",
        "user_features": out_dir / "user_features.parquet",
        "genres": out_dir / "genres.json",
    }
    for name, path in paths.items():
        if not path.exists():
            raise FileNotFoundError(f"{path} missing — run `python -m src.features` first.")
    return {
        "movie_features": pd.read_parquet(paths["movie_features"]),
        "user_features": pd.read_parquet(paths["user_features"]),
        "genres": json.loads(paths["genres"].read_text(encoding="utf-8")),
    }


if __name__ == "__main__":
    run()
