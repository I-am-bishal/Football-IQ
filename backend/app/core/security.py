"""Password hashing (argon2id) and JWT creation/validation."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.config import get_settings

ALGORITHM = "HS256"
TokenType = Literal["access", "refresh"]

_hasher = PasswordHasher()  # argon2id with library defaults (RFC 9106 low-memory profile)
# Verified against when the account does not exist, so response time doesn't reveal which emails are registered.
_DUMMY_HASH = _hasher.hash("football-iq-dummy-password")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    try:
        return _hasher.verify(password_hash or _DUMMY_HASH, password) and password_hash is not None
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


class TokenError(Exception):
    """Raised for any invalid, expired or wrong-type token."""


@dataclass(frozen=True)
class TokenPayload:
    user_id: int
    jti: str
    token_type: TokenType
    expires_at: datetime


def _encode(user_id: int, token_type: TokenType, lifetime: timedelta) -> tuple[str, str, datetime]:
    now = datetime.now(UTC)
    jti = uuid.uuid4().hex
    expires = now + lifetime
    token = jwt.encode(
        {"sub": str(user_id), "type": token_type, "jti": jti, "iat": now, "exp": expires},
        get_settings().secret_key,
        algorithm=ALGORITHM,
    )
    return token, jti, expires


def create_access_token(user_id: int) -> tuple[str, int]:
    """Returns (token, lifetime in seconds)."""
    minutes = get_settings().access_token_minutes
    token, _, _ = _encode(user_id, "access", timedelta(minutes=minutes))
    return token, minutes * 60


def create_refresh_token(user_id: int) -> tuple[str, str, datetime]:
    """Returns (token, jti, expires_at). The jti is stored server-side so the token can be revoked."""
    return _encode(user_id, "refresh", timedelta(days=get_settings().refresh_token_days))


def decode_token(token: str, expected_type: TokenType) -> TokenPayload:
    try:
        # Algorithm is pinned: never trust the token header to choose it.
        data = jwt.decode(
            token,
            get_settings().secret_key,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub", "jti", "type"]},
        )
        if data["type"] != expected_type:
            raise TokenError("wrong token type")
        return TokenPayload(
            user_id=int(data["sub"]),
            jti=str(data["jti"]),
            token_type=expected_type,
            expires_at=datetime.fromtimestamp(data["exp"], UTC),
        )
    except (jwt.PyJWTError, ValueError, KeyError) as exc:
        raise TokenError(str(exc)) from exc
