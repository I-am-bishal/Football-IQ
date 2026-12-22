"""Discovery, what-if scenarios and custom (hypothetical) predictions."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import Response

from app.core.ratelimit import client_ip, limiter
from app.deps import CatalogueAccess, DbSession
from app.models import Player
from app.routers.catalogue import Filters
from app.schemas.assistant import AssistantIn, AssistantOut
from app.schemas.insights import CustomPredictionIn, CustomPredictionOut, DiscoveryOut, ScenarioOut
from app.services import assistant as assistant_svc
from app.services import report as report_svc
from app.services import insights as svc
from app.services.modelserving import ModelUnavailable

router = APIRouter(tags=["insights"], dependencies=[CatalogueAccess])


@router.get("/discovery/valuation-gaps", response_model=DiscoveryOut, summary="Players whose recorded value differs most from the stats-only model")
def valuation_gaps(
    db: DbSession,
    filters: Filters,
    direction: Literal["under", "over"] = "under",
    min_minutes: Annotated[int | None, Query(ge=0, le=6000, description="minutes in the last completed season")] = None,
    only_outside_interval: bool = False,
    page: Annotated[int, Query(ge=1, le=10_000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
) -> DiscoveryOut:
    return svc.discover(db, svc.DiscoveryParams(filters, direction, min_minutes, only_outside_interval, page_size, (page - 1) * page_size))


@router.get("/players/{player_id}/scenarios", response_model=ScenarioOut, summary="What-if grid: age and performance sensitivity")
def player_scenarios(player_id: int, db: DbSession) -> ScenarioOut:
    if db.get(Player, player_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Player {player_id} was not found.")
    try:
        return svc.scenarios(db, player_id)
    except ModelUnavailable as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc


@router.post("/predict/custom", response_model=CustomPredictionOut, summary="Estimate for a hypothetical player (stats-only model)")
def predict_custom(body: CustomPredictionIn, db: DbSession, request: Request) -> CustomPredictionOut:
    limiter.check(f"custom:{client_ip(request)}", limit=30, window_seconds=60)
    try:
        return svc.custom_prediction(db, body)
    except ModelUnavailable as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc


@router.post("/assistant/query", response_model=AssistantOut, summary="Rule-based scouting assistant (no language model)")
def assistant_query(body: AssistantIn, db: DbSession, request: Request) -> AssistantOut:
    limiter.check(f"assistant:{client_ip(request)}", limit=60, window_seconds=60)
    return assistant_svc.answer(db, body)


@router.get("/players/{player_id}/report.pdf", summary="PDF scouting report", response_class=Response, responses={200: {"content": {"application/pdf": {}}}})
def player_report(player_id: int, db: DbSession, request: Request) -> Response:
    limiter.check(f"report:{client_ip(request)}", limit=10, window_seconds=60)
    try:
        data, filename = report_svc.build_pdf(db, player_id)
    except LookupError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Player {player_id} was not found.") from exc
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}"', "Cache-Control": "no-store"})
