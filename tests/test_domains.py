"""Unit tests for the multi-domain engine helpers and domain contracts."""

from __future__ import annotations

import numpy as np

from src.domains.base import CATALOG_COLUMNS, _json_safe, _minmax, _parse_era
from src.domains.movies import MoviesDomain
from src.domains.registry import get_domain, list_domains


def test_parse_era_mapping() -> None:
    assert _parse_era("2010s") == (2010, 2019)
    assert _parse_era("Classic (pre-1980)") == (1900, 1979)
    assert _parse_era("Any") is None
    assert _parse_era(None) is None


def test_minmax_and_json_safe() -> None:
    out = _minmax(np.array([2.0, 4.0, 6.0]))
    assert out.tolist() == [0.0, 0.5, 1.0]
    assert _json_safe(np.int64(5)) == 5
    assert _json_safe(np.float64(np.nan)) is None
    assert _json_safe("x") == "x"


def test_movies_domain_onboarding_contract() -> None:
    d = MoviesDomain()
    qs = d.onboarding_questions()
    ids = {q.id for q in qs}
    assert {"categories", "mood", "era", "popularity"} <= ids
    # categories question offers the genre vocabulary
    cat_q = next(q for q in qs if q.id == "categories")
    assert cat_q.kind == "multi"
    assert "Sci-Fi" in cat_q.options
    assert set(d.categories()) == set(cat_q.options)


def test_registry_lists_movies() -> None:
    keys = {d["key"] for d in list_domains()}
    assert "movies" in keys
    assert get_domain("movies").name == "Movies"


def test_catalog_columns_constant() -> None:
    assert CATALOG_COLUMNS[0] == "item_id"
    assert "image_url" in CATALOG_COLUMNS
