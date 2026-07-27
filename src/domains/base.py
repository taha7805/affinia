"""Domain abstraction + the shared onboarding recommendation engine.

A ``Domain`` supplies a standardized catalog and onboarding questions. The
``DomainEngine`` turns a user's answers into recommendations, identically for
every domain:

    answers -> preference embedding -> FAISS retrieve -> weighted score
            -> MMR diversity -> top-k with explanations

Standard catalog columns (every domain must produce them):
    item_id, title, subtitle, text, categories(list[str]),
    year(int|NaN), popularity(float), quality(float 0..1), image_url(str|"")
"""

from __future__ import annotations

import abc
import urllib.request
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import load_config, resolve_path
from src.logger import get_logger

log = get_logger(__name__)


def domain_data_dir(key: str) -> Path:
    """Raw-data directory for a domain (e.g. data/raw/books)."""
    d = resolve_path(load_config("train")["data"]["raw_dir"]) / key
    d.mkdir(parents=True, exist_ok=True)
    return d


def download_file(url: str, dest: Path) -> Path:
    """Idempotently download ``url`` to ``dest`` (skips if already present)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    log.info("Downloading %s", url)
    urllib.request.urlretrieve(url, dest)  # noqa: S310 (trusted dataset hosts)
    return dest


CATALOG_COLUMNS = [
    "item_id",
    "title",
    "subtitle",
    "text",
    "categories",
    "year",
    "popularity",
    "quality",
    "image_url",
]


# ── Onboarding schema ────────────────────────────────────────────────────────
@dataclass
class Question:
    """One onboarding question rendered by the UI."""

    id: str
    prompt: str
    kind: str  # "multi" | "single" | "text" | "era"
    options: list[str] = field(default_factory=list)
    help: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "prompt": self.prompt,
            "kind": self.kind,
            "options": self.options,
            "help": self.help,
        }


@dataclass
class Profile:
    """A new user's preferences, distilled from onboarding answers."""

    categories: list[str]
    text: str
    era: tuple[int, int] | None = None
    popularity_pref: str = "any"  # "popular" | "niche" | "any"
    answers: dict = field(default_factory=dict)  # raw answers for domain filters


# ── Domain contract ──────────────────────────────────────────────────────────
class Domain(abc.ABC):
    key: str
    name: str
    icon: str
    description: str
    accent: str = "#6366f1"
    rating_scale: tuple[float, float] = (0.0, 5.0)
    # Keyless cover provider for catalogs without images ("itunes_movie" |
    # "itunes_song" | "jikan"). None = catalog already has image_url.
    image_provider: str | None = None

    @abc.abstractmethod
    def load_catalog(self) -> pd.DataFrame:
        """Return a DataFrame with the standard CATALOG_COLUMNS."""

    @abc.abstractmethod
    def categories(self) -> list[str]:
        """The category vocabulary offered during onboarding."""

    @abc.abstractmethod
    def onboarding_questions(self) -> list[Question]:
        """Domain-specific onboarding questions."""

    # -- optional per-domain answer handling ---------------------------------
    def extra_text(self, answers: dict) -> str:
        """Extra words to fold into the preference embedding (e.g. occasion)."""
        return ""

    def filter_mask(self, answers: dict, catalog: pd.DataFrame) -> np.ndarray | None:
        """Boolean mask over the whole catalog for hard filters (players,
        gender, format, …). Return None for no filter. Applied softly — if it
        would leave too few candidates the engine falls back to the full pool."""
        return None

    def meta(self) -> dict:
        return {
            "key": self.key,
            "name": self.name,
            "icon": self.icon,
            "description": self.description,
            "accent": self.accent,
        }


# ── Shared embedding model (one instance across all domains) ─────────────────
@lru_cache(maxsize=1)
def _embedder():
    from sentence_transformers import SentenceTransformer

    name = load_config("model")["domains"]["embedding_model"]
    log.info("Loading embedding model %s", name)
    return SentenceTransformer(name)


