"""Unit test for the Fashion domain onboarding contract."""

from __future__ import annotations

from src.domains.fashion import FashionDomain


def test_fashion_onboarding_contract() -> None:
    d = FashionDomain()
    ids = {q.id for q in d.onboarding_questions()}
    assert {"categories", "mood"} <= ids
    assert "Dresses" in d.categories()
    assert "Watches" in d.categories()
