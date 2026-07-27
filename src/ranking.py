"""Phase 7 — Ranking Layer (Learning-to-Rank).

Stage 2 of the pipeline. A **LightGBM `LGBMRanker` (lambdarank)** reorders the
retrieval candidates using a per-candidate feature vector, then **business rules**
(popularity penalty, freshness boost, MMR diversity) produce the final top-k.

Feature vector per (user, movie) — assembled by :class:`FeatureAssembler`:
    collaborative_score  semantic_score  popularity  freshness
    movie_age            user_activity   genre_match

    python -m src.ranking          # train the ranker
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import load_config, resolve_path
from src.collaborative import load_best_collaborative
from src.features import load_features
from src.logger import get_logger
from src.preprocessing import load_processed

log = get_logger(__name__)

FEATURES = load_config("model")["ranking"]["features"]


def _models_dir() -> Path:
    d = resolve_path(load_config("train")["paths"]["models_dir"])
    d.mkdir(parents=True, exist_ok=True)
    return d


# ── Feature assembly (shared by training, inference, explainability) ─────────
class FeatureAssembler:
    """Builds the ranker's feature matrix for any (user, [movies]) pair."""

    def __init__(self) -> None:
        feats = load_features()
        mf = feats["movie_features"].sort_values("movie_idx").reset_index(drop=True)
        self.genres: list[str] = feats["genres"]
        self.genre_cols = [f"genre_{g}" for g in self.genres]
        self.aff_cols = [f"aff_{g}" for g in self.genres]

        # movie_idx-aligned arrays (row position == movie_idx)
        self.genre_mat = mf[self.genre_cols].to_numpy(dtype=np.float32)
        self.pop_log = mf["pop_log"].to_numpy(dtype=np.float32)
        self.freshness = mf["freshness"].to_numpy(dtype=np.float32)
        self.movie_age = mf["movie_age"].to_numpy(dtype=np.float32)
        self.titles = mf["title"].to_numpy()
        self.movie_ids = mf["movieId"].to_numpy()

        self.embeddings = np.load(_models_dir() / "movie_embeddings.npy")  # unit-normalized

        uf = feats["user_features"].set_index("user_idx")
        self.user_activity = uf["n_ratings"]
        self.user_aff = uf[self.aff_cols]

        _, self.collab = load_best_collaborative()

        # Pre-index the train ratings by user for O(1) per-user history lookups
        # (filtering the 24.6M-row frame per user would be prohibitively slow).
        frames = load_processed()
        self.n_movies = self.genre_mat.shape[0]
        self.n_users = len(frames["user_map"])
        tr = frames["train"].sort_values("user_idx", kind="stable")
        self._hist_movie = tr["movie_idx"].to_numpy()
        self._hist_rating = tr["rating"].to_numpy(dtype=np.float32)
        uidx = tr["user_idx"].to_numpy()
        self._starts = np.searchsorted(uidx, np.arange(self.n_users), side="left")
        self._ends = np.searchsorted(uidx, np.arange(self.n_users), side="right")

    def history(self, user_idx: int) -> tuple[np.ndarray, np.ndarray]:
        """O(1) slice of a user's (movie_idx, rating) from the pre-sorted train arrays."""
        if user_idx < 0 or user_idx >= self.n_users:
            return np.empty(0, dtype=np.int64), np.empty(0, dtype=np.float32)
        s, e = self._starts[user_idx], self._ends[user_idx]
        return self._hist_movie[s:e], self._hist_rating[s:e]

    def user_taste_emb(self, user_idx: int) -> np.ndarray | None:
        """Mean (renormalized) embedding of the user's highly-rated movies."""
        movies, ratings = self.history(user_idx)
        liked = movies[ratings >= 4]
        if liked.size == 0 and movies.size:
            liked = movies[np.argsort(-ratings)[:10]]
        if liked.size == 0:
            return None
        vec = self.embeddings[liked].mean(axis=0)
        norm = np.linalg.norm(vec)
        return vec / norm if norm > 0 else None

    def assemble(self, user_idx: int, movie_idxs: np.ndarray) -> pd.DataFrame:
        movie_idxs = np.asarray(movie_idxs, dtype=np.int64)

        collab = self.collab.score(user_idx, movie_idxs)
        taste = self.user_taste_emb(user_idx)
        semantic = (
            self.embeddings[movie_idxs] @ taste
            if taste is not None
            else np.zeros(len(movie_idxs), dtype=np.float32)
        )
        activity = float(self.user_activity.get(user_idx, 0.0))
        aff_vec = (
            self.user_aff.loc[user_idx].to_numpy(dtype=np.float32)
            if user_idx in self.user_aff.index
            else np.zeros(len(self.genres), dtype=np.float32)
        )
        genre_match = self.genre_mat[movie_idxs] @ aff_vec

        return pd.DataFrame(
            {
                "movie_idx": movie_idxs,
                "collaborative_score": collab,
                "semantic_score": semantic,
                "popularity": self.pop_log[movie_idxs],
                "freshness": self.freshness[movie_idxs],
                "movie_age": self.movie_age[movie_idxs],
                "user_activity": activity,
                "genre_match": genre_match,
            }
        )


def _relevance(rating: float) -> int:
    """Graded relevance for lambdarank: 3->0, 4->1, 5->2."""
    return int(np.clip(int(rating) - 3, 0, 2))


