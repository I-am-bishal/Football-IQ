"""Unit tests for pure helpers and for schema/config guarantees."""

from __future__ import annotations

import pytest
from alembic import command
from alembic.config import Config
from pydantic import ValidationError

from app.config import Settings
from app.core.security import TokenError, create_access_token, create_refresh_token, decode_token, hash_password, verify_password
from app.core.text import escape_like, normalize_text
from app.services.season_stats import aggregate_season, percentile_rank
from tests.conftest import BACKEND


def test_normalize_text():
    assert normalize_text("  Mbappé  ") == "mbappe"
    assert normalize_text("Ñúñez") == "nunez"
    assert normalize_text("Ødegaard") == "odegaard"
    assert normalize_text("Łukasz  Fabiański") == "lukasz fabianski"
    assert normalize_text("Müller") == normalize_text("MULLER")
    assert normalize_text("") == ""


def test_escape_like():
    assert escape_like("50%_off\\") == "50\\%\\_off\\\\"


def test_password_hashing():
    h = hash_password("s3cret-pass")
    assert h.startswith("$argon2id$") and h != hash_password("s3cret-pass")  # salted
    assert verify_password("s3cret-pass", h)
    assert not verify_password("wrong", h)
    assert not verify_password("anything", None)  # unknown user path never succeeds
    assert not verify_password("x", "not-a-hash")


def test_tokens_roundtrip_and_type_separation():
    access, seconds = create_access_token(7)
    assert seconds == 900
    p = decode_token(access, "access")
    assert p.user_id == 7 and p.token_type == "access"
    refresh, jti, _ = create_refresh_token(7)
    assert decode_token(refresh, "refresh").jti == jti
    with pytest.raises(TokenError):
        decode_token(access, "refresh")
    with pytest.raises(TokenError):
        decode_token(refresh, "access")
    with pytest.raises(TokenError):
        decode_token(access + "x", "access")


def test_percentile_rank_edge_cases():
    sample = [float(i) for i in range(10)]  # 0..9
    assert percentile_rank(sample, 9.0) == 95  # (9 below + 0.5) / 10
    assert percentile_rank(sample, 0.0) == 5
    assert percentile_rank(sample, 100.0) == 100
    assert percentile_rank(sample, -1.0) == 0
    assert percentile_rank(sample[:9], 4.0) is None  # fewer than 10 peers
    assert percentile_rank([], 1.0) is None


def _raw(**over):
    base = dict(club="A", appearances=1, minutes=900, goals=1, assists=1, xg=1.0, xa=1.0, key_passes=1, pass_pct=80.0, tackles=1, interceptions=1)
    return {**base, **over}


def test_aggregate_season_sums_and_weights():
    t = aggregate_season("2025/26", [_raw(club="A", minutes=1000, pass_pct=80.0), _raw(club="B", minutes=500, pass_pct=70.0, xg=0.5)])
    assert t.minutes == 1500 and t.goals == 2 and t.xg == 1.5 and t.club == "A / B"
    assert t.pass_pct == pytest.approx(76.666667, rel=1e-6)


def test_aggregate_season_single_row_is_exact():
    # float noise from (x * m) / m must never turn equal values into unequal ones
    assert aggregate_season("s", [_raw(pass_pct=87.3, minutes=2700)]).pass_pct == 87.3


def test_aggregate_season_unknown_is_contagious_not_zero():
    t = aggregate_season("s", [_raw(), _raw(xg=None, pass_pct=None, tackles=None)])
    assert t.xg is None and t.pass_pct is None and t.tackles is None
    assert t.xa == 2.0 and t.key_passes == 2  # fully known fields still total


def test_aggregate_season_zero_minutes():
    assert aggregate_season("s", [_raw(minutes=0)]).pass_pct is None


# ---------- config ----------
def test_production_requires_secrets(monkeypatch):
    with pytest.raises(ValidationError):
        Settings(app_env="production", database_url="postgresql://u:p@h/db", secret_key="")
    with pytest.raises(ValidationError):
        Settings(app_env="production", database_url="postgresql://u:p@h/db", secret_key="too-short")
    with pytest.raises(ValidationError):
        Settings(app_env="production", database_url="", secret_key="x" * 40)
    with pytest.raises(ValidationError):
        Settings(app_env="production", database_url="postgresql://u:p@h/db", secret_key="x" * 40, cors_origins="*")
    ok = Settings(app_env="production", database_url="postgres://u:p@h/db", secret_key="x" * 40, cors_origins="https://app.example.com/")
    assert ok.database_url == "postgresql+psycopg://u:p@h/db"  # managed-host URL rewritten for the driver
    assert ok.cors_origin_list == ["https://app.example.com"]


# ---------- schema ----------
def test_models_and_migrations_agree():
    """`alembic check` fails if a model changed without a migration."""
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "alembic"))
    command.check(cfg)


def test_database_constraints_reject_bad_rows(db, ids):
    from sqlalchemy.exc import IntegrityError

    from app.models import MarketValuation, Player, User

    with pytest.raises(IntegrityError):
        db.add(MarketValuation(player_id=ids["ana"], valuation_date="2020-01-01", value_eur=-1, data_label="DEMO"))
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        db.add(User(email="x@example.com", display_name="x", password_hash="h", role="root"))
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        p = db.get(Player, ids["ana"])
        p.position_group = "XXX"
        db.commit()
    db.rollback()
