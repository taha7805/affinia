"""Unit tests for hybrid cold-start scoring (IMDB weighted rating)."""

from __future__ import annotations

import numpy as np

from src.hybrid import imdb_weighted_rating


def test_weighted_rating_between_movie_and_global_mean() -> None:
    # A movie rated 5.0 by few votes is pulled toward the global mean C=3.0.
    wr_few = imdb_weighted_rating(v=1, r=5.0, m=100, c=3.0)
    wr_many = imdb_weighted_rating(v=10_000, r=5.0, m=100, c=3.0)
    assert 3.0 < wr_few < 5.0
    assert wr_many > wr_few            # more votes -> closer to its true 5.0
    assert wr_many > 4.9


def test_weighted_rating_vectorized() -> None:
    v = np.array([0, 100, 100])
    r = np.array([0.0, 4.0, 2.0])
    wr = imdb_weighted_rating(v, r, m=100.0, c=3.0)
    assert wr[0] == 3.0                # zero votes -> exactly C
    assert wr[1] == 3.5 and wr[2] == 2.5  # 50/50 blend at v == m
