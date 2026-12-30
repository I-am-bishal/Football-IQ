"""Converter for the Transfermarkt-style players/transfers export."""

from __future__ import annotations

import csv
from datetime import date

import pytest

from app.ingestion import tm_export

PCOLS = ["player_id", "name", "date_of_birth", "country_of_citizenship", "sub_position", "position", "foot", "height_in_cm",
         "contract_expiration_date", "current_club_name", "current_club_domestic_competition_id", "market_value_in_eur", "image_url"]


def _write(path, cols, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)


@pytest.fixture()
def files(tmp_path):
    _write(tmp_path / "p.csv", PCOLS, [
        ["1", "Ann A", "1999-01-02 00:00:00", "Spain", "Centre-Forward", "Attack", "right", "180", "", "Club A", "ES1", "20000000", "http://x/img.jpg"],
        ["2", "Bob B", "", "Spain", "Goalkeeper", "Goalkeeper", "", "", "", "Club A", "ES1", "1000000", ""],      # no birth date
        ["3", "Cy C", "1990-05-05", "Peru", "", "Missing", "", "", "", "Club A", "ES1", "1000000", ""],            # no usable position
        ["4", "Di D", "1995-05-05", "Chile", "Left-Back", "Defender", "", "", "", "", "", "1000000", ""],          # no current club
        ["5", "Ed E", "1996-05-05", "Chad", "Centre-Back", "Defender", "", "", "", "Club Z", "SER1", "", ""],      # unmapped league, no value
    ])
    _write(tmp_path / "t.csv", ["player_id", "transfer_date", "market_value_in_eur"], [
        ["1", "2022-07-01", "10000000"], ["1", "2022-07-01", "10000000"], ["1", "2030-06-30", "99000000"],
        ["1", "2023-07-01", ""], ["4", "2022-07-01", "500000"], ["5", "2021-07-01", "300000"],
    ])
    return tmp_path


def test_conversion_rules(files):
    s = tm_export.convert(files / "p.csv", files / "t.csv", files / "out", date(2026, 12, 22), today=date(2026, 12, 23))
    assert s["players"] == 2 and s["skipped_players"] == {"no birth date": 1, "no usable position": 1, "no current club": 1}
    assert s["valuations_from_transfers"] == 2          # duplicate collapsed, blank value and future row dropped, skipped player ignored
    assert s["valuations_current"] == 1                 # player 5 has no current value
    assert s["transfer_values_dated_in_future_dropped"] == 1
    players = list(csv.DictReader((files / "out" / "players.csv").open()))
    assert players[0]["date_of_birth"] == "1999-01-02" and players[0]["position_group"] == "FWD"
    assert players[0]["image_url"] == ""            # photos are only carried over when the importer asserts the right to use them
    unmapped = [p for p in players if p["source_player_id"] == "5"][0]
    assert unmapped["league_country"] == "Unmapped"       # never "Unknown": that is an importer null token


def test_images_only_with_explicit_opt_in(files):
    tm_export.convert(files / "p.csv", files / "t.csv", files / "out", date(2026, 12, 22), today=date(2026, 12, 23), include_images=True)
    assert list(csv.DictReader((files / "out" / "players.csv").open()))[0]["image_url"] == "http://x/img.jpg"


def test_transfers_file_keeps_real_moves_only(tmp_path):
    _write(tmp_path / "p.csv", PCOLS, [["1", "Ann A", "1999-01-02", "Spain", "Centre-Forward", "Attack", "", "", "", "Club A", "ES1", "1000000", ""]])
    _write(tmp_path / "t.csv", ["player_id", "transfer_date", "from_club_name", "to_club_name", "transfer_fee", "market_value_in_eur"], [
        ["1", "2020-07-01", "Club Z", "Club Y", "5000000", "100"], ["1", "2020-07-01", "Club Z", "Club Y", "5000000", "100"],  # same move twice
        ["1", "2022-07-01", "Club Y", "Club A", "0", ""],            # zero fee stays blank (free / loan / undisclosed is not stated)
        ["1", "2030-06-30", "Club A", "Club Q", "9", ""],            # scheduled, not history
    ])
    s = tm_export.convert(tmp_path / "p.csv", tmp_path / "t.csv", tmp_path / "o", date(2026, 12, 22), today=date(2026, 12, 23))
    rows = list(csv.DictReader((tmp_path / "o" / "transfers.csv").open()))
    assert s["transfers"] == 2 and [r["fee_eur"] for r in rows] == ["5000000", ""]


