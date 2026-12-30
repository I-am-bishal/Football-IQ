"""Career timeline, performance totals and achievements for one player. Every block says where it came from and when."""

from __future__ import annotations

from datetime import date

from pydantic import Field

from app.schemas.common import CamelModel
from app.models.base import DataLabel


class SourceRef(CamelModel):
    name: str
    label: DataLabel
    url: str | None = None
    retrieved_at: date | None = None  # when the source was last pulled into this database


class TransferOut(CamelModel):
    date: date
    from_club: str | None  # null = the source does not name it
    to_club: str | None
    fee_eur: int | None  # null = not stated (free, loan, undisclosed and unknown are not distinguished by the source)


class TransferSummary(CamelModel):
    moves: int
    fees_known: int  # moves with a stated fee
    highest_fee_eur: int | None  # highest stated fee; null when none is stated
    total_fees_eur: int | None  # null unless EVERY move has a stated fee (a partial sum would be misleading)


class CareerOut(CamelModel):
    available: bool  # false = no transfer history is loaded for this player
    transfers: list[TransferOut]  # oldest first
    summary: TransferSummary | None = None
    previous_clubs: list[str]  # clubs the player left, in order of first appearance in the history (current club excluded)
    current_club: str
    contract_expires: date | None
    sources: list[SourceRef]
    note: str | None = None


class SeasonPerformance(CamelModel):
    season: str
    appearances: int
    minutes: int
    goals: int
    assists: int
    yellow_cards: int | None
    red_cards: int | None
    clean_sheets: int | None
    rating: float | None


class CompetitionPerformance(CamelModel):
    competition: str
    appearances: int
    minutes: int
    goals: int
    assists: int


class PerformanceTotals(CamelModel):
    appearances: int
    minutes: int
    goals: int
    assists: int
    # Each of these is null unless EVERY loaded row has the figure: a partial sum would understate it.
    yellow_cards: int | None
    red_cards: int | None
    clean_sheets: int | None
    international_goals: int | None  # null unless the source flags national-team rows
    average_rating: float | None  # minutes-weighted over rated rows, null if none
    rated_rows: int = 0
    total_rows: int = 0


class PerformanceOut(CamelModel):
    available: bool
    first_season: str | None
    last_season: str | None
    totals: PerformanceTotals | None
    by_season: list[SeasonPerformance] = Field(default_factory=list)  # oldest first
    by_competition: list[CompetitionPerformance] = Field(default_factory=list)  # most goals first
    sources: list[SourceRef]
    last_updated: date | None = None
    note: str = "Totals cover only the seasons and competitions present in the loaded data, not necessarily the whole career."


class AchievementItem(CamelModel):
    id: int
    category: str
    title: str
    season: str | None
    team: str | None
    count: int
    detail: str | None
    reference_url: str | None
    as_of: date  # when the source was checked
    source: str | None
    label: DataLabel


class CategoryTotal(CamelModel):
    category: str
    count: int | None  # null = nothing recorded for this category in the loaded sources (NOT "zero")


class AchievementsOut(CamelModel):
    available: bool
    categories: list[CategoryTotal]
    items: list[AchievementItem]
    sources: list[SourceRef]
    last_updated: date | None = None


class ValuePoint(CamelModel):
    date: date
    value: int


class YearValue(CamelModel):
    year: int
    value: int  # the last recorded valuation in that calendar year
    change_pct: float | None  # vs the previous listed year; null for the first year


class FeeVsValue(CamelModel):
    date: date
    from_club: str | None
    to_club: str | None
    fee_eur: int
    value_eur: int  # recorded valuation on or shortly before the transfer date
    value_date: date
    ratio: float  # fee / value


class ValuationAnalysisOut(CamelModel):
    """Descriptive statistics over RECORDED valuations only. Not a model estimate and not a forecast."""

    available: bool  # false = fewer than two recorded valuations
    point_count: int
    first: ValuePoint | None = None
    latest: ValuePoint | None = None
    peak: ValuePoint | None = None
    from_peak_pct: float | None = None  # latest / peak - 1 (0 when the latest is the peak)
    max_drawdown_pct: float | None = None  # largest fall from an earlier recorded high to a later recorded low (negative)
    drawdown_from: ValuePoint | None = None
    drawdown_to: ValuePoint | None = None
    one_year_change_pct: float | None = None  # null when no valuation exists near 12 months before the latest
    three_year_change_pct: float | None = None
    annual_growth_pct: float | None = None  # compound annual growth first -> latest; null under 2 years of history or from a zero start
    by_year: list[YearValue] = []
    fee_vs_value: list[FeeVsValue] = []
    sources: list[SourceRef] = []
    last_updated: date | None = None
    note: str | None = None
