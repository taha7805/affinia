"""Fashion domain — Fashion Product Images (rich attributes + real photos).

The HF dataset embeds product images as bytes; on first load we subsample,
write each image to ``data/raw/fashion/images/{id}.jpg`` (served statically by
the API), and cache a lightweight catalog parquet. Text combines the product
name, type, colour, usage, season and gender for strong semantic matching.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.domains.base import Domain, Question, domain_data_dir
from src.logger import get_logger

log = get_logger(__name__)

_MAX_ITEMS = 8000

_CATEGORIES = [
    "Tshirts",
    "Shirts",
    "Jeans",
    "Trousers",
    "Shorts",
    "Dresses",
    "Tops",
    "Sweaters",
    "Jackets",
    "Kurtas",
    "Casual Shoes",
    "Sports Shoes",
    "Formal Shoes",
    "Heels",
    "Sandals",
    "Watches",
    "Handbags",
    "Backpacks",
    "Sunglasses",
    "Belts",
]


def _images_dir() -> Path:
    d = domain_data_dir("fashion") / "images"
    d.mkdir(parents=True, exist_ok=True)
    return d


class FashionDomain(Domain):
    key = "fashion"
    name = "Fashion"
    icon = "👗"
    description = "Clothing & accessories matched to your style."
    accent = "#ec4899"
    rating_scale = (0.0, 1.0)

    def load_catalog(self) -> pd.DataFrame:
        data_dir = domain_data_dir(self.key)
        cache = data_dir / "catalog.parquet"
        if cache.exists():
            return pd.read_parquet(cache)

        parts = sorted(data_dir.glob("*.parquet"))
        if not parts:
            raise FileNotFoundError(
                "Fashion parquet not found. Download the HF "
                "ashraq/fashion-product-images-small parquet files to data/raw/fashion/."
            )
        df = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
        df = df.dropna(subset=["productDisplayName", "articleType"])
        rng = np.random.default_rng(42)
        if len(df) > _MAX_ITEMS:
            df = df.iloc[rng.choice(len(df), _MAX_ITEMS, replace=False)].reset_index(drop=True)

        img_dir = _images_dir()
        rows = []
        for _, r in df.iterrows():
            iid = int(r["id"])
            img_path = img_dir / f"{iid}.jpg"
            if not img_path.exists():
                img = r["image"]
                data = img.get("bytes") if isinstance(img, dict) else None
                if not data:
                    continue
                img_path.write_bytes(data)
            rows.append(
                {
                    "item_id": iid,
                    "title": r["productDisplayName"],
                    "subtitle": f"{r.get('baseColour', '')} · {r['articleType']}".strip(" ·"),
                    "text": (
                        f"{r['productDisplayName']}. {r['articleType']}, "
                        f"{r.get('baseColour', '')}, {r.get('usage', '')}, "
                        f"{r.get('season', '')}, for {r.get('gender', '')}."
                    ),
                    "categories": [r["articleType"]] if r["articleType"] in _CATEGORIES else [],
                    "year": np.nan,
                    "popularity": 1.0,
                    "quality": 0.6,
                    "image_url": f"/api/static/fashion/{iid}.jpg",
                    "attributes": {
                        "gender": str(r.get("gender", "")),
                        "usage": str(r.get("usage", "")),
                    },
                }
            )
        out = pd.DataFrame(rows)
        out.to_parquet(cache, index=False)
        log.info("Fashion catalog: %s items, images in %s", f"{len(out):,}", img_dir)
        return out

    def categories(self) -> list[str]:
        return _CATEGORIES

    def extra_text(self, answers: dict) -> str:
        occ = answers.get("occasion", "Any")
        return f"for {occ.lower()} wear" if occ and occ != "Any" else ""

    def filter_mask(self, answers: dict, catalog: pd.DataFrame):
        gender = answers.get("gender", "Any")
        if gender in ("Any", None):
            return None
        want = {"Women": {"Women", "Girls"}, "Men": {"Men", "Boys"}, "Unisex": {"Unisex"}}[gender]
        return np.array([a.get("gender", "") in want for a in catalog["attributes"]], dtype=bool)

    def onboarding_questions(self) -> list[Question]:
        return [
            Question(
                id="gender",
                prompt="Who are you shopping for?",
                kind="single",
                options=["Any", "Women", "Men", "Unisex"],
            ),
            Question(
                id="categories",
                prompt="What are you shopping for?",
                kind="multi",
                options=_CATEGORIES,
            ),
            Question(
                id="occasion",
                prompt="What's the occasion?",
                kind="single",
                options=["Any", "Casual", "Formal", "Sports", "Party", "Ethnic"],
            ),
            Question(
                id="mood",
                prompt="Describe your style",
                kind="text",
                help="e.g. 'elegant minimalist neutrals' or 'bold streetwear'.",
            ),
        ]
