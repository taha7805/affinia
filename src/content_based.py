"""Phase 4 — Content-Based filtering.

Two content signals over each movie's ``content_text`` (title + genres + tags):

1. **TF-IDF + cosine** — a fast, interpretable lexical baseline.
2. **Sentence-Transformer embeddings + FAISS** — semantic similarity, the signal
   used for retrieval and the ranker's ``semantic_score``.

Movies are ordered by ``movie_idx`` (contiguous 0..N-1), so an embedding/index
position *is* the movie_idx. Artefacts are written to ``models/``. Run:

    python -m src.content_based
"""

from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.config import load_config, resolve_path
from src.features import load_features
from src.logger import get_logger

log = get_logger(__name__)


def _models_dir() -> Path:
    d = resolve_path(load_config("train")["paths"]["models_dir"])
    d.mkdir(parents=True, exist_ok=True)
    return d


def _ordered_movies() -> pd.DataFrame:
    """Movie features sorted so that row position == movie_idx."""
    mf = load_features()["movie_features"].sort_values("movie_idx").reset_index(drop=True)
    assert (mf["movie_idx"].to_numpy() == np.arange(len(mf))).all(), "movie_idx not contiguous"
    return mf


# ── TF-IDF baseline ─────────────────────────────────────────────────────────
def build_tfidf(movies: pd.DataFrame) -> tuple[TfidfVectorizer, sparse.csr_matrix]:
    cfg = load_config("model")["content"]["tfidf"]
    vec = TfidfVectorizer(
        max_features=cfg["max_features"],
        ngram_range=tuple(cfg["ngram_range"]),
        min_df=cfg["min_df"],
        stop_words="english",
    )
    matrix = vec.fit_transform(movies["content_text"].fillna(""))
    log.info("TF-IDF matrix: %s x %s", *matrix.shape)
    joblib.dump(vec, _models_dir() / "tfidf_vectorizer.joblib")
    sparse.save_npz(_models_dir() / "tfidf_matrix.npz", matrix)
    return vec, matrix


# ── Semantic embeddings + FAISS ─────────────────────────────────────────────
def build_embeddings(movies: pd.DataFrame) -> np.ndarray:
    from sentence_transformers import SentenceTransformer

    cfg = load_config("model")["content"]["embedding"]
    model = SentenceTransformer(cfg["model_name"])
    emb = model.encode(
        movies["content_text"].fillna("").tolist(),
        batch_size=cfg["batch_size"],
        normalize_embeddings=cfg["normalize"],  # unit vectors -> inner product = cosine
        show_progress_bar=True,
        convert_to_numpy=True,
    ).astype("float32")
    log.info("Embeddings: %s x %s (%s)", *emb.shape, cfg["model_name"])
    np.save(_models_dir() / "movie_embeddings.npy", emb)
    return emb


def build_faiss_index(embeddings: np.ndarray):
    import faiss

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)  # cosine via normalized inner product
    index.add(embeddings)
    faiss.write_index(index, str(_models_dir() / "faiss.index"))
    log.info("FAISS index: %s vectors, dim %s", index.ntotal, dim)
    return index


# ── Recommender (inference) ─────────────────────────────────────────────────
class ContentRecommender:
    """Serve 'movies similar to X' from the saved embeddings + FAISS index."""

    def __init__(self) -> None:
        import faiss

        self.movies = _ordered_movies()
        self._id_to_idx = dict(zip(self.movies["movieId"], self.movies["movie_idx"]))
        self._titles = self.movies.set_index("movie_idx")["title"]
        self.embeddings = np.load(_models_dir() / "movie_embeddings.npy")
        self.index = faiss.read_index(str(_models_dir() / "faiss.index"))

    def recommend_similar(self, movie_id: int, k: int = 10) -> pd.DataFrame:
        """Top-k most similar movies to ``movie_id`` (excludes the query itself)."""
        if movie_id not in self._id_to_idx:
            raise KeyError(f"movieId {movie_id} not in catalogue")
        idx = self._id_to_idx[movie_id]
        query = self.embeddings[idx : idx + 1]
        scores, positions = self.index.search(query, k + 1)  # +1 to drop self
        rows = [
            {
                "movieId": int(self.movies.loc[p, "movieId"]),
                "title": self._titles[p],
                "score": float(s),
            }
            for s, p in zip(scores[0], positions[0])
            if p != idx
        ][:k]
        return pd.DataFrame(rows)

    def similar_by_idx(self, movie_idx: int, k: int = 10) -> tuple[np.ndarray, np.ndarray]:
        """Low-level: return (movie_idx array, score array) for retrieval use."""
        query = self.embeddings[movie_idx : movie_idx + 1]
        scores, positions = self.index.search(query, k + 1)
        mask = positions[0] != movie_idx
        return positions[0][mask][:k], scores[0][mask][:k]


def tfidf_similar(vec, matrix, movies, movie_id: int, k: int = 10) -> pd.DataFrame:
    """TF-IDF cosine baseline for a single movie (used in the notebook comparison)."""
    id_to_idx = dict(zip(movies["movieId"], movies["movie_idx"]))
    idx = id_to_idx[movie_id]
    sims = cosine_similarity(matrix[idx], matrix).ravel()
    order = np.argsort(-sims)
    order = order[order != idx][:k]
    return pd.DataFrame(
        {
            "movieId": movies.loc[order, "movieId"].to_numpy(),
            "title": movies.loc[order, "title"].to_numpy(),
            "score": sims[order],
        }
    )


def run() -> None:
    movies = _ordered_movies()
    build_tfidf(movies)
    emb = build_embeddings(movies)
    build_faiss_index(emb)
    log.info("Content-based artefacts written to %s", _models_dir())


if __name__ == "__main__":
    run()
