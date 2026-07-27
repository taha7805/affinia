"""Unit tests for collaborative-filtering building blocks (no full training)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.collaborative import _build_neumf, rmse, sample_users


def test_sample_users_distinct_and_sized() -> None:
    train = pd.DataFrame({"user_idx": np.repeat(np.arange(100), 3)})
    picked = sample_users(train, n=10, seed=0)
    assert len(picked) == 10
    assert len(set(picked)) == 10
    # n >= population returns all users.
    assert set(sample_users(train, n=1000, seed=0)) == set(range(100))


def test_rmse_zero_on_exact() -> None:
    assert rmse(np.array([1.0, 2.0]), np.array([1.0, 2.0])) == 0.0
    assert rmse(np.array([1.0]), np.array([2.0])) == 1.0


def test_neumf_forward_shape_and_finite() -> None:
    import torch

    cfg = {"embedding_dim": 8, "mlp_layers": [16, 8], "dropout": 0.0}
    model = _build_neumf(n_users=50, n_movies=30, cfg=cfg)
    u = torch.randint(0, 50, (5,))
    i = torch.randint(0, 30, (5,))
    out = model(u, i)
    assert out.shape == (5,)
    assert torch.isfinite(out).all()
