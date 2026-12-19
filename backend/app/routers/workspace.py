"""Per-user content: favourites, watchlists and saved comparisons.

Ownership rule: every query is scoped to the current user. Another user's resource is reported as
404 (not 403) so ids can't be probed.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.deps import CurrentUser, DbSession
from app.models import Player, SavedComparison, Season, Watchlist, WatchlistItem
from app.schemas.football import PlayerOut
from app.schemas.workspace import (
    ComparisonCreate,
    ComparisonOut,
    WatchlistCreate,
    WatchlistDetail,
    WatchlistItemIn,
    WatchlistItemOut,
    WatchlistRename,
    WatchlistSummary,
)
from app.services.compare import season_id
from app.services.players import get_players_by_ids

router = APIRouter(tags=["workspace"])

MAX_WATCHLISTS = 50
MAX_ITEMS_PER_LIST = 500
MAX_COMPARISONS = 100


# ---------- helpers ----------
def _own_watchlist(db: Session, user_id: int, watchlist_id: int) -> Watchlist:
    wl = db.scalar(
        select(Watchlist).where(Watchlist.id == watchlist_id, Watchlist.user_id == user_id, Watchlist.is_favorites.is_(False))
    )
    if wl is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Watchlist not found.")
    return wl


def _favorites(db: Session, user_id: int, create: bool) -> Watchlist | None:
    wl = db.scalar(select(Watchlist).where(Watchlist.user_id == user_id, Watchlist.is_favorites.is_(True)))
    if wl is None and create:
        wl = Watchlist(user_id=user_id, name="Favourites", is_favorites=True)
        db.add(wl)
        db.flush()
    return wl


def _require_player(db: Session, player_id: int) -> None:
    if db.scalar(select(Player.id).where(Player.id == player_id)) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Player {player_id} was not found.")


def _items_out(db: Session, wl: Watchlist) -> list[WatchlistItemOut]:
    rows = db.scalars(
        select(WatchlistItem).where(WatchlistItem.watchlist_id == wl.id).order_by(WatchlistItem.added_at.desc(), WatchlistItem.player_id)
    ).all()
    players = get_players_by_ids(db, [r.player_id for r in rows])
    # A player with no recorded valuation isn't in the read model; skip rather than fail.
    return [WatchlistItemOut(player=players[r.player_id], note=r.note, added_at=r.added_at) for r in rows if r.player_id in players]


def _add_item(db: Session, wl: Watchlist, player_id: int, note: str | None) -> None:
    _require_player(db, player_id)
    existing = db.get(WatchlistItem, (wl.id, player_id))
    if existing is not None:
        existing.note = note if note is not None else existing.note
        return
    count = db.scalar(select(func.count()).select_from(WatchlistItem).where(WatchlistItem.watchlist_id == wl.id)) or 0
    if count >= MAX_ITEMS_PER_LIST:
        raise HTTPException(status.HTTP_409_CONFLICT, f"A list can hold at most {MAX_ITEMS_PER_LIST} players.")
    db.add(WatchlistItem(watchlist_id=wl.id, player_id=player_id, note=note))


# ---------- favourites ----------
@router.get("/favorites", response_model=list[PlayerOut], summary="List favourite players")
def list_favorites(user: CurrentUser, db: DbSession) -> list[PlayerOut]:
    wl = _favorites(db, user.id, create=False)
    return [i.player for i in _items_out(db, wl)] if wl else []


@router.put("/favorites/{player_id}", status_code=status.HTTP_204_NO_CONTENT)
def add_favorite(player_id: int, user: CurrentUser, db: DbSession) -> Response:
    wl = _favorites(db, user.id, create=True)
    assert wl is not None
    _add_item(db, wl, player_id, None)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/favorites/{player_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_favorite(player_id: int, user: CurrentUser, db: DbSession) -> Response:
    wl = _favorites(db, user.id, create=False)
    item = db.get(WatchlistItem, (wl.id, player_id)) if wl else None
    if item is not None:
        db.delete(item)
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- watchlists ----------
@router.get("/watchlists", response_model=list[WatchlistSummary])
def list_watchlists(user: CurrentUser, db: DbSession) -> list[WatchlistSummary]:
    rows = db.execute(
        select(Watchlist, func.count(WatchlistItem.player_id))
        .outerjoin(WatchlistItem, WatchlistItem.watchlist_id == Watchlist.id)
        .where(Watchlist.user_id == user.id, Watchlist.is_favorites.is_(False))
        .group_by(Watchlist.id)
        .order_by(Watchlist.created_at.desc(), Watchlist.id.desc())
    ).all()
    return [WatchlistSummary(id=w.id, name=w.name, item_count=n, created_at=w.created_at) for w, n in rows]


@router.post("/watchlists", response_model=WatchlistSummary, status_code=status.HTTP_201_CREATED)
def create_watchlist(body: WatchlistCreate, user: CurrentUser, db: DbSession) -> WatchlistSummary:
    count = db.scalar(select(func.count()).select_from(Watchlist).where(Watchlist.user_id == user.id, Watchlist.is_favorites.is_(False))) or 0
    if count >= MAX_WATCHLISTS:
        raise HTTPException(status.HTTP_409_CONFLICT, f"You can have at most {MAX_WATCHLISTS} watchlists.")
    wl = Watchlist(user_id=user.id, name=body.name)
    db.add(wl)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "You already have a watchlist with that name.") from None
    return WatchlistSummary(id=wl.id, name=wl.name, item_count=0, created_at=wl.created_at)


@router.get("/watchlists/{watchlist_id}", response_model=WatchlistDetail)
def get_watchlist(watchlist_id: int, user: CurrentUser, db: DbSession) -> WatchlistDetail:
    wl = _own_watchlist(db, user.id, watchlist_id)
    return WatchlistDetail(id=wl.id, name=wl.name, created_at=wl.created_at, items=_items_out(db, wl))


@router.patch("/watchlists/{watchlist_id}", response_model=WatchlistSummary)
def rename_watchlist(watchlist_id: int, body: WatchlistRename, user: CurrentUser, db: DbSession) -> WatchlistSummary:
    wl = _own_watchlist(db, user.id, watchlist_id)
    wl.name = body.name
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "You already have a watchlist with that name.") from None
    n = db.scalar(select(func.count()).select_from(WatchlistItem).where(WatchlistItem.watchlist_id == wl.id)) or 0
    return WatchlistSummary(id=wl.id, name=wl.name, item_count=n, created_at=wl.created_at)


@router.delete("/watchlists/{watchlist_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_watchlist(watchlist_id: int, user: CurrentUser, db: DbSession) -> Response:
    db.delete(_own_watchlist(db, user.id, watchlist_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/watchlists/{watchlist_id}/items/{player_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Add a player (or update its note)")
def put_watchlist_item(
    watchlist_id: int, player_id: int, user: CurrentUser, db: DbSession, body: WatchlistItemIn | None = None
) -> Response:
    wl = _own_watchlist(db, user.id, watchlist_id)
    _add_item(db, wl, player_id, body.note if body else None)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/watchlists/{watchlist_id}/items/{player_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_watchlist_item(watchlist_id: int, player_id: int, user: CurrentUser, db: DbSession) -> Response:
    wl = _own_watchlist(db, user.id, watchlist_id)
    item = db.get(WatchlistItem, (wl.id, player_id))
    if item is not None:
        db.delete(item)
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- saved comparisons ----------
def _comparison_out(c: SavedComparison, season_label: str) -> ComparisonOut:
    return ComparisonOut(id=c.id, title=c.title, player_ids=list(c.player_ids), season=season_label, created_at=c.created_at)


@router.get("/comparisons", response_model=list[ComparisonOut])
def list_comparisons(user: CurrentUser, db: DbSession) -> list[ComparisonOut]:
    rows = db.execute(
        select(SavedComparison, Season.label)
        .join(Season, Season.id == SavedComparison.season_id)
        .where(SavedComparison.user_id == user.id)
        .order_by(SavedComparison.created_at.desc(), SavedComparison.id.desc())
    ).all()
    return [_comparison_out(c, label) for c, label in rows]


@router.post("/comparisons", response_model=ComparisonOut, status_code=status.HTTP_201_CREATED)
def create_comparison(body: ComparisonCreate, user: CurrentUser, db: DbSession) -> ComparisonOut:
    if len(set(body.player_ids)) != len(body.player_ids):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Each player can only be selected once.")
    count = db.scalar(select(func.count()).select_from(SavedComparison).where(SavedComparison.user_id == user.id)) or 0
    if count >= MAX_COMPARISONS:
        raise HTTPException(status.HTTP_409_CONFLICT, f"You can save at most {MAX_COMPARISONS} comparisons.")
    sid = season_id(db, body.season)
    found = set(db.scalars(select(Player.id).where(Player.id.in_(body.player_ids))).all())
    missing = [i for i in body.player_ids if i not in found]
    if missing:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Player(s) not found: {', '.join(map(str, missing))}.")
    comparison = SavedComparison(user_id=user.id, title=body.title, player_ids=body.player_ids, season_id=sid)
    db.add(comparison)
    db.commit()
    return _comparison_out(comparison, body.season)


@router.get("/comparisons/{comparison_id}", response_model=ComparisonOut)
def get_comparison(comparison_id: int, user: CurrentUser, db: DbSession) -> ComparisonOut:
    row = db.execute(
        select(SavedComparison, Season.label)
        .join(Season, Season.id == SavedComparison.season_id)
        .where(SavedComparison.id == comparison_id, SavedComparison.user_id == user.id)
    ).first()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Comparison not found.")
    return _comparison_out(*row)


@router.delete("/comparisons/{comparison_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comparison(comparison_id: int, user: CurrentUser, db: DbSession) -> Response:
    c = db.scalar(select(SavedComparison).where(SavedComparison.id == comparison_id, SavedComparison.user_id == user.id))
    if c is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Comparison not found.")
    db.delete(c)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
