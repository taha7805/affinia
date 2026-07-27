"""Unit tests for ranking logic: graded relevance + MMR business rules."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.ranking import _relevance, apply_business_rules


def test_relevance_grading() -> None:
    assert _relevance(5.0) == 2
    assert _relevance(4.0) == 1
    assert _relevance(4.5) == 1
    assert _relevance(3.0) == 0
    assert _relevance(1.0) == 0


def test_business_rules_return_k_items() -> None:
    df = pd.DataFrame(
        {
            "movie_idx": [0, 1, 2, 3],
            "rank_score": [3.0, 2.0, 1.0, 0.5],
            "popularity": [1.0, 1.0, 1.0, 1.0],
            "freshness": [0.5, 0.5, 0.5, 0.5],
        }
    )
    emb = np.eye(4, dtype=np.float32)  # all orthogonal
    out = apply_business_rules(df, emb, k=2)
    assert len(out) == 2
    assert out.iloc[0]["movie_idx"] == 0  # highest relevance leads


def test_mmr_avoids_near_duplicates() -> None:
    # Items 0 and 1 are near-identical embeddings and both top-scored; item 2 is
    # distinct. MMR should prefer the distinct item over the duplicate for slot 2.
    df = pd.DataFrame(
        {
            "movie_idx": [0, 1, 2],
            "rank_score": [3.0, 2.9, 1.0],
            "popularity": [0.0, 0.0, 0.0],
            "freshness": [0.0, 0.0, 0.0],
        }
    )
    emb = np.array([[1.0, 0.0], [0.999, 0.0447], [0.0, 1.0]], dtype=np.float32)
    out = apply_business_rules(df, emb, k=2)
    assert out.iloc[0]["movie_idx"] == 0
    assert out.iloc[1]["movie_idx"] == 2  # distinct item beats the near-duplicate
