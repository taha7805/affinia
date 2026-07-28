"""Unit tests for ranking-evaluation metric math."""

from __future__ import annotations

import numpy as np

from src.evaluation import _dcg_hit


def test_dcg_hit_top_rank() -> None:
    hit, ndcg, mrr = _dcg_hit(0, k=10)
    assert hit == 1
    assert ndcg == 1.0  # 1/log2(2)
    assert mrr == 1.0


def test_dcg_hit_within_k() -> None:
    hit, ndcg, mrr = _dcg_hit(2, k=10)
    assert hit == 1
    assert np.isclose(ndcg, 1.0 / np.log2(4))
    assert np.isclose(mrr, 1.0 / 3)


def test_dcg_hit_outside_k() -> None:
    hit, ndcg, mrr = _dcg_hit(20, k=10)
    assert hit == 0
    assert ndcg == 0.0
    assert np.isclose(mrr, 1.0 / 21)  # MRR is not truncated at k
