"""Phase 10 — Evaluation of the movie ranking pipeline.

Uses the standard **sampled-negatives** protocol (as in the NeuMF paper): for
each evaluation user, rank their held-out test movie against 99 sampled
negatives, and measure where the true item lands. This isolates *ranking*
quality and compares three scorers on identical candidate sets:

    Content-only  ·  Collaborative (NCF)  ·  Hybrid + LightGBM LTR

Metrics: **HitRate@K, NDCG@K, MRR**, plus catalogue **Coverage**. Results are
logged to MLflow. Run:

    python -m src.evaluation
"""

from __future__ import annotations

import json

import numpy as np

from src.collaborative import _seed, sample_users
from src.config import load_config, resolve_path
from src.logger import get_logger
from src.preprocessing import load_processed
from src.ranking import FEATURES, FeatureAssembler

log = get_logger(__name__)


def _dcg_hit(rank: int, k: int) -> tuple[int, float, float]:
    """(hit@k, ndcg@k, reciprocal-rank) for a single positive at 0-based ``rank``."""
    hit = 1 if rank < k else 0
    ndcg = 1.0 / np.log2(rank + 2) if rank < k else 0.0
    return hit, ndcg, 1.0 / (rank + 1)


def evaluate(n_users: int = 2000, n_neg: int = 99, k: int = 10) -> dict:
    cfg = load_config("train")
    frames = load_processed()
    train, test = frames["train"], frames["test"]
    n_movies = len(frames["movie_map"])
    all_movies = np.arange(n_movies)
    rng = np.random.default_rng(_seed())

    assembler = FeatureAssembler()

    import lightgbm as lgb

    ranker = lgb.Booster(model_file=str(resolve_path(cfg["paths"]["models_dir"]) / "ranker.txt"))

    # Evaluate on users the collaborative model was actually trained on.
    n_sample = cfg["data"].get("ncf_sample_users")
    trained = set(sample_users(train, n_sample, _seed()))
    test_item = test.groupby("user_idx")["movie_idx"].first()
    eval_users = [u for u in test_item.index.to_numpy() if u in trained]
    rng.shuffle(eval_users)
    eval_users = eval_users[:n_users]
    log.info("Evaluating on %s users (1 + %s sampled negatives)…", len(eval_users), n_neg)

    methods = ["content", "collaborative", "hybrid"]
    agg = {m: {"hr": [], "ndcg": [], "mrr": []} for m in methods}
    covered = {m: set() for m in methods}

    for u in eval_users:
        pos = int(test_item[u])
        seen, _ = assembler.history(int(u))
        blocked = set(seen.tolist()) | {pos}
        negs = rng.choice(np.setdiff1d(all_movies, list(blocked)), size=n_neg, replace=False)
        cands = np.concatenate([[pos], negs])  # positive is index 0

        feats = assembler.assemble(int(u), cands)
        scores = {
            "content": feats["semantic_score"].to_numpy(),
            "collaborative": feats["collaborative_score"].to_numpy(),
            "hybrid": ranker.predict(feats[FEATURES]),
        }
        for m, sc in scores.items():
            order = np.argsort(-sc)
            rank = int(np.where(order == 0)[0][0])  # rank of the positive (index 0)
            hit, ndcg, mrr = _dcg_hit(rank, k)
            agg[m]["hr"].append(hit)
            agg[m]["ndcg"].append(ndcg)
            agg[m]["mrr"].append(mrr)
            covered[m].update(cands[order[:k]].tolist())

    results = {
        m: {
            f"HitRate@{k}": float(np.mean(agg[m]["hr"])),
            f"NDCG@{k}": float(np.mean(agg[m]["ndcg"])),
            "MRR": float(np.mean(agg[m]["mrr"])),
            "Coverage": len(covered[m]) / n_movies,
        }
        for m in methods
    }
    _print_table(results, k)
    out = resolve_path(cfg["data"]["processed_dir"]) / "evaluation.json"
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    log.info("Wrote %s", out)

    _log_mlflow(results, {"n_users": len(eval_users), "n_neg": n_neg, "k": k})
    return results


def _print_table(results: dict, k: int) -> None:
    cols = [f"HitRate@{k}", f"NDCG@{k}", "MRR", "Coverage"]
    log.info("%-14s | %s", "model", " | ".join(f"{c:>10}" for c in cols))
    for m, r in results.items():
        log.info("%-14s | %s", m, " | ".join(f"{r[c]:10.4f}" for c in cols))


def _log_mlflow(results: dict, params: dict) -> None:
    """Best-effort MLflow logging — never let tracking issues fail evaluation."""
    try:
        import mlflow

        cfg = load_config("train")["mlflow"]
        mlflow.set_tracking_uri(cfg["tracking_uri"])
        mlflow.set_experiment(cfg["experiment_name"])
        with mlflow.start_run(run_name="ranking-eval"):
            mlflow.log_params(params)
            for method, metrics in results.items():
                for name, value in metrics.items():
                    mlflow.log_metric(f"{method}/{name}".replace("@", "_at_"), value)
        log.info("Logged metrics to MLflow (%s)", cfg["tracking_uri"])
    except Exception as exc:  # noqa: BLE001 — tracking is optional
        log.warning("MLflow logging skipped: %s", exc)


if __name__ == "__main__":
    evaluate()
