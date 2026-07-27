"""Unit tests for explainability contribution grouping."""

from __future__ import annotations

from src.explainability import FEATURE_BUCKET, bucket_contributions
from src.ranking import FEATURES


def test_every_feature_has_a_bucket() -> None:
    for f in FEATURES:
        assert f in FEATURE_BUCKET, f"feature {f} has no explanation bucket"


def test_bucket_contributions_sum_and_grouping() -> None:
    per_feature = {
        "collaborative_score": 6.0,
        "semantic_score": 2.0,
        "genre_match": 2.0,   # also "Genre match" bucket
        "popularity": 1.0,
        "freshness": 0.0,
        "movie_age": 0.0,
        "user_activity": -3.0,  # negative -> ignored
    }
    out = bucket_contributions(per_feature)
    assert out["Collaborative"] == 55       # 6 / 11
    assert "User activity" not in out        # negative contribution dropped
    assert abs(sum(out.values()) - 100) <= 1  # integer rounding
    # sorted descending
    assert list(out) == sorted(out, key=lambda k: -out[k])


def test_bucket_contributions_empty_when_no_positive() -> None:
    assert bucket_contributions({"popularity": -1.0, "freshness": 0.0}) == {}
