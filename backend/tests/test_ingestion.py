"""Ingestion pipeline: validation, rejection reasons, dedupe, idempotency, dry-run, label rules."""

from __future__ import annotations

import io

import pytest
from sqlalchemy import func, select

from app.ingestion.pipeline import SourceMeta, run_ingest
from app.models import DataSource, MarketValuation, Player, PlayerStatistic

PLAYERS = (
    "source_player_id,name,date_of_birth,nationality,position,club_name,league_name,league_country,height_cm,foot\n"
    "1,Alpha Forward,2000-05-01,Spain,Centre-Forward,Club A,League X,Spain,180,right\n"
    "2,Beta Mid,1998-02-03,France,Central Midfield,Club A,League X,Spain,175,left\n"
    "3,Gamma Keeper,1995-09-09,Brazil,Goalkeeper,Club B,League X,Spain,NA,\n"
)
VALUATIONS = (
    "source_player_id,valuation_date,value_eur\n"
    "1,2022-01-01,10000000\n"
    "1,2023-01-01,15000000\n"
    "2,2023-01-01,5000000\n"
)
STATS = (
    "source_player_id,season,club_name,competition,appearances,minutes,goals,assists,xg\n"
    "1,2021/22,Club A,League X,30,2500,12,5,9.5\n"
    "2,2021/22,Club A,League X,28,2400,3,6,NA\n"
)


def f(text: str) -> io.BytesIO:
    return io.BytesIO(text.encode())


def meta(label: str = "HISTORICAL_DATASET", name: str = "Test source") -> SourceMeta:
    return SourceMeta(name=name, label=label)


def counts(db):
    return {
        "players": db.scalar(select(func.count()).select_from(Player)),
        "vals": db.scalar(select(func.count()).select_from(MarketValuation)),
        "stats": db.scalar(select(func.count()).select_from(PlayerStatistic)),
    }


def full(db, **kw):
    return run_ingest(db, {"players": f(PLAYERS), "valuations": f(VALUATIONS), "statistics": f(STATS)}, meta(), **kw)


def test_happy_path_counts_and_nulls(db):
    r = full(db)
    assert r.status == "completed" and r.rows_rejected == 0
    assert counts(db) == {"players": 3, "vals": 3, "stats": 2}
    # Unknown stays NULL, never zero
    keeper = db.scalar(select(Player).where(Player.source_player_id == "3"))
    assert keeper.height_cm is None and keeper.foot is None
    xa_missing = db.scalar(select(PlayerStatistic).join(Player).where(Player.source_player_id == "2"))
    assert xa_missing.xg is None
    assert r.created["players"] == 3 and r.created["valuations"] == 3 and r.created["statistics"] == 2


def test_reimport_is_idempotent(db):
    full(db)
    r = full(db)
    assert counts(db) == {"players": 3, "vals": 3, "stats": 2}
    assert r.created["players"] == 0 and r.updated["players"] == 3
    assert r.created["valuations"] == 0 and r.updated["valuations"] == 3


def test_dry_run_changes_nothing_but_reports(db):
    r = full(db, dry_run=True)
    assert r.status == "dry_run" and r.rows_ok > 0
    assert counts(db) == {"players": 0, "vals": 0, "stats": 0}
    assert db.scalar(select(func.count()).select_from(DataSource)) == 0


def test_label_is_restricted(db):
    with pytest.raises(ValueError):
        run_ingest(db, {"players": f(PLAYERS)}, meta(label="AI_ESTIMATE"))


def test_missing_required_column_rejects_whole_file(db):
    bad = PLAYERS.replace("nationality,", "")
    r = run_ingest(db, {"players": f(bad)}, meta())
    assert r.status == "rejected" and "nationality" in (r.error or "")
    assert counts(db)["players"] == 0


def test_non_utf8_rejected(db):
    r = run_ingest(db, {"players": io.BytesIO(b"source_player_id,name\n\xff\xfe\x00")}, meta())
    assert r.status == "rejected"


