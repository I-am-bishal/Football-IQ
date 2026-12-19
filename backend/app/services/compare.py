"""Player comparison: per-90 rates, position-group percentiles, consistency and value for money.

Fairness rules (mirrored in docs/SCORING_FORMULAS.md):
  * All players are compared over the SAME season.
  * Counting stats are converted to per-90 so playing time doesn't dominate.
  * Percentiles are measured against players in the same position group with 900+ minutes that season,
    so a centre-back is never ranked against strikers on goals.
  * Under 450 minutes the row is flagged `lowSample`, and value-for-money is withheld.
"""

from __future__ import annotations

import math
from collections import defaultdict

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Season
from app.schemas.football import CompareOut, CompareRowOut, RadarMetricOut
from app.services.players import get_players_by_ids
from app.services.season_stats import (
    METRICS,
    SeasonTotals,
    metric_value,
    peer_group_totals,
    percentile_rank,
    player_seasons,
)

LOW_SAMPLE_MINUTES = 450
CONSISTENCY_MIN_SEASONS = 2
MAX_PLAYERS = 4


def season_id(db: Session, label: str) -> int:
    sid = db.scalar(select(Season.id).where(Season.label == label))
    if sid is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Unknown season '{label}'.")
    return sid


def _consistency(seasons: list[SeasonTotals]) -> float | None:
    """Population std-dev of (goals + assists) per 90 across seasons with 450+ minutes. Lower = steadier."""
    xs = [(s.goals + s.assists) / s.minutes * 90 for s in seasons if s.minutes >= LOW_SAMPLE_MINUTES]
    if len(xs) < CONSISTENCY_MIN_SEASONS:
        return None
    mean = sum(xs) / len(xs)
    return math.sqrt(sum((x - mean) ** 2 for x in xs) / len(xs))


def compare(db: Session, ids: list[int], season: str) -> CompareOut:
    if not 1 <= len(ids) <= MAX_PLAYERS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Select between 1 and {MAX_PLAYERS} players.")
    if len(set(ids)) != len(ids):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Each player can only be selected once.")
    sid = season_id(db, season)

    players = get_players_by_ids(db, ids)
    missing = [i for i in ids if i not in players]
    if missing:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Player(s) not found: {', '.join(map(str, missing))}.")

    # One reference sample per position group, shared by every selected player in that group.
    reference: dict[str, dict[str, list[float]]] = {}
    for group in {p.position_group.value for p in players.values()}:
        sample: dict[str, list[float]] = defaultdict(list)
        for t in peer_group_totals(db, sid, group):
            for key, _ in METRICS:
                v = metric_value(t, key)
                if v is not None:
                    sample[key].append(v)
        reference[group] = {k: sorted(v) for k, v in sample.items()}

    rows: list[CompareRowOut] = []
    for pid in ids:
        player = players[pid]
        seasons = player_seasons(db, pid)
        this = next((s for s in seasons if s.season == season), None)
        p90: dict[str, float | None] = {}
        pct: dict[str, int | None] = {}
        for key, _ in METRICS:
            v = metric_value(this, key) if this else None
            p90[key] = None if v is None else round(v, 4)
            pct[key] = None if v is None else percentile_rank(reference[player.position_group.value].get(key, []), v)
        minutes = this.minutes if this else 0
        value_for_money = None
        if this and minutes >= LOW_SAMPLE_MINUTES and player.current_value > 0:
            contribution = (this.goals + this.assists) / minutes * 90
            value_for_money = contribution / (player.current_value / 1e6)
        consistency = _consistency(seasons)
        rows.append(
            CompareRowOut(
                player=player,
                season=season,
                minutes=minutes,
                low_sample=minutes < LOW_SAMPLE_MINUTES,
                stat=this.to_out() if this else None,
                per90=p90,
                percentile=pct,
                consistency=None if consistency is None else round(consistency, 4),
                value_for_money=None if value_for_money is None else round(value_for_money, 5),
            )
        )
    return CompareOut(season=season, metrics=[RadarMetricOut(key=k, label=lbl) for k, lbl in METRICS], rows=rows)
