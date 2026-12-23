"""Rule-based assistant: parsing, grounding, and honest fallbacks."""

from __future__ import annotations

import pytest

from tests.test_insights import add_preds, latest, s_model  # noqa: F401  (fixture re-use)


def ask(client, msg):
    r = client.post("/assistant/query", json={"message": msg})
    assert r.status_code == 200, r.text
    return r.json()


def test_help_for_unknown_requests_and_no_invention(client, ids):
    j = ask(client, "what is the weather in Madrid")
    assert j["intent"] == "help" and j["players"] == [] and j["suggestions"] and j["kind"] == "rule_based"


def test_top_value_with_position_and_limit(client, ids):
    j = ask(client, "top 3 forwards")
    assert j["intent"] == "top_value" and j["filtersUsed"] == {"position": "FWD"} and len(j["players"]) == 3
    values = [p["recordedEur"] for p in j["players"]]
    assert values == sorted(values, reverse=True) and j["players"][0]["player"]["name"] == "Ana Striker"


def test_value_and_age_filters_are_parsed(client, ids):
    j = ask(client, "most valuable players under €5m")
    assert j["filtersUsed"]["maximum value (EUR)"] == 5_000_000 and all(p["recordedEur"] <= 5_000_000 for p in j["players"])
    j = ask(client, "most valuable players under 25")          # no unit: an age, not money
    assert j["filtersUsed"] == {"maximum age": 24} and all(p["player"]["age"] <= 24 for p in j["players"])
    j = ask(client, "most valuable u21 players")
    assert j["filtersUsed"] == {"maximum age": 21}
    j = ask(client, "most valuable players over 30")
    assert j["filtersUsed"] == {"minimum age": 31} and all(p["player"]["age"] >= 31 for p in j["players"])


def test_player_lookup_normalises_accents_and_states_no_estimate(client, ids):
    j = ask(client, "tell me about Edgar Nunez")
    assert j["intent"] == "player" and j["players"][0]["player"]["name"] == "Édgar Ñúñez"
    assert j["players"][0]["estimateEur"] is None and "No model estimate" in j["answer"]


def test_compare_two_players(client, ids):
    j = ask(client, "Ana Striker vs Bruno Wing")
    assert j["intent"] == "compare" and j["compareIds"] == [ids["ana"], ids["bruno"]]


def test_undervalued_needs_a_model_then_uses_it(client, db, ids):
    j = ask(client, "undervalued forwards")
    assert j["intent"] == "undervalued" and j["players"] == [] and "can't compare estimates" in j["answer"]
    from app.models.ml import ModelRegistry

    db.add(ModelRegistry(version="S-stub", algo="xgb", variant="S", feature_list=[], is_active=True, metrics={"trained_on_demo_data": True, "interval": {"level": 0.8}}))
    db.commit()
    add_preds(db, {ids["ana"]: 2.0, ids["bruno"]: 1.4})
    j = ask(client, "undervalued young forwards under 23")
    assert j["intent"] == "undervalued" and [p["player"]["name"] for p in j["players"]] == ["Bruno Wing"]
    assert j["players"][0]["ves"] > 0 and any("synthetic demo data" in c for c in j["caveats"])
    j = ask(client, "overvalued midfielders")
    assert j["intent"] == "overvalued"


@pytest.mark.parametrize("bad", ["", "x", "a" * 301])
def test_message_limits(client, bad):
    assert client.post("/assistant/query", json={"message": bad}).status_code == 422
