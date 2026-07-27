"""Board Games domain — BoardGameGeek via the TidyTuesday snapshot.

Tailored onboarding: player count and play time are real filters (not generic
era/popularity), alongside theme and a free-text vibe.
"""

from __future__ import annotations

import ast

import numpy as np
import pandas as pd

from src.domains.base import Domain, Question, domain_data_dir, download_file

_BASE = "https://raw.githubusercontent.com/rfordatascience/tidytuesday/master/data/2022/2022-01-25/"

_CATEGORIES = [
    "Card Game",
    "Fantasy",
    "Wargame",
    "Economic",
    "Science Fiction",
    "Fighting",
    "Adventure",
    "Dice",
    "Abstract Strategy",
    "Party Game",
    "Bluffing",
    "Deduction",
    "Ancient",
    "Medieval",
    "Horror",
    "Humor",
    "Civilization",
    "Exploration",
    "Miniatures",
    "Puzzle",
    "Racing",
    "Nautical",
    "Animals",
]

_MIN_RATINGS = 100
_MAX_ITEMS = 8000


def _parse_list(s) -> list[str]:
    try:
        v = ast.literal_eval(s)
        return [str(x) for x in v] if isinstance(v, list) else []
    except (ValueError, SyntaxError):
        return []


def _players_ok(attr: dict, choice: str) -> bool:
    lo, hi = attr.get("minplayers") or 0, attr.get("maxplayers") or 0
    if choice == "1 (solo)":
        return lo <= 1 <= hi
    if choice == "2":
        return lo <= 2 <= hi
    if choice == "3–4":
        return hi >= 3 and lo <= 4
    if choice == "5+":
        return hi >= 5
    return True


def _time_ok(attr: dict, choice: str) -> bool:
    t = attr.get("playtime") or 0
    if choice == "Quick (<30m)":
        return 0 < t < 30
    if choice == "Medium (30–90m)":
        return 30 <= t <= 90
    if choice == "Long (90m+)":
        return t > 90
    return True


class BoardGamesDomain(Domain):
    key = "boardgames"
    name = "Board Games"
    icon = "🎲"
    description = "Tabletop games matched by players, length and theme."
    accent = "#f97316"
    rating_scale = (0.0, 10.0)

    def load_catalog(self) -> pd.DataFrame:
        d = domain_data_dir(self.key)
        det = pd.read_csv(download_file(_BASE + "details.csv", d / "details.csv"))
        rat = pd.read_csv(download_file(_BASE + "ratings.csv", d / "ratings.csv"))

        df = det.merge(rat[["id", "average", "users_rated", "thumbnail"]], on="id", how="inner")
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
        attrs = [
            {
                "minplayers": int(mn) if pd.notna(mn) else 0,
                "maxplayers": int(mx) if pd.notna(mx) else 0,
                "playtime": int(pt) if pd.notna(pt) else 0,
            }
            for mn, mx, pt in zip(df["minplayers"], df["maxplayers"], df["playingtime"])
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
                "attributes": attrs,
            }
        )

    def categories(self) -> list[str]:
        return _CATEGORIES

    def filter_mask(self, answers: dict, catalog: pd.DataFrame) -> np.ndarray | None:
        players = answers.get("players", "Any")
        playtime = answers.get("playtime", "Any")
        if players in ("Any", None) and playtime in ("Any", None):
            return None
        attrs = catalog["attributes"]
        return np.array(
            [_players_ok(a, players) and _time_ok(a, playtime) for a in attrs], dtype=bool
        )

    def onboarding_questions(self) -> list[Question]:
        return [
            Question(
                id="players",
                prompt="How many players, usually?",
                kind="single",
                options=["Any", "1 (solo)", "2", "3–4", "5+"],
            ),
            Question(
                id="playtime",
                prompt="How long should a game run?",
                kind="single",
                options=["Any", "Quick (<30m)", "Medium (30–90m)", "Long (90m+)"],
            ),
            Question(
                id="categories",
                prompt="What themes do you enjoy?",
                kind="multi",
                options=_CATEGORIES,
            ),
            Question(
                id="mood",
                prompt="Describe your ideal game night",
                kind="text",
                help="e.g. 'a brainy strategy game for two' or 'a chaotic party game for a crowd'.",
            ),
        ]
