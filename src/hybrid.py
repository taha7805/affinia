"""Phase 8 — Orchestration + Cold-Start.

Ties the two-stage pipeline together behind one entry point and handles the two
cold-start situations that break a pure collaborative model:

    Retrieval  ->  Ranking  ->  (Explainability, Phase 9)

- **Warm user** — full retrieve -> rank path.
- **User cold-start** — unknown / too-few ratings: recommend quality-popular movies
  in the user's *favourite genres* (IMDB weighted rating).
- **Movie cold-start** — a new movie: embedding -> FAISS neighbours (item-to-item).

    python -m src.hybrid           # smoke-run warm + cold paths
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import load_config
from src.content_based import ContentRecommender
from src.logger import get_logger
from src.preprocessing import load_processed
from src.ranking import FeatureAssembler, Ranker
from src.retrieval import Retriever

log = get_logger(__name__)


def imdb_weighted_rating(v, r, m: float, c: float):
    """IMDB weighted rating: balances a movie's mean rating R (over v votes)
    against the global mean C, damped by the vote threshold m. Favours movies
    that are both well-rated AND well-attested (avoids tiny-sample 5.0s)."""
    return (v / (v + m)) * r + (m / (v + m)) * c


class HybridRecommender:
    """Single façade over retrieval, ranking, and cold-start."""

    def __init__(self) -> None:
        self.assembler = FeatureAssembler()
        self.ranker = Ranker(assembler=self.assembler)
        self.retriever = Retriever()
        self.content = ContentRecommender()

        cold = load_config("model")["cold_start"]
        self.min_ratings = cold["user_min_ratings"]
        self.fallback_k = cold["popular_fallback_k"]

        frames = load_processed()
        self.user_map = frames["user_map"].set_index("userId")["user_idx"]
        self.movie_features = frames["movies"].merge(
            self.assembler_movie_stats(), on="movie_idx", how="left"
        )
        self._precompute_popularity()

    # ── popularity / cold-start scaffolding ─────────────────────────────────
    def assembler_movie_stats(self) -> pd.DataFrame:
        """movie_idx-indexed popularity + genre columns from the Feature Store."""
        from src.features import load_features

        mf = load_features()["movie_features"]
        keep = ["movie_idx", "pop_count", "pop_mean"] + [
            c for c in mf.columns if c.startswith("genre_")
        ]
        return mf[keep]

    def _precompute_popularity(self) -> None:
        """IMDB weighted rating: WR = v/(v+m)*R + m/(v+m)*C (quality-aware popularity)."""
        mf = self.movie_features
        v, r = mf["pop_count"].fillna(0.0), mf["pop_mean"].fillna(0.0)
        m = float(v.quantile(0.80))
        c = float(r[v > 0].mean())
        self.movie_features = mf.assign(weighted_rating=imdb_weighted_rating(v, r, m, c))
        self._m, self._c = m, c

    # ── main entry ──────────────────────────────────────────────────────────
    def recommend(
        self,
        user_id: int | None = None,
        favorite_genres: list[str] | None = None,
        k: int = 10,
    ) -> pd.DataFrame:
        """Recommend top-k. Routes warm users through retrieve->rank, else cold-start."""
        if user_id is not None and user_id in self.user_map.index:
            user_idx = int(self.user_map.loc[user_id])
            movies, _ = self.assembler.history(user_idx)
            if movies.size >= self.min_ratings:
                candidates = self.retriever.retrieve(user_idx)
                if not candidates.empty:
                    out = self.ranker.rank(user_idx, candidates, k)
                    out["reason"] = "personalized"
                    return out[["movieId", "title", "reason"]].reset_index(drop=True)
        # fall through to cold-start
        return self.cold_start_user(favorite_genres, k)

    def cold_start_user(
        self, favorite_genres: list[str] | None = None, k: int = 10
    ) -> pd.DataFrame:
        """Quality-popular movies, optionally filtered to favourite genres."""
        pool = self.movie_features
        reason = "popular"
        if favorite_genres:
            cols = [f"genre_{g}" for g in favorite_genres if f"genre_{g}" in pool.columns]
            if cols:
                pool = pool[pool[cols].sum(axis=1) > 0]
                reason = "popular in your favourite genres"
        top = pool.nlargest(k, "weighted_rating")
        out = top[["movieId", "title"]].copy()
        out["reason"] = reason
        return out.reset_index(drop=True)

    def recommend_similar(self, movie_id: int, k: int = 10) -> pd.DataFrame:
        """Movie cold-start / item-to-item via content embeddings + FAISS."""
        out = self.content.recommend_similar(movie_id, k)
        out["reason"] = "similar movie"
        return out[["movieId", "title", "reason"]]


if __name__ == "__main__":
    from src.collaborative import _seed, sample_users

    hyb = HybridRecommender()
    train = load_processed()["train"]

    # pick a warm, trained, active user and map user_idx -> userId
    n = load_config("train")["data"]["ncf_sample_users"]
    trained = set(sample_users(train, n, _seed()))
    counts = train[train["user_idx"].isin(trained)]["user_idx"].value_counts()
    warm_uidx = int(counts.index[500])
    idx_to_id = {v: k for k, v in hyb.user_map.items()}
    warm_userid = idx_to_id[warm_uidx]

    log.info("=== WARM user %s (personalized) ===", warm_userid)
    print(hyb.recommend(user_id=warm_userid, k=8).to_string(index=False))

    log.info("=== COLD user (favourite genres: Animation, Adventure) ===")
    print(
        hyb.recommend(
            user_id=None, favorite_genres=["Animation", "Adventure"], k=8
        ).to_string(index=False)
    )

    log.info("=== MOVIE cold-start: similar to Toy Story (movieId=1) ===")
    print(hyb.recommend_similar(movie_id=1, k=8).to_string(index=False))
