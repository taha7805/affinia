"""Unit tests for the Games domain helpers."""

from __future__ import annotations

import numpy as np

from src.domains.games import GamesDomain, _first_year


def test_first_year_parsing() -> None:
    assert _first_year("Oct 21, 2011") == 2011.0
    assert _first_year("2015") == 2015.0
    assert np.isnan(_first_year("TBA"))


def test_games_onboarding_contract() -> None:
    d = GamesDomain()
    ids = {q.id for q in d.onboarding_questions()}
    assert {"categories", "mood", "era", "popularity"} <= ids
    assert "Roguelike" in d.categories()
    assert "RPG" in d.categories()
