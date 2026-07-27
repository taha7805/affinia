"""Unit test for the TF-IDF content baseline (no heavy embedding models needed)."""

from __future__ import annotations

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from src.content_based import tfidf_similar


def test_tfidf_similar_ranks_related_movie_first() -> None:
    movies = pd.DataFrame(
        {
            "movieId": [1, 2, 3],
            "movie_idx": [0, 1, 2],
            "title": ["Galaxy A", "Galaxy B", "Paris Love"],
            "content_text": [
                "space sci-fi adventure aliens galaxy",
                "space sci-fi aliens spaceship galaxy",  # near-duplicate of #1
                "romantic comedy love wedding paris",     # unrelated
            ],
        }
    )
    vec = TfidfVectorizer()
    matrix = vec.fit_transform(movies["content_text"])

    out = tfidf_similar(vec, matrix, movies, movie_id=1, k=2)
    # The near-duplicate sci-fi movie must rank first; itself is excluded.
    assert list(out["movieId"]) == [2, 3]
    assert 1 not in out["movieId"].tolist()
    assert out.iloc[0]["score"] > out.iloc[1]["score"]
