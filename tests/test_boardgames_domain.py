"""Unit tests for the Board Games domain helpers."""

from __future__ import annotations

from src.domains.boardgames import BoardGamesDomain, _parse_list


def test_parse_list_handles_bgg_strings() -> None:
    assert _parse_list("['Medical', 'Economic']") == ["Medical", "Economic"]
    assert _parse_list("[]") == []
    assert _parse_list(float("nan")) == []
    assert _parse_list("not a list") == []


def test_boardgames_onboarding_contract() -> None:
    d = BoardGamesDomain()
    ids = {q.id for q in d.onboarding_questions()}
    assert {"categories", "mood", "popularity"} <= ids
    assert "Economic" in d.categories()
