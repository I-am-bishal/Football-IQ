from __future__ import annotations

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from sqlalchemy import select

from app.config import get_settings
from app.models import RefreshToken, Role, User
from tests.conftest import PASSWORD, bearer, login, make_user


def register(client, email="new@example.com", password=PASSWORD, name="New User"):
    return client.post("/auth/register", json={"email": email, "password": password, "displayName": name})


def test_register_returns_tokens_and_least_privileged_role(client, db):
    r = register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["tokenType"] == "bearer" and body["expiresIn"] == 15 * 60
    assert body["user"]["role"] == "user"
    assert "passwordHash" not in body["user"] and "password" not in str(body["user"]).lower()
    stored = db.scalar(select(User).where(User.email == "new@example.com"))
    assert stored.password_hash.startswith("$argon2id$")


def test_register_cannot_choose_a_role(client):
    r = client.post("/auth/register", json={"email": "sneaky@example.com", "password": PASSWORD, "displayName": "S", "role": "admin"})
    assert r.status_code == 201
    assert r.json()["user"]["role"] == "user"


def test_register_duplicate_email_is_case_insensitive(client):
    assert register(client, "Dup@Example.com").status_code == 201
    r = register(client, "dup@example.COM")
    assert r.status_code == 409


@pytest.mark.parametrize(
    "payload,fragment",
    [
        ({"email": "not-an-email", "password": PASSWORD, "displayName": "x"}, "email"),
        ({"email": "a@example.com", "password": "short", "displayName": "x"}, "at least 8"),
        ({"email": "a@example.com", "password": "12345678", "displayName": "x"}, "digits only"),
        ({"email": "a@example.com", "password": PASSWORD, "displayName": "   "}, "blank"),
        ({"email": "a@example.com", "password": "x" * 200, "displayName": "x"}, "at most"),
    ],
)
def test_register_validation_gives_readable_errors(client, payload, fragment):
    r = client.post("/auth/register", json=payload)
    assert r.status_code == 422
    body = r.json()
    assert isinstance(body["detail"], str) and fragment in body["detail"].lower()
    assert body["errors"]


def test_login_and_me(client, db):
    make_user(db, "Mixed@Example.com")
    tokens = login(client, "mixed@example.com")
    me = client.get("/auth/me", headers=bearer(tokens))
    assert me.status_code == 200 and me.json()["email"] == "mixed@example.com"
    assert login(client, "MIXED@EXAMPLE.COM")["user"]["id"] == me.json()["id"]  # email is case-insensitive


def test_login_failures_are_indistinguishable(client, db):
    make_user(db, "real@example.com")
    wrong_pw = client.post("/auth/login", json={"email": "real@example.com", "password": "wrong-password"})
    no_user = client.post("/auth/login", json={"email": "ghost@example.com", "password": "wrong-password"})
    assert wrong_pw.status_code == no_user.status_code == 401
    assert wrong_pw.json() == no_user.json()


def test_deactivated_account_cannot_login(client, db):
    make_user(db, "off@example.com", active=False)
    r = client.post("/auth/login", json={"email": "off@example.com", "password": PASSWORD})
    assert r.status_code == 403


def test_me_requires_a_valid_access_token(client, db):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
    secret = get_settings().secret_key
    user = make_user(db, "tok@example.com")
    now = datetime.now(UTC)

    def forge(**over):
        claims = {"sub": str(user.id), "type": "access", "jti": "x", "iat": now, "exp": now + timedelta(minutes=5), **over}
        return jwt.encode(claims, secret, algorithm="HS256")

    ok = client.get("/auth/me", headers={"Authorization": f"Bearer {forge()}"})
    assert ok.status_code == 200
    expired = client.get("/auth/me", headers={"Authorization": f"Bearer {forge(exp=now - timedelta(minutes=1))}"})
    assert expired.status_code == 401
    wrong_type = client.get("/auth/me", headers={"Authorization": f"Bearer {forge(type='refresh')}"})
    assert wrong_type.status_code == 401
    bad_sig = jwt.encode({"sub": str(user.id), "type": "access", "jti": "x", "exp": now + timedelta(minutes=5)}, "other-secret-other-secret-other-secret", algorithm="HS256")
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {bad_sig}"}).status_code == 401
    none_alg = jwt.encode({"sub": str(user.id), "type": "access", "jti": "x", "exp": now + timedelta(minutes=5)}, None, algorithm="none")
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {none_alg}"}).status_code == 401


def test_refresh_rotates_and_reuse_revokes_the_whole_family(client, db):
    make_user(db, "rot@example.com")
    t1 = login(client, "rot@example.com")
    r2 = client.post("/auth/refresh", json={"refreshToken": t1["refreshToken"]})
    assert r2.status_code == 200
    t2 = r2.json()
    assert t2["refreshToken"] != t1["refreshToken"]
    # Replaying the already-rotated token is treated as theft: rejected, and the new token dies too.
    replay = client.post("/auth/refresh", json={"refreshToken": t1["refreshToken"]})
    assert replay.status_code == 401
    assert client.post("/auth/refresh", json={"refreshToken": t2["refreshToken"]}).status_code == 401
    active = db.scalars(select(RefreshToken).where(RefreshToken.revoked_at.is_(None))).all()
    assert active == []


