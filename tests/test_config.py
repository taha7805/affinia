"""Smoke tests for the Phase-0 scaffold: config loading and logging."""

from __future__ import annotations

import pytest

from src.config import load_config
from src.logger import get_logger


@pytest.mark.parametrize("name", ["model", "train", "api"])
def test_configs_load_and_are_mappings(name: str) -> None:
    cfg = load_config(name)
    assert isinstance(cfg, dict)
    assert cfg, f"{name}.yaml parsed to an empty config"


def test_model_config_declares_ltr_ranker() -> None:
    cfg = load_config("model")
    assert cfg["ranking"]["lightgbm"]["objective"] == "lambdarank"
    # Ranking features must match the documented Learning-to-Rank inputs.
    assert "collaborative_score" in cfg["ranking"]["features"]
    assert "semantic_score" in cfg["ranking"]["features"]


def test_unknown_config_raises() -> None:
    with pytest.raises(ValueError):
        load_config("does-not-exist")


def test_logger_returns_named_logger() -> None:
    log = get_logger("test")
    assert log.name == "test"
    log.info("logger smoke test")
