"""Domain registry — the single place that lists available domains.

Adding a domain = implement a :class:`Domain` and register it here.
Engines are cached so each domain's index loads only once per process.
"""

from __future__ import annotations

from functools import lru_cache

from src.domains.anime import AnimeDomain
from src.domains.base import Domain, DomainEngine
from src.domains.boardgames import BoardGamesDomain
from src.domains.books import BooksDomain
from src.domains.fashion import FashionDomain
from src.domains.games import GamesDomain
from src.domains.movies import MoviesDomain
from src.domains.music import MusicDomain

# Register domains here (order = display order in the UI).
_DOMAIN_CLASSES: list[type[Domain]] = [
    MoviesDomain,
    BooksDomain,
    GamesDomain,
    BoardGamesDomain,
    AnimeDomain,
    MusicDomain,
    FashionDomain,
]


@lru_cache(maxsize=1)
def _domains() -> dict[str, Domain]:
    return {d.key: d() for d in _DOMAIN_CLASSES}


def list_domains() -> list[dict]:
    """Metadata for every domain (for the UI's domain picker)."""
    return [d.meta() for d in _domains().values()]


def get_domain(key: str) -> Domain:
    domains = _domains()
    if key not in domains:
        raise KeyError(f"Unknown domain '{key}'. Available: {list(domains)}")
    return domains[key]


@lru_cache(maxsize=None)
def get_engine(key: str) -> DomainEngine:
    return DomainEngine(get_domain(key))
