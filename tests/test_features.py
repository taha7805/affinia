"""Unit tests for Feature Store building blocks (synthetic data, no full dataset)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.features import (
    _clean_title,
    _genre_list,
    _genre_multihot,
    _parse_year,
    build_user_features,
)


def test_parse_and_clean_title() -> None:
    assert _parse_year("Toy Story (1995)") == 1995.0
    assert np.isnan(_parse_year("No Year Here"))
    assert _clean_title("Toy Story (1995)") == "Toy Story"


def test_genre_list_and_multihot() -> None:
    movies = pd.DataFrame(
        {
            "movie_idx": [0, 1, 2],
            "genres": ["Action|Comedy", "Comedy", "(no genres listed)"],
        }
    )
    genres = _genre_list(movies)
    assert genres == ["Action", "Comedy"]  # sorted, sentinel excluded

    mh = _genre_multihot(movies, genres).set_index("movie_idx")
    assert mh.loc[0].tolist() == [1, 1]  # Action + Comedy
    assert mh.loc[1].tolist() == [0, 1]  # Comedy only
    assert mh.loc[2].tolist() == [0, 0]  # no genres


def test_user_genre_affinity_normalizes_to_fractions() -> None:
    genres = ["Action", "Comedy"]
    movies = pd.DataFrame({"movie_idx": [0, 1], "genres": ["Action", "Comedy"]})
    # user 0 rates only the Action movie (idx 0); user 1 rates both.
    train = pd.DataFrame(
        {"user_idx": [0, 1, 1], "movie_idx": [0, 0, 1], "rating": [5.0, 4.0, 3.0]}
    )
    frames = {
        "train": train,
        "movies": movies,
        "user_map": pd.DataFrame({"userId": [10, 11], "user_idx": [0, 1]}),
        "movie_map": pd.DataFrame({"movieId": [100, 101], "movie_idx": [0, 1]}),
    }
    feats = build_user_features(frames, genres).set_index("user_idx")

    # user 0: 100% Action. user 1: 50/50.
    assert feats.loc[0, "aff_Action"] == 1.0
    assert feats.loc[0, "aff_Comedy"] == 0.0
    assert feats.loc[1, "aff_Action"] == 0.5
    assert feats.loc[1, "aff_Comedy"] == 0.5
    assert feats.loc[1, "n_ratings"] == 2
