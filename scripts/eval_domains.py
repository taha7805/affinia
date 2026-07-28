"""Quality check for the multi-domain onboarding engine.

For each domain, runs many random onboarding profiles and reports:
- **Diversity** — intra-list diversity (1 − mean pairwise cosine of the result
  embeddings); higher means the MMR re-ranking avoids near-duplicates.
- **Coverage** — fraction of the catalogue surfaced across all profiles; higher
  means less popularity bias.
- **Latency** — mean per-request time.

    python -m scripts.eval_domains
"""

from __future__ import annotations

import random
import time

import numpy as np

from src.domains.registry import get_engine, list_domains
from src.logger import get_logger

log = get_logger("eval-domains")


def _intra_list_diversity(emb: np.ndarray) -> float:
    k = len(emb)
    if k < 2:
        return 0.0
    sims = emb @ emb.T
    mean_offdiag = (sims.sum() - k) / (k * (k - 1))  # embeddings are unit-normalized
    return float(1.0 - mean_offdiag)


def run(n_profiles: int = 40, k: int = 12, seed: int = 42) -> None:
    rng = random.Random(seed)
    log.info("%-12s | %8s | %9s | %8s | %9s", "domain", "items", "diversity", "coverage", "latency")
    for meta in list_domains():
        eng = get_engine(meta["key"])
        id2pos = {str(iid): i for i, iid in enumerate(eng.catalog["item_id"])}
        cats = eng.domain.categories()

        covered: set[int] = set()
        divs: list[float] = []
        lat: list[float] = []
        for _ in range(n_profiles):
            chosen = rng.sample(cats, min(len(cats), rng.randint(1, 3)))
            t = time.perf_counter()
            recs = eng.recommend(eng.build_profile({"categories": chosen, "mood": ""}), k)
            lat.append((time.perf_counter() - t) * 1000)
            pos = [id2pos[str(r["item_id"])] for r in recs if str(r["item_id"]) in id2pos]
            covered.update(pos)
            if len(pos) > 1:
                divs.append(_intra_list_diversity(eng.embeddings[pos]))

        log.info(
            "%-12s | %8s | %9.3f | %8.3f | %7.0fms",
            meta["key"],
            f"{eng.n:,}",
            float(np.mean(divs)) if divs else 0.0,
            len(covered) / eng.n,
            float(np.mean(lat)),
        )


if __name__ == "__main__":
    run()
