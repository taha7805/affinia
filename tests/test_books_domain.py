"""Unit tests for the Books domain's tag->genre mapping."""

from __future__ import annotations

from src.domains.books import BooksDomain, _genre_of


def test_genre_of_maps_known_shelves() -> None:
    assert _genre_of("epic-fantasy") == "Fantasy"
    assert _genre_of("science-fiction") == "Science Fiction"
    assert _genre_of("historical-fiction") == "Historical"
    assert _genre_of("young-adult") == "Young Adult"
    assert _genre_of("to-read") is None


def test_books_onboarding_contract() -> None:
    d = BooksDomain()
    ids = {q.id for q in d.onboarding_questions()}
    assert {"categories", "mood", "era", "popularity"} <= ids
    assert "Fantasy" in d.categories()
