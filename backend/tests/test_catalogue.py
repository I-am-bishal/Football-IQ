from __future__ import annotations

import statistics

import pytest

from app.config import get_settings
from app.models import Player
from tests.conftest import bearer, login, make_user
from tests.dataset import M

ALL = 19  # 7 named players + 12 filler forwards


def names(resp) -> list[str]:
    return [p["name"] for p in resp.json()["items"]]


def get(client, path, **params):
    return client.get(path, params=params)


# ---------- health / meta ----------
def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_meta_reports_labels_and_latest_valuation(client, ids):
    body = client.get("/meta").json()
    assert body["labels"] == {"HISTORICAL_DATASET": ALL}
    assert body["updatedAt"] == "2026-06-01"


def test_empty_database_is_handled_everywhere(client):
    assert client.get("/players").json() == {"items": [], "total": 0, "page": 1, "pageSize": 20}
    d = client.get("/dashboard/summary").json()
    assert d["kpis"] == {"players": 0, "leagues": 0, "avgValue": 0.0, "medianValue": 0.0}
    assert d["dataLabel"] == "DEMO"  # nothing to vouch for: never claim real data
    assert d["trend"] == [] and d["mostValuable"] == []
    assert client.get("/filters/options").json()["maxValue"] == 0


# ---------- listing, filters, sorting ----------
def test_player_fields_and_camel_case_contract(client, ids):
    p = client.get(f"/players/{ids['ana']}").json()
    assert p["name"] == "Ana Striker" and p["age"] == 24
    assert p["positionGroup"] == "FWD" and p["club"] == "Alpha FC" and p["league"] == "Alpha League"
    assert p["currentValue"] == 40 * M and p["valuationDate"] == "2026-06-01"
    assert p["valueChange12m"] == 1.0  # key must be exactly 'valueChange12m'
    assert p["dataLabel"] == "HISTORICAL_DATASET"
    assert "value_change_12m" not in p and "valueChange12M" not in p


def test_value_change_rules(client, ids):
    change = {k: client.get(f"/players/{ids[k]}").json()["valueChange12m"] for k in ids.players}
    assert change["ana"] == 1.0
    assert change["bruno"] == 1.5  # prior valuation 12 days away from the 12-month mark: accepted
    assert change["carl"] == pytest.approx(-0.2)
    assert change["edgar"] == 0.0
    assert abs(change["gus"] - 0.25) < 1e-9
    assert change["dani"] is None  # nearest older valuation is 165 days off: too far
    assert change["fiona"] is None  # only one valuation


def test_default_listing_sorts_by_value_desc_and_paginates(client, ids):
    r = client.get("/players?page_size=3").json()
    assert r["total"] == ALL and r["pageSize"] == 3
    assert [p["name"] for p in r["items"]] == ["Ana Striker", "Carl Mid", "Bruno Wing"]
    page2 = client.get("/players?page_size=3&page=2").json()["items"]
    assert [p["name"] for p in page2][0] == "Édgar Ñúñez"
    assert client.get("/players?page=99").json()["items"] == []


def test_sort_by_change_puts_unknowns_last_in_both_directions(client, ids):
    for direction in ("desc", "asc"):
        items = client.get(f"/players?sort=valueChange12m&dir={direction}&page_size=100").json()["items"]
        flags = [p["valueChange12m"] is None for p in items]
        assert flags == sorted(flags), "null changes must always sort last"
    desc = client.get("/players?sort=valueChange12m&dir=desc&page_size=5").json()["items"]
    assert [p["name"] for p in desc] == ["Bruno Wing", "Ana Striker", "Gus Back", "Édgar Ñúñez", "Carl Mid"]
    asc = client.get("/players?sort=valueChange12m&dir=asc&page_size=3").json()["items"]
    assert [p["name"] for p in asc] == ["Carl Mid", "Édgar Ñúñez", "Gus Back"]


