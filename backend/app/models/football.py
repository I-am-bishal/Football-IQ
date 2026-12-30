"""Football domain tables: sources, leagues, clubs, seasons, players, statistics, valuations, transfers."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, DataLabel, PositionGroup, sql_in

_LABEL_CHECK = f"data_label IN ({sql_in(DataLabel)})"


class DataSource(Base):
    """Where a batch of rows came from (dataset, API, synthetic generator). Drives source attribution."""

    __tablename__ = "data_sources"
    __table_args__ = (CheckConstraint(_LABEL_CHECK, name="label_valid"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    license: Mapped[str | None] = mapped_column(String(255))
    url: Mapped[str | None] = mapped_column(String(500))
    data_label: Mapped[str] = mapped_column(String(24))
    notes: Mapped[str | None] = mapped_column(Text)
    retrieved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class League(Base):
    __tablename__ = "leagues"
    __table_args__ = (UniqueConstraint("name", "country", name="uq_leagues_name_country"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    country: Mapped[str] = mapped_column(String(80))
    tier: Mapped[int] = mapped_column(SmallInteger, default=1, server_default="1")
    source_code: Mapped[str | None] = mapped_column(String(32))


class Club(Base):
    __tablename__ = "clubs"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    name_search: Mapped[str] = mapped_column(String(160))  # normalised copy used for search
    league_id: Mapped[int] = mapped_column(ForeignKey("leagues.id"), index=True)
    country: Mapped[str | None] = mapped_column(String(80))
    source_club_id: Mapped[str | None] = mapped_column(String(64))

    __table_args__ = (
        Index("ix_clubs_name_search_trgm", "name_search", postgresql_using="gin", postgresql_ops={"name_search": "gin_trgm_ops"}),
    )


class Season(Base):
    __tablename__ = "seasons"

    id: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str] = mapped_column(String(16), unique=True)  # e.g. "2025/26"
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)


class Player(Base):
    __tablename__ = "players"
    __table_args__ = (
        CheckConstraint(f"position_group IN ({sql_in(PositionGroup)})", name="position_group_valid"),
        CheckConstraint("foot IN ('Left', 'Right', 'Both')", name="foot_valid"),
        CheckConstraint("height_cm IS NULL OR height_cm BETWEEN 120 AND 230", name="height_range"),
        CheckConstraint("shirt_number IS NULL OR shirt_number BETWEEN 1 AND 99", name="shirt_number_range"),
        CheckConstraint(_LABEL_CHECK, name="label_valid"),
        UniqueConstraint("source_id", "source_player_id", name="uq_players_source_player"),
        Index("ix_players_name_search_trgm", "name_search", postgresql_using="gin", postgresql_ops={"name_search": "gin_trgm_ops"}),
        Index("ix_players_position_group", "position_group"),
        Index("ix_players_nationality", "nationality"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    name_search: Mapped[str] = mapped_column(String(160))
    dob: Mapped[date] = mapped_column(Date)  # required: age is a core model feature, ingestion rejects rows without it
    nationality: Mapped[str] = mapped_column(String(80))
    position: Mapped[str] = mapped_column(String(40))  # detailed, e.g. "Centre-Back"
    position_group: Mapped[str] = mapped_column(String(3))
    foot: Mapped[str | None] = mapped_column(String(5))
    height_cm: Mapped[int | None] = mapped_column(SmallInteger)
    current_club_id: Mapped[int] = mapped_column(ForeignKey("clubs.id"), index=True)
    contract_expires: Mapped[date | None] = mapped_column(Date)
    image_url: Mapped[str | None] = mapped_column(String(500))  # only set when the image is licensed
    full_name: Mapped[str | None] = mapped_column(String(200))
    nickname: Mapped[str | None] = mapped_column(String(80))
    shirt_number: Mapped[int | None] = mapped_column(SmallInteger)  # null = unknown
    source_player_id: Mapped[str | None] = mapped_column(String(64))
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"))
    data_label: Mapped[str] = mapped_column(String(24))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class PlayerStatistic(Base):
    """One row per player, season, club and competition. xG/xA and event stats are nullable: null means 'unknown', never zero."""

    __tablename__ = "player_statistics"
    __table_args__ = (
        # club_id is null for clubs outside the tracked set (club_name then carries the name); NULLs compare equal so re-imports upsert.
        UniqueConstraint("player_id", "season_id", "club_id", "club_name", "competition", name="uq_player_statistics_grain", postgresql_nulls_not_distinct=True),
        CheckConstraint("club_id IS NOT NULL OR club_name IS NOT NULL", name="club_known_by_id_or_name"),
        CheckConstraint("rating IS NULL OR rating BETWEEN 0 AND 10", name="rating_range"),
        CheckConstraint("yellow_cards IS NULL OR yellow_cards >= 0", name="yellow_non_negative"),
        CheckConstraint("red_cards IS NULL OR red_cards >= 0", name="red_non_negative"),
        CheckConstraint("clean_sheets IS NULL OR clean_sheets >= 0", name="clean_sheets_non_negative"),
        CheckConstraint("appearances >= 0 AND minutes >= 0 AND goals >= 0 AND assists >= 0", name="non_negative_counts"),
        CheckConstraint("pass_pct IS NULL OR pass_pct BETWEEN 0 AND 100", name="pass_pct_range"),
        CheckConstraint(_LABEL_CHECK, name="label_valid"),
        Index("ix_player_statistics_season_player", "season_id", "player_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), index=True)
    season_id: Mapped[int] = mapped_column(ForeignKey("seasons.id"))
    club_id: Mapped[int | None] = mapped_column(ForeignKey("clubs.id"))
    club_name: Mapped[str | None] = mapped_column(String(160))
    competition: Mapped[str] = mapped_column(String(80), default="League", server_default="League")
    appearances: Mapped[int] = mapped_column(Integer, default=0)
    minutes: Mapped[int] = mapped_column(Integer, default=0)
    goals: Mapped[int] = mapped_column(Integer, default=0)
    assists: Mapped[int] = mapped_column(Integer, default=0)
    xg: Mapped[float | None] = mapped_column(Float)
    xa: Mapped[float | None] = mapped_column(Float)
    key_passes: Mapped[int | None] = mapped_column(Integer)
    pass_pct: Mapped[float | None] = mapped_column(Float)
    tackles: Mapped[int | None] = mapped_column(Integer)
    interceptions: Mapped[int | None] = mapped_column(Integer)
    yellow_cards: Mapped[int | None] = mapped_column(Integer)  # null = not recorded, never zero
    red_cards: Mapped[int | None] = mapped_column(Integer)
    clean_sheets: Mapped[int | None] = mapped_column(Integer)  # goalkeepers only
    rating: Mapped[float | None] = mapped_column(Float)  # 0-10, only if the source publishes one
    is_international: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")  # national-team rows, only if the source says so
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"))
    data_label: Mapped[str] = mapped_column(String(24))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class MarketValuation(Base):
    """A recorded (not model-estimated) valuation. Model estimates live in `predictions`."""

    __tablename__ = "market_valuations"
    __table_args__ = (
        UniqueConstraint("player_id", "valuation_date", "source_id", name="uq_market_valuations_snapshot"),
        CheckConstraint("value_eur >= 0", name="value_non_negative"),
        CheckConstraint(_LABEL_CHECK, name="label_valid"),
        Index("ix_market_valuations_player_date", "player_id", "valuation_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"))
    valuation_date: Mapped[date] = mapped_column(Date)
    value_eur: Mapped[int] = mapped_column(BigInteger)
    club_id: Mapped[int | None] = mapped_column(ForeignKey("clubs.id"))
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"))
    data_label: Mapped[str] = mapped_column(String(24))


class Transfer(Base):
    __tablename__ = "transfers"
    __table_args__ = (
        CheckConstraint("fee_eur IS NULL OR fee_eur >= 0", name="fee_non_negative"),
        UniqueConstraint("player_id", "transfer_date", "from_club_name", "to_club_name", name="uq_transfers_event"),
        Index("ix_transfers_player_date", "player_id", "transfer_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"))
    from_club_id: Mapped[int | None] = mapped_column(ForeignKey("clubs.id"))
    to_club_id: Mapped[int | None] = mapped_column(ForeignKey("clubs.id"))
    transfer_date: Mapped[date] = mapped_column(Date)
    # Club names are stored as text because many clubs (lower leagues, abroad, "retired") are not in `clubs`. '' = unknown.
    from_club_name: Mapped[str] = mapped_column(String(160), default="", server_default="")
    to_club_name: Mapped[str] = mapped_column(String(160), default="", server_default="")
    fee_eur: Mapped[int | None] = mapped_column(BigInteger)  # null = undisclosed / free / unknown
    type: Mapped[str | None] = mapped_column(String(24))
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"))
    data_label: Mapped[str] = mapped_column(String(24))


ACHIEVEMENT_CATEGORIES = (
    "league_title", "champions_league", "domestic_cup", "international_trophy", "individual_award",
    "golden_boot", "ballon_dor", "player_of_the_season", "national_team", "record",
)


class PlayerAchievement(Base):
    """A trophy, award or record for one player. Never inferred: every row comes from an import that names its source and the
    date that source was checked (`as_of`). Season/team are '' when the source does not say."""

    __tablename__ = "player_achievements"
    __table_args__ = (
        UniqueConstraint("player_id", "category", "title", "season", "team", name="uq_player_achievements_item"),
        CheckConstraint("category IN (" + ", ".join(f"'{c}'" for c in ACHIEVEMENT_CATEGORIES) + ")", name="category_valid"),
        CheckConstraint("count >= 1", name="count_positive"),
        CheckConstraint(_LABEL_CHECK, name="label_valid"),
        Index("ix_player_achievements_player", "player_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"))
    category: Mapped[str] = mapped_column(String(24))
    title: Mapped[str] = mapped_column(String(200))
    season: Mapped[str] = mapped_column(String(16), default="", server_default="")
    team: Mapped[str] = mapped_column(String(160), default="", server_default="")
    count: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    detail: Mapped[str | None] = mapped_column(String(500))
    reference_url: Mapped[str | None] = mapped_column(String(500))
    as_of: Mapped[date] = mapped_column(Date)  # when the source was checked: shown next to every item
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"))
    data_label: Mapped[str] = mapped_column(String(24))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
