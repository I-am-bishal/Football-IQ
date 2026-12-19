"""Shared Pydantic base. The API speaks camelCase to match the TypeScript contract in frontend/src/types.ts."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class Paged[T](CamelModel):
    items: list[T]
    total: int
    page: int
    page_size: int