def test_sort_by_age(client, ids):
    youngest = client.get("/players?sort=age&dir=asc&page_size=4").json()["items"]
    assert [p["age"] for p in youngest] == [20, 21, 22, 24]
    oldest = client.get("/players?sort=age&dir=desc&page_size=1").json()["items"]
    assert oldest[0]["name"] == "Dani Old" and oldest[0]["age"] == 34


def test_sort_by_name_and_snake_case_aliases(client, ids):
    asc = client.get("/players?sort=name&dir=asc&page_size=2").json()["items"]
    assert [p["name"] for p in asc] == ["Ana Striker", "Bruno Wing"]
    a = client.get("/players?sort=current_value&dir=desc&page_size=1").json()["items"][0]["name"]
    b = client.get("/players?sort=currentValue&dir=desc&page_size=1").json()["items"][0]["name"]
    assert a == b == "Ana Striker"


def test_pagination_is_stable_with_tied_values(client, ids):
    # Many players share an identical value, so ordering must fall back to a deterministic tie-break.
    seen: list[int] = []
    for page in range(1, 5):
        seen += [p["id"] for p in client.get(f"/players?sort=age&dir=asc&page={page}&page_size=5").json()["items"]]
    assert len(seen) == len(set(seen)) == ALL


def test_search_is_accent_and_case_insensitive_and_matches_clubs(client, ids):
    assert names(client.get("/players?q=nunez")) == ["Édgar Ñúñez"]
    assert names(client.get("/players?q=ÉDGAR")) == ["Édgar Ñúñez"]
    by_club = names(client.get("/players?q=atletico&sort=name&dir=asc"))
    assert by_club == ["Fiona Keeper", "Gus Back"]
    assert client.get("/players?q=ana").json()["total"] >= 1


def test_search_treats_wildcards_literally(client, ids):
    assert client.get("/players?q=%25").json()["total"] == 0
    assert client.get("/players?q=_").json()["total"] == 0
    assert client.get("/players?q=a%25b").json()["total"] == 0


def test_filters(client, ids):
    def total(**params):
        return client.get("/players", params=params).json()["total"]

    assert total(position="FWD") == 14
    assert total(position="GK") == 1
    assert total(league=ids.leagues["Beta League"]) == 4
    assert total(club=ids.clubs["Gamma CF"]) == 2
    assert total(nat="Brazil") == 12
    assert total(age_min=25, age_max=29) == 14  # 12 fillers (25) + Carl (27) + Fiona (29)
    assert total(value_min=10 * M) == 3  # inclusive lower bound: Bruno is exactly 10M
    assert total(value_max=2 * M) == 13  # Dani 1.5M, Gus 2.0M and fillers 1.0M..2.0M (11 of them)
    assert total(value_min=1 * M, value_max=2 * M, position="FWD") == 11  # the fillers 1.0M..2.0M
    assert total(position="FWD", league=ids.leagues["Beta League"]) == 0
    assert total(q="zzz") == 0


def test_value_bounds_are_inclusive_and_exact(client, ids):
    exactly = client.get("/players", params={"value_min": 2 * M, "value_max": 2 * M}).json()
    assert [p["name"] for p in exactly["items"]] == ["Gus Back", "Filler Fwd 10"]


def test_validation_errors_are_readable(client, ids):
    for url in (
        "/players?position=XX",
        "/players?page=0",
        "/players?page_size=1000",
        "/players?sort=bogus",
        "/players?dir=sideways",
        "/players?age_min=40&age_max=20",
        "/players?value_min=5000000&value_max=1000",
        "/players?age_min=3",
    ):
        r = client.get(url)
        assert r.status_code == 422, url
        assert isinstance(r.json()["detail"], str) and r.json()["detail"], url


