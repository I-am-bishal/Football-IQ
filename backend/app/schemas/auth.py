from __future__ import annotations

from datetime import datetime

from pydantic import EmailStr, Field, field_validator

from app.models.base import Role
from app.schemas.common import CamelModel

PASSWORD_MIN = 8
PASSWORD_MAX = 128


def _check_password(value: str) -> str:
    if len(value) < PASSWORD_MIN:
        raise ValueError(f"Password must be at least {PASSWORD_MIN} characters.")
    if len(value) > PASSWORD_MAX:
        raise ValueError(f"Password must be at most {PASSWORD_MAX} characters.")
    if value.strip() == "" or value.isdigit():
        raise ValueError("Password must not be blank or digits only.")
    return value


class RegisterRequest(CamelModel):
    email: EmailStr
    password: str
    display_name: str = Field(min_length=1, max_length=80)

    _pw = field_validator("password")(_check_password)

    @field_validator("display_name")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Display name must not be blank.")
        return v


class LoginRequest(CamelModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=PASSWORD_MAX)


class RefreshRequest(CamelModel):
    refresh_token: str = Field(min_length=10, max_length=2048)


class ChangePasswordRequest(CamelModel):
    current_password: str = Field(min_length=1, max_length=PASSWORD_MAX)
    new_password: str

    _pw = field_validator("new_password")(_check_password)


class UpdateProfileRequest(CamelModel):
    display_name: str = Field(min_length=1, max_length=80)

    @field_validator("display_name")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Display name must not be blank.")
        return v


class UserOut(CamelModel):
    id: int
    email: str
    display_name: str
    role: Role
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None = None


class TokenResponse(CamelModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # access-token lifetime in seconds
    user: UserOut


class AdminUserUpdate(CamelModel):
    role: Role | None = None
    is_active: bool | None = None
