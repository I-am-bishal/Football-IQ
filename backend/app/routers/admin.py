"""Administrator-only user management."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select

from app.deps import AdminUser, DbSession
from app.models import Role, User
from app.schemas.auth import AdminUserUpdate, UserOut
from app.schemas.common import Paged
from app.services.auth import revoke_all_tokens

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=Paged[UserOut])
def list_users(
    _: AdminUser,
    db: DbSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
) -> Paged[UserOut]:
    total = db.scalar(select(func.count()).select_from(User)) or 0
    rows = db.scalars(select(User).order_by(User.id).limit(page_size).offset((page - 1) * page_size)).all()
    return Paged[UserOut](items=[UserOut.model_validate(u) for u in rows], total=total, page=page, page_size=page_size)


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, body: AdminUserUpdate, admin: AdminUser, db: DbSession) -> UserOut:
    # Lock the row so two admins can't race each other into having no active admin.
    user = db.scalar(select(User).where(User.id == user_id).with_for_update())
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found.")

    demoting = body.role is not None and body.role.value != Role.ADMIN.value and user.role == Role.ADMIN.value
    deactivating = body.is_active is False and user.is_active
    if user.id == admin.id and (demoting or deactivating):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You can't remove your own admin access or deactivate yourself.")
    if (demoting or (deactivating and user.role == Role.ADMIN.value)):
        others = db.scalar(
            select(func.count()).select_from(User).where(User.role == Role.ADMIN.value, User.is_active.is_(True), User.id != user.id)
        )
        if not others:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "At least one active administrator must remain.")

    if body.role is not None:
        user.role = body.role.value
    if body.is_active is not None:
        user.is_active = body.is_active
        if not body.is_active:
            revoke_all_tokens(db, user.id)
    db.commit()
    return UserOut.model_validate(user)
