"""Board Games domain — BoardGameGeek via the TidyTuesday snapshot.

Rich embedding text (name + categories + mechanics + description) and real
thumbnails from BGG. Quality = average BGG rating; popularity = #ratings.
"""

from __future__ import annotations

import ast

import numpy as np
import pandas as pd

from src.domains.base import Domain, Question, domain_data_dir, download_file

_BASE = "https://raw.githubusercontent.com/rfordatascience/tidytuesday/master/data/2022/2022-01-25/"

_CATEGORIES = [
    "Card Game", "Fantasy", "Wargame", "Economic", "Science Fiction", "Fighting",
    "Adventure", "Dice", "Abstract Strategy", "Party Game", "Bluffing", "Deduction",
    "Ancient", "Medieval", "Horror", "Humor", "Civilization", "Exploration",
    "Miniatures", "Puzzle", "Racing", "Nautical", "Animals",
]

_MIN_RATINGS = 100
_MAX_ITEMS = 8000


def _parse_list(s) -> list[str]:
    try:
        v = ast.literal_eval(s)
        return [str(x) for x in v] if isinstance(v, list) else []
    except (ValueError, SyntaxError):
        return []


class BoardGamesDomain(Domain):
    key = "boardgames"
    name = "Board Games"
    icon = "🎲"
    description = "Tabletop games matched by theme, mechanics and vibe."
    accent = "#f97316"
    rating_scale = (0.0, 10.0)

    def load_catalog(self) -> pd.DataFrame:
        d = domain_data_dir(self.key)
        det = pd.read_csv(download_file(_BASE + "details.csv", d / "details.csv"))
        rat = pd.read_csv(download_file(_BASE + "ratings.csv", d / "ratings.csv"))

        df = det.merge(
            rat[["id", "average", "users_rated", "thumbnail"]], on="id", how="inner"
        )
        df = df.dropna(subset=["primary", "description"])
        df = df[df["users_rated"] >= _MIN_RATINGS]
        df = df.sort_values("users_rated", ascending=False).head(_MAX_ITEMS).reset_index(drop=True)

        cats = df["boardgamecategory"].map(_parse_list)
        mechs = df["boardgamemechanic"].map(_parse_list)
        desc = df["description"].fillna("").map(lambda s: str(s)[:400])
        text = [
            f"{n}. Categories: {', '.join(c)}. Mechanics: {', '.join(m[:5])}. {ds}"
            for n, c, m, ds in zip(df["primary"], cats, mechs, desc)
        ]

        return pd.DataFrame(
            {
                "item_id": df["id"].to_numpy(),
                "title": df["primary"],
                "subtitle": df["yearpublished"].apply(
                    lambda y: "" if pd.isna(y) or y == 0 else str(int(y))
                ),
                "text": text,
                "categories": cats,
                "year": pd.to_numeric(df["yearpublished"], errors="coerce"),
                "popularity": df["users_rated"].astype(float),
                "quality": (df["average"].fillna(0.0) / 10.0).clip(0, 1),
                "image_url": df["thumbnail"].fillna(""),
            }
        )

    def categories(self) -> list[str]:
        return _CATEGORIES

    def onboarding_questions(self) -> list[Question]:
        return [
            Question(
                id="categories",
                prompt="What themes do you enjoy in board games?",
                kind="multi",
                options=_CATEGORIES,
            ),
            Question(
                id="mood",
                prompt="Describe your ideal game night",
                kind="text",
                help="e.g. 'a heavy strategy euro for 2 players' or 'a light party game for a big group'.",
            ),
            Question(
                id="popularity",
                prompt="Big hits or hidden gems?",
                kind="single",
                options=["any", "popular", "niche"],
            ),
        ]
