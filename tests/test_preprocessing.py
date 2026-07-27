"""Unit tests for preprocessing logic on tiny synthetic data (no full dataset)."""

from __future__ import annotations

import pandas as pd

from src.preprocessing import build_id_maps, filter_active, temporal_split


def _ratings(rows: list[tuple[int, int, float, int]]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["userId", "movieId", "rating", "timestamp"])


def test_filter_active_removes_sparse_users_and_items() -> None:
    # Dense 2-core: users 1,2,3 each rate movies 10 & 11.
    core = [(u, m, 5, u * 10 + m) for u in (1, 2, 3) for m in (10, 11)]
    # Plus a sparse user (4, one rating) and a sparse item (99, one rating).
    df = _ratings(core + [(4, 10, 5, 99), (1, 99, 5, 100)])

    out = filter_active(df, min_user=2, min_item=2)
    assert set(out["userId"]) == {1, 2, 3}     # sparse user 4 dropped
    assert set(out["movieId"]) == {10, 11}     # sparse item 99 dropped


def test_build_id_maps_are_contiguous_and_consistent() -> None:
    df = _ratings([(5, 200, 5, 1), (5, 100, 4, 2), (9, 200, 3, 3)])
    out, user_map, movie_map = build_id_maps(df)

    assert sorted(user_map["user_idx"]) == list(range(user_map.shape[0]))
    assert sorted(movie_map["movie_idx"]) == list(range(movie_map.shape[0]))
    # idx columns on ratings match the maps.
    merged = out.merge(user_map, on="userId", suffixes=("", "_m"))
    assert (merged["user_idx"] == merged["user_idx_m"]).all()


def test_temporal_split_leaves_last_n_by_time() -> None:
    # One evaluable user (5 interactions) + one too-short user (2 interactions).
    df = _ratings(
        [(1, 10, 5, 1), (1, 11, 5, 2), (1, 12, 5, 3), (1, 13, 5, 4), (1, 14, 5, 5)]
        + [(2, 10, 5, 1), (2, 11, 5, 2)]
    )
    train, val, test = temporal_split(df, test_n=1, val_n=1, min_history=3)

    # Most recent interaction -> test, previous -> val, for the evaluable user.
    assert test.query("userId == 1")["timestamp"].tolist() == [5]
    assert val.query("userId == 1")["timestamp"].tolist() == [4]
    assert sorted(train.query("userId == 1")["timestamp"]) == [1, 2, 3]

    # Short user stays entirely in train (never leaks into val/test).
    assert test.query("userId == 2").empty
    assert val.query("userId == 2").empty
    assert sorted(train.query("userId == 2")["timestamp"]) == [1, 2]


def test_split_partitions_all_rows() -> None:
    df = _ratings([(u, m, 5, m) for u in range(1, 4) for m in range(1, 6)])
    train, val, test = temporal_split(df, test_n=1, val_n=1, min_history=3)
    assert len(train) + len(val) + len(test) == len(df)
