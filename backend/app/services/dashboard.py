"""Executive dashboard aggregates, computed in SQL over the filtered player set."""

from __future__ import annotations

import math
import time

from sqlalchemy import Date, DateTime, String, and_, case, cast, distinct, func, select, true
from sqlalchemy.orm import Session

from app.models import League, MarketValuation, Player
from app.models.base import DataLabel
from app.schemas.football import (
    AgeValuePoint,
    DashboardOut,
    DistributionBucket,
    Kpis,
    LeagueValue,
    PositionValue,
    TrendPoint,
)
from app.services.players import POSITION_LABELS, meta, overall_label
from app.services.snapshot import PlayerFilters, PlayerReadModel, to_player_out

# Recorded-value brackets: (label, exclusive upper bound in EUR).
BUCKETS: list[tuple[str, float]] = [
    ("<€1M", 1e6),
    ("€1–5M", 5e6),
    ("€5–10M", 10e6),
    ("€10–25M", 25e6),
    ("€25–50M", 50e6),
    ("€50–100M", 100e6),
    ("€100M+", math.inf),
]
LIST_SIZE = 6
MOVER_MIN_VALUE = 1_000_000  # ignore tiny valuations: +100% on €50k is noise, not news
YOUNG_MAX_AGE = 21
SCATTER_LIMIT = 3000


_CACHE: dict[tuple, tuple[float, DashboardOut]] = {}
CACHE_TTL_SECONDS = 120
CACHE_MAX_ENTRIES = 64


def clear_cache() -> None:
    _CACHE.clear()


def dashboard(db: Session, f: PlayerFilters) -> DashboardOut:
    """Cached briefly: the summary scans every player's latest valuation (about 12 queries). The key includes the newest valuation and
    ingestion-run ids, so new data shows up at once; the TTL only bounds staleness of age-derived numbers."""
    version = (db.scalar(select(func.max(MarketValuation.id))), db.scalar(select(func.count(MarketValuation.id))))
    key = (repr(f), version)
    hit = _CACHE.get(key)
    now = time.monotonic()
    if hit and now - hit[0] < CACHE_TTL_SECONDS:
        return hit[1]
    out = _compute_dashboard(db, f)
    if len(_CACHE) >= CACHE_MAX_ENTRIES:
        _CACHE.clear()
    _CACHE[key] = (now, out)
    return out


def _compute_dashboard(db: Session, f: PlayerFilters) -> DashboardOut:
    rm = PlayerReadModel()
    where = and_(true(), *rm.conditions(f))
    value = rm.snap.c.current_value

    # KPIs
    n, leagues, avg, median, latest = db.execute(
        select(
            func.count(),
            func.count(distinct(League.id)),
            func.avg(value),
            func.percentile_cont(0.5).within_group(value),
            func.max(rm.snap.c.valuation_date),
        )
        .select_from(rm.source)
        .where(where)
    ).one()

    # Provenance label for exactly the players on screen.
    counts = dict(db.execute(select(Player.data_label, func.count()).select_from(rm.source).where(where).group_by(Player.data_label)).all())
    label: DataLabel = overall_label(counts) if counts else overall_label(meta(db).labels)

    def top(extra: list, order: list, limit: int = LIST_SIZE):
        stmt = rm.players(f).order_by(*order, Player.id).limit(limit)
        for cond in extra:
            stmt = stmt.where(cond)
        return [to_player_out(r) for r in db.execute(stmt).all()]

    change = rm.snap.c.change12m
    movers = [value >= MOVER_MIN_VALUE, change.is_not(None)]
    young = [*movers, rm.age.element <= YOUNG_MAX_AGE]

    # Value distribution
    bucket_idx = case(*[(value < edge, i) for i, (_, edge) in enumerate(BUCKETS[:-1])], else_=len(BUCKETS) - 1)
    bucket_counts = dict(db.execute(select(bucket_idx, func.count()).select_from(rm.source).where(where).group_by(bucket_idx)).all())

    # League and position averages
    league_rows = db.execute(
        select(League.name, func.avg(value), func.sum(value), func.count())
        .select_from(rm.source)
        .where(where)
        .group_by(League.name)
        .order_by(League.name)
    ).all()
    pos_rows = db.execute(
        select(Player.position_group, func.avg(value), func.count()).select_from(rm.source).where(where).group_by(Player.position_group)
    ).all()

    # Age vs value scatter (deterministic sample if the selection is huge)
    scatter = db.execute(
        select(Player.id, Player.name, rm.age, value, Player.position_group)
        .select_from(rm.source)
        .where(where)
        .order_by(func.md5(cast(Player.id, String)))
        .limit(SCATTER_LIMIT)
    ).all()

    # Trend: mean of all recorded valuations per calendar quarter for the selected players.
    ids = select(Player.id).select_from(rm.source).where(where)
    quarter = cast(func.date_trunc("quarter", cast(MarketValuation.valuation_date, DateTime)), Date)
    trend_rows = db.execute(
        select(quarter, func.avg(MarketValuation.value_eur))
        .where(MarketValuation.player_id.in_(ids))
        .group_by(quarter)
        .order_by(quarter)
    ).all()

    return DashboardOut(
        data_label=label,
        updated_at=latest,
        kpis=Kpis(players=n, leagues=leagues, avg_value=float(avg or 0), median_value=float(median or 0)),
        most_valuable=top([], [value.desc()]),
        risers=top(movers, [change.desc()]),
        fallers=top(movers, [change.asc()]),
        young_talents=top(young, [change.desc()]),
        recently_updated=top([], [rm.snap.c.valuation_date.desc()]),
        distribution=[DistributionBucket(label=lbl, count=int(bucket_counts.get(i, 0))) for i, (lbl, _) in enumerate(BUCKETS)],
        age_value=[AgeValuePoint(id=i, name=nm, age=a, value=v, group=g) for i, nm, a, v, g in scatter],
        league_value=[LeagueValue(league=nm, avg_value=float(a), total_value=int(t), players=c) for nm, a, t, c in league_rows],
        position_value=[PositionValue(position=POSITION_LABELS[g], avg_value=float(a), players=c) for g, a, c in pos_rows],
        trend=[TrendPoint(date=d, avg_value=float(a)) for d, a in trend_rows],
    )
