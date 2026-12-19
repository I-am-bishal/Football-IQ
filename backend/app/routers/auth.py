from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response, status

from app.core.ratelimit import client_ip, limiter
from app.core.security import hash_password, verify_password
from app.deps import CurrentUser, DbSession
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UpdateProfileRequest,
    UserOut,
)
from app.services import auth as svc

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, request: Request, db: DbSession) -> TokenResponse:
    limiter.check(f"register:{client_ip(request)}", limit=10, window_seconds=3600)
    user = svc.register_user(db, body.email, body.password, body.display_name)
    tokens = svc.issue_tokens(db, user)
    db.commit()
    return tokens


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, request: Request, db: DbSession) -> TokenResponse:
    limiter.check(f"login-ip:{client_ip(request)}", limit=20, window_seconds=60)
    limiter.check(f"login-email:{body.email.lower()}", limit=8, window_seconds=300)
    user = svc.authenticate(db, body.email, body.password)
    tokens = svc.issue_tokens(db, user)
    db.commit()
    return tokens


@router.post("/refresh", response_model=TokenResponse)
def refresh(body: RefreshRequest, request: Request, db: DbSession) -> TokenResponse:
    limiter.check(f"refresh-ip:{client_ip(request)}", limit=60, window_seconds=60)
    tokens = svc.rotate_refresh_token(db, body.refresh_token)
    db.commit()
    return tokens


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(body: RefreshRequest, db: DbSession) -> Response:
    svc.revoke_refresh_token(db, body.refresh_token)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


@router.patch("/me", response_model=UserOut)
def update_me(body: UpdateProfileRequest, user: CurrentUser, db: DbSession) -> UserOut:
    user.display_name = body.display_name
    db.commit()
    return UserOut.model_validate(user)


@router.post("/change-password", response_model=TokenResponse)
def change_password(body: ChangePasswordRequest, user: CurrentUser, db: DbSession) -> TokenResponse:
    limiter.check(f"change-password:{user.id}", limit=5, window_seconds=300)
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect.")
    user.password_hash = hash_password(body.new_password)
    # Sign out every other session, then hand this one a fresh pair.
    svc.revoke_all_tokens(db, user.id)
    tokens = svc.issue_tokens(db, user)
    db.commit()
    return tokens
