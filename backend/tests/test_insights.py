"""Discovery, scenarios and custom predictions. A stub predictor stands in for the trained model."""

from __future__ import annotations

import pytest
from sqlalchemy import func, select

from app.models import MarketValuation, Player
from app.models.ml import ModelRegistry, Prediction
from app.services import modelserving


def latest(db):
    sub = select(MarketValuation.player_id, func.max(MarketValuation.valuation_date).label("d")).group_by(MarketValuation.player_id).subquery()
    rows = db.execute(select(MarketValuation.player_id, MarketValuation.value_eur).join(sub, (sub.c.player_id == MarketValuation.player_id) & (sub.c.d == MarketValuation.valuation_date))).all()
    return dict(rows)


@pytest.fixture
def s_model(db, ids):
    m = ModelRegistry(version="S-stub", algo="xgb", variant="S", feature_list=[], is_active=True,
                      metrics={"trained_on_demo_data": True, "interval": {"level": 0.8}})
    db.add(m); db.commit()
    return m


def add_preds(db, factor_by_pid, minutes=2000):
    rec = latest(db)
    for pid, f in factor_by_pid.items():
        est = int(rec[pid] * f)
        db.add(Prediction(player_id=pid, model_version="S-stub", predicted_value_eur=est, interval_low=int(est * 0.8), interval_high=int(est * 1.25),
                          top_factors=[], feature_snapshot={"as_of": "2026-01-01", "minutes_l1": minutes, "age": 24.0, "age_sq": 576.0, "goals_p90_l1": 0.5,
                                                            "minutes_l2": 1000.0, "position_group": "FWD", "sub_position": "x", "league": "L"}))
    db.commit()
    return rec


def test_discovery_unavailable_without_model(client, ids):
    j = client.get("/discovery/valuation-gaps").json()
    assert j["available"] is False and j["rows"] == [] and j["caveats"]


def test_discovery_ranks_by_gap_and_flags_interval(client, db, s_model):
    pids = list(latest(db))[:4]
    add_preds(db, {pids[0]: 2.0, pids[1]: 1.2, pids[2]: 1.0, pids[3]: 0.5})
    j = client.get("/discovery/valuation-gaps").json()
    assert j["available"] and j["trainedOnDemoData"] is True and j["total"] == 4
    order = [r["player"]["id"] for r in j["rows"]]
    assert order == [pids[0], pids[1], pids[2], pids[3]]
    assert j["rows"][0]["ves"] == pytest.approx(0.6931, abs=1e-3) and j["rows"][0]["outsideInterval"] is True   # est 2x, low 1.6x > recorded
    assert j["rows"][2]["outsideInterval"] is False
    over = client.get("/discovery/valuation-gaps?direction=over").json()
    assert [r["player"]["id"] for r in over["rows"]][0] == pids[3] and over["rows"][0]["outsideInterval"] is True
    flagged = client.get("/discovery/valuation-gaps?only_outside_interval=true").json()
    assert {r["player"]["id"] for r in flagged["rows"]} == {pids[0]}


def test_discovery_filters_and_minutes(client, db, s_model):
    pids = list(latest(db))[:3]
    add_preds(db, {p: 1.5 for p in pids}, minutes=500)
    assert client.get("/discovery/valuation-gaps?min_minutes=900").json()["total"] == 0
    assert client.get("/discovery/valuation-gaps?min_minutes=400").json()["total"] == 3
    assert client.get("/discovery/valuation-gaps?age_min=40").json()["total"] == 0
    assert client.get("/discovery/valuation-gaps?direction=sideways").status_code == 422


class Stub:
    numeric = ["age", "age_sq", "minutes_l1", "goals_p90_l1"]
    categorical = ["position_group", "sub_position", "league"]
    seen: list = []
    pipeline = None

    def predict(self, rows, explain=True):
        Stub.seen = rows
        return [{"estimate_eur": int(1e6 * (1 + r["goals_p90_l1"] - 0.1 * (r["age"] - 24))), "low_eur": 1, "high_eur": 9_999_999, "factors": []} for r in rows]


