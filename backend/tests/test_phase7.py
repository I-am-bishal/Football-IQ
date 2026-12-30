"""Image kill-switch, valuation analysis, competition-code validation, career summary and coverage."""

from __future__ import annotations

import csv
from datetime import date

import pytest
from sqlalchemy import select

from app.config import get_settings
from app.ingestion.competitions import build_registry, load_overrides, validate_players
from app.models import MarketValuation, Player, Transfer
from app.services.dashboard import clear_cache


def _p(db) -> Player:
    return db.scalars(select(Player).order_by(Player.id).limit(1)).one()


# ---- images ----
def test_image_url_is_hidden_unless_the_server_switch_is_on(client, ids, db, monkeypatch):
    p = _p(db)
    p.image_url = "https://example.com/photo.jpg"; db.commit()
    assert client.get(f"/players/{p.id}").json()["imageUrl"] is None          # stored, but never served by default
    assert all(i["imageUrl"] is None for i in client.get("/players").json()["items"])
    monkeypatch.setenv("PLAYER_IMAGES_ENABLED", "true"); get_settings.cache_clear()
    try:
        assert client.get(f"/players/{p.id}").json()["imageUrl"] == "https://example.com/photo.jpg"
        assert client.get("/meta").json()["coverage"]["imagesEnabled"] is True
    finally:
        monkeypatch.delenv("PLAYER_IMAGES_ENABLED"); get_settings.cache_clear()
    assert client.get("/meta").json()["coverage"]["imagesEnabled"] is False


# ---- valuation analysis ----
def _vals(db, p, rows):
    db.query(MarketValuation).filter(MarketValuation.player_id == p.id).delete()
    for d, v in rows:
        db.add(MarketValuation(player_id=p.id, valuation_date=d, value_eur=v, data_label="HISTORICAL_DATASET"))
    db.commit(); clear_cache()


def test_valuation_analysis_peak_drawdown_growth(client, ids, db):
    p = _p(db)
    _vals(db, p, [(date(2021, 1, 1), 10_000_000), (date(2022, 1, 1), 40_000_000), (date(2023, 1, 1), 20_000_000), (date(2024, 1, 1), 30_000_000)])
    j = client.get(f"/players/{p.id}/valuation-analysis").json()
    assert j["available"] and j["pointCount"] == 4
    assert j["peak"] == {"date": "2022-01-01", "value": 40_000_000}
    assert j["fromPeakPct"] == -25.0
    assert j["maxDrawdownPct"] == -50.0 and j["drawdownFrom"]["date"] == "2022-01-01" and j["drawdownTo"]["date"] == "2023-01-01"
    assert j["oneYearChangePct"] == 50.0 and j["threeYearChangePct"] == 200.0
    assert j["annualGrowthPct"] == pytest.approx(44.2, abs=0.1)
    assert [y["year"] for y in j["byYear"]] == [2021, 2022, 2023, 2024]


def test_valuation_analysis_withholds_what_it_cannot_support(client, ids, db):
    p = _p(db)
    _vals(db, p, [(date(2024, 1, 1), 10_000_000)])
    j = client.get(f"/players/{p.id}/valuation-analysis").json()
    assert j["available"] is False and j["first"] is None and "two recorded" in j["note"]
    _vals(db, p, [(date(2024, 1, 1), 10_000_000), (date(2024, 6, 1), 12_000_000)])
    j = client.get(f"/players/{p.id}/valuation-analysis").json()
    assert j["annualGrowthPct"] is None            # under two years of history
    assert j["oneYearChangePct"] is None               # nothing recorded near 12 months earlier
    assert client.get("/players/999999/valuation-analysis").status_code == 404


def test_fee_vs_value_uses_nearby_recorded_value(client, ids, db):
    p = _p(db)
    _vals(db, p, [(date(2020, 1, 1), 20_000_000), (date(2022, 1, 1), 30_000_000)])
    db.query(Transfer).filter(Transfer.player_id == p.id).delete()
    db.add(Transfer(player_id=p.id, transfer_date=date(2020, 2, 1), from_club_name="A", to_club_name="B", fee_eur=30_000_000, data_label="HISTORICAL_DATASET"))
    db.add(Transfer(player_id=p.id, transfer_date=date(2021, 6, 1), from_club_name="B", to_club_name="C", fee_eur=9_000_000, data_label="HISTORICAL_DATASET"))  # nearest value is >180 days older
    db.commit()
    f = client.get(f"/players/{p.id}/valuation-analysis").json()["feeVsValue"]
    assert len(f) == 1 and f[0]["ratio"] == 1.5 and f[0]["valueDate"] == "2020-01-01"


