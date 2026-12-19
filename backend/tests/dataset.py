"""Small hand-built dataset with exactly known answers, so tests assert real numbers (not 'something came back').

Layout
  Leagues  : Alpha League (England) -> Alpha FC, Beta United ; Beta League (Spain) -> Gamma CF, Delta Atlético
  Seasons  : 2024/25, 2025/26
  Players  : ana (FWD, 24), bruno (FWD, 20), carl (MID, 27), dani (DEF, 34), edgar (MID, 22, accented name),
             fiona (GK, 29), gus (DEF, 21), plus 12 filler forwards that make a 14-strong FWD peer group in 2025/26.

Recorded values (EUR) and the 12-month change they imply:
  ana    40M (2026-06-01) vs 20M (2025-06-01)  -> +100%
  bruno  10M (2026-06-01) vs  4M (2025-05-20)  -> +150%   (12 days off the 12-month mark: within tolerance)
  carl   12M              vs 15M               -> -20%
  dani   1.5M             vs 1.4M 200 days ago -> null    (outside the 100-day tolerance)
  edgar  6M               vs 6M                -> 0%
  fiona  3M, single valuation                  -> null
  gus    2M               vs 1.6M (59 days off)-> +25%
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.core.text import normalize_text
from app.models import Club, DataSource, League, MarketValuation, Player, PlayerStatistic, Season

M = 1_000_000
LABEL = "HISTORICAL_DATASET"


def dob_for_age(age: int) -> date:
    """A date of birth that gives exactly `age` today and keeps doing so for ~8 months."""
    today = date.today()
    return date(today.year - age, today.month, min(today.day, 28)) - timedelta(days=120)


@dataclass
class Ids:
    players: dict[str, int] = field(default_factory=dict)
    fillers: list[int] = field(default_factory=list)
    clubs: dict[str, int] = field(default_factory=dict)
    leagues: dict[str, int] = field(default_factory=dict)
    seasons: dict[str, int] = field(default_factory=dict)

    def __getitem__(self, key: str) -> int:
        return self.players[key]


def _stat(player_id, season_id, club_id, *, minutes, app, g, a, xg, xa, kp, pp, tk, ic, comp="League") -> PlayerStatistic:
    return PlayerStatistic(
        player_id=player_id, season_id=season_id, club_id=club_id, competition=comp, appearances=app, minutes=minutes,
        goals=g, assists=a, xg=xg, xa=xa, key_passes=kp, pass_pct=pp, tackles=tk, interceptions=ic, data_label=LABEL,
    )


def load(db: Session) -> Ids:
    ids = Ids()
    src = DataSource(name="Test fixture", data_label=LABEL)
    db.add(src)
    db.flush()

    for name, country in (("Alpha League", "England"), ("Beta League", "Spain")):
        lg = League(name=name, country=country, tier=1)
        db.add(lg)
        db.flush()
        ids.leagues[name] = lg.id
    for name, league in (("Alpha FC", "Alpha League"), ("Beta United", "Alpha League"), ("Gamma CF", "Beta League"), ("Delta Atlético", "Beta League")):
        c = Club(name=name, name_search=normalize_text(name), league_id=ids.leagues[league])
        db.add(c)
        db.flush()
        ids.clubs[name] = c.id
    for label, y in (("2024/25", 2024), ("2025/26", 2025)):
        s = Season(label=label, start_date=date(y, 7, 1), end_date=date(y + 1, 6, 30))
        db.add(s)
        db.flush()
        ids.seasons[label] = s.id

    def add_player(key, name, group, position, age, club, nationality, vals, foot="Right") -> int:
        p = Player(
            name=name, name_search=normalize_text(name), dob=dob_for_age(age), nationality=nationality, position=position,
            position_group=group, foot=foot, height_cm=180, current_club_id=ids.clubs[club], source_id=src.id, data_label=LABEL,
            contract_expires=date(2028, 6, 30),
        )
        db.add(p)
        db.flush()
        for d, v in vals:
            db.add(MarketValuation(player_id=p.id, valuation_date=date.fromisoformat(d), value_eur=int(round(v * M)), club_id=p.current_club_id, source_id=src.id, data_label=LABEL))
        if key:
            ids.players[key] = p.id
        return p.id

    ana = add_player("ana", "Ana Striker", "FWD", "Centre-Forward", 24, "Alpha FC", "England", [("2024-06-01", 10), ("2025-06-01", 20), ("2026-06-01", 40)])
    bruno = add_player("bruno", "Bruno Wing", "FWD", "Left Winger", 20, "Beta United", "Spain", [("2025-05-20", 4), ("2026-06-01", 10)])
    carl = add_player("carl", "Carl Mid", "MID", "Central Midfield", 27, "Alpha FC", "England", [("2025-06-01", 15), ("2026-06-01", 12)])
    dani = add_player("dani", "Dani Old", "DEF", "Centre-Back", 34, "Gamma CF", "Spain", [("2025-11-13", 1.4), ("2026-06-01", 1.5)])
    edgar = add_player("edgar", "Édgar Ñúñez", "MID", "Defensive Midfield", 22, "Gamma CF", "Ecuador", [("2025-06-01", 6), ("2026-06-01", 6)])
    fiona = add_player("fiona", "Fiona Keeper", "GK", "Goalkeeper", 29, "Delta Atlético", "England", [("2026-03-01", 3)])
    gus = add_player("gus", "Gus Back", "DEF", "Left-Back", 21, "Delta Atlético", "Spain", [("2025-07-30", 1.6), ("2026-06-01", 2)], foot="Left")
    for i in range(12):
        ids.fillers.append(add_player(None, f"Filler Fwd {i:02d}", "FWD", "Centre-Forward", 25, "Beta United", "Brazil", [("2026-05-01", 1 + i * 0.1)]))

    s24, s25 = ids.seasons["2024/25"], ids.seasons["2025/26"]
    c = ids.clubs
    db.add_all(
        [
            _stat(ana, s24, c["Alpha FC"], minutes=2000, app=25, g=10, a=4, xg=9.0, xa=3.0, kp=30, pp=72.0, tk=12, ic=6),
            _stat(ana, s25, c["Alpha FC"], minutes=2700, app=30, g=18, a=5, xg=16.0, xa=4.0, kp=40, pp=74.0, tk=15, ic=8),
            _stat(bruno, s25, c["Beta United"], minutes=900, app=14, g=3, a=1, xg=2.5, xa=1.0, kp=15, pp=70.0, tk=5, ic=2),
            _stat(carl, s25, c["Alpha FC"], minutes=400, app=8, g=0, a=2, xg=0.3, xa=1.0, kp=10, pp=85.0, tk=8, ic=4),
            # Dani: the source has no event data, so every optional statistic is unknown (never zero).
            _stat(dani, s24, c["Gamma CF"], minutes=1800, app=22, g=0, a=1, xg=None, xa=None, kp=None, pp=None, tk=None, ic=None),
            # Édgar moved mid-season: two rows in 2024/25. The second has no xG, so the season total must be unknown.
            _stat(edgar, s24, c["Gamma CF"], minutes=1000, app=12, g=4, a=1, xg=3.0, xa=1.0, kp=10, pp=80.0, tk=20, ic=10),
            _stat(edgar, s24, c["Alpha FC"], minutes=500, app=8, g=1, a=0, xg=None, xa=0.5, kp=5, pp=70.0, tk=9, ic=4, comp="Cup"),
            _stat(fiona, s25, c["Delta Atlético"], minutes=3000, app=33, g=0, a=0, xg=None, xa=None, kp=None, pp=66.0, tk=None, ic=None),
        ]
    )
    for i, fid in enumerate(ids.fillers):
        db.add(_stat(fid, s25, c["Beta United"], minutes=1800, app=20, g=i, a=2, xg=i + 1.0, xa=2.0, kp=20, pp=70 + i * 0.5, tk=10, ic=5))
    db.commit()
    return ids