def test_bad_rows_rejected_with_reasons(db):
    bad = PLAYERS + (
        "4,Future Kid,2099-01-01,Spain,Goalkeeper,Club B,League X,Spain,,\n"       # dob in the future
        "5,No Pos,2000-01-01,Spain,Striker-ish,Club B,League X,Spain,,\n"          # unknown position
        "6,Tall Guy,2000-01-01,Spain,Goalkeeper,Club B,League X,Spain,999,\n"      # height out of range: row kept, height dropped (optional field)
        "1,Dup Id,2001-01-01,Spain,Goalkeeper,Club B,League X,Spain,,\n"           # duplicate id
        "7,Alpha Forward,2000-05-01,Spain,Centre-Forward,Club A,League X,Spain,,\n"  # same name+dob
        "8,Bad Date,01/02/2000,Spain,Goalkeeper,Club B,League X,Spain,,\n"         # non-ISO date
    )
    r = run_ingest(db, {"players": f(bad)}, meta())
    assert r.status == "completed"
    assert r.files["players"].rows_ok == 4 and r.files["players"].rows_rejected == 5
    assert counts(db)["players"] == 4
    assert db.scalar(select(Player.height_cm).where(Player.source_player_id == "6")) is None
    reasons = " | ".join(x["reason"] for x in r.rejects_sample)
    assert "duplicate source_player_id" in reasons and "possible duplicate" in reasons


def test_valuations_validation(db):
    vals = VALUATIONS + (
        "99,2023-01-01,1000000\n"        # unknown player
        "1,2023-01-01,15000000\n"        # identical duplicate -> collapsed
        "1,2023-01-01,16000000\n"        # conflicting duplicate -> rejected
        "1,2024-01-01,-5\n"              # negative
        "1,2024-01-01,9999999999999\n"   # absurd
        "1,2099-01-01,1000000\n"         # future
        "2,1990-01-01,1000000\n"         # before the player was 14
    )
    r = run_ingest(db, {"players": f(PLAYERS), "valuations": f(vals)}, meta())
    v = r.files["valuations"]
    assert v.rows_rejected == 6 and v.duplicates_identical == 1
    assert counts(db)["vals"] == 3


def test_statistics_validation(db):
    stats = STATS + (
        "1,2021-22,Club A,League X,10,900,1,1,\n"        # bad season format
        "1,2020/21,Club A,League X,10,100,1,1,\n"        # minutes per appearance implausibly low is OK; goals fine
        "1,2019/20,Club A,League X,5,99999,1,1,\n"       # minutes absurd
        "1,2018/19,Club A,League X,5,400,-1,1,\n"        # negative goals
        "1,2017/18,Club A,League X,5,400,1,1,-3\n"       # negative xg
    )
    r = run_ingest(db, {"players": f(PLAYERS), "statistics": f(stats)}, meta())
    assert r.files["statistics"].rows_rejected == 4
    assert counts(db)["stats"] == 3


def test_images_dropped_unless_licensed(db):
    p = PLAYERS.replace("height_cm,foot", "height_cm,foot,image_url").replace(",right\n", ",right,https://x.test/a.jpg\n", 1)
    run_ingest(db, {"players": f(p)}, meta())
    assert db.scalar(select(Player.image_url).where(Player.source_player_id == "1")) is None
    m = meta(); m.images_licensed = True
    run_ingest(db, {"players": f(p)}, m)
    assert db.scalar(select(Player.image_url).where(Player.source_player_id == "1")) == "https://x.test/a.jpg"


def test_cross_source_duplicate_rejected(db):
    run_ingest(db, {"players": f(PLAYERS)}, meta(name="Source one"))
    r = run_ingest(db, {"players": f(PLAYERS)}, meta(name="Source two"))
    assert r.files["players"].rows_ok == 0 and r.files["players"].rows_rejected == 3
    assert counts(db)["players"] == 3


def test_valuations_can_be_imported_alone_for_known_source(db):
    run_ingest(db, {"players": f(PLAYERS)}, meta())
    r = run_ingest(db, {"valuations": f(VALUATIONS)}, meta())
    assert r.status == "completed" and counts(db)["vals"] == 3


def test_audit_row_and_label_stored(db):
    r = full(db)
    from app.models import IngestionRun

    run = db.get(IngestionRun, r.run_id)
    assert run.status == "completed" and run.rows_in == r.rows_in
    assert db.scalar(select(Player.data_label).limit(1)) == "HISTORICAL_DATASET"
