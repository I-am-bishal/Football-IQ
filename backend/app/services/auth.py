"""Account logic: registration, login, token issue/rotation/revocation."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import (
    TokenError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    needs_rehash,
    verify_password,
)
from app.models import RefreshToken, Role, User
from app.schemas.auth import TokenResponse, UserOut

INVALID_CREDENTIALS = "Incorrect email or password."


def _now() -> datetime:
    return datetime.now(UTC)


def issue_tokens(db: Session, user: User, family_id: str | None = None) -> TokenResponse:
    """Create an access + refresh pair and record the refresh token's jti. Caller commits.

    A new login starts a new token family; rotation passes the existing family_id along.
    """
    access, expires_in = create_access_token(user.id)
    refresh, jti, expires_at = create_refresh_token(user.id)
    db.add(RefreshToken(user_id=user.id, jti=jti, family_id=family_id or uuid.uuid4().hex, expires_at=expires_at))
    # Opportunistic housekeeping: forget this user's long-expired tokens.
    db.execute(delete(RefreshToken).where(RefreshToken.user_id == user.id, RefreshToken.expires_at < _now()))
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=expires_in,
        user=UserOut.model_validate(user),
    )


def revoke_all_tokens(db: Session, user_id: int) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=_now())
    )


def revoke_family(db: Session, family_id: str) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=_now())
    )


def register_user(db: Session, email: str, password: str, display_name: str) -> User:
    email = email.strip().lower()
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.")
    # Self-registration always yields the least-privileged role; admins promote users explicitly.
    user = User(email=email, display_name=display_name, password_hash=hash_password(password), role=Role.USER.value)
    db.add(user)
    try:
        db.flush()
    except IntegrityError:  # lost a race with a concurrent registration
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.") from None
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    # verify_password does equivalent work whether or not the user exists.
    ok = verify_password(password, user.password_hash if user else None)
    if user is None or not ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, INVALID_CREDENTIALS)
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account has been deactivated.")
    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
    user.last_login_at = _now()
    return user


def rotate_refresh_token(db: Session, token: str) -> TokenResponse:
    """Exchange a refresh token for a new pair. A reused (already revoked) token revokes that login's whole family."""
    invalid = HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired refresh token.")
    try:
        payload = decode_token(token, "refresh")
    except TokenError:
        raise invalid from None

    row = db.scalar(select(RefreshToken).where(RefreshToken.jti == payload.jti).with_for_update())
    if row is None or row.user_id != payload.user_id:
        raise invalid
    if row.revoked_at is not None:
        # A token that was already rotated or logged out is being replayed: it may have been stolen, so end
        # this login's whole chain. Other devices (other families) are unaffected.
        revoke_family(db, row.family_id)
        db.commit()
        raise invalid
    user = db.get(User, row.user_id)
    if user is None or not user.is_active:
        raise invalid

    row.revoked_at = _now()
    return issue_tokens(db, user, family_id=row.family_id)


def revoke_refresh_token(db: Session, token: str) -> None:
    """Logout. Silent on bad input: the client is discarding the token either way."""
    try:
        payload = decode_token(token, "refresh")
    except TokenError:
        return
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.jti == payload.jti, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=_now())
    )
