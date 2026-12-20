"""Read stored model estimates for a player and set them beside the recorded valuation."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MarketValuation
from app.models.ml import ModelRegistry, Prediction
from app.schemas.prediction import EstimateOut, FactorOut, ModelSummary, PredictionOut, RecordedValue

VARIANT_TEXT = {
    "H": "Uses recorded valuations from at least six months earlier plus performance stats",
    "S": "Uses age, position, league and performance stats only (no valuation history)",
}
LIMITS = [
    "A model estimate is not a verified market value. It reproduces patterns in the training data.",
    "Contract length, injuries, wages and transfer-market context are not model inputs.",
    "The interval is calibrated on a past period; coverage on newer data can be lower (see model details).",
]


def _summary(m: ModelRegistry) -> ModelSummary:
    x = m.metrics or {}
    return ModelSummary(
        test_median_abs_pct_error=(x.get("test") or {}).get("median_abs_pct_error"),
        baseline_median_abs_pct_error=(x.get("test_baseline") or {}).get("median_abs_pct_error"),
        baseline_description=x.get("baseline_description"),
        interval_test_coverage=(x.get("interval") or {}).get("test_coverage"),
        data_cutoff=m.data_cutoff,
    )


def player_prediction(db: Session, player_id: int) -> PredictionOut:
    rec = db.execute(
        select(MarketValuation.value_eur, MarketValuation.valuation_date).where(MarketValuation.player_id == player_id).order_by(MarketValuation.valuation_date.desc()).limit(1)
    ).first()
    recorded = RecordedValue(value_eur=rec[0], date=rec[1]) if rec else None
    rows = db.execute(
        select(Prediction, ModelRegistry)
        .join(ModelRegistry, ModelRegistry.version == Prediction.model_version)
        .where(Prediction.player_id == player_id, ModelRegistry.is_active.is_(True))
        .order_by(ModelRegistry.variant)
    ).all()
    estimates = []
    for p, m in rows:
        level = ((m.metrics or {}).get("interval") or {}).get("level", 0.8)
        estimates.append(EstimateOut(
            variant=m.variant, variant_description=VARIANT_TEXT.get(m.variant, ""), model_version=m.version, algo=m.algo,
            estimate_eur=p.predicted_value_eur, low_eur=p.interval_low, high_eur=p.interval_high, interval_level=level,
            as_of=((p.feature_snapshot or {}).get("as_of")), factors=[FactorOut(**f) for f in (p.top_factors or [])],
            gap_pct=(p.predicted_value_eur / recorded.value_eur - 1) if recorded and recorded.value_eur > 0 else None,
            recorded_within_interval=(p.interval_low <= recorded.value_eur <= p.interval_high) if recorded else None,
            trained_on_demo_data=bool((m.metrics or {}).get("trained_on_demo_data", True)), model=_summary(m),
        ))
    return PredictionOut(player_id=player_id, recorded=recorded, estimates=estimates, limitations=LIMITS)
