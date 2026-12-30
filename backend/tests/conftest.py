"""Test harness: dedicated database, schema built by Alembic, clean tables for every test."""

from __future__ import annotations

import os
from pathlib import Path

# Must be set BEFORE the app is imported: settings and the engine are created at import time.
TEST_DB_URL = os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg://footballiq:footballiq_dev@localhost:5432/footballiq_test")
os.environ.update(
    APP_ENV="test",
    DATABASE_URL=TEST_DB_URL,
    SECRET_KEY="test-secret-key-0123456789abcdef0123456789",
    RATE_LIMIT_ENABLED="false",
    REQUIRE_AUTH_FOR_DATA="false",
)

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.core.ratelimit import limiter  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.database import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base, Role, User  # noqa: E402
from tests import dataset  # noqa: E402

BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session", autouse=True)
def schema() -> None:
    """Build the schema from scratch with Alembic, so the migration itself is exercised on every run."""
    db_name = engine.url.database or ""
    # Hard guard: this fixture drops the whole schema. It must never point at a real database.
    assert db_name.endswith("_test"), f"Refusing to run tests against database '{db_name}': its name must end in '_test'."
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "alembic"))
    command.upgrade(cfg, "head")


@pytest.fixture(autouse=True)
def clean_state():
    """Empty every table (keeping the schema) and reset the rate limiter before each test."""
    tables = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    limiter.reset()
    from app.services import dashboard as _dash

    _dash.clear_cache()
    settings = get_settings()
    original = (settings.rate_limit_enabled, settings.require_auth_for_data)
    yield
    settings.rate_limit_enabled, settings.require_auth_for_data = original


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def ids(db) -> dataset.Ids:
    return dataset.load(db)


# ---------- auth helpers ----------
PASSWORD = "correct-horse-battery"


def make_user(db, email: str, role: Role = Role.USER, password: str = PASSWORD, active: bool = True) -> User:
    user = User(email=email.lower(), display_name=email.split("@")[0], password_hash=hash_password(password), role=role.value, is_active=active)
    db.add(user)
    db.commit()
    return user


def login(client: TestClient, email: str, password: str = PASSWORD) -> dict:
    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()


def bearer(tokens: dict) -> dict[str, str]:
    return {"Authorization": f"Bearer {tokens['accessToken']}"}


@pytest.fixture
def user_headers(db, client) -> dict[str, str]:
    make_user(db, "user@example.com")
    return bearer(login(client, "user@example.com"))


@pytest.fixture
def admin_headers(db, client) -> dict[str, str]:
    make_user(db, "admin@example.com", Role.ADMIN)
    return bearer(login(client, "admin@example.com"))
