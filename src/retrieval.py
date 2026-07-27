"""Phase 6 — Retrieval Layer (candidate generation).

Stage 1 of the two-stage pipeline. Cheaply gathers a small candidate set (~50)
for a user from two complementary sources, then hands it to the ranker:

    Content / FAISS   (movies similar to the user's favourites)
          +                                     ->  Candidate Set (~50)
    Collaborative     (top movies by the best collaborative model)

Kept deliberately separate from ranking. The raw ``content_score`` /
``collab_score`` produced here are passed forward as ranking features (no recompute).

    python -m src.retrieval        # smoke-run for one user
"""

from __future__ import annotations

from itertools import zip_longest

import numpy as np
import pandas as pd

from src.collaborative import load_best_collaborative
from src.config import load_config
from src.content_based import ContentRecommender
from src.logger import get_logger
from src.preprocessing import load_processed

log = get_logger(__name__)


class Retriever:
    """Generate a deduped candidate pool for a user from content + collaborative."""

    def __init__(self) -> None:
        cfg = load_config("model")["retrieval"]
        self.per_source = cfg["candidates_per_source"]
        self.pool_size = cfg["final_candidate_pool"]
        self.seed_movies = cfg["user_seed_movies"]

        frames = load_processed()
        self.train = frames["train"]
        self.n_movies = len(frames["movie_map"])
        self.all_movies = np.arange(self.n_movies, dtype=np.int64)

        self.content = ContentRecommender()
        self.collab_name, self.collab = load_best_collaborative()
        log.info("Retriever ready (collaborative=%s)", self.collab_name)

    # ── per-user helpers ────────────────────────────────────────────────────
    def _user_history(self, user_idx: int) -> pd.DataFrame:
        return self.train[self.train["user_idx"] == user_idx]

    def _content_scores(self, user_idx: int) -> dict[int, float]:
        """FAISS neighbours of the user's top-rated movies -> {movie_idx: best_sim}."""
        hist = self._user_history(user_idx)
        if hist.empty:
            return {}
        seeds = hist.sort_values("rating", ascending=False).head(self.seed_movies)
        pool: dict[int, float] = {}
        for seed_idx in seeds["movie_idx"].to_numpy():
            idxs, scores = self.content.similar_by_idx(int(seed_idx), self.per_source)
            for m, s in zip(idxs, scores):
                m = int(m)
                if s > pool.get(m, -1.0):
                    pool[m] = float(s)
        return pool

    # ── main entry ──────────────────────────────────────────────────────────
    def retrieve(self, user_idx: int) -> pd.DataFrame:
        """Return a candidate DataFrame: movie_idx, content_score, collab_score, sources."""
        seen = set(self._user_history(user_idx)["movie_idx"].to_numpy())

        # Collaborative: one pass over the whole catalogue (cheap for NCF).
        collab_all = self.collab.score(user_idx, self.all_movies)
        collab_rank = np.argsort(-collab_all)
        collab_cands = [int(m) for m in collab_rank if int(m) not in seen][: self.per_source]

        # Content: neighbours of the user's favourites.
        content_scores = self._content_scores(user_idx)
        content_cands = [m for m in content_scores if m not in seen]

        if not collab_cands and not content_cands:
            return pd.DataFrame(
                columns=[
                    "movie_idx",
                    "content_score",
                    "collab_score",
                    "from_content",
                    "from_collab",
                ]
            )

        # Balanced round-robin merge so BOTH sources reach the pool (recall > either alone).
        content_sorted = sorted(content_cands, key=lambda m: content_scores[m], reverse=True)
        candidates = _round_robin(content_sorted, collab_cands, self.pool_size)

        collab_set, content_set = set(collab_cands), set(content_scores)
        df = pd.DataFrame({"movie_idx": candidates})
        df["content_score"] = df["movie_idx"].map(content_scores).fillna(0.0)
        df["collab_score"] = collab_all[df["movie_idx"].to_numpy()]
        df["from_content"] = df["movie_idx"].isin(content_set)
        df["from_collab"] = df["movie_idx"].isin(collab_set)
        return df.reset_index(drop=True)


def _round_robin(a: list[int], b: list[int], limit: int) -> list[int]:
    """Interleave two ranked lists, dropping duplicates, up to ``limit`` items."""
    out: list[int] = []
    seen: set[int] = set()
    for x, y in zip_longest(a, b):
        for m in (x, y):
            if m is not None and m not in seen:
                out.append(m)
                seen.add(m)
                if len(out) >= limit:
                    return out
    return out


def _minmax(s: pd.Series) -> pd.Series:
    lo, hi = s.min(), s.max()
    if hi - lo < 1e-9:
        return pd.Series(np.zeros(len(s)), index=s.index)
    return (s - lo) / (hi - lo)


if __name__ == "__main__":
    r = Retriever()
    # demo on an active, trained user
    from src.collaborative import _seed, sample_users

    n_sample = load_config("train")["data"]["ncf_sample_users"]
    trained = set(sample_users(r.train, n_sample, _seed()))
    counts = r.train[r.train["user_idx"].isin(trained)]["user_idx"].value_counts()
    uid = int(counts.index[500])
    cands = r.retrieve(uid)
    log.info(
        "user %d -> %d candidates (content=%d, collab=%d)",
        uid,
        len(cands),
        cands["from_content"].sum(),
        cands["from_collab"].sum(),
    )
    print(cands.head(10).to_string(index=False))
