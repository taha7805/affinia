"""Phase 9 — Explainability Engine.

Explains *why* a movie was recommended to a user, with two parts:

1. **Contribution %** — real local attributions from the ranker via TreeSHAP
   (LightGBM ``pred_contrib=True``), grouped into named signal buckets, e.g.
   ``Collaborative 63% · Semantic 27% · Popularity 10%``.
2. **Human-readable reasons** — grounded in the actual feature values
   (semantic match, favourite-genre overlap, acclaim), not canned text.

    python -m src.explainability   # smoke-run on a sample user
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import load_config
from src.features import load_features
from src.logger import get_logger
from src.ranking import FEATURES, FeatureAssembler, Ranker

log = get_logger(__name__)

# Map each ranker feature to a human-facing signal bucket.
FEATURE_BUCKET = {
    "collaborative_score": "Collaborative",
    "semantic_score": "Semantic",
    "genre_match": "Genre match",
    "popularity": "Popularity",
    "freshness": "Freshness",
    "movie_age": "Freshness",
    "user_activity": "User activity",
}


def bucket_contributions(per_feature: dict[str, float]) -> dict[str, int]:
    """Group positive per-feature SHAP values into signal buckets as integer %."""
    buckets: dict[str, float] = {}
    for name, val in per_feature.items():
        if val > 0:  # only signals that pushed the score UP explain the pick
            b = FEATURE_BUCKET[name]
            buckets[b] = buckets.get(b, 0.0) + float(val)
    total = sum(buckets.values())
    if total == 0:
        return {}
    pct = {b: round(100 * v / total) for b, v in buckets.items()}
    return dict(sorted(pct.items(), key=lambda kv: -kv[1]))


class Explainer:
    """Produce contribution breakdowns + reasons for a (user, movie) pair."""

    def __init__(self, ranker: Ranker | None = None, assembler: FeatureAssembler | None = None) -> None:
        self.assembler = assembler or FeatureAssembler()
        self.ranker = ranker or Ranker(assembler=self.assembler)
        self.booster = self.ranker.model

        feats = load_features()
        mf = feats["movie_features"].sort_values("movie_idx").reset_index(drop=True)
        self.genres: list[str] = feats["genres"]
        self.pop_count = mf["pop_count"].to_numpy()
        self.pop_mean = mf["pop_mean"].to_numpy()
        self.genre_mat = mf[[f"genre_{g}" for g in self.genres]].to_numpy()

        ecfg = load_config("model")["explainability"]
        self.top_reasons = ecfg["top_reasons"]

    # ── contribution % (TreeSHAP) ────────────────────────────────────────────
    def contributions(self, feat_row: pd.DataFrame) -> dict[str, int]:
        """Grouped positive SHAP contributions as integer percentages (sum≈100)."""
        shap = self.booster.predict(feat_row[FEATURES], pred_contrib=True)[0]
        per_feature = dict(zip(FEATURES, shap[:-1]))  # drop the trailing base value
        return bucket_contributions(per_feature)

    # ── human-readable reasons ───────────────────────────────────────────────
    def reasons(self, user_idx: int, movie_idx: int, row: pd.Series) -> list[str]:
        out: list[str] = []

        if row["collaborative_score"] >= 4.0:
            out.append(f"✔ Fans with similar taste rate it ~{row['collaborative_score']:.1f}/5")
        if row["semantic_score"] >= 0.40:
            out.append(f"✔ {row['semantic_score'] * 100:.0f}% semantic match to films you love")

        movie_genres = [g for g, on in zip(self.genres, self.genre_mat[movie_idx]) if on]
        if user_idx in self.assembler.user_aff.index:
            aff = self.assembler.user_aff.loc[user_idx]
            top_user = {
                g for g in self.genres
                if aff[f"aff_{g}"] >= np.sort(aff.to_numpy())[-5:][0]
            }
            matched = [g for g in movie_genres if g in top_user]
            if matched:
                out.append("✔ In your favourite genres: " + ", ".join(matched[:3]))

        v, r = int(self.pop_count[movie_idx]), float(self.pop_mean[movie_idx])
        if r >= 3.8 and v >= 1000:
            out.append(f"✔ Widely acclaimed: {r:.1f}/5 from {v:,} ratings")

        return out[: self.top_reasons] or ["✔ A strong overall match for your profile"]

    # ── public entry ─────────────────────────────────────────────────────────
    def generate_explanation(self, user_idx: int, movie_idx: int) -> dict:
        feat_row = self.assembler.assemble(user_idx, np.array([movie_idx]))
        row = feat_row.iloc[0]
        return {
            "movie_idx": int(movie_idx),
            "contributions": self.contributions(feat_row),
            "reasons": self.reasons(user_idx, movie_idx, row),
        }

    def format_explanation(self, exp: dict) -> str:
        contrib = "  ".join(f"{b} {p}%" for b, p in exp["contributions"].items())
        lines = [f"Contribution:  {contrib}"] + exp["reasons"]
        return "\n".join(lines)


if __name__ == "__main__":
    from src.collaborative import _seed, sample_users
    from src.preprocessing import load_processed
    from src.retrieval import Retriever

    exp = Explainer()
    retr = Retriever()
    train = load_processed()["train"]
    n = load_config("train")["data"]["ncf_sample_users"]
    trained = set(sample_users(train, n, _seed()))
    counts = train[train["user_idx"].isin(trained)]["user_idx"].value_counts()
    uid = int(counts.index[500])

    top = exp.ranker.rank(uid, retr.retrieve(uid), k=3)
    for _, rec in top.iterrows():
        e = exp.generate_explanation(uid, int(rec["movie_idx"]))
        log.info("── %s ──", rec["title"])
        print(exp.format_explanation(e))
        print()
