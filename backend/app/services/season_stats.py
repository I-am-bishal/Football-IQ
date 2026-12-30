"""Collapse raw player_statistics rows (one per club/competition) into one row per player-season.

Missing-data rule: a statistic is only reported for a season if EVERY contributing row has it.
Summing the rows that happen to have xG while ignoring those that don't would silently understate
the total, so we report "unknown" (None) instead. None is never turned into zero.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Club, Player, PlayerStatistic, Season
from app.schemas.football import SeasonStatOut

_OPTIONAL_SUMS = ("xg", "xa", "key_passes", "tackles", "interceptions")

# (key, label) in radar order. Keys match the frontend's RADAR_METRICS.
METRICS: list[tuple[str, str]] = [
    ("goals90", "Goals"),
    ("assists90", "Assists"),
    ("xg90", "xG"),
    ("xa90", "xA"),
    ("keyPasses90", "Key passes"),
    ("passPct", "Pass %"),
    ("tackles90", "Tackles"),
    ("interceptions90", "Interceptions"),
]

MIN_MINUTES_FOR_PEER_GROUP = 900  # players below this are not used as the percentile reference
MIN_PEER_GROUP_SIZE = 10  # smaller reference groups give meaningless percentiles


@dataclass
class SeasonTotals:
    season: str
    club: str
    appearances: int
    minutes: int
    goals: int
    assists: int
    xg: float | None
    xa: float | None
    key_passes: int | None
    pass_pct: float | None
    tackles: int | None
    interceptions: int | None

    def to_out(self) -> SeasonStatOut:
        return SeasonStatOut(
            season=self.season,
            club=self.club,
            appearances=self.appearances,
            minutes=self.minutes,
            goals=self.goals,
            assists=self.assists,
            xg=None if self.xg is None else round(self.xg, 2),
            xa=None if self.xa is None else round(self.xa, 2),
            key_passes=self.key_passes,
            pass_pct=None if self.pass_pct is None else round(self.pass_pct, 1),
            tackles=self.tackles,
            interceptions=self.interceptions,
        )


def _sum_all_or_none(values: Sequence[Any]) -> Any:
    return None if any(v is None for v in values) else sum(values)


def aggregate_season(season: str, rows: Sequence[dict[str, Any]]) -> SeasonTotals:
    """`rows`: raw stat rows (dicts) for one player in one season. Each includes a 'club' name."""
    minutes = sum(r["minutes"] for r in rows)
    clubs: dict[str, int] = defaultdict(int)
    for r in rows:
        clubs[r["club"]] += r["minutes"]
    club = " / ".join(name for name, _ in sorted(clubs.items(), key=lambda kv: (-kv[1], kv[0])))

    pass_values = [r["pass_pct"] for r in rows]
    if any(v is None for v in pass_values) or minutes <= 0:
        pass_pct = None
    elif len(rows) == 1:
        pass_pct = rows[0]["pass_pct"]  # exact: avoids float noise turning equal values into unequal ones
    else:  # minutes-weighted: passes attempted aren't stored, minutes are the best available weight
        pass_pct = round(sum(r["pass_pct"] * r["minutes"] for r in rows) / minutes, 6)

    optional = {k: _sum_all_or_none([r[k] for r in rows]) for k in _OPTIONAL_SUMS}
    return SeasonTotals(
        season=season,
        club=club,
        appearances=sum(r["appearances"] for r in rows),
        minutes=minutes,
        goals=sum(r["goals"] for r in rows),
        assists=sum(r["assists"] for r in rows),
        pass_pct=pass_pct,
        **optional,
    )


def _group_rows(rows: Iterable[Any]) -> dict[tuple[int, str], list[dict[str, Any]]]:
    grouped: dict[tuple[int, str], list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        m = dict(r._mapping)
        grouped[(m["player_id"], m["season"])].append(m)
    return grouped


_STAT_COLUMNS = (
    PlayerStatistic.player_id,
    Season.label.label("season"),
    func.coalesce(Club.name, PlayerStatistic.club_name).label("club"),  # untracked clubs are stored by name only
    PlayerStatistic.appearances,
    PlayerStatistic.minutes,
    PlayerStatistic.goals,
    PlayerStatistic.assists,
    PlayerStatistic.xg,
    PlayerStatistic.xa,
    PlayerStatistic.key_passes,
    PlayerStatistic.pass_pct,
    PlayerStatistic.tackles,
    PlayerStatistic.interceptions,
)


def player_seasons(db: Session, player_id: int) -> list[SeasonTotals]:
    """All seasons for a player, newest first."""
    rows = db.execute(
        select(*_STAT_COLUMNS)
        .join(Season, Season.id == PlayerStatistic.season_id)
        .outerjoin(Club, Club.id == PlayerStatistic.club_id)
        .where(PlayerStatistic.player_id == player_id)
    ).all()
    totals = [aggregate_season(season, group) for (_, season), group in _group_rows(rows).items()]
    return sorted(totals, key=lambda t: t.season, reverse=True)


def peer_group_totals(db: Session, season_id: int, position_group: str) -> list[SeasonTotals]:
    """Season totals of every player in a position group with enough minutes to be a fair reference."""
    rows = db.execute(
        select(*_STAT_COLUMNS)
        .join(Season, Season.id == PlayerStatistic.season_id)
        .outerjoin(Club, Club.id == PlayerStatistic.club_id)
        .join(Player, Player.id == PlayerStatistic.player_id)
        .where(PlayerStatistic.season_id == season_id, Player.position_group == position_group)
    ).all()
    totals = [aggregate_season(season, group) for (_, season), group in _group_rows(rows).items()]
    return [t for t in totals if t.minutes >= MIN_MINUTES_FOR_PEER_GROUP]


def per90(total: float | int | None, minutes: int) -> float | None:
    # Rounded to 9 d.p. so mathematically equal rates (10/900 vs 20/1800) are exactly equal floats;
    # otherwise float noise would break ties in percentile ranks.
    return None if total is None or minutes <= 0 else round(total / minutes * 90, 9)


def metric_value(t: SeasonTotals, key: str) -> float | None:
    match key:
        case "goals90":
            return per90(t.goals, t.minutes)
        case "assists90":
            return per90(t.assists, t.minutes)
        case "xg90":
            return per90(t.xg, t.minutes)
        case "xa90":
            return per90(t.xa, t.minutes)
        case "keyPasses90":
            return per90(t.key_passes, t.minutes)
        case "passPct":
            return t.pass_pct
        case "tackles90":
            return per90(t.tackles, t.minutes)
        case "interceptions90":
            return per90(t.interceptions, t.minutes)
    return None


def percentile_rank(sorted_values: Sequence[float], value: float) -> int | None:
    """Mid-rank percentile (0-100) of `value` within a sorted reference sample; None if the sample is too small."""
    if len(sorted_values) < MIN_PEER_GROUP_SIZE:
        return None
    less = sum(1 for x in sorted_values if x < value)
    equal = sum(1 for x in sorted_values if x == value)
    return math.floor((less + equal / 2) / len(sorted_values) * 100 + 0.5)