# ── Training ─────────────────────────────────────────────────────────────────
def build_training_data(assembler: FeatureAssembler) -> tuple[pd.DataFrame, np.ndarray]:
    """Assemble a grouped LTR dataset: rated movies (graded) + sampled negatives."""
    cfg = load_config("model")["ranking"]["training"]
    seed = load_config("model")["seed"]
    rng = np.random.default_rng(seed)

    n_movies = assembler.n_movies
    all_movies = np.arange(n_movies)
    users = np.arange(assembler.n_users)
    if cfg["n_users"] < len(users):
        users = rng.choice(users, size=cfg["n_users"], replace=False)

    parts: list[pd.DataFrame] = []
    for u in users:
        movies_u, ratings_u = assembler.history(int(u))
        if movies_u.size == 0:
            continue
        n_pos = min(cfg["pos_per_user"], movies_u.size)
        pos_sel = rng.choice(movies_u.size, size=n_pos, replace=False)
        pos_movies, pos_ratings = movies_u[pos_sel], ratings_u[pos_sel]

        neg_pool = np.setdiff1d(all_movies, movies_u, assume_unique=False)
        n_neg = min(cfg["neg_per_user"], len(neg_pool))
        neg = rng.choice(neg_pool, size=n_neg, replace=False)

        movies = np.concatenate([pos_movies, neg])
        rel = np.concatenate(
            [np.array([_relevance(r) for r in pos_ratings]), np.zeros(n_neg, dtype=int)]
        )
        feats = assembler.assemble(int(u), movies)
        feats["relevance"] = rel
        feats["user_idx"] = int(u)
        parts.append(feats)

    data = pd.concat(parts, ignore_index=True).sort_values("user_idx").reset_index(drop=True)
    groups = data.groupby("user_idx", sort=True).size().to_numpy()
    log.info("LTR data: %s rows, %s groups (users)", f"{len(data):,}", len(groups))
    return data, groups


def train_ranker() -> dict:
    import lightgbm as lgb

    cfg = load_config("model")["ranking"]["lightgbm"]
    assembler = FeatureAssembler()
    data, groups = build_training_data(assembler)

    model = lgb.LGBMRanker(
        objective=cfg["objective"],
        metric=cfg["metric"],
        n_estimators=cfg["n_estimators"],
        learning_rate=cfg["learning_rate"],
        num_leaves=cfg["num_leaves"],
        random_state=load_config("model")["seed"],
        verbose=-1,
    )
    model.fit(
        data[FEATURES],
        data["relevance"],
        group=groups,
        eval_at=cfg["ndcg_eval_at"],
    )
    model.booster_.save_model(str(_models_dir() / "ranker.txt"))

    importance = dict(
        sorted(
            zip(FEATURES, model.feature_importances_.tolist()),
            key=lambda kv: -kv[1],
        )
    )
    (_models_dir() / "ranker_importance.json").write_text(
        json.dumps(importance, indent=2), encoding="utf-8"
    )
    log.info("Ranker trained. Feature importance: %s", importance)
    return importance


# ── Business rules ───────────────────────────────────────────────────────────
def apply_business_rules(ranked: pd.DataFrame, embeddings: np.ndarray, k: int) -> pd.DataFrame:
    """Popularity penalty + freshness boost, then MMR diversity re-ranking to top-k."""
    br = load_config("model")["ranking"]["business_rules"]
    df = ranked.copy()

    pop = _minmax(df["popularity"])
    df["adj_score"] = (
        df["rank_score"]
        - br["popularity_penalty"] * pop
        + br["freshness_boost"] * df["freshness"]
    )

    # MMR: greedily balance adjusted relevance against similarity to picks so far.
    lam = br["diversity_lambda"]
    order = df.sort_values("adj_score", ascending=False).reset_index(drop=True)
    idxs = order["movie_idx"].to_numpy()
    rel = _minmax(order["adj_score"]).to_numpy()
    emb = embeddings[idxs]

    selected: list[int] = []
    remaining = list(range(len(order)))
    while remaining and len(selected) < k:
        if not selected:
            best = remaining[0]
        else:
            sel_emb = emb[selected]
            best, best_val = remaining[0], -np.inf
            for j in remaining:
                max_sim = float(np.max(emb[j] @ sel_emb.T))
                mmr = lam * rel[j] - (1 - lam) * max_sim
                if mmr > best_val:
                    best_val, best = mmr, j
        selected.append(best)
        remaining.remove(best)

    return order.iloc[selected].reset_index(drop=True)


def _minmax(s: pd.Series) -> pd.Series:
    lo, hi = s.min(), s.max()
    if hi - lo < 1e-9:
        return pd.Series(np.zeros(len(s)), index=s.index)
    return (s - lo) / (hi - lo)


# ── Inference ────────────────────────────────────────────────────────────────
class Ranker:
    """Score + business-rule re-rank retrieval candidates into a final top-k."""

    def __init__(self, assembler: FeatureAssembler | None = None) -> None:
        import lightgbm as lgb

        self.model = lgb.Booster(model_file=str(_models_dir() / "ranker.txt"))
        self.assembler = assembler or FeatureAssembler()

    def rank(self, user_idx: int, candidates: pd.DataFrame, k: int = 10) -> pd.DataFrame:
        if candidates.empty:
            return candidates
        movie_idxs = candidates["movie_idx"].to_numpy()
        feats = self.assembler.assemble(user_idx, movie_idxs)
        feats["rank_score"] = self.model.predict(feats[FEATURES])
        ranked = apply_business_rules(feats, self.assembler.embeddings, k)
        ranked["title"] = self.assembler.titles[ranked["movie_idx"].to_numpy()]
        ranked["movieId"] = self.assembler.movie_ids[ranked["movie_idx"].to_numpy()]
        return ranked


if __name__ == "__main__":
    train_ranker()
