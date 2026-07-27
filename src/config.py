"""Central configuration loading.

All tunable parameters live in ``configs/*.yaml`` — nothing is hardcoded in
source. Modules load what they need via :func:`load_config`.

    >>> from src.config import load_config
    >>> cfg = load_config("model")          # -> configs/model.yaml as a dict
    >>> cfg["ranking"]["lightgbm"]["objective"]
    'lambdarank'
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

# Project root = parent of the `src` package directory.
ROOT_DIR = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT_DIR / "configs"

_VALID = {"model", "train", "api"}


def resolve_path(path: str | Path) -> Path:
    """Resolve a config path against the project root (not the current cwd).

    This keeps data/model/log locations stable no matter where code runs from —
    e.g. a notebook executing inside ``notebooks/`` still reads/writes the repo's
    top-level ``data/`` rather than creating a stray ``notebooks/data/``.
    """
    p = Path(path)
    return p if p.is_absolute() else ROOT_DIR / p


@lru_cache(maxsize=None)
def load_config(name: str) -> dict[str, Any]:
    """Load and cache ``configs/<name>.yaml`` as a dict.

    Args:
        name: one of ``"model"``, ``"train"``, ``"api"``.
    """
    if name not in _VALID:
        raise ValueError(f"Unknown config '{name}'. Expected one of {sorted(_VALID)}.")

    path = CONFIG_DIR / f"{name}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)

    if not isinstance(data, dict):
        raise ValueError(f"Config '{path}' did not parse to a mapping.")
    return data
