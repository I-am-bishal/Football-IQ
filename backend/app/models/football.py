"""Football domain tables: sources, leagues, clubs, seasons, players, statistics, valuations, transfers."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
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
    source_player_id: Mapped[str | None] = mapped_column(String(64))
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"))
    data_label: Mapped[str] = mapped_column(String(24))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class PlayerStatistic(Base):
    """One row per player, season, club and competition. xG/xA and event stats are nullable: null means 'unknown', never zero."""

    __tablename__ = "player_statistics"
    __table_args__ = (
        UniqueConstraint("player_id", "season_id", "club_id", "competition", name="uq_player_statistics_grain"),
        CheckConstraint("appearances >= 0 AND minutes >= 0 AND goals >= 0 AND assists >= 0", name="non_negative_counts"),
        CheckConstraint("pass_pct IS NULL OR pass_pct BETWEEN 0 AND 100", name="pass_pct_range"),
        CheckConstraint(_LABEL_CHECK, name="label_valid"),
        Index("ix_player_statistics_season_player", "season_id", "player_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), index=True)
    season_id: Mapped[int] = mapped_column(ForeignKey("seasons.id"))
    club_id: Mapped[int] = mapped_column(ForeignKey("clubs.id"))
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
        Index("ix_transfers_player_date", "player_id", "transfer_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"))
    from_club_id: Mapped[int | None] = mapped_column(ForeignKey("clubs.id"))
    to_club_id: Mapped[int | None] = mapped_column(ForeignKey("clubs.id"))
    transfer_date: Mapped[date] = mapped_column(Date)
    fee_eur: Mapped[int | None] = mapped_column(BigInteger)  # null = undisclosed / free / unknown
    type: Mapped[str | None] = mapped_column(String(24))
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"))
    data_label: Mapped[str] = mapped_column(String(24))