# ---------- detail ----------
def test_player_detail_404_and_shape(client, ids):
    r = client.get("/players/999999")
    assert r.status_code == 404 and "999999" in r.json()["detail"]
    assert client.get("/players/not-a-number").status_code == 422
    d = client.get(f"/players/{ids['ana']}").json()
    assert [s["season"] for s in d["stats"]] == ["2025/26", "2024/25"]  # newest first
    assert [v["date"] for v in d["valuations"]] == ["2024-06-01", "2025-06-01", "2026-06-01"]  # oldest first
    assert d["valuations"][-1]["value"] == d["currentValue"]


def test_unknown_stats_stay_null_not_zero(client, ids):
    dani = client.get(f"/players/{ids['dani']}").json()["stats"][0]
    assert dani["xg"] is None and dani["xa"] is None and dani["keyPasses"] is None
    assert dani["passPct"] is None and dani["tackles"] is None and dani["interceptions"] is None
    assert dani["minutes"] == 1800 and dani["assists"] == 1  # known values are kept


def test_multi_club_season_is_aggregated_conservatively(client, ids):
    s = client.get(f"/players/{ids['edgar']}").json()["stats"][0]
    assert s["season"] == "2024/25" and s["club"] == "Gamma CF / Alpha FC"
    assert (s["minutes"], s["appearances"], s["goals"], s["assists"]) == (1500, 20, 5, 1)
    assert s["xg"] is None  # one contributing row lacks xG, so the total is unknown rather than understated
    assert s["xa"] == 1.5 and s["keyPasses"] == 15 and s["tackles"] == 29 and s["interceptions"] == 14
    assert s["passPct"] == 76.7  # minutes-weighted (80*1000 + 70*500) / 1500


def test_player_sub_resources(client, ids):
    stats = client.get(f"/players/{ids['ana']}/stats").json()
    vals = client.get(f"/players/{ids['ana']}/valuations").json()
    assert len(stats) == 2 and len(vals) == 3
    assert client.get("/players/999999/stats").status_code == 404
    assert client.get("/players/999999/valuations").status_code == 404


def test_player_without_any_valuation_is_not_listed(client, ids, db):
    p = db.get(Player, ids["fiona"])
    from app.models import MarketValuation
    from sqlalchemy import delete

    db.execute(delete(MarketValuation).where(MarketValuation.player_id == p.id))
    db.commit()
    assert client.get("/players").json()["total"] == ALL - 1
    assert client.get(f"/players/{p.id}").status_code == 404


# ---------- filter options ----------
def test_filter_options(client, ids):
    o = client.get("/filters/options").json()
    assert [l["name"] for l in o["leagues"]] == ["Alpha League", "Beta League"]
    assert {c["name"] for c in o["clubs"]} == {"Alpha FC", "Beta United", "Gamma CF", "Delta Atlético"}
    assert o["seasons"] == ["2024/25", "2025/26"]
    assert o["nationalities"] == ["Brazil", "Ecuador", "England", "Spain"]
    assert [p["value"] for p in o["positions"]] == ["GK", "DEF", "MID", "FWD"]
    assert o["maxValue"] == 40 * M


# ---------- dashboard ----------
def expected_values() -> list[int]:
    named = [40, 10, 12, 1.5, 6, 3, 2]
    fillers = [1 + i * 0.1 for i in range(12)]
    return [int(round(v * M)) for v in named + fillers]


def test_dashboard_kpis_and_lists(client, ids):
    d = client.get("/dashboard/summary").json()
    vals = expected_values()
    assert d["kpis"]["players"] == ALL and d["kpis"]["leagues"] == 2
    assert abs(d["kpis"]["avgValue"] - sum(vals) / len(vals)) < 1
    assert d["kpis"]["medianValue"] == statistics.median(vals)
    assert [p["name"] for p in d["mostValuable"]][:3] == ["Ana Striker", "Carl Mid", "Bruno Wing"]
    assert [p["name"] for p in d["risers"]] == ["Bruno Wing", "Ana Striker", "Gus Back", "Édgar Ñúñez", "Carl Mid"]
    assert [p["name"] for p in d["fallers"]] == ["Carl Mid", "Édgar Ñúñez", "Gus Back", "Ana Striker", "Bruno Wing"]
    assert [p["name"] for p in d["youngTalents"]] == ["Bruno Wing", "Gus Back"]  # aged <= 21 with a comparable valuation
    assert len(d["recentlyUpdated"]) == 6
    assert d["updatedAt"] == "2026-06-01" and d["dataLabel"] == "HISTORICAL_DATASET"


