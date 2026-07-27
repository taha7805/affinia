"""Books domain — goodbooks-10k (10k popular books with real cover images).

Categories are distilled from Goodreads shelf tags via a curated keyword map;
the embedding text combines title, author, and the book's top shelves.
"""

from __future__ import annotations

import re

import pandas as pd

from src.domains.base import Domain, Question, domain_data_dir, download_file

_BASE = "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/"

# Curated genre vocabulary → substrings that identify it in a Goodreads shelf name.
_GENRE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Fantasy": ("fantasy",),
    "Science Fiction": ("science-fiction", "sci-fi", "scifi"),
    "Romance": ("romance",),
    "Mystery": ("mystery",),
    "Thriller": ("thriller", "suspense"),
    "Horror": ("horror",),
    "Historical": ("historical", "history"),
    "Nonfiction": ("non-fiction", "nonfiction"),
    "Biography": ("biography", "memoir"),
    "Young Adult": ("young-adult", "young adult"),
    "Classics": ("classic",),
    "Contemporary": ("contemporary",),
    "Crime": ("crime",),
    "Adventure": ("adventure",),
    "Poetry": ("poetry",),
    "Children": ("children", "picture-book"),
    "Comics": ("graphic-novel", "graphic novel", "comics", "manga"),
    "Philosophy": ("philosophy",),
}

# Non-genre shelves to keep OUT of the display text.
_JUNK = {
    "to-read",
    "currently-reading",
    "favorites",
    "owned",
    "books-i-own",
    "to-buy",
    "default",
    "wish-list",
    "library",
    "kindle",
    "ebook",
    "ebooks",
    "audiobook",
    "audiobooks",
    "series",
    "re-read",
    "reread",
    "owned-books",
}


def _genre_of(tag_name: str) -> str | None:
    t = str(tag_name).lower()
    for genre, keys in _GENRE_KEYWORDS.items():
        if any(k in t for k in keys):
            return genre
    return None


class BooksDomain(Domain):
    key = "books"
    name = "Books"
    icon = "📚"
    description = "10k of the most-loved books, with real covers."
    accent = "#f59e0b"
    rating_scale = (0.0, 5.0)

    def _raw(self):
        d = domain_data_dir(self.key)
        for f in ("books.csv", "tags.csv", "book_tags.csv"):
            download_file(_BASE + f, d / f)
        return d

    def load_catalog(self) -> pd.DataFrame:
        d = self._raw()
        books = pd.read_csv(d / "books.csv")
        tags = pd.read_csv(d / "tags.csv")
        book_tags = pd.read_csv(d / "book_tags.csv")

        tags["genre"] = tags["tag_name"].map(_genre_of)
        gid_to_bid = dict(zip(books["goodreads_book_id"], books["book_id"]))

        bt = book_tags.merge(tags, on="tag_id", how="left")
        bt["book_id"] = bt["goodreads_book_id"].map(gid_to_bid)
        bt = bt.dropna(subset=["book_id"])
        bt["book_id"] = bt["book_id"].astype(int)

        # Genres per book: sum shelf counts per genre, keep the top 3.
        gsum = (
            bt.dropna(subset=["genre"])
            .groupby(["book_id", "genre"])["count"]
            .sum()
            .reset_index()
            .sort_values(["book_id", "count"], ascending=[True, False])
        )
        genres_by_book = gsum.groupby("book_id")["genre"].apply(lambda s: list(s)[:3])

        # Top shelves (for embedding text), excluding junk shelves.
        clean = bt[~bt["tag_name"].isin(_JUNK)].sort_values(
            ["book_id", "count"], ascending=[True, False]
        )
        shelves_by_book = clean.groupby("book_id")["tag_name"].apply(
            lambda s: [t for t in s if isinstance(t, str)][:8]
        )

        title_clean = books["title"].map(lambda t: re.sub(r"\s*\(.*?\)\s*$", "", str(t)).strip())
        cats = (
            books["book_id"].map(genres_by_book).apply(lambda x: x if isinstance(x, list) else [])
        )
        shelves = (
            books["book_id"].map(shelves_by_book).apply(lambda x: x if isinstance(x, list) else [])
        )

        text = [
            f"{t} by {a}. Shelves: {', '.join(sh)}"
            for t, a, sh in zip(title_clean, books["authors"].fillna(""), shelves)
        ]

        return pd.DataFrame(
            {
                "item_id": books["book_id"].to_numpy(),
                "title": title_clean,
                "subtitle": books["authors"].fillna(""),
                "text": text,
                "categories": cats,
                "year": books["original_publication_year"],
                "popularity": books["ratings_count"].fillna(0.0),
                "quality": (books["average_rating"].fillna(0.0) / 5.0),
                "image_url": books["image_url"].fillna(""),
            }
        )

    def categories(self) -> list[str]:
        return list(_GENRE_KEYWORDS.keys())

    def onboarding_questions(self) -> list[Question]:
        return [
            Question(
                id="categories",
                prompt="What kinds of books do you love?",
                kind="multi",
                options=self.categories(),
                help="Pick a few genres.",
            ),
            Question(
                id="mood",
                prompt="What are you in the mood to read?",
                kind="text",
                help="e.g. 'an epic fantasy with morally grey characters' or 'a cosy small-town romance'.",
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
                prompt="Bestsellers or hidden gems?",
                kind="single",
                options=["any", "popular", "niche"],
            ),
        ]
