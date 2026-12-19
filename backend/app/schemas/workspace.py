from __future__ import annotations

from datetime import datetime

from pydantic import Field, field_validator

from app.schemas.common import CamelModel
from app.schemas.football import PlayerOut


def _clean_name(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("Name must not be blank.")
    return v


class WatchlistCreate(CamelModel):
    name: str = Field(min_length=1, max_length=80)
    _clean = field_validator("name")(_clean_name)


class WatchlistRename(WatchlistCreate):
    pass


class WatchlistItemIn(CamelModel):
    note: str | None = Field(default=None, max_length=500)


class WatchlistSummary(CamelModel):
    id: int
    name: str
    item_count: int
    created_at: datetime


class WatchlistItemOut(CamelModel):
    player: PlayerOut
    note: str | None
    added_at: datetime


class WatchlistDetail(CamelModel):
    id: int
    name: str
    created_at: datetime
    items: list[WatchlistItemOut]


class ComparisonCreate(CamelModel):
    title: str = Field(min_length=1, max_length=120)
    player_ids: list[int] = Field(min_length=2, max_length=4)
    season: str = Field(min_length=4, max_length=16)
    _clean = field_validator("title")(_clean_name)


class ComparisonOut(CamelModel):
    id: int
    title: str
    player_ids: list[int]
    season: str
    created_at: datetime
