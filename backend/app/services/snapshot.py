"""The 'current player' read model: player + club + league + latest recorded valuation + 12-month change.

Every catalogue endpoint (list, detail, dashboard, compare, watchlists) reads players through this one
module, so a player's age, current value and 12-month change are computed identically everywhere.

Definitions (mirrored in the frontend demo adapter):
  * current value   = most recent recorded valuation (ties on date broken by highest row id)
  * 12-month change = current / prior - 1, where prior is the recorded valuation closest to
                      (latest date - 365 days), at most 100 days away and strictly older than the latest.
                      No comparable valuation -> null (never zero, never guessed).
  * age             = completed years between date of birth and today (database clock).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy import ColumnElement, Float, Integer, Select, and_, case, cast, func, select, true
from sqlalchemy.orm import aliased

from app.config import get_settings
from app.core.text import escape_like, normalize_text
from app.models import Club, League, MarketValuation, Player
from app.schemas.football import PlayerOut

# Maximum distance (days) between "12 months ago" and the valuation used as the comparison point.
PRIOR_TOLERANCE_DAYS = 100


@dataclass
class PlayerFilters:
    q: str | None = None
    league_id: int | None = None
    club_id: int | None = None
    position: str | None = None
    nationality: str | None = None
    age_min: int | None = None
    age_max: int | None = None
    value_min: int | None = None
    value_max: int | None = None
    ids: list[int] | None = field(default=None)  # restrict to explicit players (watchlists, compare)


def age_expr() -> ColumnElement[int]:
    return cast(func.date_part("year", func.age(func.current_date(), Player.dob)), Integer)


class PlayerReadModel:
    """Builds queries over players joined with their valuation snapshot. One instance = one request."""

    def __init__(self) -> None:
        mv = MarketValuation
        latest = (
            select(mv.player_id, mv.value_eur.label("current_value"), mv.valuation_date.label("valuation_date"))
            .ext(distinct_on(mv.player_id))
            .order_by(mv.player_id, mv.valuation_date.desc(), mv.id.desc())
            .subquery("latest")
        )
        older = aliased(MarketValuation)
        # (older.date - latest.date) is an integer number of days; the target offset is -365.
        gap = func.abs((older.valuation_date - latest.c.valuation_date) + 365)
        prior = (
            select(older.value_eur.label("prior_value"))
            .where(
                older.player_id == latest.c.player_id,
                older.valuation_date < latest.c.valuation_date,
                gap <= PRIOR_TOLERANCE_DAYS,
            )
            .order_by(gap, older.valuation_date.desc())
            .limit(1)
            .correlate(latest)
            .lateral("prior")
        )
        self.snap = (
            select(
                latest.c.player_id,
                latest.c.current_value,
                latest.c.valuation_date,
                case(
                    (prior.c.prior_value > 0, cast(latest.c.current_value, Float) / cast(prior.c.prior_value, Float) - 1),
                    else_=None,
                ).label("change12m"),
            )
            .select_from(latest.outerjoin(prior, true()))
            .subquery("snap")
        )
        self.age = age_expr().label("age")
        # Inner join to the snapshot: a player without any recorded valuation is not listed.
        self.source = (
            Player.__table__.join(Club.__table__, Club.id == Player.current_club_id)
            .join(League.__table__, League.id == Club.league_id)
            .join(self.snap, self.snap.c.player_id == Player.id)
        )

    # ---- filters ----
    def conditions(self, f: PlayerFilters) -> list[ColumnElement[bool]]:
        c: list[ColumnElement[bool]] = []
        if f.q:
            term = normalize_text(f.q)
            if term:
                pattern = f"%{escape_like(term)}%"
                c.append(Player.name_search.like(pattern, escape="\\") | Club.name_search.like(pattern, escape="\\"))
        if f.league_id is not None:
            c.append(League.id == f.league_id)
        if f.club_id is not None:
            c.append(Club.id == f.club_id)
        if f.position:
            c.append(Player.position_group == f.position)
        if f.nationality:
            c.append(Player.nationality == f.nationality)
        if f.age_min is not None:
            c.append(age_expr() >= f.age_min)
        if f.age_max is not None:
            c.append(age_expr() <= f.age_max)
        if f.value_min is not None:
            c.append(self.snap.c.current_value >= f.value_min)
        if f.value_max is not None:
            c.append(self.snap.c.current_value <= f.value_max)
        if f.ids is not None:
            c.append(Player.id.in_(f.ids))
        return c

    # ---- selects ----
    def player_columns(self) -> list[Any]:
        return [
            Player.id,
            Player.name,
            self.age,
            Player.nationality,
            Player.position,
            Player.position_group,
            Club.id.label("club_id"),
            Club.name.label("club"),
            League.id.label("league_id"),
            League.name.label("league"),
            Player.foot,
            Player.height_cm,
            Player.contract_expires,
            self.snap.c.current_value,
            self.snap.c.valuation_date,
            self.snap.c.change12m.label("value_change_12m"),
            Player.data_label,
            Player.image_url,
            Player.shirt_number,
        ]

    def players(self, f: PlayerFilters) -> Select[Any]:
        return select(*self.player_columns()).select_from(self.source).where(and_(true(), *self.conditions(f)))

    def count(self, f: PlayerFilters) -> Select[Any]:
        return select(func.count()).select_from(self.source).where(and_(true(), *self.conditions(f)))


def to_player_out(row: Any) -> PlayerOut:
    """Convert a row from PlayerReadModel.players() into the API model."""
    m = row._mapping
    return PlayerOut(
        id=m["id"],
        name=m["name"],
        age=m["age"],
        nationality=m["nationality"],
        position=m["position"],
        position_group=m["position_group"],
        club_id=m["club_id"],
        club=m["club"],
        league_id=m["league_id"],
        league=m["league"],
        foot=m["foot"],
        height_cm=m["height_cm"],
        contract_expires=m["contract_expires"],
        current_value=m["current_value"],
        valuation_date=m["valuation_date"],
        value_change_12m=m["value_change_12m"],
        data_label=m["data_label"],
        image_url=m["image_url"] if get_settings().player_images_enabled else None,
        shirt_number=m["shirt_number"],
    )
