"""Player profile extras: career timeline, performance totals, achievements. Read-only, same access rules as the catalogue."""

from __future__ import annotations

from fastapi import APIRouter

from app.deps import CatalogueAccess, DbSession
from app.schemas.profile import AchievementsOut, CareerOut, PerformanceOut, ValuationAnalysisOut
from app.services import profile as svc

router = APIRouter(tags=["profile"], dependencies=[CatalogueAccess])


@router.get("/players/{player_id}/career", response_model=CareerOut, summary="Transfer history, previous clubs and contract")
def get_career(player_id: int, db: DbSession) -> CareerOut:
    return svc.career(db, player_id)


@router.get("/players/{player_id}/performance", response_model=PerformanceOut, summary="Career totals, per-season and per-competition output")
def get_performance(player_id: int, db: DbSession) -> PerformanceOut:
    return svc.performance(db, player_id)


@router.get("/players/{player_id}/achievements", response_model=AchievementsOut, summary="Trophies, awards and records with their sources")
def get_achievements(player_id: int, db: DbSession) -> AchievementsOut:
    return svc.achievements(db, player_id)


@router.get("/players/{player_id}/valuation-analysis", response_model=ValuationAnalysisOut, summary="Peak, drawdown, growth and fee-vs-value over recorded valuations")
def get_valuation_analysis(player_id: int, db: DbSession) -> ValuationAnalysisOut:
    return svc.valuation_analysis(db, player_id)
