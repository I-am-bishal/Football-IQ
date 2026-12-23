"""Read-only football data: players, filters, dashboard, comparison, provenance metadata."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select

from app.deps import CatalogueAccess, DbSession
from app.models import ModelRegistry, Player
from app.models.base import PositionGroup
from app.schemas.common import Paged
from app.schemas.prediction import ModelOut, PredictionOut
from app.schemas.football import (
    CompareOut,
    DashboardOut,
    FilterOptionsOut,
    MetaOut,
    PlayerDetailOut,
    PlayerOut,
    SeasonStatOut,
    ValuationOut,
)
from app.services import compare as compare_svc
from app.services import dashboard as dashboard_svc
from app.services import players as players_svc
from app.services import prediction as prediction_svc
from app.services.season_stats import player_seasons
from app.services.snapshot import PlayerFilters

router = APIRouter(tags=["catalogue"], dependencies=[CatalogueAccess])


def _filters(
    q: Annotated[str | None, Query(max_length=100)] = None,
    league: Annotated[int | None, Query(ge=1)] = None,
    club: Annotated[int | None, Query(ge=1)] = None,
    position: PositionGroup | None = None,
    nat: Annotated[str | None, Query(max_length=80)] = None,
    age_min: Annotated[int | None, Query(ge=14, le=50)] = None,
    age_max: Annotated[int | None, Query(ge=14, le=50)] = None,
    value_min: Annotated[int | None, Query(ge=0)] = None,
    value_max: Annotated[int | None, Query(ge=0)] = None,
) -> PlayerFilters:
    if age_min is not None and age_max is not None and age_min > age_max:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "age_min must not exceed age_max.")
    if value_min is not None and value_max is not None and value_min > value_max:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "value_min must not exceed value_max.")
    return PlayerFilters(
        q=q,
        league_id=league,
        club_id=club,
        position=position.value if position else None,
        nationality=nat,
        age_min=age_min,
        age_max=age_max,
        value_min=value_min,
        value_max=value_max,
    )


Filters = Annotated[PlayerFilters, Depends(_filters)]


@router.get("/meta", response_model=MetaOut, summary="Data provenance summary")
def get_meta(db: DbSession) -> MetaOut:
    return players_svc.meta(db)


@router.get("/filters/options", response_model=FilterOptionsOut)
def get_filter_options(db: DbSession) -> FilterOptionsOut:
    return players_svc.filter_options(db)


@router.get("/dashboard/summary", response_model=DashboardOut)
def get_dashboard(db: DbSession, filters: Filters) -> DashboardOut:
    return dashboard_svc.dashboard(db, filters)


@router.get("/players", response_model=Paged[PlayerOut], summary="Search and list players")
def list_players(
    db: DbSession,
    filters: Filters,
    sort: Annotated[str, Query(description="name | age | currentValue | valueChange12m")] = "currentValue",
    dir: Literal["asc", "desc"] = "desc",
    page: Annotated[int, Query(ge=1, le=100_000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=players_svc.MAX_PAGE_SIZE)] = 20,
) -> Paged[PlayerOut]:
    return players_svc.list_players(db, filters, sort, dir, page, page_size)


@router.get("/players/{player_id}", response_model=PlayerDetailOut)
def get_player(player_id: int, db: DbSession) -> PlayerDetailOut:
    return players_svc.get_player_detail(db, player_id)


@router.get("/players/{player_id}/stats", response_model=list[SeasonStatOut])
def get_player_stats(player_id: int, db: DbSession) -> list[SeasonStatOut]:
    if players_svc.get_player(db, player_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Player {player_id} was not found.")
    return [t.to_out() for t in player_seasons(db, player_id)]


@router.get("/players/{player_id}/valuations", response_model=list[ValuationOut])
def get_player_valuations(player_id: int, db: DbSession) -> list[ValuationOut]:
    if players_svc.get_player(db, player_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Player {player_id} was not found.")
    return players_svc.player_valuations(db, player_id)


@router.get("/compare", response_model=CompareOut, summary="Compare 1-4 players over one season")
def get_compare(
    db: DbSession,
    ids: Annotated[str, Query(description="Comma-separated player ids, e.g. 1,2,3")],
    season: Annotated[str, Query(max_length=16)],
) -> CompareOut:
    try:
        parsed = [int(x) for x in ids.split(",") if x.strip()]
    except ValueError:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "ids must be a comma-separated list of integers.") from None
    return compare_svc.compare(db, parsed, season)


@router.get("/players/{player_id}/prediction", response_model=PredictionOut, summary="Model estimates for a player (AI_ESTIMATE)")
def player_prediction(player_id: int, db: DbSession) -> PredictionOut:
    if db.get(Player, player_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Player not found.")
    return prediction_svc.player_prediction(db, player_id)


@router.get("/models", response_model=list[ModelOut], summary="Active valuation models and their evaluation metrics")
def active_models(db: DbSession) -> list[ModelOut]:
    rows = db.scalars(select(ModelRegistry).where(ModelRegistry.is_active.is_(True)).order_by(ModelRegistry.variant)).all()
    return [ModelOut(version=m.version, algo=m.algo, variant=m.variant, trained_at=m.trained_at, data_cutoff=m.data_cutoff,
                     trained_on_demo_data=bool((m.metrics or {}).get("trained_on_demo_data", True)), metrics=m.metrics) for m in rows]
