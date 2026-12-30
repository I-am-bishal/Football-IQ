"""Response models for the football catalogue. Field names mirror frontend/src/types.ts (camelCase on the wire)."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import Field

from app.models.base import DataLabel, PositionGroup
from app.schemas.common import CamelModel


class PlayerOut(CamelModel):
    id: int
    name: str
    age: int
    nationality: str
    position: str
    position_group: PositionGroup
    club_id: int
    club: str
    league_id: int
    league: str
    foot: str | None
    height_cm: int | None
    contract_expires: date | None
    current_value: int  # latest *recorded* valuation in EUR
    valuation_date: date
    # ratio vs the valuation ~12 months earlier, null if none comparable.
    # Explicit alias: the camelCase generator would otherwise emit 'valueChange12M'.
    value_change_12m: float | None = Field(alias="valueChange12m")
    data_label: DataLabel
    # Photo URL exactly as imported (only present when the importer asserted the right to use it) and shirt number (null = unknown).
    image_url: str | None = None
    shirt_number: int | None = None


class SeasonStatOut(CamelModel):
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


class ValuationOut(CamelModel):
    date: date
    value: int


class PlayerDetailOut(PlayerOut):
    stats: list[SeasonStatOut]
    valuations: list[ValuationOut]
    # identity facts; null = the source does not provide them
    full_name: str | None = None
    nickname: str | None = None
    date_of_birth: date | None = None


# ---- filters ----
class LeagueOption(CamelModel):
    id: int
    name: str


class ClubOption(CamelModel):
    id: int
    name: str
    league_id: int


class PositionOption(CamelModel):
    value: PositionGroup
    label: str


class FilterOptionsOut(CamelModel):
    leagues: list[LeagueOption]
    clubs: list[ClubOption]
    positions: list[PositionOption]
    nationalities: list[str]
    seasons: list[str]
    max_value: int


class SourceOut(CamelModel):
    name: str
    label: str
    license: str | None
    url: str | None
    retrieved_at: datetime | None


class CoverageOut(CamelModel):
    """How much of each kind of data is loaded, so the UI can say "unavailable" for the rest instead of implying completeness."""

    players: int
    with_statistics: int
    with_transfers: int
    with_achievements: int
    with_valuation_history: int  # two or more recorded valuations
    statistic_seasons: int
    images_enabled: bool  # server switch; false = no photo URL is ever returned


class MetaOut(CamelModel):
    """What kind of data the database holds, so the UI can show honest provenance banners."""

    labels: dict[str, int]  # data label -> number of players
    updated_at: date | None  # latest recorded valuation date
    sources: list[SourceOut] = []  # attribution for the data behind the labels
    coverage: CoverageOut | None = None


# ---- dashboard ----
class Kpis(CamelModel):
    players: int
    leagues: int
    avg_value: float
    median_value: float


class DistributionBucket(CamelModel):
    label: str
    count: int


class AgeValuePoint(CamelModel):
    id: int
    name: str
    age: int
    value: int
    group: PositionGroup


class LeagueValue(CamelModel):
    league: str
    avg_value: float
    total_value: int
    players: int


class PositionValue(CamelModel):
    position: str
    avg_value: float
    players: int


class TrendPoint(CamelModel):
    date: date
    avg_value: float


class DashboardOut(CamelModel):
    data_label: DataLabel
    updated_at: date | None
    kpis: Kpis
    most_valuable: list[PlayerOut]
    risers: list[PlayerOut]
    fallers: list[PlayerOut]
    young_talents: list[PlayerOut]
    recently_updated: list[PlayerOut]
    distribution: list[DistributionBucket]
    age_value: list[AgeValuePoint]
    league_value: list[LeagueValue]
    position_value: list[PositionValue]
    trend: list[TrendPoint]


# ---- compare ----
class RadarMetricOut(CamelModel):
    key: str
    label: str


class CompareRowOut(CamelModel):
    player: PlayerOut
    season: str
    minutes: int
    low_sample: bool
    stat: SeasonStatOut | None
    per90: dict[str, float | None]
    percentile: dict[str, int | None]
    consistency: float | None
    value_for_money: float | None


class CompareOut(CamelModel):
    season: str
    metrics: list[RadarMetricOut]
    rows: list[CompareRowOut]