def test_scenarios_grid(client, db, s_model, monkeypatch):
    pid = list(latest(db))[0]
    add_preds(db, {pid: 1.0})
    monkeypatch.setattr(modelserving, "predictor", lambda db, v: (Stub(), db.scalar(select(ModelRegistry))))
    j = client.get(f"/players/{pid}/scenarios").json()
    assert j["available"] and len(j["cells"]) == 12 and j["method"] and "not a forecast" in j["method"]
    cell = {(c["yearsAhead"], c["performanceChange"]): c for c in j["cells"]}
    assert cell[(0, 0.0)]["estimateEur"] == j["baselineEur"] == 1_500_000
    assert cell[(2, 0.0)]["age"] == 26.0 and cell[(2, 0.0)]["estimateEur"] < cell[(0, 0.0)]["estimateEur"]
    assert cell[(0, 0.2)]["estimateEur"] > cell[(0, -0.2)]["estimateEur"]
    sent = [r for r in Stub.seen if r["age"] == 25.0 and r["goals_p90_l1"] == pytest.approx(0.4)]
    assert sent and sent[0]["age_sq"] == 625.0 and sent[0]["minutes_l1"] == 2000   # minutes untouched by the output scenario


def test_scenarios_unavailable_and_404(client, ids, db):
    pid = db.scalar(select(Player.id).limit(1))
    assert client.get(f"/players/{pid}/scenarios").json()["available"] is False
    assert client.get("/players/999999/scenarios").status_code == 404


def test_custom_validation_and_unavailable(client, ids):
    ok = {"age": 22, "positionGroup": "FWD", "minutes": 2000}
    assert client.post("/predict/custom", json=ok).status_code == 503       # no active model
    for bad in ({**ok, "age": 5}, {**ok, "positionGroup": "XXX"}, {**ok, "goalsP90": -1}, {**ok, "minutes": 99999}, {"positionGroup": "FWD"}):
        assert client.post("/predict/custom", json=bad).status_code == 422


def test_custom_prediction_maps_inputs_honestly(client, db, s_model, monkeypatch):
    from types import SimpleNamespace as NS

    class P(Stub):
        pipeline = NS(named_steps={"pre": NS(named_transformers_={"cat": NS(categories_=[["FWD"], ["x"], ["La Liga"]])})})
    monkeypatch.setattr(modelserving, "predictor", lambda db, v: (P(), db.scalar(select(ModelRegistry))))
    r = client.post("/predict/custom", json={"age": 22, "positionGroup": "FWD", "goalsP90": 0.5, "league": "Narnia League"})
    assert r.status_code == 200
    j = r.json()
    assert j["dataLabel"] == "AI_ESTIMATE" and j["hypothetical"] is True and j["trainedOnDemoData"] is True
    row = P.seen[0]
    assert row["goals_p90_l1"] == row["goals_p90_l12"] == 0.5 and row["xg_p90_l1"] is None and row["has_advanced_l1"] == 0.0   # unknown stays unknown
    assert any("Narnia" in a for a in j["assumptions"]) and any("unknown, not zero" in a for a in j["assumptions"])


def test_discovery_warns_where_the_model_was_biased_on_test(client, db, ids):
    db.add(ModelRegistry(version="S-stub", algo="xgb", variant="S", feature_list=[], is_active=True, metrics={"trained_on_demo_data": False, "breakdown_test": {"by_value_bracket": [
        {"group": "< €1m", "n": 169, "median_ratio_pred_to_actual": 1.4}, {"group": "€1–5m", "n": 341, "median_ratio_pred_to_actual": 1.05},
        {"group": "€50m+", "n": 5, "median_ratio_pred_to_actual": 0.5}]}}))
    db.commit()
    add_preds(db, {list(latest(db))[0]: 1.5})
    c = client.get("/discovery/valuation-gaps").json()["caveats"]
    assert any("< €1m" in x and "1.40x" in x for x in c)
    assert not any("€1–5m" in x or "€50m+" in x for x in c)      # in-range bracket and tiny sample are not flagged
