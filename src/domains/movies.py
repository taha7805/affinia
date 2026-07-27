"""Movies domain — catalog from the processed MovieLens Feature Store.

The movies domain reuses the rich ``content_text`` (title + genres + tags) built
in Phase 3, so its onboarding embeddings capture real semantic signal. (The full
NCF/LightGBM pipeline still powers the *known-user* path in ``src.hybrid``.)
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.domains.base import Domain, Question
from src.features import load_features
from src.hybrid import imdb_weighted_rating


class MoviesDomain(Domain):
    key = "movies"
    name = "Movies"
    icon = "🎬"
    description = "Films across every genre — from MovieLens 25M."
    accent = "#e11d48"
    rating_scale = (0.0, 5.0)
    image_provider = "tmdb"  # real posters when TMDB_API_KEY is set, else gradient

    _GENRES = [
        "Action",
        "Adventure",
        "Animation",
        "Children",
        "Comedy",
        "Crime",
        "Documentary",
        "Drama",
        "Fantasy",
        "Film-Noir",
        "Horror",
        "Musical",
        "Mystery",
        "Romance",
        "Sci-Fi",
        "Thriller",
        "War",
        "Western",
    ]

    def load_catalog(self) -> pd.DataFrame:
        mf = load_features()["movie_features"].sort_values("movie_idx").reset_index(drop=True)
        genre_cols = [c for c in mf.columns if c.startswith("genre_")]
        categories = [
            [c[len("genre_") :] for c in genre_cols if row[c] == 1]
            for _, row in mf[genre_cols].iterrows()
        ]

        v, r = mf["pop_count"].fillna(0.0), mf["pop_mean"].fillna(0.0)
        m = float(v.quantile(0.80))
        c = float(r[v > 0].mean())
        quality = imdb_weighted_rating(v, r, m, c) / 5.0

        return pd.DataFrame(
            {
                "item_id": mf["movieId"].to_numpy(),
                "title": mf["title"].str.replace(r"\s*\(\d{4}\)\s*$", "", regex=True),
                "subtitle": mf["year"].apply(lambda y: "" if np.isnan(y) else str(int(y))),
                "text": mf["content_text"].fillna(""),
                "categories": categories,
                "year": mf["year"],
                "popularity": v,
                "quality": quality,
                "image_url": "",  # wired to TMDB posters when TMDB_API_KEY is set
            }
        )

    def categories(self) -> list[str]:
        return self._GENRES

    def onboarding_questions(self) -> list[Question]:
        return [
            Question(
                id="categories",
                prompt="Which genres are you in the mood for?",
                kind="multi",
                options=self._GENRES,
                help="Pick a few — we'll blend them.",
            ),
            Question(
                id="mood",
                prompt="Describe what you feel like watching",
                kind="text",
                help="e.g. 'a mind-bending sci-fi with a twist' or 'cosy feel-good animation'.",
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
            Question(
                id="popularity",
                prompt="Blockbusters or hidden gems?",
                kind="single",
                options=["any", "popular", "niche"],
                help="'popular' leans to crowd favourites; 'niche' surfaces deeper cuts.",
            ),
        ]
