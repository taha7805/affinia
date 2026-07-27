"""Unit tests for the Board Games domain helpers."""

from __future__ import annotations

from src.domains.boardgames import BoardGamesDomain, _parse_list, _players_ok, _time_ok


def test_players_filter() -> None:
    two_to_four = {"minplayers": 2, "maxplayers": 4, "playtime": 60}
    assert _players_ok(two_to_four, "2")
    assert _players_ok(two_to_four, "3–4")
    assert not _players_ok(two_to_four, "1 (solo)")
    assert not _players_ok(two_to_four, "5+")
    assert _players_ok(two_to_four, "Any")


def test_playtime_filter() -> None:
    quick = {"playtime": 20}
    assert _time_ok(quick, "Quick (<30m)")
    assert not _time_ok(quick, "Long (90m+)")
    assert _time_ok({"playtime": 120}, "Long (90m+)")
    assert _time_ok(quick, "Any")


def test_parse_list_handles_bgg_strings() -> None:
    assert _parse_list("['Medical', 'Economic']") == ["Medical", "Economic"]
    assert _parse_list("[]") == []
    assert _parse_list(float("nan")) == []
    assert _parse_list("not a list") == []


def test_boardgames_onboarding_contract() -> None:
    d = BoardGamesDomain()
    ids = {q.id for q in d.onboarding_questions()}
    assert {"players", "playtime", "categories", "mood"} <= ids
    assert "Economic" in d.categories()
