"""Undervalued discovery, what-if scenarios and custom predictions, all built on the active stats-only model (S).

Why S: model H leans on the player's own earlier valuations, so it mostly agrees with the market by construction.
S answers a different question: "what do age, position, league and recent output alone suggest?"
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Float, and_, cast, func, select
from sqlalchemy.orm import Session

from app.models import Player
from app.models.ml import ModelRegistry, Prediction
from app.schemas.insights import CustomPredictionIn, CustomPredictionOut, DiscoveryOut, DiscoveryRow, ScenarioCell, ScenarioOut
from app.schemas.prediction import FactorOut
from app.services import modelserving
from app.services.modelserving import ModelUnavailable
from app.services.snapshot import PlayerFilters, PlayerReadModel, to_player_out

METHOD_VES = (
    "Value-efficiency score = ln(model estimate / recorded valuation), from the stats-only model (age, position, league and "
    "last-two-season output; no valuation history). A positive score means those inputs alone suggest a higher value than the recorded one."
)
CAVEATS = [
    "This ranks disagreement between a statistical model and recorded valuations. It is a lead to investigate, not a finding.",
    "Injuries, contract length, wages, tactical role and transfer-market context are not model inputs.",
    "Rows are flagged as outside the interval only when the recorded value is beyond the model's 80% range; that range was calibrated on a past period.",
]


def _demo(m: ModelRegistry | None) -> bool:
    return bool(m and (m.metrics or {}).get("trained_on_demo_data", True))


def _bias_caveats(m: ModelRegistry) -> list[str]:
    """Where the model was systematically high or low on the held-out test period, say so: gaps there are partly model bias."""
    out = []
    for b in ((m.metrics or {}).get("breakdown_test") or {}).get("by_value_bracket", []):
        r = b.get("median_ratio_pred_to_actual")
        if r is not None and b.get("n", 0) >= 25 and (r >= 1.15 or r <= 0.87):
            out.append(f"On the held-out test period, estimates for players recorded at {b['group']} were a median {r:.2f}x their recorded value "
                       f"({b['n']} rows), so large gaps in that range partly reflect model bias, not necessarily mispricing.")
    return out


@dataclass
class DiscoveryParams:
    filters: PlayerFilters
    direction: str = "under"
    min_minutes: int | None = None
    only_outside_interval: bool = False
    limit: int = 25
    offset: int = 0


def discover(db: Session, p: DiscoveryParams) -> DiscoveryOut:
    base = dict(direction=p.direction, method=METHOD_VES, caveats=CAVEATS)
    try:
        m = modelserving.active_model(db, "S")
    except ModelUnavailable as exc:
        base["caveats"] = [str(exc)] + CAVEATS
        return DiscoveryOut(available=False, rows=[], total=0, model_version=None, trained_on_demo_data=False, as_of=None, **base)
    base["caveats"] = _bias_caveats(m) + CAVEATS
    rm = PlayerReadModel()
    rec = rm.snap.c.current_value
    ves = func.ln(cast(Prediction.predicted_value_eur, Float) / cast(rec, Float))
    conds = list(rm.conditions(p.filters))
    conds.append(rec > 0)
    if p.min_minutes:
        conds.append(cast(Prediction.feature_snapshot["minutes_l1"].astext, Float) >= p.min_minutes)
    if p.only_outside_interval:
        conds.append(rec < Prediction.interval_low if p.direction == "under" else rec > Prediction.interval_high)
    src = rm.source.join(Prediction, and_(Prediction.player_id == Player.id, Prediction.model_version == m.version))
    total = db.scalar(select(func.count()).select_from(src).where(*conds)) or 0
    q = (
        select(*rm.player_columns(), Prediction.predicted_value_eur, Prediction.interval_low, Prediction.interval_high, ves.label("ves"),
               Prediction.feature_snapshot["as_of"].astext.label("as_of"))
        .select_from(src).where(*conds)
        .order_by(ves.desc() if p.direction == "under" else ves.asc(), Player.id)
        .limit(p.limit).offset(p.offset)
    )
    rows, as_of = [], None
    for r in db.execute(q):
        mp = r._mapping
        recorded = mp["current_value"]
        est = mp["predicted_value_eur"]
        as_of = as_of or mp["as_of"]
        rows.append(DiscoveryRow(
            player=to_player_out(r), recorded_eur=recorded, estimate_eur=est, low_eur=mp["interval_low"], high_eur=mp["interval_high"],
            ves=round(float(mp["ves"]), 4), gap_pct=est / recorded - 1,
            outside_interval=(recorded < mp["interval_low"]) if p.direction == "under" else (recorded > mp["interval_high"]),
        ))
    return DiscoveryOut(available=True, rows=rows, total=total, model_version=m.version, trained_on_demo_data=_demo(m), as_of=as_of, **base)


# ------------------------------------------------------------------------------------------------ scenarios
YEARS = [0, 1, 2, 3]
PERFORMANCE = [-0.2, 0.0, 0.2]


def _scaled(snapshot: dict[str, Any], numeric: list[str], years: int, perf: float) -> dict[str, Any]:
    row = {k: snapshot.get(k) for k in numeric + ["position_group", "sub_position", "league"]}
    if row.get("age") is not None:
        row["age"] = float(row["age"]) + years
        row["age_sq"] = row["age"] ** 2
    for k in numeric:
        if "_p90_" in k and row.get(k) is not None:
            row[k] = float(row[k]) * (1 + perf)  # per-90 output scaled; minutes, pass % and flags untouched
    return row


def scenarios(db: Session, player_id: int) -> ScenarioOut:
    method = (
        "What-if grid from the stats-only model: the player's current inputs, aged 0-3 years, with per-90 output 20% lower, unchanged or 20% higher. "
        "Everything else is held fixed. It is a sensitivity analysis, not a forecast."
    )
    caveats = [
        "The model learned from a short window of valuations, so it has not seen how individual careers unfold. Ageing effects come from comparing different players of different ages.",
        "Injuries, transfers, role changes and contract situations are not modelled.",
        "Beyond age 35 there is very little training data: treat those cells as extrapolation.",
    ]
    empty = dict(player_id=player_id, available=False, baseline_eur=None, performance_changes=PERFORMANCE, years=YEARS, cells=[], model_version=None,
                 trained_on_demo_data=False, method=method, caveats=caveats)
    try:
        m = modelserving.active_model(db, "S")
    except ModelUnavailable as exc:
        empty["caveats"] = [str(exc)] + list(empty["caveats"])
        return ScenarioOut(**empty)
    pred = db.scalar(select(Prediction).where(Prediction.player_id == player_id, Prediction.model_version == m.version))
    if pred is None:
        return ScenarioOut(**{**empty, "model_version": m.version, "trained_on_demo_data": _demo(m)})
    predictor, _ = modelserving.predictor(db, "S")
    grid = [(y, c) for y in YEARS for c in PERFORMANCE]
    snap = pred.feature_snapshot or {}
    outs = predictor.predict([_scaled(snap, predictor.numeric, y, c) for y, c in grid], explain=False)
    cells = [
        ScenarioCell(years_ahead=y, performance_change=c, age=round(float(snap.get("age", math.nan)) + y, 2), estimate_eur=o["estimate_eur"], low_eur=o["low_eur"], high_eur=o["high_eur"])
        for (y, c), o in zip(grid, outs, strict=True)
    ]
    base = next(c for c in cells if c.years_ahead == 0 and c.performance_change == 0)
    return ScenarioOut(player_id=player_id, available=True, baseline_eur=base.estimate_eur, performance_changes=PERFORMANCE, years=YEARS, cells=cells,
                       model_version=m.version, trained_on_demo_data=_demo(m), method=method, caveats=caveats)


# ------------------------------------------------------------------------------------------------ custom prediction
FIELD_LABELS = {
    "sub_position": "detailed position", "league": "league", "minutes": "minutes", "pass_pct": "pass completion", "goals_p90": "goals per 90",
    "assists_p90": "assists per 90", "xg_p90": "xG per 90", "xa_p90": "xA per 90", "key_passes_p90": "key passes per 90",
    "tackles_p90": "tackles per 90", "interceptions_p90": "interceptions per 90",
}
RATE_FIELDS = {"goals_p90": "goals", "assists_p90": "assists", "xg_p90": "xg", "xa_p90": "xa", "key_passes_p90": "key_passes", "tackles_p90": "tackles", "interceptions_p90": "interceptions"}


def custom_prediction(db: Session, body: CustomPredictionIn) -> CustomPredictionOut:
    predictor, m = modelserving.predictor(db, "S")
    row: dict[str, Any] = {"age": body.age, "age_sq": body.age**2, "position_group": body.position_group.value, "sub_position": body.sub_position or "unknown", "league": body.league or "unknown"}
    row.update(minutes_l1=body.minutes, minutes_l2=None, apps_l1=None, pass_pct_l1=body.pass_pct, ga_p90_improvement=None)
    for field, stat in RATE_FIELDS.items():
        v = getattr(body, field)
        row[f"{stat}_p90_l1"] = v
        row[f"{stat}_p90_l12"] = v  # assumes the same output in the two most recent seasons
    row["has_advanced_l1"] = 1.0 if (body.xg_p90 is not None) else 0.0
    out = predictor.predict([row])[0]
    unknown = [FIELD_LABELS[k] for k, v in body.model_dump().items() if v is None and k in FIELD_LABELS]
    assumptions = [
        "Hypothetical player: nothing here is recorded data.",
        "Per-90 rates you gave are used for both of the last two seasons.",
        f"Left blank (treated as unknown, not zero): {', '.join(unknown) if unknown else 'nothing'}.",
    ]
    known_leagues = set(predictor.pipeline.named_steps["pre"].named_transformers_["cat"].categories_[predictor.categorical.index("league")])
    if body.league is not None and body.league not in known_leagues:
        assumptions.append(f"League '{body.league}' was not seen in training and is treated as unknown.")
    return CustomPredictionOut(
        estimate_eur=out["estimate_eur"], low_eur=out["low_eur"], high_eur=out["high_eur"], interval_level=((m.metrics or {}).get("interval") or {}).get("level", 0.8),
        factors=[FactorOut(**f) for f in out["factors"]], model_version=m.version, trained_on_demo_data=_demo(m), assumptions=assumptions,
    )
