"""Career, performance and achievements endpoints: honest about gaps, partial sums and sources."""

from __future__ import annotations

from datetime import date

from sqlalchemy import select

from app.models import DataSource, Player, PlayerAchievement, PlayerStatistic, Season, Transfer


def _pid(db) -> Player:
    return db.scalars(select(Player).order_by(Player.id).limit(1)).one()


def _season(db, label="2030/31") -> Season:
    s = db.scalar(select(Season).where(Season.label == label))
    if s is None:
        s = Season(label=label, start_date=date(2030, 7, 1), end_date=date(2031, 6, 30))
        db.add(s); db.flush()
    return s


def _stat(db, p, season, **kw):
    base = dict(player_id=p.id, season_id=season.id, club_id=p.current_club_id, competition="League", appearances=10, minutes=900, goals=3,
                assists=2, data_label="HISTORICAL_DATASET")
    db.add(PlayerStatistic(**{**base, **kw}))


def test_unknown_player_is_404_everywhere(client, ids):
    for part in ("career", "performance", "achievements"):
        assert client.get(f"/players/999999/{part}").status_code == 404


def test_empty_states_are_explicit_not_zero(client, ids, db):
    p = _pid(db)
    db.query(Transfer).delete(); db.query(PlayerStatistic).delete(); db.query(PlayerAchievement).delete(); db.commit()
    c = client.get(f"/players/{p.id}/career").json()
    assert c["available"] is False and c["transfers"] == [] and "No transfer history" in c["note"]
    perf = client.get(f"/players/{p.id}/performance").json()
    assert perf["available"] is False and perf["totals"] is None
    a = client.get(f"/players/{p.id}/achievements").json()
    assert a["available"] is False and all(c["count"] is None for c in a["categories"])


def test_career_timeline_previous_clubs_and_unknown_fee(client, ids, db):
    p = _pid(db)
    db.query(Transfer).delete()
    cur = db.scalar(select(Player.current_club_id).where(Player.id == p.id))
    for d, a, b, fee in ((date(2019, 7, 1), "Youth FC", "Old Club", 5_000_000), (date(2021, 7, 1), "Old Club", "Without Club", None), (date(2022, 1, 1), "Without Club", "Current", None)):
        db.add(Transfer(player_id=p.id, transfer_date=d, from_club_name=a, to_club_name=b, fee_eur=fee, data_label="HISTORICAL_DATASET"))
    db.commit()
    cname = client.get(f"/players/{p.id}").json()["club"]
    db.query(Transfer).filter(Transfer.to_club_name == "Current").update({"to_club_name": cname}); db.commit()
    j = client.get(f"/players/{p.id}/career").json()
    assert j["available"] and [t["date"] for t in j["transfers"]] == ["2019-07-01", "2021-07-01", "2022-01-01"]
    assert j["previousClubs"] == ["Youth FC", "Old Club"]          # current club and the 'Without Club' gap are not previous clubs
    assert j["transfers"][1]["feeEur"] is None and cur is not None


def test_performance_withholds_partial_sums_and_unflagged_international(client, ids, db):
    p = _pid(db)
    db.query(PlayerStatistic).delete()
    s1, s2 = _season(db, "2030/31"), _season(db, "2031/32")
    _stat(db, p, s1, yellow_cards=4, red_cards=0, rating=7.0)
    _stat(db, p, s2, yellow_cards=None, red_cards=1, goals=5, club_id=None, club_name="Far Away FC", competition="Cup")   # untracked club
    db.commit()
    j = client.get(f"/players/{p.id}/performance").json()
    t = j["totals"]
    assert (t["appearances"], t["goals"], t["assists"]) == (20, 8, 4)
    assert t["yellowCards"] is None                    # one season has no figure: a total would understate it
    assert t["redCards"] == 1
    assert t["internationalGoals"] is None             # nothing is flagged international: unknown, not zero
    assert t["averageRating"] == 7.0 and (t["ratedRows"], t["totalRows"]) == (1, 2)
    assert [s["season"] for s in j["bySeason"]] == ["2030/31", "2031/32"] and j["bySeason"][1]["yellowCards"] is None
    assert j["byCompetition"][0]["competition"] == "Cup" and j["firstSeason"] == "2030/31"
    # the existing season table must still show the untracked-club season
    clubs = {r["season"]: r["club"] for r in client.get(f"/players/{p.id}/stats").json()}
    assert clubs["2031/32"] == "Far Away FC"


def test_international_goals_only_when_flagged(client, ids, db):
    p = _pid(db)
    db.query(PlayerStatistic).delete()
    s = _season(db)
    _stat(db, p, s)
    _stat(db, p, s, competition="World Cup qualifiers", goals=4, club_id=None, club_name="National team", is_international=True)
    db.commit()
    assert client.get(f"/players/{p.id}/performance").json()["totals"]["internationalGoals"] == 4


def test_achievements_counts_sources_and_missing_categories(client, ids, db):
    p = _pid(db)
    db.query(PlayerAchievement).delete()
    src = DataSource(name="Trophy source", data_label="HISTORICAL_DATASET", url="https://example.org"); db.add(src); db.flush()
    for cat, title, season, n in (("league_title", "Premier League", "2022/23", 1), ("league_title", "La Liga", "2019/20", 2), ("ballon_dor", "Ballon d'Or", "", 1)):
        db.add(PlayerAchievement(player_id=p.id, category=cat, title=title, season=season, count=n, as_of=date(2026, 6, 1), source_id=src.id, data_label="HISTORICAL_DATASET"))
    db.commit()
    j = client.get(f"/players/{p.id}/achievements").json()
    cats = {c["category"]: c["count"] for c in j["categories"]}
    assert cats["league_title"] == 3 and cats["ballon_dor"] == 1
    assert cats["champions_league"] is None            # no record in the loaded sources: shown as unavailable, never as 0
    assert j["lastUpdated"] == "2026-06-01" and j["sources"][0]["name"] == "Trophy source"
    assert all(i["source"] == "Trophy source" and i["asOf"] == "2026-06-01" for i in j["items"])
    assert next(i for i in j["items"] if i["title"] == "Ballon d'Or")["season"] is None


def test_detail_and_list_expose_photo_and_identity_fields(client, ids, db, monkeypatch):
    from app.config import get_settings

    monkeypatch.setenv("PLAYER_IMAGES_ENABLED", "true"); get_settings.cache_clear()  # photos are off by default (see test_phase7)
    p = _pid(db)
    db.query(Player).filter(Player.id == p.id).update({"image_url": "https://example.org/p.jpg", "shirt_number": 7, "nickname": "Ace", "full_name": "Ace Full Name"})
    db.commit()
    d = client.get(f"/players/{p.id}").json()
    assert (d["imageUrl"], d["shirtNumber"], d["nickname"], d["fullName"]) == ("https://example.org/p.jpg", 7, "Ace", "Ace Full Name")
    assert d["dateOfBirth"] == p.dob.isoformat()
    first = client.get("/players?page_size=100").json()["items"]
    assert any(i["imageUrl"] == "https://example.org/p.jpg" for i in first) and any(i["imageUrl"] is None for i in first)
    monkeypatch.delenv("PLAYER_IMAGES_ENABLED"); get_settings.cache_clear()
