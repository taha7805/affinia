"""Music domain — Spotify Tracks dataset.

No cover art, but the audio features (energy, valence, danceability, …) are
distilled into mood words so free-text prompts like "energetic upbeat workout"
match semantically. A single sub-genre per track is mapped to a broad category.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.domains.base import Domain, Question, domain_data_dir, download_file

_URL = (
    "https://huggingface.co/datasets/maharshipandya/spotify-tracks-dataset/resolve/main/dataset.csv"
)

# Broad onboarding categories -> substrings that identify a Spotify sub-genre.
# Order matters: more specific keys (K-Pop) must precede broader ones (Pop),
# since the first matching bucket wins.
_BROAD: dict[str, tuple[str, ...]] = {
    "K-Pop": ("k-pop",),
    "Pop": ("pop", "power-pop"),
    "Rock": ("rock", "grunge"),
    "Metal": ("metal", "metalcore"),
    "Punk": ("punk",),
    "Hip-Hop": ("hip-hop", "rap"),
    "Electronic": ("edm", "house", "techno", "trance", "electro", "dubstep", "dance", "dnb"),
    "R&B / Soul": ("r-n-b", "soul", "funk"),
    "Jazz": ("jazz",),
    "Classical": ("classical", "piano", "opera"),
    "Country": ("country", "honky"),
    "Folk / Acoustic": ("folk", "acoustic", "singer-songwriter"),
    "Latin": ("latin", "salsa", "reggaeton", "samba", "brazil"),
    "Indie": ("indie",),
    "Blues": ("blues",),
    "Reggae": ("reggae", "dancehall", "dub"),
    "Ambient / Chill": ("ambient", "chill", "sleep", "study"),
    "Soundtrack": ("soundtrack", "anime", "disney", "show-tunes"),
}


def _broad_genre(sub: str) -> str | None:
    s = str(sub).lower()
    for broad, keys in _BROAD.items():
        if any(k in s for k in keys):
            return broad
    return None


def _mood_words(row) -> str:
    w: list[str] = []
    if row["energy"] >= 0.66:
        w.append("energetic")
    elif row["energy"] <= 0.33:
        w.append("mellow")
    if row["valence"] >= 0.66:
        w.append("happy upbeat")
    elif row["valence"] <= 0.33:
        w.append("melancholic emotional")
    if row["danceability"] >= 0.66:
        w.append("danceable groovy")
    if row["acousticness"] >= 0.6:
        w.append("acoustic")
    if row["instrumentalness"] >= 0.5:
        w.append("instrumental")
    return " ".join(w)


class MusicDomain(Domain):
    key = "music"
    name = "Music"
    icon = "🎵"
    description = "Tracks matched by genre, mood and energy."
    accent = "#22c55e"
    rating_scale = (0.0, 100.0)
    image_provider = "itunes_song"  # keyless album art via iTunes Search

    def load_catalog(self) -> pd.DataFrame:
        d = domain_data_dir(self.key)
        path = download_file(_URL, d / "spotify.csv")
        df = pd.read_csv(path)

        df = df.dropna(subset=["track_name", "artists"])
        df["broad"] = df["track_genre"].map(_broad_genre)
        df = df.sort_values("popularity", ascending=False).drop_duplicates("track_id")
        df = df[df["popularity"] >= 15].reset_index(drop=True)  # keep the meaningful set

        mood = df.apply(_mood_words, axis=1)
        text = [
            f"{t} by {a}. {g}. {m}"
            for t, a, g, m in zip(df["track_name"], df["artists"], df["track_genre"], mood)
        ]
        categories = [[b] if isinstance(b, str) else [] for b in df["broad"]]

        return pd.DataFrame(
            {
                "item_id": df["track_id"].to_numpy(),
                "title": df["track_name"],
                "subtitle": df["artists"],
                "text": text,
                "categories": categories,
                "year": np.nan,
                "popularity": df["popularity"].astype(float),
                "quality": (df["popularity"].astype(float) / 100.0).clip(0, 1),
                "image_url": "",
            }
        )

    def categories(self) -> list[str]:
        return list(_BROAD.keys())

    def onboarding_questions(self) -> list[Question]:
        return [
            Question(
                id="categories",
                prompt="What genres are you into?",
                kind="multi",
                options=self.categories(),
            ),
            Question(
                id="mood",
                prompt="Set the vibe",
                kind="text",
                help="e.g. 'energetic upbeat songs for a workout' or 'mellow acoustic for studying'.",
            ),
            Question(
                id="popularity",
                prompt="Chart-toppers or deep cuts?",
                kind="single",
                options=["any", "popular", "niche"],
            ),
        ]
