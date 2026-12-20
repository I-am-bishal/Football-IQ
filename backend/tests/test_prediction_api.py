"""Prediction API: estimates are separate from recorded values, honest about demo training, and gracefully empty."""

from __future__ import annotations

from sqlalchemy import select

from app.models import MarketValuation, Player
from app.models.ml import ModelRegistry, Prediction


def _model(db, variant="H", demo=True, active=True):
    m = ModelRegistry(
        version=f"{variant}-xgb-test", algo="xgb", variant=variant, feature_list=["age"], is_active=active, data_cutoff=None,
        metrics={"trained_on_demo_data": demo, "test": {"median_abs_pct_error": 0.12}, "test_baseline": {"median_abs_pct_error": 0.19},
                 "baseline_description": "persistence", "interval": {"level": 0.8, "test_coverage": 0.7}},
    )
    db.add(m); db.commit()
    return m


def _pred(db, pid, version, est=10_000_000, lo=8_000_000, hi=13_000_000):
    db.add(Prediction(player_id=pid, model_version=version, predicted_value_eur=est, interval_low=lo, interval_high=hi,
                      top_factors=[{"feature": "age", "label": "Age", "value": 24.0, "known": True, "effect": 1.2, "direction": "up"}],
                      feature_snapshot={"as_of": "2026-01-01"}))
    db.commit()


def test_empty_when_no_model(client, ids, db):
    pid = db.scalar(select(Player.id).limit(1))
    r = client.get(f"/players/{pid}/prediction")
    assert r.status_code == 200 and r.json()["estimates"] == [] and r.json()["limitations"]
    assert client.get("/models").json() == []


def test_estimate_is_labelled_and_separate_from_recorded(client, ids, db):
    pid = db.scalar(select(Player.id).limit(1))
    rec = db.scalar(select(MarketValuation.value_eur).where(MarketValuation.player_id == pid).order_by(MarketValuation.valuation_date.desc()))
    m = _model(db); _pred(db, pid, m.version, est=rec * 2, lo=rec, hi=rec * 3)
    j = client.get(f"/players/{pid}/prediction").json()
    e = j["estimates"][0]
    assert e["dataLabel"] == "AI_ESTIMATE" and e["trainedOnDemoData"] is True
    assert j["recorded"]["valueEur"] == rec and e["estimateEur"] == rec * 2
    assert abs(e["gapPct"] - 1.0) < 1e-9 and e["recordedWithinInterval"] is True
    assert e["factors"][0]["effect"] == 1.2 and e["model"]["baselineMedianAbsPctError"] == 0.19


def test_inactive_models_hidden_and_404(client, ids, db):
    pid = db.scalar(select(Player.id).limit(1))
    m = _model(db, active=False); _pred(db, pid, m.version)
    assert client.get(f"/players/{pid}/prediction").json()["estimates"] == []
    assert client.get("/players/999999/prediction").status_code == 404


def test_one_active_model_per_variant(db):
    import pytest
    from sqlalchemy.exc import IntegrityError

    _model(db, "H")
    db.add(ModelRegistry(version="H-other", algo="rf", variant="H", metrics={}, feature_list=[], is_active=True))
    with pytest.raises(IntegrityError):
        db.commit()
