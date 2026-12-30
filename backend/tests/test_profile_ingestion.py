"""Transfers, achievements and the extra statistic columns: validation, honesty rules and idempotency."""

from __future__ import annotations

import io

from sqlalchemy import func, select

from app.ingestion.pipeline import SourceMeta, run_ingest
from app.models import Player, PlayerAchievement, PlayerStatistic, Transfer

PLAYERS = (
    "source_player_id,name,date_of_birth,nationality,position,club_name,league_name,league_country,full_name,nickname,shirt_number\n"
    "1,Alpha Forward,2000-05-01,Spain,Centre-Forward,Club A,League X,Spain,Alpha Q Forward,Alfi,9\n"
    "2,Beta Mid,1998-02-03,France,Central Midfield,Club A,League X,Spain,,,123\n"
)


def f(t: str) -> io.BytesIO:
    return io.BytesIO(t.encode())


def run(db, **files):
    return run_ingest(db, {"players": f(PLAYERS), **{k: f(v) for k, v in files.items()}}, SourceMeta(name="Test src", label="HISTORICAL_DATASET"))


def test_player_profile_fields_and_bad_shirt_number(db):
    rep = run(db)
    assert rep.status == "completed"
    a, b = db.scalars(select(Player).order_by(Player.id)).all()
    assert (a.full_name, a.nickname, a.shirt_number) == ("Alpha Q Forward", "Alfi", 9)
    assert (b.full_name, b.nickname, b.shirt_number) == (None, None, None)  # 123 is not a shirt number: dropped with a warning, never guessed


def test_transfers_validation_and_idempotency(db):
    T = ("source_player_id,transfer_date,from_club_name,to_club_name,fee_eur\n"
         "1,2011-07-01,Home Academy,Old FC,\n"      # an academy move at age 11 is real history
         "1,2020-07-01,Old FC,Club A,5000000\n"
         "1,2020-07-01,Old FC,Club A,5000000\n"      # identical duplicate
         "1,2003-01-01,Cradle,Nursery,\n"           # before age 6: a date error
         "1,2021-07-01,Club A,Club B,\n"            # fee unknown stays NULL
         "1,2999-01-01,Club A,Club C,1\n"           # future
         "1,2021-07-01,,,\n"                         # no clubs at all
         "9,2021-07-01,X,Y,1\n")                     # unknown player
    rep = run(db, transfers=T)
    assert rep.created["transfers"] == 3
    assert rep.reject_reasons and sum(rep.reject_reasons.values()) == 4
    fees = {t.to_club_name: t.fee_eur for t in db.scalars(select(Transfer))}
    assert fees == {"Old FC": None, "Club A": 5000000, "Club B": None}
    # club A is a tracked club so it links; untracked names stay text only
    assert db.scalar(select(Transfer.to_club_id).where(Transfer.to_club_name == "Club A")) is not None
    assert db.scalar(select(Transfer.from_club_id).where(Transfer.from_club_name == "Old FC")) is None
    rep2 = run(db, transfers=T)
    assert rep2.created["transfers"] == 0 and db.scalar(select(func.count()).select_from(Transfer)) == 3


def test_achievements_require_a_source_date_and_a_known_category(db):
    A = ("source_player_id,category,title,as_of,season,team,count,reference_url\n"
         "1,league_title,Premier League,2025-06-01,2023/24,Club A,1,https://example.org/x\n"
         "1,ballon_dor,Ballon d'Or,2025-06-01,,,1,\n"
         "1,league_title,Cup of Invention,,2023/24,Club A,1,\n"          # no as_of: rejected, never defaulted to today
         "1,fantasy_cup,Fantasy,2025-06-01,,,1,\n"                       # unknown category
         "1,record,Most goals,2025-06-01,,,0,\n"                         # count must be >= 1
         "1,record,Most goals,2025-06-01,,,1,ftp://bad\n")               # bad URL dropped, row kept
    rep = run(db, achievements=A)
    assert rep.created["achievements"] == 3 and sum(rep.reject_reasons.values()) == 3
    rows = {a.title: a for a in db.scalars(select(PlayerAchievement))}
    assert rows["Premier League"].as_of.isoformat() == "2025-06-01" and rows["Most goals"].reference_url is None


def test_statistics_extras_unknown_stays_null_and_untracked_clubs_keep_their_name(db):
    S = ("source_player_id,season,club_name,competition,appearances,minutes,goals,assists,yellow_cards,red_cards,clean_sheets,rating,is_international\n"
         "1,2023/24,Club A,League X,30,2500,12,5,4,0,,7.1,false\n"
         "1,2022/23,Far Away FC,Other Cup,10,800,2,1,,,,,true\n"
         "1,2022/23,Far Away FC,Other Cup,10,800,2,1,,,,,true\n")      # identical duplicate collapses
    rep = run(db, statistics=S)
    assert rep.created["statistics"] == 2
    rows = {r.competition: r for r in db.scalars(select(PlayerStatistic))}
    a, b = rows["League X"], rows["Other Cup"]
    assert (a.yellow_cards, a.red_cards, a.clean_sheets, a.rating, a.club_name) == (4, 0, None, 7.1, None)
    assert (b.yellow_cards, b.club_id, b.club_name, b.is_international) == (None, None, "Far Away FC", True)
    rep2 = run(db, statistics=S)   # NULL club_id must still upsert, not duplicate
    assert rep2.created["statistics"] == 0 and db.scalar(select(func.count()).select_from(PlayerStatistic)) == 2
