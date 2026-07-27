"""Phase 5 — Collaborative Filtering.

Two collaborative models trained on the **same** sampled user subset (for a fair
comparison and CPU tractability), then the better one is chosen:

    SVD  ->  Neural CF  ->  Comparison (RMSE)  ->  Best Collaborative

- **SVD** (`scikit-surprise`) — matrix-factorization baseline.
- **Neural CF** (PyTorch NeuMF: GMF + MLP) — rating-regression deep model.

Both expose ``score(user_idx, movie_idxs)`` so downstream retrieval/ranking can
query a collaborative signal. Artefacts land in ``models/``. Run:

    python -m src.collaborative
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.config import load_config, resolve_path
from src.logger import get_logger
from src.preprocessing import load_processed

log = get_logger(__name__)

RATING_MIN, RATING_MAX = 0.5, 5.0


def _models_dir() -> Path:
    d = resolve_path(load_config("train")["paths"]["models_dir"])
    d.mkdir(parents=True, exist_ok=True)
    return d


def _seed() -> int:
    return int(load_config("model")["seed"])


# ── User sampling (shared by both models) ────────────────────────────────────
def sample_users(train: pd.DataFrame, n: int | None, seed: int) -> np.ndarray:
    """Pick ``n`` distinct user_idx for training (all users if n is None/too big)."""
    users = train["user_idx"].unique()
    if n is None or n >= len(users):
        return users
    rng = np.random.default_rng(seed)
    return rng.choice(users, size=n, replace=False)


def _restrict(df: pd.DataFrame, user_ids: np.ndarray) -> pd.DataFrame:
    return df[df["user_idx"].isin(user_ids)].reset_index(drop=True)


def rmse(pred: np.ndarray, true: np.ndarray) -> float:
    return float(np.sqrt(np.mean((np.asarray(pred) - np.asarray(true)) ** 2)))


# ── SVD (surprise) ───────────────────────────────────────────────────────────
def train_svd(train_df: pd.DataFrame):
    from surprise import SVD, Dataset, Reader

    cfg = load_config("model")["collaborative"]["svd"]
    reader = Reader(rating_scale=(RATING_MIN, RATING_MAX))
    data = Dataset.load_from_df(train_df[["user_idx", "movie_idx", "rating"]], reader)
    trainset = data.build_full_trainset()
    algo = SVD(
        n_factors=cfg["n_factors"],
        n_epochs=cfg["n_epochs"],
        lr_all=cfg["lr_all"],
        reg_all=cfg["reg_all"],
        random_state=_seed(),
    )
    log.info("Training SVD on %s ratings…", f"{len(train_df):,}")
    algo.fit(trainset)
    joblib.dump(algo, _models_dir() / "svd.joblib")
    return algo


def svd_scores(algo, user_idx: int, movie_idxs: np.ndarray) -> np.ndarray:
    return np.array([algo.predict(int(user_idx), int(m)).est for m in movie_idxs])


# ── Neural CF (PyTorch NeuMF) ────────────────────────────────────────────────
def _build_neumf(n_users: int, n_movies: int, cfg: dict):
    import torch
    from torch import nn

    class NeuMF(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            d = cfg["embedding_dim"]
            mlp_in = cfg["mlp_layers"][0] // 2
            self.gmf_u = nn.Embedding(n_users, d)
            self.gmf_i = nn.Embedding(n_movies, d)
            self.mlp_u = nn.Embedding(n_users, mlp_in)
            self.mlp_i = nn.Embedding(n_movies, mlp_in)

            layers: list[nn.Module] = []
            inp = mlp_in * 2
            for h in cfg["mlp_layers"][1:]:
                layers += [nn.Linear(inp, h), nn.ReLU(), nn.Dropout(cfg["dropout"])]
                inp = h
            self.mlp = nn.Sequential(*layers)
            self.head = nn.Linear(d + inp, 1)
            for emb in (self.gmf_u, self.gmf_i, self.mlp_u, self.mlp_i):
                nn.init.normal_(emb.weight, std=0.01)

        def forward(self, u, i):
            gmf = self.gmf_u(u) * self.gmf_i(i)
            mlp = self.mlp(torch.cat([self.mlp_u(u), self.mlp_i(i)], dim=-1))
            return self.head(torch.cat([gmf, mlp], dim=-1)).squeeze(-1)

    return NeuMF()


def train_ncf(train_df: pd.DataFrame, val_df: pd.DataFrame, n_users: int, n_movies: int):
    import torch
    from torch import nn
    from torch.utils.data import DataLoader, TensorDataset

    cfg = load_config("model")["collaborative"]["ncf"]
    torch.manual_seed(_seed())

    def _loader(df: pd.DataFrame, shuffle: bool) -> DataLoader:
        ds = TensorDataset(
            torch.as_tensor(df["user_idx"].to_numpy(), dtype=torch.long),
            torch.as_tensor(df["movie_idx"].to_numpy(), dtype=torch.long),
            torch.as_tensor(df["rating"].to_numpy(), dtype=torch.float32),
        )
        return DataLoader(ds, batch_size=cfg["batch_size"], shuffle=shuffle)

    train_loader = _loader(train_df, True)
    val_u = torch.as_tensor(val_df["user_idx"].to_numpy(), dtype=torch.long)
    val_i = torch.as_tensor(val_df["movie_idx"].to_numpy(), dtype=torch.long)
    val_r = val_df["rating"].to_numpy()

    model = _build_neumf(n_users, n_movies, cfg)
    opt = torch.optim.Adam(model.parameters(), lr=cfg["lr"], weight_decay=cfg["weight_decay"])
    loss_fn = nn.MSELoss()

    best_rmse, best_state, bad_epochs = float("inf"), None, 0
    for epoch in range(cfg["epochs"]):
        model.train()
        for u, i, r in train_loader:
            opt.zero_grad()
            loss = loss_fn(model(u, i), r)
            loss.backward()
            opt.step()

        model.eval()
        with torch.no_grad():
            val_pred = model(val_u, val_i).clamp(RATING_MIN, RATING_MAX).numpy()
        val_rmse = rmse(val_pred, val_r)
        log.info("  NCF epoch %2d/%d — val RMSE %.4f", epoch + 1, cfg["epochs"], val_rmse)

        if val_rmse < best_rmse - 1e-4:
            best_rmse, best_state, bad_epochs = (
                val_rmse,
                {k: v.clone() for k, v in model.state_dict().items()},
                0,
            )
        else:
            bad_epochs += 1
            if bad_epochs >= cfg["patience"]:
                log.info("  early stopping at epoch %d", epoch + 1)
                break

    if best_state is not None:
        model.load_state_dict(best_state)
    torch.save(
        {"state_dict": model.state_dict(), "n_users": n_users, "n_movies": n_movies, "cfg": cfg},
        _models_dir() / "ncf.pt",
    )
    return model, best_rmse


def ncf_scores(model, user_idx: int, movie_idxs: np.ndarray) -> np.ndarray:
    import torch

    model.eval()
    u = torch.full((len(movie_idxs),), int(user_idx), dtype=torch.long)
    i = torch.as_tensor(np.asarray(movie_idxs), dtype=torch.long)
    with torch.no_grad():
        return model(u, i).clamp(RATING_MIN, RATING_MAX).numpy()


# ── Inference wrappers (used by retrieval / ranking) ─────────────────────────
class SVDRecommender:
    def __init__(self) -> None:
        self.algo = joblib.load(_models_dir() / "svd.joblib")

    def score(self, user_idx: int, movie_idxs: np.ndarray) -> np.ndarray:
        return svd_scores(self.algo, user_idx, movie_idxs)


class NCFRecommender:
    def __init__(self) -> None:
        import torch

        ckpt = torch.load(_models_dir() / "ncf.pt", map_location="cpu", weights_only=False)
        self.model = _build_neumf(ckpt["n_users"], ckpt["n_movies"], ckpt["cfg"])
        self.model.load_state_dict(ckpt["state_dict"])
        self.model.eval()

    def score(self, user_idx: int, movie_idxs: np.ndarray) -> np.ndarray:
        return ncf_scores(self.model, user_idx, movie_idxs)


def load_best_collaborative():
    """Return (name, recommender) for whichever model won the RMSE comparison."""
    meta_path = _models_dir() / "best_collaborative.json"
    if not meta_path.exists():
        raise FileNotFoundError("Run `python -m src.collaborative` first.")
    name = json.loads(meta_path.read_text(encoding="utf-8"))["best"]
    return name, (SVDRecommender() if name == "svd" else NCFRecommender())


def run() -> dict:
    frames = load_processed()
    train, val = frames["train"], frames["val"]
    n_users, n_movies = len(frames["user_map"]), len(frames["movie_map"])

    n_sample = load_config("train")["data"].get("ncf_sample_users")
    users = sample_users(train, n_sample, _seed())
    tr, va = _restrict(train, users), _restrict(val, users)
    log.info(
        "Collaborative on %s users: train %s / val %s ratings",
        f"{len(users):,}",
        f"{len(tr):,}",
        f"{len(va):,}",
    )

    algo = train_svd(tr)
    svd_val = np.array(
        [algo.predict(int(u), int(m)).est for u, m in zip(va["user_idx"], va["movie_idx"])]
    )
    svd_rmse = rmse(svd_val, va["rating"].to_numpy())
    log.info("SVD  val RMSE: %.4f", svd_rmse)

    _, ncf_rmse = train_ncf(tr, va, n_users, n_movies)
    log.info("NCF  val RMSE: %.4f", ncf_rmse)

    best = "svd" if svd_rmse <= ncf_rmse else "ncf"
    meta = {
        "svd_rmse": svd_rmse,
        "ncf_rmse": ncf_rmse,
        "best": best,
        "n_users_trained": int(len(users)),
    }
    (_models_dir() / "best_collaborative.json").write_text(
        json.dumps(meta, indent=2), encoding="utf-8"
    )
    log.info("Best collaborative: %s  (SVD %.4f vs NCF %.4f)", best.upper(), svd_rmse, ncf_rmse)
    return meta


if __name__ == "__main__":
    run()
