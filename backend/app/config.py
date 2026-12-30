"""Application settings, loaded from environment variables (and .env in development)."""

from __future__ import annotations

import logging
import secrets
from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

log = logging.getLogger(__name__)

_DEV_DATABASE_URL = "postgresql+psycopg://footballiq:footballiq_dev@localhost:5432/footballiq"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"  # development | test | production
    database_url: str = ""
    secret_key: str = ""
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    cors_origins: str = "http://localhost:5173"
    rate_limit_enabled: bool = True
    require_auth_for_data: bool = False
    # Model serving (custom predictions, scenarios). Defaults point at the repo's ml/ folder next to backend/.
    # Player photos. OFF by default: the API never returns an image URL unless this is true, whatever is stored in the database.
    # Turn it on only after the image licences are verified (see docs/DATA_FORMAT.md, "Player images").
    player_images_enabled: bool = False
    ml_repo_root: str = ""
    ml_artifacts_dir: str = ""

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    @model_validator(mode="after")
    def _finalise(self) -> "Settings":
        # Managed hosts hand out "postgres://" or "postgresql://"; SQLAlchemy needs the driver name.
        url = self.database_url
        if not url:
            if self.is_production:
                raise ValueError("DATABASE_URL must be set in production.")
            url = _DEV_DATABASE_URL
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                url = "postgresql+psycopg://" + url[len(prefix):]
        self.database_url = url

        if not self.secret_key:
            if self.is_production:
                raise ValueError("SECRET_KEY must be set in production.")
            self.secret_key = secrets.token_urlsafe(48)
            log.warning("SECRET_KEY is not set: using an ephemeral key. Tokens become invalid on restart.")
        elif self.is_production and len(self.secret_key) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters in production.")

        if self.is_production and "*" in self.cors_origin_list:
            raise ValueError("CORS_ORIGINS must list explicit origins in production, not '*'.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