def test_replay_only_ends_that_logins_chain_not_other_devices(client, db):
    make_user(db, "multi@example.com")
    laptop, phone = login(client, "multi@example.com"), login(client, "multi@example.com")
    laptop2 = client.post("/auth/refresh", json={"refreshToken": laptop["refreshToken"]}).json()
    # A stale laptop tab replays the old token: the laptop's chain dies...
    assert client.post("/auth/refresh", json={"refreshToken": laptop["refreshToken"]}).status_code == 401
    assert client.post("/auth/refresh", json={"refreshToken": laptop2["refreshToken"]}).status_code == 401
    # ...but the phone, a separate login, stays signed in.
    assert client.post("/auth/refresh", json={"refreshToken": phone["refreshToken"]}).status_code == 200


def test_logged_out_token_replay_does_not_sign_out_other_sessions(client, db):
    make_user(db, "stale@example.com")
    a, b = login(client, "stale@example.com"), login(client, "stale@example.com")
    client.post("/auth/logout", json={"refreshToken": a["refreshToken"]})
    assert client.post("/auth/refresh", json={"refreshToken": a["refreshToken"]}).status_code == 401
    assert client.post("/auth/refresh", json={"refreshToken": b["refreshToken"]}).status_code == 200


def test_access_token_cannot_be_used_to_refresh(client, db):
    make_user(db, "x@example.com")
    t = login(client, "x@example.com")
    assert client.post("/auth/refresh", json={"refreshToken": t["accessToken"]}).status_code == 401


def test_logout_revokes_refresh_token_and_is_idempotent(client, db):
    make_user(db, "out@example.com")
    t = login(client, "out@example.com")
    assert client.post("/auth/logout", json={"refreshToken": t["refreshToken"]}).status_code == 204
    assert client.post("/auth/refresh", json={"refreshToken": t["refreshToken"]}).status_code == 401
    assert client.post("/auth/logout", json={"refreshToken": t["refreshToken"]}).status_code == 204
    assert client.post("/auth/logout", json={"refreshToken": "not-a-real-token-at-all"}).status_code == 204


def test_change_password(client, db):
    make_user(db, "pw@example.com")
    old = login(client, "pw@example.com")
    other_session = login(client, "pw@example.com")
    bad = client.post("/auth/change-password", headers=bearer(old), json={"currentPassword": "nope-nope-nope", "newPassword": "a-brand-new-pass"})
    assert bad.status_code == 400
    ok = client.post("/auth/change-password", headers=bearer(old), json={"currentPassword": PASSWORD, "newPassword": "a-brand-new-pass"})
    assert ok.status_code == 200
    # Other sessions are signed out; the current one gets a fresh pair.
    assert client.post("/auth/refresh", json={"refreshToken": other_session["refreshToken"]}).status_code == 401
    assert client.post("/auth/refresh", json={"refreshToken": ok.json()["refreshToken"]}).status_code == 200
    assert client.post("/auth/login", json={"email": "pw@example.com", "password": PASSWORD}).status_code == 401
    assert login(client, "pw@example.com", "a-brand-new-pass")


def test_update_profile(client, db):
    make_user(db, "me@example.com")
    h = bearer(login(client, "me@example.com"))
    r = client.patch("/auth/me", headers=h, json={"displayName": "  Scout Sam  "})
    assert r.status_code == 200 and r.json()["displayName"] == "Scout Sam"
    assert client.patch("/auth/me", headers=h, json={"displayName": " "}).status_code == 422


def test_deactivation_takes_effect_immediately(client, db, admin_headers):
    victim = make_user(db, "victim@example.com")
    t = login(client, "victim@example.com")
    assert client.get("/auth/me", headers=bearer(t)).status_code == 200
    r = client.patch(f"/admin/users/{victim.id}", headers=admin_headers, json={"isActive": False})
    assert r.status_code == 200
    assert client.get("/auth/me", headers=bearer(t)).status_code == 401  # access token dies at once
    assert client.post("/auth/refresh", json={"refreshToken": t["refreshToken"]}).status_code == 401


def test_login_is_rate_limited(client, db):
    get_settings().rate_limit_enabled = True
    make_user(db, "rl@example.com")
    codes = [client.post("/auth/login", json={"email": "rl@example.com", "password": "wrong-password"}).status_code for _ in range(9)]
    assert codes[:8] == [401] * 8
    assert codes[8] == 429
    blocked = client.post("/auth/login", json={"email": "rl@example.com", "password": PASSWORD})
    assert blocked.status_code == 429 and int(blocked.headers["Retry-After"]) > 0


def test_register_is_rate_limited(client):
    get_settings().rate_limit_enabled = True
    codes = [register(client, f"u{i}@example.com").status_code for i in range(11)]
    assert codes[:10] == [201] * 10 and codes[10] == 429


def test_roles(client, db):
    assert {r.value for r in Role} == {"admin", "analyst", "user"}
