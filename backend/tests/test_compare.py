from __future__ import annotations

import math

import pytest

SEASON = "2025/26"


def cmp(client, *player_ids, season=SEASON):
    return client.get("/compare", params={"ids": ",".join(map(str, player_ids)), "season": season})


def row(body, player_id):
    return next(r for r in body["rows"] if r["player"]["id"] == player_id)


def test_per90_rates_normalise_for_playing_time(client, ids):
    body = cmp(client, ids["ana"], ids["bruno"]).json()
    ana, bruno = row(body, ids["ana"]), row(body, ids["bruno"])
    assert ana["minutes"] == 2700 and bruno["minutes"] == 900
    # Ana scored 18 in 2700 min, Bruno 3 in 900 min: 0.60 vs 0.30 per 90, not 18 vs 3.
    assert ana["per90"]["goals90"] == pytest.approx(0.6)
    assert bruno["per90"]["goals90"] == pytest.approx(0.3)
    assert ana["per90"]["xg90"] == pytest.approx(16 / 2700 * 90, abs=1e-4)  # API rounds to 4 d.p.
    assert ana["per90"]["passPct"] == 74.0  # a rate already, not scaled


def test_percentiles_are_measured_within_position_group(client, ids):
    body = cmp(client, ids["ana"], ids["bruno"]).json()
    ana, bruno = row(body, ids["ana"]), row(body, ids["bruno"])
    # FWD reference group in 2025/26 (>= 900 min): 12 fillers + Ana + Bruno = 14 players.
    # goals/90: fillers 0.00..0.55, Bruno 0.30, Ana 0.60
    assert ana["percentile"]["goals90"] == 96  # (13 below + half of 1 tie) / 14
    assert bruno["percentile"]["goals90"] == 50  # 6 below, ties with filler #6 and himself
    # assists/90: fillers all 0.10 (ties with Bruno), Ana 0.167
    assert bruno["percentile"]["assists90"] == 46
    # xG/90: fillers 0.05..0.60, Bruno 0.25, Ana 0.533
    assert ana["percentile"]["xg90"] == 82
    assert bruno["percentile"]["xg90"] == 36


def test_tied_values_get_a_mid_rank(client, ids):
    # Identical per-90 rates reached by different totals (3/900 vs 6/1800) must tie exactly, not split on float noise.
    bruno = row(cmp(client, ids["ana"], ids["bruno"]).json(), ids["bruno"])
    assert bruno["percentile"]["goals90"] == 50


def test_small_peer_groups_give_no_percentile(client, ids):
    body = cmp(client, ids["fiona"], ids["carl"]).json()
    for r in body["rows"]:
        assert all(v is None for v in r["percentile"].values()), "fewer than 10 peers: no percentile is better than a misleading one"
    fiona = row(body, ids["fiona"])
    assert fiona["per90"]["passPct"] == 66.0  # raw values are still reported
    assert fiona["per90"]["xg90"] is None and fiona["per90"]["tackles90"] is None  # unknown stays unknown


def test_low_minutes_are_flagged_and_value_for_money_withheld(client, ids):
    carl = row(cmp(client, ids["carl"], ids["ana"]).json(), ids["carl"])
    assert carl["minutes"] == 400 and carl["lowSample"] is True
    assert carl["valueForMoney"] is None
    bruno = row(cmp(client, ids["bruno"], ids["ana"]).json(), ids["bruno"])
    assert bruno["minutes"] == 900 and bruno["lowSample"] is False  # 450 is the threshold


def test_value_for_money_and_consistency(client, ids):
    ana = row(cmp(client, ids["ana"], ids["bruno"]).json(), ids["ana"])
    contribution = (18 + 5) / 2700 * 90
    assert ana["valueForMoney"] == pytest.approx(contribution / 40, rel=1e-3)  # per EUR 1M of recorded value
    a, b = (10 + 4) / 2000 * 90, (18 + 5) / 2700 * 90
    assert ana["consistency"] == pytest.approx(math.sqrt(((a - (a + b) / 2) ** 2 + (b - (a + b) / 2) ** 2) / 2), rel=1e-3)
    bruno = row(cmp(client, ids["ana"], ids["bruno"]).json(), ids["bruno"])
    assert bruno["consistency"] is None  # a single season is not evidence of consistency


def test_player_without_stats_for_the_season(client, ids):
    body = cmp(client, ids["gus"], ids["ana"]).json()
    gus = row(body, ids["gus"])
    assert gus["stat"] is None and gus["minutes"] == 0 and gus["lowSample"] is True
    assert all(v is None for v in gus["per90"].values()) and all(v is None for v in gus["percentile"].values())
    # Other seasons are independent: Ana has 2024/25 stats, Bruno does not.
    old = cmp(client, ids["ana"], ids["bruno"], season="2024/25").json()
    assert row(old, ids["ana"])["minutes"] == 2000 and row(old, ids["bruno"])["stat"] is None


def test_single_player_returns_own_percentiles_for_the_profile_radar(client, ids):
    body = cmp(client, ids["ana"]).json()
    assert len(body["rows"]) == 1 and body["rows"][0]["percentile"]["goals90"] == 96


def test_metric_list_and_row_order_follow_the_request(client, ids):
    body = cmp(client, ids["bruno"], ids["ana"]).json()
    assert [r["player"]["name"] for r in body["rows"]] == ["Bruno Wing", "Ana Striker"]
    assert [m["key"] for m in body["metrics"]] == ["goals90", "assists90", "xg90", "xa90", "keyPasses90", "passPct", "tackles90", "interceptions90"]


@pytest.mark.parametrize(
    "query,status,fragment",
    [
        ("ids=&season=2025/26", 422, "between 1 and 4"),
        ("ids=1,2,3,4,5&season=2025/26", 422, "between 1 and 4"),
        ("ids=1,1&season=2025/26", 422, "once"),
        ("ids=a,b&season=2025/26", 422, "integers"),
        ("ids=1,2&season=1999/00", 422, "Unknown season"),
        ("ids=1,2", 422, "season"),
        ("ids=1,999999&season=2025/26", 404, "999999"),
    ],
)
def test_invalid_comparisons(client, ids, query, status, fragment):
    r = client.get(f"/compare?{query}")
    assert r.status_code == status
    assert fragment.lower() in r.json()["detail"].lower()
