"""Shared FastAPI dependencies: current user, role checks, catalogue access gate."""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.security import TokenError, decode_token
from app.database import get_db
from app.models import Role, User

DbSession = Annotated[Session, Depends(get_db)]
_bearer = HTTPBearer(auto_error=False, description="Access token from POST /auth/login")


def _unauthorized(message: str = "Not authenticated.") -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, message, headers={"WWW-Authenticate": "Bearer"})


def get_optional_user(
    db: DbSession,
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User | None:
    """Resolve the user behind a bearer token, or None if no token was sent. Bad tokens are 401."""
    if creds is None:
        return None
    try:
        payload = decode_token(creds.credentials, "access")
    except TokenError:
        raise _unauthorized("Invalid or expired token.") from None
    # Load from the database on every request so deactivation and role changes apply immediately.
    user = db.get(User, payload.user_id)
    if user is None or not user.is_active:
        raise _unauthorized("Invalid or expired token.")
    return user


def get_current_user(user: Annotated[User | None, Depends(get_optional_user)]) -> User:
    if user is None:
        raise _unauthorized()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: Role) -> Callable[[User], User]:
    """Dependency factory: 403 unless the user's role is one of `roles`."""
    allowed = {r.value for r in roles}

    def checker(user: CurrentUser) -> User:
        if user.role not in allowed:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You don't have permission to do that.")
        return user

    return checker


AdminUser = Annotated[User, Depends(require_roles(Role.ADMIN))]


def catalogue_access(user: Annotated[User | None, Depends(get_optional_user)]) -> None:
    """Gate for read-only football data. Open by default; set REQUIRE_AUTH_FOR_DATA=true to require login."""
    if get_settings().require_auth_for_data and user is None:
        raise _unauthorized("Please sign in to view football data.")


CatalogueAccess = Depends(catalogue_access)
