"""Machine-learning bookkeeping tables. Populated by the ML pipeline in Phase 4."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import BigInteger, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ModelRegistry(Base):
    __tablename__ = "model_registry"
    __table_args__ = (Index("uq_model_registry_active_variant", "variant", unique=True, postgresql_where=text("is_active")),)

    version: Mapped[str] = mapped_column(String(64), primary_key=True)
    algo: Mapped[str] = mapped_column(String(32))
    variant: Mapped[str] = mapped_column(String(16), default="H", server_default="H")  # S = stats-only, H = with history
    metrics: Mapped[dict[str, Any]] = mapped_column(JSONB)
    feature_list: Mapped[list[str]] = mapped_column(JSONB)
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    data_cutoff: Mapped[date | None] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")


class Prediction(Base):
    """A model estimate. Always an AI estimate, never a verified valuation."""

    __tablename__ = "predictions"
    __table_args__ = (
        CheckConstraint("interval_low <= predicted_value_eur AND predicted_value_eur <= interval_high", name="interval_contains_estimate"),
        Index("ix_predictions_player_model", "player_id", "model_version"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"))
    season_id: Mapped[int | None] = mapped_column(ForeignKey("seasons.id"))
    model_version: Mapped[str] = mapped_column(ForeignKey("model_registry.version"))
    predicted_value_eur: Mapped[int] = mapped_column(BigInteger)
    interval_low: Mapped[int] = mapped_column(BigInteger)
    interval_high: Mapped[int] = mapped_column(BigInteger)
    top_factors: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)  # SHAP contributions
    feature_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
