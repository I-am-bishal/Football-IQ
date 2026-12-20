"""Model-estimate responses. An estimate is always an AI_ESTIMATE, kept separate from recorded valuations."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from app.schemas.common import CamelModel


class FactorOut(CamelModel):
    feature: str
    label: str
    value: Any | None  # null when the input was unknown (the model then used a typical value)
    known: bool
    effect: float  # multiplicative effect on the estimate, e.g. 1.2 = +20%
    direction: str


class ModelSummary(CamelModel):
    test_median_abs_pct_error: float | None
    baseline_median_abs_pct_error: float | None
    baseline_description: str | None
    interval_test_coverage: float | None
    data_cutoff: date | None


class EstimateOut(CamelModel):
    variant: str  # "H" (uses valuation history) or "S" (stats only)
    variant_description: str
    model_version: str
    algo: str
    data_label: str = "AI_ESTIMATE"
    estimate_eur: int
    low_eur: int
    high_eur: int
    interval_level: float
    as_of: date | None
    factors: list[FactorOut]
    gap_pct: float | None  # estimate vs the latest recorded valuation
    recorded_within_interval: bool | None
    trained_on_demo_data: bool
    model: ModelSummary


class RecordedValue(CamelModel):
    value_eur: int
    date: date


class PredictionOut(CamelModel):
    player_id: int
    recorded: RecordedValue | None
    estimates: list[EstimateOut]
    limitations: list[str]


class ModelOut(CamelModel):
    version: str
    algo: str
    variant: str
    trained_at: datetime
    data_cutoff: date | None
    trained_on_demo_data: bool
    metrics: dict[str, Any]
