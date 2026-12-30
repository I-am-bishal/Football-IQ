"""Career, performance and achievements for a player.

Honesty rules: unknown stays null (never 0); partial sums are withheld; a category with no recorded rows is "nothing recorded",
not "zero"; every block names its sources and the date they were checked.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Club, DataSource, MarketValuation, Player, PlayerAchievement, PlayerStatistic, Season, Transfer
from app.models.football import ACHIEVEMENT_CATEGORIES
from app.schemas.profile import (
    AchievementItem,
    AchievementsOut,
    CareerOut,
    CategoryTotal,
    CompetitionPerformance,
    PerformanceOut,
    PerformanceTotals,
    SeasonPerformance,
    SourceRef,
    TransferOut,
    TransferSummary,
    FeeVsValue,
    ValuationAnalysisOut,
    ValuePoint,
    YearValue,
)


def _player(db: Session, player_id: int) -> Player:
    p = db.get(Player, player_id)
    if p is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Player {player_id} was not found.")
    return p


def _sources(db: Session, ids: set[int | None]) -> list[SourceRef]:
    wanted = {i for i in ids if i is not None}
    if not wanted:
        return []
    rows = db.scalars(select(DataSource).where(DataSource.id.in_(wanted)).order_by(DataSource.name)).all()
    return [SourceRef(name=r.name, label=r.data_label, url=r.url, retrieved_at=r.retrieved_at.date() if r.retrieved_at else None) for r in rows]


def career(db: Session, player_id: int) -> CareerOut:
    p = _player(db, player_id)
    current = db.scalar(select(Club.name).where(Club.id == p.current_club_id)) or ""
    rows = db.scalars(select(Transfer).where(Transfer.player_id == player_id).order_by(Transfer.transfer_date, Transfer.id)).all()
    moves = [TransferOut(date=t.transfer_date, from_club=t.from_club_name or None, to_club=t.to_club_name or None, fee_eur=t.fee_eur) for t in rows]
    # Clubs the player LEFT: the from-club of each move. (Matching destinations against the current club by name is unreliable:
    # sources write "Man City" where the clubs table says "Manchester City".)
    previous: list[str] = []
    for t in rows:
        name = t.from_club_name
        if name and name != current and name not in previous and name not in _NOT_CLUBS:
            previous.append(name)
    return CareerOut(
        available=bool(rows),
        transfers=moves,
        summary=TransferSummary(
            moves=len(rows),
            fees_known=sum(1 for t in rows if t.fee_eur is not None),
            highest_fee_eur=max((t.fee_eur for t in rows if t.fee_eur is not None), default=None),
            total_fees_eur=_all_or_none([t.fee_eur for t in rows]),
        ) if rows else None,
        previous_clubs=previous,
        current_club=current,
        contract_expires=p.contract_expires,
        sources=_sources(db, {t.source_id for t in rows}),
        note=None if rows else "No transfer history is loaded for this player.",
    )


# pseudo-entries some sources use for the end or gap of a career; they are shown on the timeline but are not previous clubs
_NOT_CLUBS = frozenset({"Without Club", "Retired", "Career break", "Unknown"})


def _all_or_none(values: list[int | None]) -> int | None:
    return None if not values or any(v is None for v in values) else sum(v for v in values if v is not None)


def performance(db: Session, player_id: int) -> PerformanceOut:
    _player(db, player_id)
    rows = db.execute(
        select(PlayerStatistic, Season.label)
        .join(Season, Season.id == PlayerStatistic.season_id)
        .where(PlayerStatistic.player_id == player_id)
        .order_by(Season.label)
    ).all()
    if not rows:
        return PerformanceOut(available=False, first_season=None, last_season=None, totals=None, sources=[])
    stats = [r[0] for r in rows]

    by_season: dict[str, list[PlayerStatistic]] = defaultdict(list)
    by_comp: dict[str, list[PlayerStatistic]] = defaultdict(list)
    for s, label in rows:
        by_season[label].append(s)
        by_comp[s.competition].append(s)

    def season_row(label: str, group: list[PlayerStatistic]) -> SeasonPerformance:
        rated = [(g.rating, g.minutes) for g in group if g.rating is not None]
        w = sum(m for _, m in rated)
        return SeasonPerformance(
            season=label,
            appearances=sum(g.appearances for g in group),
            minutes=sum(g.minutes for g in group),
            goals=sum(g.goals for g in group),
            assists=sum(g.assists for g in group),
            yellow_cards=_all_or_none([g.yellow_cards for g in group]),
            red_cards=_all_or_none([g.red_cards for g in group]),
            clean_sheets=_all_or_none([g.clean_sheets for g in group]),
            rating=round(sum(r * m for r, m in rated) / w, 2) if w else (round(sum(r for r, _ in rated) / len(rated), 2) if rated else None),
        )

    seasons = [season_row(label, g) for label, g in by_season.items()]
    comps = [
        CompetitionPerformance(competition=c, appearances=sum(g.appearances for g in grp), minutes=sum(g.minutes for g in grp),
                               goals=sum(g.goals for g in grp), assists=sum(g.assists for g in grp))
        for c, grp in by_comp.items()
    ]
    comps.sort(key=lambda c: (-c.goals, -c.appearances, c.competition))

    intl = [s for s in stats if s.is_international]
    rated_all = [(s.rating, s.minutes) for s in stats if s.rating is not None]
    wt = sum(m for _, m in rated_all)
    totals = PerformanceTotals(
        appearances=sum(s.appearances for s in stats),
        minutes=sum(s.minutes for s in stats),
        goals=sum(s.goals for s in stats),
        assists=sum(s.assists for s in stats),
        yellow_cards=_all_or_none([s.yellow_cards for s in stats]),
        red_cards=_all_or_none([s.red_cards for s in stats]),
        clean_sheets=_all_or_none([s.clean_sheets for s in stats]),
        international_goals=sum(s.goals for s in intl) if intl else None,
        average_rating=(round(sum(r * m for r, m in rated_all) / wt, 2) if wt else round(sum(r for r, _ in rated_all) / len(rated_all), 2)) if rated_all else None,
        rated_rows=len(rated_all),
        total_rows=len(stats),
    )
    return PerformanceOut(
        available=True,
        first_season=seasons[0].season,
        last_season=seasons[-1].season,
        totals=totals,
        by_season=seasons,
        by_competition=comps,
        sources=_sources(db, {s.source_id for s in stats}),
        last_updated=max(s.updated_at for s in stats).date(),
    )


def achievements(db: Session, player_id: int) -> AchievementsOut:
    _player(db, player_id)
    rows = db.scalars(
        select(PlayerAchievement).where(PlayerAchievement.player_id == player_id).order_by(PlayerAchievement.category, PlayerAchievement.season.desc(), PlayerAchievement.title)
    ).all()
    src = {s.id: s.name for s in db.scalars(select(DataSource).where(DataSource.id.in_({r.source_id for r in rows if r.source_id})))} if rows else {}
    totals: dict[str, int] = defaultdict(int)
    for r in rows:
        totals[r.category] += r.count
    return AchievementsOut(
        available=bool(rows),
        categories=[CategoryTotal(category=c, count=totals.get(c)) for c in ACHIEVEMENT_CATEGORIES],
        items=[
            AchievementItem(id=r.id, category=r.category, title=r.title, season=r.season or None, team=r.team or None, count=r.count, detail=r.detail,
                            reference_url=r.reference_url, as_of=r.as_of, source=src.get(r.source_id), label=r.data_label)
            for r in rows
        ],
        sources=_sources(db, {r.source_id for r in rows}),
        last_updated=max((r.as_of for r in rows), default=None),
    )


_NEAR_DAYS = 180  # how far from the target date a valuation may be and still stand in for it


def _on_or_before(points: list[tuple[date, int]], target: date) -> tuple[date, int] | None:
    best = None
    for d, v in points:
        if d <= target:
            best = (d, v)
        else:
            break
    if best is None or (target - best[0]).days > _NEAR_DAYS:
        return None
    return best


def _pct(new: int, old: int) -> float | None:
    return None if old <= 0 else round((new / old - 1) * 100, 1)


def valuation_analysis(db: Session, player_id: int) -> ValuationAnalysisOut:
    _player(db, player_id)
    rows = db.scalars(select(MarketValuation).where(MarketValuation.player_id == player_id).order_by(MarketValuation.valuation_date, MarketValuation.id)).all()
    # one value per date (the later row wins), oldest first
    by_date: dict[date, int] = {}
    for r in rows:
        by_date[r.valuation_date] = r.value_eur
    pts = sorted(by_date.items())
    if len(pts) < 2:
        return ValuationAnalysisOut(available=False, point_count=len(pts), note="At least two recorded valuations are needed for an analysis.")

    first, latest = pts[0], pts[-1]
    top = max(v for _, v in pts)
    peak = max((p for p in pts if p[1] == top), key=lambda p: p[0])

    # largest fall from an earlier high to a later low
    run_high = pts[0]
    worst: tuple[float, tuple[date, int], tuple[date, int]] | None = None
    for p in pts:
        if p[1] > run_high[1]:
            run_high = p
        if run_high[1] > 0:
            dd = p[1] / run_high[1] - 1
            if dd < 0 and (worst is None or dd < worst[0]):
                worst = (dd, run_high, p)

    def back(months: int) -> float | None:
        try:
            target = latest[0].replace(year=latest[0].year - months // 12)
        except ValueError:  # 29 Feb
            target = latest[0].replace(year=latest[0].year - months // 12, day=28)
        ref = _on_or_before(pts[:-1], target)
        return None if ref is None else _pct(latest[1], ref[1])

    years = (latest[0] - first[0]).days / 365.25
    cagr = round(((latest[1] / first[1]) ** (1 / years) - 1) * 100, 1) if years >= 2 and first[1] > 0 else None

    year_last: dict[int, int] = {}
    for d, v in pts:
        year_last[d.year] = v
    ys = sorted(year_last.items())
    by_year = [YearValue(year=y, value=v, change_pct=None if i == 0 else _pct(v, ys[i - 1][1])) for i, (y, v) in enumerate(ys)]

    fees: list[FeeVsValue] = []
    for t in db.scalars(select(Transfer).where(Transfer.player_id == player_id, Transfer.fee_eur.is_not(None)).order_by(Transfer.transfer_date)).all():
        ref = _on_or_before(pts, t.transfer_date)
        if ref and ref[1] > 0 and t.fee_eur:
            fees.append(FeeVsValue(date=t.transfer_date, from_club=t.from_club_name or None, to_club=t.to_club_name or None, fee_eur=t.fee_eur,
                                   value_eur=ref[1], value_date=ref[0], ratio=round(t.fee_eur / ref[1], 2)))

    src_ids = {r.source_id for r in rows}
    return ValuationAnalysisOut(
        available=True,
        point_count=len(pts),
        first=ValuePoint(date=first[0], value=first[1]),
        latest=ValuePoint(date=latest[0], value=latest[1]),
        peak=ValuePoint(date=peak[0], value=peak[1]),
        from_peak_pct=_pct(latest[1], peak[1]),
        max_drawdown_pct=None if worst is None else round(worst[0] * 100, 1),
        drawdown_from=None if worst is None else ValuePoint(date=worst[1][0], value=worst[1][1]),
        drawdown_to=None if worst is None else ValuePoint(date=worst[2][0], value=worst[2][1]),
        one_year_change_pct=back(12),
        three_year_change_pct=back(36),
        annual_growth_pct=cagr,
        by_year=by_year,
        fee_vs_value=fees,
        sources=_sources(db, src_ids),
        last_updated=latest[0],
        note="Descriptive statistics over recorded valuations only. Not a model estimate and not a forecast. Valuations are sparse, so changes use the nearest earlier recorded value (within 180 days) and are left blank when none exists.",
    )
