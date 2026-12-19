"""Declarative base, naming convention and shared constants."""

from __future__ import annotations

from enum import StrEnum

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# Deterministic constraint names make Alembic migrations (and downgrades) reliable.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class Role(StrEnum):
    ADMIN = "admin"
    ANALYST = "analyst"
    USER = "user"


class DataLabel(StrEnum):
    """Provenance of a row. Surfaced in the UI so demo/estimated data is never mistaken for real data."""

    VERIFIED_API = "VERIFIED_API"
    HISTORICAL_DATASET = "HISTORICAL_DATASET"
    DEMO = "DEMO"
    AI_ESTIMATE = "AI_ESTIMATE"


class PositionGroup(StrEnum):
    GK = "GK"
    DEF = "DEF"
    MID = "MID"
    FWD = "FWD"


def sql_in(values: type[StrEnum]) -> str:
    """Render the members of a StrEnum as a SQL IN-list for CHECK constraints."""
    return ", ".join(f"'{v.value}'" for v in values)
