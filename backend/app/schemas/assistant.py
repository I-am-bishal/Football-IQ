from __future__ import annotations

from typing import Annotated

from pydantic import Field, StringConstraints

from app.schemas.common import CamelModel
from app.schemas.football import PlayerOut


class AssistantIn(CamelModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=300)]


class AssistantPlayer(CamelModel):
    player: PlayerOut
    recorded_eur: int
    estimate_eur: int | None = None
    low_eur: int | None = None
    high_eur: int | None = None
    ves: float | None = None


class AssistantOut(CamelModel):
    intent: str  # undervalued | overvalued | top_value | player | compare | help
    answer: str
    players: list[AssistantPlayer] = Field(default_factory=list)
    filters_used: dict[str, str | int] = Field(default_factory=dict)
    caveats: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    compare_ids: list[int] | None = None
    kind: str = "rule_based"  # no language model is involved: answers are assembled from database results
