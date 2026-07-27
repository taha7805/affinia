"""Unit test for the image-enrichment dispatch (no live network)."""

from __future__ import annotations

import os

from src.domains import images


def test_tmdb_provider_noops_without_key(monkeypatch) -> None:
    monkeypatch.delenv("TMDB_API_KEY", raising=False)
    items = [{"item_id": 1, "title": "X", "image_url": ""}]
    images.resolve("tmdb", "movies", items)
    # Stays empty (gradient card) and makes no network call.
    assert items[0]["image_url"] == ""


def test_resolve_keeps_existing_images(monkeypatch) -> None:
    # Items that already have an image are left untouched (books/games path).
    items = [{"item_id": 9, "title": "Y", "image_url": "http://x/cover.jpg"}]
    images.resolve("itunes_song", "books", items)
    assert items[0]["image_url"] == "http://x/cover.jpg"
