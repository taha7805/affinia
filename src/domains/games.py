"""Games domain — Steam games dataset (descriptions, genres, real cover art).

Subsampled to the most-reviewed titles for a tight, high-signal catalogue.
Quality = share of positive reviews; covers = Steam header images.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from src.domains.base import Domain, Question, domain_data_dir, download_file

_URL = "https://huggingface.co/datasets/FronkonGames/steam-games-dataset/resolve/main/games.csv"

_CATEGORIES = [
    "Action",
    "Adventure",
    "RPG",
    "Strategy",
    "Simulation",
    "Indie",
    "Casual",
    "Sports",
    "Racing",
    "Puzzle",
    "Shooter",
    "Horror",
    "Survival",
    "Open World",
    "Platformer",
    "Story Rich",
    "Roguelike",
    "Multiplayer",
    "Fighting",
    "Stealth",
]

_MIN_REVIEWS = 200
_MAX_ITEMS = 12000


def _first_year(s: str) -> float:
    m = re.search(r"(19|20)\d{2}", str(s))
    return float(m.group(0)) if m else np.nan


class GamesDomain(Domain):
    key = "games"
    name = "Games"
    icon = "🎮"
    description = "Steam titles matched by genre, tags and description."
    accent = "#3b82f6"
    rating_scale = (0.0, 1.0)

    def load_catalog(self) -> pd.DataFrame:
        data_dir = domain_data_dir(self.key)
        cache = data_dir / "catalog.parquet"
        if cache.exists():
            return pd.read_parquet(cache)

        path = download_file(_URL, data_dir / "games.csv")
        cols = [
            "Name",
            "About the game",
            "Genres",
            "Tags",
            "Positive",
            "Negative",
            "Header image",
            "Release date",
        ]
        # index_col=False: the CSV has a leading id column with no header name,
        # which otherwise shifts every column by one.
        df = pd.read_csv(path, usecols=lambda c: c in cols, low_memory=False, index_col=False)
        df = df.dropna(subset=["Name", "About the game"])

        pos = pd.to_numeric(df["Positive"], errors="coerce").fillna(0.0)
        neg = pd.to_numeric(df["Negative"], errors="coerce").fillna(0.0)
        total = pos + neg
        df = df.assign(_pos=pos, _total=total)
        df = df[df["_total"] >= _MIN_REVIEWS]
        df = df.sort_values("_total", ascending=False).head(_MAX_ITEMS).reset_index(drop=True)

        genres = df["Genres"].fillna("")
        tags = df["Tags"].fillna("")
        combined = (genres + "," + tags).str.lower()
        categories = [[c for c in _CATEGORIES if c.lower() in combo] for combo in combined]

        about = df["About the game"].fillna("").map(lambda s: str(s)[:400])
        text = [
            f"{n}. Genres: {g}. Tags: {t}. {a}"
            for n, g, t, a in zip(
                df["Name"], genres, tags.map(lambda s: ",".join(str(s).split(",")[:6])), about
            )
        ]

        years = df["Release date"].map(_first_year)
        out = pd.DataFrame(
            {
                "item_id": np.arange(len(df)),
                "title": df["Name"].to_numpy(),
                "subtitle": [("" if np.isnan(y) else str(int(y))) for y in years],
                "text": text,
                "categories": categories,
                "year": years.to_numpy(),
                "popularity": df["_total"].to_numpy(),
                "quality": (df["_pos"] / df["_total"].clip(lower=1)).clip(0, 1).to_numpy(),
                "image_url": df["Header image"].fillna("").to_numpy(),
                "attributes": [{"tags": t} for t in combined],
            }
        )
        out.to_parquet(cache, index=False)  # cache so we don't re-read 400MB each start
        return out

    def categories(self) -> list[str]:
        return _CATEGORIES

    def filter_mask(self, answers: dict, catalog):
        mode = answers.get("playmode", "Any")
        if mode in ("Any", None):
            return None
        keys = {
            "Singleplayer": ("single-player", "singleplayer"),
            "Multiplayer": ("multi-player", "multiplayer", "pvp"),
            "Co-op": ("co-op", "cooperative", "coop"),
        }[mode]
        return np.array(
            [any(k in a.get("tags", "") for k in keys) for a in catalog["attributes"]], dtype=bool
        )

    def onboarding_questions(self) -> list[Question]:
        return [
            Question(
                id="categories",
                prompt="What kinds of games do you play?",
                kind="multi",
                options=_CATEGORIES,
            ),
            Question(
                id="playmode",
                prompt="How do you like to play?",
                kind="single",
                options=["Any", "Singleplayer", "Multiplayer", "Co-op"],
            ),
            Question(
                id="mood",
                prompt="What are you looking for?",
                kind="text",
                help="e.g. 'a hard roguelike with tight combat' or 'a relaxing cosy building sim'.",
            ),
            Question(
                id="era",
                prompt="Any era preference?",
                kind="single",
                options=[
                    "Any",
                    "Classic (pre-1980)",
                    "80s & 90s",
                    "2000s",
                    "2010s",
                    "Newest (2020+)",
                ],
            ),
        ]
