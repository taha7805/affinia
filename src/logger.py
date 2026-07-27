"""Central logging for the whole project.

Every module should obtain its logger via ``get_logger(__name__)`` so that all
output shares one consistent format and level. Level can be overridden with the
``LOG_LEVEL`` environment variable (e.g. ``LOG_LEVEL=DEBUG``).
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
_DEFAULT_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

# Anchor logs to the project root (parent of src/) so running from any cwd
# (e.g. a notebook in notebooks/) does not scatter stray logs/ directories.
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_LOG_DIR = Path(os.getenv("LOG_DIR", _PROJECT_ROOT / "logs"))
_configured = False


def _configure_root() -> None:
    """Attach console + file handlers to the root logger exactly once."""
    global _configured
    if _configured:
        return

    # Ensure UTF-8 console output (Windows defaults to cp1252, which cannot
    # encode characters like ✔ or ── used in explanations).
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass

    root = logging.getLogger()
    root.setLevel(_DEFAULT_LEVEL)

    formatter = logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT)

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    root.addHandler(console)

    try:
        _LOG_DIR.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(_LOG_DIR / "app.log", encoding="utf-8")
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)
    except OSError:
        # File logging is best-effort (e.g. read-only container FS); console still works.
        root.warning("Could not create log file in %s; console logging only.", _LOG_DIR)

    _configured = True


def get_logger(name: str | None = None) -> logging.Logger:
    """Return a configured logger. Use ``get_logger(__name__)`` in each module."""
    _configure_root()
    return logging.getLogger(name if name else "hybrid-recommender")