# ---- career summary ----
def test_transfer_summary_withholds_partial_totals(client, ids, db):
    p = _p(db)
    db.query(Transfer).filter(Transfer.player_id == p.id).delete()
    db.add(Transfer(player_id=p.id, transfer_date=date(2020, 1, 1), from_club_name="A", to_club_name="B", fee_eur=5_000_000, data_label="HISTORICAL_DATASET"))
    db.add(Transfer(player_id=p.id, transfer_date=date(2021, 1, 1), from_club_name="B", to_club_name="C", fee_eur=None, data_label="HISTORICAL_DATASET"))
    db.commit()
    s = client.get(f"/players/{p.id}/career").json()["summary"]
    assert s == {"moves": 2, "feesKnown": 1, "highestFeeEur": 5_000_000, "totalFeesEur": None}


# ---- coverage ----
def test_meta_coverage_counts_only_what_is_loaded(client, ids, db):
    c = client.get("/meta").json()["coverage"]
    assert c["players"] > 0 and c["withAchievements"] == 0 and isinstance(c["imagesEnabled"], bool)


# ---- competition codes ----
def _players_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["current_club_domestic_competition_id", "country_of_citizenship"]); w.writerows(rows)


def test_validate_codes_flags_unmapped_conflict_and_consistent(tmp_path):
    f = tmp_path / "players.csv"
    rows = [("GB1", "England")] * 60 + [("GB1", "Spain")] * 10 + [("ES1", "Japan")] * 80 + [("ZZ9", "Serbia")] * 70 + [("", "Chile")] * 3
    _players_csv(f, rows)
    rep = validate_players(f, build_registry())
    st = {c["code"]: c["status"] for c in rep["codes"]}
    assert st == {"GB1": "data_consistent", "ES1": "conflict", "ZZ9": "unmapped", "(blank)": "no_code"}
    assert rep["playersUnmapped"] == 70
    z = next(c for c in rep["codes"] if c["code"] == "ZZ9")
    assert "name" not in z and "Serbia" in z["hint"]            # a hint, never a guessed name


def test_codes_file_confirms_and_overrides_and_is_validated(tmp_path):
    good = tmp_path / "codes.csv"
    good.write_text("code,name,country,kind,verified_by\nZZ9,Test League,Serbia,domestic_league,checked on the official site\n")
    reg = build_registry(load_overrides(good))
    assert reg["ZZ9"].status == "confirmed" and reg["GB1"].status == "unverified"
    bad = tmp_path / "bad.csv"
    bad.write_text("code,name,country,kind,verified_by\nZZ9,Test League,Serbia,domestic_league,\n")
    with pytest.raises(ValueError, match="verified_by"):
        load_overrides(bad)
    bad.write_text("code,name,country,kind,verified_by\nZZ9,Test League,Serbia,nonsense,me\n")
    with pytest.raises(ValueError, match="kind"):
        load_overrides(bad)


def test_strict_codes_refuses_unmapped_leagues(tmp_path):
    from app.ingestion.tm_export import ConversionError, convert

    players = tmp_path / "p.csv"
    players.write_text("player_id,name,first_name,last_name,date_of_birth,country_of_citizenship,position,sub_position,foot,height_in_cm,current_club_id,current_club_name,current_club_domestic_competition_id,contract_expiration_date,market_value_in_eur,image_url\n"
                       "1,Test Player,Test,Player,2000-01-01,Serbia,Attack,Centre-Forward,right,180,5,Some FC,ZZ9,,1000000,\n")
    transfers = tmp_path / "t.csv"
    transfers.write_text("player_id,transfer_date,from_club_name,to_club_name,transfer_fee,market_value_in_eur\n")
    with pytest.raises(ConversionError, match="ZZ9"):
        convert(players, transfers, tmp_path / "out", date(2026, 12, 22), strict_codes=True)
    ok = convert(players, transfers, tmp_path / "out2", date(2026, 12, 22))
    assert ok["unmapped_competition_codes"] == {"ZZ9": 1}
