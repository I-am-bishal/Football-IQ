"""Discovery, scenarios and custom-prediction models. Everything model-derived is an AI_ESTIMATE."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import Field

from app.models.base import PositionGroup
from app.schemas.common import CamelModel
from app.schemas.football import PlayerOut
from app.schemas.prediction import FactorOut


class DiscoveryRow(CamelModel):
    player: PlayerOut
    recorded_eur: int
    estimate_eur: int
    low_eur: int
    high_eur: int
    ves: float  # value-efficiency score = ln(estimate / recorded). +0.2 means the stats-only model says ~22% more.
    gap_pct: float
    outside_interval: bool  # recorded value is outside the model's 80% range in the flagged direction


class DiscoveryOut(CamelModel):
    available: bool
    direction: Literal["under", "over"]
    rows: list[DiscoveryRow]
    total: int
    model_version: str | None
    trained_on_demo_data: bool
    as_of: date | None
    method: str
    caveats: list[str]


class CustomPredictionIn(CamelModel):
    """Hypothetical player, stats-only model. Anything left out is treated as unknown (not zero)."""

    age: float = Field(ge=14, le=45)
    position_group: PositionGroup
    sub_position: str | None = Field(default=None, max_length=60)
    league: str | None = Field(default=None, max_length=120)
    minutes: float | None = Field(default=None, ge=0, le=6000, description="minutes in the last completed season")
    pass_pct: float | None = Field(default=None, ge=0, le=100)
    goals_p90: float | None = Field(default=None, ge=0, le=5)
    assists_p90: float | None = Field(default=None, ge=0, le=5)
    xg_p90: float | None = Field(default=None, ge=0, le=5)
    xa_p90: float | None = Field(default=None, ge=0, le=5)
    key_passes_p90: float | None = Field(default=None, ge=0, le=10)
    tackles_p90: float | None = Field(default=None, ge=0, le=15)
    interceptions_p90: float | None = Field(default=None, ge=0, le=15)


class CustomPredictionOut(CamelModel):
    data_label: Literal["AI_ESTIMATE"] = "AI_ESTIMATE"
    hypothetical: bool = True
    estimate_eur: int
    low_eur: int
    high_eur: int
    interval_level: float
    factors: list[FactorOut]
    model_version: str
    trained_on_demo_data: bool
    assumptions: list[str]


class ScenarioCell(CamelModel):
    years_ahead: int
    performance_change: float  # -0.2 = per-90 output 20% lower than now
    age: float
    estimate_eur: int
    low_eur: int
    high_eur: int


class ScenarioOut(CamelModel):
    player_id: int
    available: bool
    baseline_eur: int | None
    performance_changes: list[float]
    years: list[int]
    cells: list[ScenarioCell]
    model_version: str | None
    trained_on_demo_data: bool
    method: str
    caveats: list[str]