def test_appearances_are_summed_by_season_club_competition(tmp_path):
    _write(tmp_path / "p.csv", PCOLS + ["current_club_id", "first_name", "last_name"], [["1", "Ann A", "1999-01-02", "Spain", "Centre-Forward", "Attack", "", "", "", "Club A", "ES1", "1000000", "", "10", "Ann", "A"]])
    _write(tmp_path / "t.csv", ["player_id", "from_club_id", "to_club_id", "from_club_name", "to_club_name"], [["1", "7", "10", "Club Old", "Club A"]])
    A = ["player_id", "date", "player_club_id", "competition_id", "yellow_cards", "red_cards", "goals", "assists", "minutes_played"]
    _write(tmp_path / "a.csv", A, [
        ["1", "2024-08-20", "10", "ES1", "1", "0", "2", "1", "90"], ["1", "2025-03-01", "10", "ES1", "0", "0", "0", "0", "30"],
        ["1", "2025-07-02", "10", "ES1", "0", "0", "1", "0", "45"],   # new season starts 1 July
        ["1", "2024-10-01", "7", "CL", "0", "1", "0", "0", "60"],     # club resolved from the transfers file
        ["1", "2024-10-01", "99", "ES1", "0", "0", "5", "5", "90"],   # club id with no known name: skipped, never guessed
        ["1", "2024-10-01", "10", "ES1", "", "0", "1", "0", "90"],    # missing number: skipped, never read as zero
    ])
    s = tm_export.convert_appearances(tmp_path / "a.csv", tmp_path / "p.csv", tmp_path / "t.csv", tmp_path / "o", today=date(2026, 1, 1))
    rows = {(r["season"], r["club_name"], r["competition"]): r for r in csv.DictReader((tmp_path / "o" / "statistics.csv").open())}
    r = rows[("2024/25", "Club A", "ES1")] if ("2024/25", "Club A", "ES1") in rows else next(v for k, v in rows.items() if k[1] == "Club A" and k[0] == "2024/25")
    assert (r["appearances"], r["minutes"], r["goals"], r["assists"], r["yellow_cards"]) == ("2", "120", "2", "1", "1")
    assert ("2025/26", "Club A") in {(k[0], k[1]) for k in rows}
    assert any(k[1] == "Club Old" and k[2] == "UEFA Champions League" and v["red_cards"] == "1" for k, v in rows.items())
    assert s["skipped_appearances"] == {"club id has no known name": 1, "missing or negative number": 1}


def test_future_current_value_date_is_refused(files):
    with pytest.raises(tm_export.ConversionError):
        tm_export.convert(files / "p.csv", files / "t.csv", files / "out", date(2027, 1, 1), today=date(2026, 12, 23))


def test_missing_columns_are_reported(tmp_path):
    _write(tmp_path / "p.csv", ["player_id"], [["1"]])
    _write(tmp_path / "t.csv", ["player_id"], [["1"]])
    with pytest.raises(tm_export.ConversionError, match="missing column"):
        tm_export.convert(tmp_path / "p.csv", tmp_path / "t.csv", tmp_path / "o", date(2026, 1, 1), today=date(2026, 2, 1))


def test_dashboard_cache_returns_same_object_until_data_changes(db_session=None):
    from app.database import SessionLocal
    from app.services import dashboard as dash
    from app.services.snapshot import PlayerFilters

    with SessionLocal() as db:
        a = dash.dashboard(db, PlayerFilters())
        assert dash.dashboard(db, PlayerFilters()) is a
        dash.clear_cache()
        assert dash.dashboard(db, PlayerFilters()) is not a