def test_dashboard_distribution_and_groupings(client, ids):
    d = client.get("/dashboard/summary").json()
    dist = {b["label"]: b["count"] for b in d["distribution"]}
    assert list(dist) == ["<€1M", "€1–5M", "€5–10M", "€10–25M", "€25–50M", "€50–100M", "€100M+"]
    assert sum(dist.values()) == ALL
    assert dist["<€1M"] == 0 and dist["€25–50M"] == 1  # Ana 40M
    assert dist["€10–25M"] == 2  # Bruno exactly 10M (lower bound inclusive) and Carl 12M
    assert dist["€5–10M"] == 1  # Edgar 6M
    leagues = {l["league"]: l for l in d["leagueValue"]}
    assert leagues["Beta League"]["players"] == 4
    assert leagues["Beta League"]["totalValue"] == int(1.5 * M + 6 * M + 3 * M + 2 * M)
    positions = {p["position"]: p["players"] for p in d["positionValue"]}
    assert positions == {"Forwards": 14, "Midfielders": 2, "Defenders": 2, "Goalkeepers": 1}
    assert len(d["ageValue"]) == ALL


def test_dashboard_respects_filters(client, ids):
    d = client.get("/dashboard/summary", params={"league": ids.leagues["Beta League"], "age_max": 30}).json()
    assert d["kpis"]["players"] == 3 and d["kpis"]["leagues"] == 1  # Dani (34) is excluded
    none = client.get("/dashboard/summary", params={"q": "zzz"}).json()
    assert none["kpis"]["players"] == 0 and none["distribution"] and sum(b["count"] for b in none["distribution"]) == 0


def test_dashboard_trend_is_quarterly_and_sorted(client, ids):
    trend = client.get("/dashboard/summary").json()["trend"]
    dates = [t["date"] for t in trend]
    assert dates == sorted(dates) and len(set(dates)) == len(dates)
    assert all(d[5:] in ("01-01", "04-01", "07-01", "10-01") for d in dates)
    q2_2026 = next(t for t in trend if t["date"] == "2026-04-01")
    # Valuations dated in 2026 Q2: ana 40, bruno 10, carl 12, dani 1.5, edgar 6, gus 2, fillers (2026-05-01) 1.0..2.1
    q2 = [40, 10, 12, 1.5, 6, 2] + [1 + i * 0.1 for i in range(12)]
    assert abs(q2_2026["avgValue"] - sum(q2) * M / len(q2)) < 1


def test_demo_rows_always_force_the_demo_label(client, ids, db):
    db.get(Player, ids["ana"]).data_label = "DEMO"
    db.commit()
    assert client.get("/dashboard/summary").json()["dataLabel"] == "DEMO"
    assert client.get("/meta").json()["labels"]["DEMO"] == 1
    # A selection that excludes the demo row is labelled by its own rows.
    only_beta = client.get("/dashboard/summary", params={"league": ids.leagues["Beta League"]}).json()
    assert only_beta["dataLabel"] == "HISTORICAL_DATASET"


# ---------- access gate ----------
def test_catalogue_can_require_login(client, ids, db):
    get_settings().require_auth_for_data = True
    for path in ("/players", "/dashboard/summary", "/filters/options", "/meta", f"/players/{ids['ana']}", "/compare?ids=1&season=2025/26"):
        assert client.get(path).status_code == 401, path
    assert client.get("/health").status_code == 200
    make_user(db, "viewer@example.com")
    h = bearer(login(client, "viewer@example.com"))
    assert client.get("/players", headers=h).status_code == 200
