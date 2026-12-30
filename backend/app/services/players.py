"""Player listing, detail, filter options and data-provenance metadata."""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, status
from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Club, DataSource, League, MarketValuation, Player, PlayerAchievement, PlayerStatistic, Season, Transfer
from app.models.base import DataLabel
from app.schemas.common import Paged
from app.schemas.football import (
    CoverageOut,
    ClubOption,
    FilterOptionsOut,
    LeagueOption,
    MetaOut,
    PlayerDetailOut,
    PlayerOut,
    PositionOption,
    SourceOut,
    ValuationOut,
)
from app.services.season_stats import player_seasons
from app.services.snapshot import PlayerFilters, PlayerReadModel, to_player_out

POSITION_LABELS = {"GK": "Goalkeepers", "DEF": "Defenders", "MID": "Midfielders", "FWD": "Forwards"}

# Accepts the frontend's camelCase keys and snake_case aliases.
SORT_ALIASES = {
    "name": "name",
    "age": "age",
    "currentvalue": "value",
    "current_value": "value",
    "valuechange12m": "change",
    "value_change_12m": "change",
}
MAX_PAGE_SIZE = 100


def parse_sort(sort: str) -> str:
    key = SORT_ALIASES.get(sort.replace("-", "_").lower()) or SORT_ALIASES.get(sort.lower())
    if key is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Unknown sort key '{sort}'.")
    return key


def list_players(
    db: Session,
    filters: PlayerFilters,
    sort: str,
    direction: Literal["asc", "desc"],
    page: int,
    page_size: int,
) -> Paged[PlayerOut]:
    rm = PlayerReadModel()
    key = parse_sort(sort)
    asc = direction == "asc"

    order: list[ColumnElement]
    if key == "name":
        col = Player.name_search
        order = [col.asc() if asc else col.desc()]
    elif key == "age":
        # Older = earlier date of birth, so ascending age is descending dob.
        order = [Player.dob.desc() if asc else Player.dob.asc()]
    elif key == "value":
        order = [rm.snap.c.current_value.asc() if asc else rm.snap.c.current_value.desc()]
    else:  # change: players without a comparable valuation always sort last
        col = rm.snap.c.change12m
        order = [col.asc().nulls_last() if asc else col.desc().nulls_last()]
    order.append(Player.id.asc())  # deterministic pagination

    total = db.scalar(rm.count(filters)) or 0
    rows = db.execute(rm.players(filters).order_by(*order).limit(page_size).offset((page - 1) * page_size)).all()
    return Paged[PlayerOut](items=[to_player_out(r) for r in rows], total=total, page=page, page_size=page_size)


def get_player(db: Session, player_id: int) -> PlayerOut | None:
    row = db.execute(PlayerReadModel().players(PlayerFilters(ids=[player_id]))).first()
    return to_player_out(row) if row else None


def get_players_by_ids(db: Session, ids: list[int]) -> dict[int, PlayerOut]:
    if not ids:
        return {}
    rows = db.execute(PlayerReadModel().players(PlayerFilters(ids=ids))).all()
    return {r._mapping["id"]: to_player_out(r) for r in rows}


def player_valuations(db: Session, player_id: int) -> list[ValuationOut]:
    rows = db.execute(
        select(MarketValuation.valuation_date, MarketValuation.value_eur)
        .where(MarketValuation.player_id == player_id)
        .order_by(MarketValuation.valuation_date, MarketValuation.id)
    ).all()
    by_date = {d: v for d, v in rows}  # same-day duplicates from different sources: last one wins
    return [ValuationOut(date=d, value=v) for d, v in by_date.items()]


def get_player_detail(db: Session, player_id: int) -> PlayerDetailOut:
    base = get_player(db, player_id)
    if base is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Player {player_id} was not found.")
    ident = db.execute(select(Player.full_name, Player.nickname, Player.dob).where(Player.id == player_id)).one()
    return PlayerDetailOut(
        **base.model_dump(),
        full_name=ident.full_name,
        nickname=ident.nickname,
        date_of_birth=ident.dob,
        stats=[t.to_out() for t in player_seasons(db, player_id)],
        valuations=player_valuations(db, player_id),
    )


def filter_options(db: Session) -> FilterOptionsOut:
    rm = PlayerReadModel()
    leagues = db.execute(select(League.id, League.name).order_by(League.name)).all()
    clubs = db.execute(select(Club.id, Club.name, Club.league_id).order_by(Club.name)).all()
    nationalities = db.scalars(select(Player.nationality).distinct().order_by(Player.nationality)).all()
    seasons = db.scalars(select(Season.label).order_by(Season.label)).all()
    max_value = db.scalar(select(func.max(rm.snap.c.current_value))) or 0
    return FilterOptionsOut(
        leagues=[LeagueOption(id=i, name=n) for i, n in leagues],
        clubs=[ClubOption(id=i, name=n, league_id=lid) for i, n, lid in clubs],
        positions=[PositionOption(value=k, label=v) for k, v in POSITION_LABELS.items()],
        nationalities=list(nationalities),
        seasons=list(seasons),
        max_value=int(max_value),
    )


def overall_label(counts: dict[str, int]) -> DataLabel:
    """Single provenance label for a set of rows. Demo data anywhere in the set wins, so it can't masquerade as real."""
    if not counts or counts.get(DataLabel.DEMO.value, 0) > 0:
        return DataLabel.DEMO
    return DataLabel(max(counts, key=lambda k: counts[k]))


def meta(db: Session) -> MetaOut:
    counts = dict(db.execute(select(Player.data_label, func.count()).group_by(Player.data_label)).all())
    updated = db.scalar(select(func.max(MarketValuation.valuation_date)))
    sources = db.scalars(select(DataSource).where(DataSource.id.in_(select(Player.source_id).distinct())).order_by(DataSource.name)).all()
    def distinct_players(model: type) -> int:
        return int(db.scalar(select(func.count(func.distinct(model.player_id)))) or 0)

    two_plus = select(MarketValuation.player_id).group_by(MarketValuation.player_id).having(func.count(func.distinct(MarketValuation.valuation_date)) >= 2).subquery()
    coverage = CoverageOut(
        players=int(sum(counts.values())),
        with_statistics=distinct_players(PlayerStatistic),
        with_transfers=distinct_players(Transfer),
        with_achievements=distinct_players(PlayerAchievement),
        with_valuation_history=int(db.scalar(select(func.count()).select_from(two_plus)) or 0),
        statistic_seasons=int(db.scalar(select(func.count(func.distinct(PlayerStatistic.season_id)))) or 0),
        images_enabled=get_settings().player_images_enabled,
    )
    return MetaOut(
        coverage=coverage,
        labels={k: int(v) for k, v in counts.items()},
        updated_at=updated,
        sources=[SourceOut(name=s.name, label=s.data_label, license=s.license, url=s.url, retrieved_at=s.retrieved_at) for s in sources],
    )
