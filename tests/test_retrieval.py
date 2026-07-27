"""Unit tests for retrieval helpers (heavy end-to-end path covered by the smoke run)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.retrieval import _minmax, _round_robin


def test_round_robin_interleaves_and_dedupes() -> None:
    # content=[1,2,3], collab=[3,4,5] -> 1,3,2,4,(3 skipped),5
    out = _round_robin([1, 2, 3], [3, 4, 5], limit=10)
    assert out == [1, 3, 2, 4, 5]
    assert len(out) == len(set(out))  # no duplicates


def test_round_robin_respects_limit() -> None:
    out = _round_robin([1, 2, 3, 4], [5, 6, 7, 8], limit=3)
    assert len(out) == 3
    assert out == [1, 5, 2]


def test_minmax_scales_to_unit_range() -> None:
    out = _minmax(pd.Series([0.0, 5.0, 10.0]))
    assert out.tolist() == [0.0, 0.5, 1.0]


def test_minmax_constant_series_is_zero() -> None:
    out = _minmax(pd.Series([3.0, 3.0, 3.0]))
    assert (out == 0.0).all()
    assert not out.isna().any()
