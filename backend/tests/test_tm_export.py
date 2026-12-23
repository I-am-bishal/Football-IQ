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
    assert "image_url" not in players[0]
    unmapped = [p for p in players if p["source_player_id"] == "5"][0]
    assert unmapped["league_country"] == "Unmapped"       # never "Unknown": that is an importer null token


def test_future_current_value_date_is_refused(files):
    with pytest.raises(tm_export.ConversionError):
        tm_export.convert(files / "p.csv", files / "t.csv", files / "out", date(2027, 1, 1), today=date(2026, 12, 23))


def test_missing_columns_are_reported(tmp_path):
    _write(tmp_path / "p.csv", ["player_id"], [["1"]])
    _write(tmp_path / "t.csv", ["player_id"], [["1"]])
    with pytest.raises(tm_export.ConversionError, match="missing column"):
        tm_export.convert(tmp_path / "p.csv", tmp_path / "t.csv", tmp_path / "o", date(2026, 1, 1), today=date(2026, 2, 1))
