"""Anime domain — MyAnimeList database (synopsis + genres + community score)."""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from src.domains.base import Domain, Question, domain_data_dir, download_file

_BASE = "https://raw.githubusercontent.com/Hernan4444/MyAnimeList-Database/master/data/"

_CATEGORIES = [
    "Action",
    "Adventure",
    "Comedy",
    "Drama",
    "Fantasy",
    "Sci-Fi",
    "Romance",
    "Slice of Life",
    "Mystery",
    "Horror",
    "Supernatural",
    "Sports",
    "Mecha",
    "Psychological",
    "Thriller",
    "Historical",
    "Music",
    "School",
    "Military",
    "Magic",
]
_CAT_SET = set(_CATEGORIES)


def _first_year(aired: str) -> float:
    m = re.search(r"(19|20)\d{2}", str(aired))
    return float(m.group(0)) if m else np.nan


class AnimeDomain(Domain):
    key = "anime"
    name = "Anime"
    icon = "🍿"
    description = "17k anime titles, matched on story and vibe."
    accent = "#8b5cf6"
    rating_scale = (0.0, 10.0)
    image_provider = "anilist"  # keyless anime covers via AniList GraphQL (batched)

    def load_catalog(self) -> pd.DataFrame:
        d = domain_data_dir(self.key)
        download_file(_BASE + "anime.csv", d / "anime.csv")
        download_file(_BASE + "anime_with_synopsis.csv", d / "anime_with_synopsis.csv")

        meta = pd.read_csv(d / "anime.csv")
        syn = pd.read_csv(d / "anime_with_synopsis.csv")[["MAL_ID", "sypnopsis"]]
        a = meta.merge(syn, on="MAL_ID", how="left")

        score = pd.to_numeric(a["Score"], errors="coerce").fillna(0.0)
        members = pd.to_numeric(a["Members"], errors="coerce").fillna(0.0)
        year = a["Aired"].map(_first_year)

        categories = [
            [g.strip() for g in str(gs).split(",") if g.strip() in _CAT_SET] for gs in a["Genres"]
        ]
        synopsis = a["sypnopsis"].fillna("").map(lambda s: str(s)[:500])
        text = [
            f"{name} ({typ}). Genres: {gs}. {syn}"
            for name, typ, gs, syn in zip(
                a["Name"], a["Type"].fillna(""), a["Genres"].fillna(""), synopsis
            )
        ]

        return pd.DataFrame(
            {
                "item_id": a["MAL_ID"].to_numpy(),
                "title": a["Name"],
                "subtitle": a["Studios"].fillna("").replace("Unknown", ""),
                "text": text,
                "categories": categories,
                "year": year,
                "popularity": members,
                "quality": (score / 10.0).clip(0, 1),
                "image_url": "",  # covers fetched via AniList
                "attributes": [{"type": str(t)} for t in a["Type"].fillna("")],
            }
        )

    def filter_mask(self, answers: dict, catalog):
        fmt = answers.get("format", "Any")
        if fmt in ("Any", None):
            return None
        want = {"TV Series": {"TV"}, "Movie": {"Movie"}, "OVA/Special": {"OVA", "Special", "ONA"}}[
            fmt
        ]
        return np.array([a.get("type", "") in want for a in catalog["attributes"]], dtype=bool)

    def categories(self) -> list[str]:
        return _CATEGORIES

    def onboarding_questions(self) -> list[Question]:
        return [
            Question(
                id="categories",
                prompt="Which anime genres do you enjoy?",
                kind="multi",
                options=_CATEGORIES,
            ),
            Question(
                id="format",
                prompt="What format do you prefer?",
                kind="single",
                options=["Any", "TV Series", "Movie", "OVA/Special"],
            ),
            Question(
                id="mood",
                prompt="What kind of story are you after?",
                kind="text",
                help="e.g. 'a dark psychological thriller' or 'a wholesome slice-of-life about friendship'.",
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