def embed_texts(texts: list[str]) -> np.ndarray:
    return (
        _embedder()
        .encode(
            texts,
            batch_size=256,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        .astype("float32")
    )


# ── The engine ───────────────────────────────────────────────────────────────
class DomainEngine:
    """Builds/caches a domain's index and serves onboarding recommendations."""

    def __init__(self, domain: Domain) -> None:
        self.domain = domain
        self.cfg = load_config("model")["domains"]
        self.catalog = self._validated_catalog(domain.load_catalog())
        self.n = len(self.catalog)
        self.category_sets = [set(c) for c in self.catalog["categories"]]
        self._log_pop = np.log1p(self.catalog["popularity"].to_numpy(dtype=np.float32))
        self.embeddings, self.index = self._load_or_build_index()

    # -- setup ---------------------------------------------------------------
    def _validated_catalog(self, cat: pd.DataFrame) -> pd.DataFrame:
        missing = [c for c in CATALOG_COLUMNS if c not in cat.columns]
        if missing:
            raise ValueError(f"{self.domain.key} catalog missing columns: {missing}")
        keep = [*CATALOG_COLUMNS, "attributes"] if "attributes" in cat.columns else CATALOG_COLUMNS
        cat = cat[keep].reset_index(drop=True).copy()
        cat["categories"] = cat["categories"].apply(lambda x: list(x) if x is not None else [])
        cat["quality"] = cat["quality"].clip(0.0, 1.0).fillna(0.0)
        cat["image_url"] = cat["image_url"].fillna("")
        if "attributes" not in cat.columns:
            cat["attributes"] = [{} for _ in range(len(cat))]
        return cat

    def _cache_dir(self) -> Path:
        d = resolve_path(load_config("train")["paths"]["models_dir"]) / "domains" / self.domain.key
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _load_or_build_index(self):
        import faiss

        cache = self._cache_dir()
        emb_path, idx_path = cache / "embeddings.npy", cache / "faiss.index"
        if emb_path.exists() and idx_path.exists():
            emb = np.load(emb_path)
            if len(emb) == self.n:
                return emb, faiss.read_index(str(idx_path))

        log.info("Building index for domain '%s' (%s items)…", self.domain.key, f"{self.n:,}")
        emb = embed_texts(self.catalog["text"].fillna("").tolist())
        index = faiss.IndexFlatIP(emb.shape[1])
        index.add(emb)
        np.save(emb_path, emb)
        faiss.write_index(index, str(idx_path))
        return emb, index

    # -- onboarding ----------------------------------------------------------
    def build_profile(self, answers: dict) -> Profile:
        """Turn raw onboarding answers into a Profile (+ preference text)."""
        cats = list(answers.get("categories", []) or [])
        free = str(answers.get("mood", "") or "").strip()
        era = _parse_era(answers.get("era"))
        pop_pref = answers.get("popularity", "any") or "any"

        pieces = []
        if cats:
            pieces.append("I enjoy " + ", ".join(cats) + ".")
        if free:
            pieces.append(free)
        extra = self.domain.extra_text(answers).strip()
        if extra:
            pieces.append(extra)
        text = " ".join(pieces) or "Recommend something great."
        return Profile(
            categories=cats, text=text, era=era, popularity_pref=pop_pref, answers=answers
        )

    def _preference_embedding(self, profile: Profile) -> np.ndarray:
        return embed_texts([profile.text])[0]

    # -- recommend -----------------------------------------------------------
    def recommend(self, profile: Profile, k: int | None = None) -> list[dict]:
        import faiss  # noqa: F401 (index already loaded)

        k = k or self.cfg["final_k"]
        pref = self._preference_embedding(profile)

        pool = min(self.cfg["retrieval_pool"], self.n)
        sims, idxs = self.index.search(pref[None, :], pool)
        cand = idxs[0]
        semantic = sims[0]

        # Era filter (soft: fall back to full pool if it prunes too hard).
        if profile.era is not None:
            years = self.catalog["year"].to_numpy()
            lo, hi = profile.era
            mask = np.array([(not np.isnan(years[i])) and lo <= years[i] <= hi for i in cand])
            if mask.sum() >= k:
                cand, semantic = cand[mask], semantic[mask]

        # Domain-specific hard filters (players, gender, format, …) — also soft.
        dmask = self.domain.filter_mask(profile.answers, self.catalog)
        if dmask is not None:
            m = dmask[cand]
            if m.sum() >= k:
                cand, semantic = cand[m], semantic[m]

        scores, breakdown = self._score(cand, semantic, profile)
        ranked = self._mmr(cand, scores, k)
        results = [self._present(cand[j], scores[j], breakdown[j], profile) for j in ranked]

        if self.domain.image_provider:
            from src.domains import images

            images.resolve(self.domain.image_provider, self.domain.key, results)
        return results

    def _score(self, cand: np.ndarray, semantic: np.ndarray, profile: Profile):
        w = self.cfg["weights"]
        sel = set(profile.categories)

        sem = _minmax(semantic)
        cat = np.array(
            [len(self.category_sets[i] & sel) / max(len(sel), 1) for i in cand], dtype=np.float32
        )
        qual = self.catalog["quality"].to_numpy()[cand]
        pop = _minmax(self._log_pop[cand])
        if profile.popularity_pref == "niche":
            pop = 1.0 - pop

        contrib = {
            "semantic": w["semantic"] * sem,
            "category": w["category"] * cat,
            "quality": w["quality"] * qual,
            "popularity": w["popularity"] * pop,
        }
        total = sum(contrib.values())
        breakdown = [{kk: float(vv[j]) for kk, vv in contrib.items()} for j in range(len(cand))]
        return total, breakdown

    def _mmr(self, cand: np.ndarray, scores: np.ndarray, k: int) -> list[int]:
        lam = self.cfg["diversity_lambda"]
        order = np.argsort(-scores)
        rel = _minmax(scores)
        emb = self.embeddings[cand]

        selected: list[int] = []
        remaining = list(order)
        while remaining and len(selected) < k:
            if not selected:
                best = remaining[0]
            else:
                sel_emb = emb[selected]
                best, best_val = remaining[0], -np.inf
                for j in remaining:
                    max_sim = float(np.max(emb[j] @ sel_emb.T))
                    val = lam * rel[j] - (1 - lam) * max_sim
                    if val > best_val:
                        best_val, best = val, j
            selected.append(best)
            remaining.remove(best)
        return selected

    def _present(self, row_idx: int, score: float, breakdown: dict, profile: Profile) -> dict:
        item = self.catalog.iloc[row_idx]
        total = sum(breakdown.values()) or 1.0
        contributions = {
            k: round(100 * v / total)
            for k, v in sorted(breakdown.items(), key=lambda kv: -kv[1])
            if v > 0
        }
        matched = [c for c in item["categories"] if c in set(profile.categories)]
        # Structured reasons: {code, value?} so the UI can localize them.
        reasons: list[dict] = []
        if breakdown["semantic"] > 0:
            pct = round(breakdown["semantic"] / self.cfg["weights"]["semantic"] * 100)
            reasons.append({"code": "match", "value": pct})
        if matched:
            reasons.append({"code": "in_picks", "value": matched[:3]})
        if item["quality"] >= 0.75 and item["popularity"] >= 1000:
            lo, hi = self.domain.rating_scale
            reasons.append(
                {
                    "code": "rating",
                    "value": round(lo + item["quality"] * (hi - lo), 1),
                    "scale": round(hi),
                }
            )
        if not reasons:
            reasons.append({"code": "overall"})
        return {
            "item_id": _json_safe(item["item_id"]),
            "title": item["title"],
            "subtitle": item["subtitle"],
            "categories": item["categories"],
            "year": _json_safe(item["year"]),
            "image_url": item["image_url"],
            "score": round(float(score), 4),
            "contributions": contributions,
            "reasons": reasons,
        }


# ── helpers ──────────────────────────────────────────────────────────────────
def _minmax(a: np.ndarray) -> np.ndarray:
    a = np.asarray(a, dtype=np.float32)
    lo, hi = float(a.min()), float(a.max())
    if hi - lo < 1e-9:
        return np.zeros_like(a)
    return (a - lo) / (hi - lo)


def _parse_era(era) -> tuple[int, int] | None:
    if not era or era in ("any", "Any"):
        return None
    mapping = {
        "Classic (pre-1980)": (1900, 1979),
        "80s & 90s": (1980, 1999),
        "2000s": (2000, 2009),
        "2010s": (2010, 2019),
        "Newest (2020+)": (2020, 2100),
    }
    return mapping.get(era)


def _json_safe(v):
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return None if np.isnan(v) else float(v)
    return v
