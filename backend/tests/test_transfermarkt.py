"""Converter logic on a tiny fixture in the ASSUMED dcaribou schema. This does NOT prove compatibility with the real files."""

from __future__ import annotations

import pytest

from app.ingestion.pipeline import SourceMeta, run_ingest
from app.ingestion.transfermarkt import ConversionError, convert


def write(p, name, text):
    (p / name).write_text(text)


@pytest.fixture
def raw(tmp_path):
    d = tmp_path / "raw"; d.mkdir()
    write(d, "competitions.csv", "competition_id,name,country_name\nGB1,premier-league,England\nXX9,other-league,Nowhere\n")
    write(d, "clubs.csv", "club_id,name,domestic_competition_id\n1,Club A,GB1\n2,Club Z,XX9\n")
    write(d, "players.csv",
          "player_id,name,date_of_birth,country_of_citizenship,sub_position,foot,height_in_cm,contract_expiration_date,current_club_id\n"
          "10,Test Forward,2000-05-01 00:00:00,Spain,Centre-Forward,right,180,2027-06-30 00:00:00,1\n"
          "11,Other League Guy,1999-01-01 00:00:00,Spain,Goalkeeper,left,190,,2\n"
          "12,No Dob,,Spain,Goalkeeper,left,190,,1\n")
    write(d, "player_valuations.csv", "player_id,date,market_value_in_eur,current_club_id\n10,2022-03-01,5000000.0,1\n10,2023-03-01,8000000.0,1\n11,2023-03-01,1000000,2\n")
    write(d, "appearances.csv",
          "player_id,date,player_club_id,competition_id,goals,assists,minutes_played\n"
          "10,2022-08-15,1,GB1,1,0,90\n10,2022-09-01,1,GB1,0,1,60\n10,2023-02-01,1,GB1,2,0,90\n10,2023-08-20,1,GB1,0,0,45\n")
    return d


def test_convert_and_import(raw, tmp_path, db):
    out = tmp_path / "out"
    n = convert(raw, out)
    assert n == {"players": 1, "valuations": 2, "statistics": 2}  # other-league and no-DOB players dropped
    files = {k: (out / f"{k}.csv").open("rb") for k in ("clubs", "players", "valuations", "statistics")}
    r = run_ingest(db, files, SourceMeta(name="TM fixture", label="HISTORICAL_DATASET"))
    assert r.status == "completed" and r.rows_rejected == 0
    stats = (out / "statistics.csv").read_text().splitlines()
    assert any("2022/23,Club A,premier-league,3,240,3,1" in s for s in stats)   # July boundary: Aug 2022 + Feb 2023 = one season
    assert any("2023/24" in s and ",1,45,0,0" in s for s in stats)


def test_missing_column_fails_loudly(raw, tmp_path):
    write(raw, "clubs.csv", "club_id,name\n1,Club A\n")
    with pytest.raises(ConversionError, match="domestic_competition_id"):
        convert(raw, tmp_path / "out")
