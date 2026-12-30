"""Importing this package registers every table on Base.metadata (needed by Alembic)."""

from app.models.accounts import RefreshToken, User
from app.models.base import Base, DataLabel, PositionGroup, Role
from app.models.football import (
    Club,
    DataSource,
    League,
    MarketValuation,
    Player,
    PlayerAchievement,
    PlayerStatistic,
    Season,
    Transfer,
)
from app.models.ml import ModelRegistry, Prediction
from app.models.workspace import IngestionRun, SavedComparison, ScoutingReport, Watchlist, WatchlistItem

__all__ = [
    "Base",
    "Club",
    "DataLabel",
    "DataSource",
    "IngestionRun",
    "League",
    "MarketValuation",
    "ModelRegistry",
    "Player",
    "PlayerAchievement",
    "PlayerStatistic",
    "PositionGroup",
    "Prediction",
    "RefreshToken",
    "Role",
    "SavedComparison",
    "ScoutingReport",
    "Season",
    "Transfer",
    "User",
    "Watchlist",
    "WatchlistItem",
]
