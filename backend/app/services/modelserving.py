"""Lazy bridge to the ml/ package so the API starts (and everything else works) without ML dependencies installed."""

from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.ml import ModelRegistry


class ModelUnavailable(Exception):
    """No active model, or the ML dependencies / artifact are not installed here."""


def _repo_root() -> Path:
    s = get_settings().ml_repo_root
    return Path(s) if s else Path(__file__).resolve().parents[3]


def _artifacts() -> Path:
    s = get_settings().ml_artifacts_dir
    return Path(s) if s else _repo_root() / "ml" / "artifacts"


@lru_cache(maxsize=4)
def _load(version: str) -> Any:
    root = str(_repo_root())
    if root not in sys.path:
        sys.path.insert(0, root)
    try:
        from ml.inference import Predictor
    except ImportError as exc:
        raise ModelUnavailable("Model serving is not installed on this server (pip install -r ml/requirements.txt).") from exc
    try:
        return Predictor.load(version, _artifacts())
    except FileNotFoundError as exc:
        raise ModelUnavailable(f"Model file for {version} is not present on this server. Retrain with `python -m ml.train`.") from exc


def active_model(db: Session, variant: str) -> ModelRegistry:
    m = db.scalar(select(ModelRegistry).where(ModelRegistry.variant == variant, ModelRegistry.is_active.is_(True)))
    if m is None:
        raise ModelUnavailable(unavailable_reason(db, variant))
    return m


def predictor(db: Session, variant: str) -> tuple[Any, ModelRegistry]:
    m = active_model(db, variant)
    return _load(m.version), m


def clear_cache() -> None:
    _load.cache_clear()


def unavailable_reason(db: Session, variant: str) -> str:
    """Say why a model is missing. For the stats-only model the usual reason on a values-only import is that no statistics exist."""
    if variant == "S":
        from app.models import PlayerStatistic

        if db.scalar(select(PlayerStatistic.id).limit(1)) is None:
            return ("No match statistics are loaded, so the stats-only model (S) cannot be trained. This feature compares performance-based "
                    "estimates with recorded values and needs per-season statistics (see docs/DATA_FORMAT.md, statistics.csv).")
    return f"No active model for variant {variant}. Train one with `python -m ml.train`."
