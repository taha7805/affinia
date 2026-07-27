"""Unit tests for anime/music domain mapping helpers."""

from __future__ import annotations

import numpy as np

from src.domains.anime import _first_year
from src.domains.music import _broad_genre, _mood_words


def test_anime_first_year_parsing() -> None:
    assert _first_year("Apr 3, 1998 to Apr 24, 1999") == 1998.0
    assert _first_year("2016") == 2016.0
    assert np.isnan(_first_year("Unknown"))


def test_music_broad_genre_mapping() -> None:
    assert _broad_genre("k-pop") == "K-Pop"
    assert _broad_genre("alt-rock") == "Rock"
    assert _broad_genre("deep-house") == "Electronic"
    assert _broad_genre("reggaeton") == "Latin"
    assert _broad_genre("some-unknown-genre") is None


def test_music_mood_words() -> None:
    hot = {
        "energy": 0.9,
        "valence": 0.8,
        "danceability": 0.9,
        "acousticness": 0.1,
        "instrumentalness": 0.0,
    }
    words = _mood_words(hot)
    assert "energetic" in words and "happy upbeat" in words and "danceable" in words

    calm = {
        "energy": 0.2,
        "valence": 0.2,
        "danceability": 0.2,
        "acousticness": 0.9,
        "instrumentalness": 0.7,
    }
    words = _mood_words(calm)
    assert "mellow" in words and "melancholic" in words and "acoustic" in words
