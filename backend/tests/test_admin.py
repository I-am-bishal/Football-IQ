from __future__ import annotations

from app.models import Role
from tests.conftest import bearer, login, make_user


def test_admin_endpoints_require_authentication_and_the_admin_role(client, db, user_headers):
    assert client.get("/admin/users").status_code == 401
    assert client.get("/admin/users", headers=user_headers).status_code == 403
    make_user(db, "analyst@example.com", Role.ANALYST)
    analyst = bearer(login(client, "analyst@example.com"))
    assert client.get("/admin/users", headers=analyst).status_code == 403
    assert client.patch("/admin/users/1", headers=analyst, json={"role": "admin"}).status_code == 403


def test_admin_lists_users_with_pagination(client, db, admin_headers):
    for i in range(4):
        make_user(db, f"p{i}@example.com")
    r = client.get("/admin/users?page=2&page_size=2", headers=admin_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 5 and body["page"] == 2 and len(body["items"]) == 2
    assert all("passwordHash" not in u for u in body["items"])


def test_admin_can_change_roles(client, db, admin_headers):
    u = make_user(db, "promote@example.com")
    r = client.patch(f"/admin/users/{u.id}", headers=admin_headers, json={"role": "analyst"})
    assert r.status_code == 200 and r.json()["role"] == "analyst"
    assert client.patch(f"/admin/users/{u.id}", headers=admin_headers, json={"role": "superuser"}).status_code == 422
    assert client.patch("/admin/users/999999", headers=admin_headers, json={"role": "user"}).status_code == 404


def test_admin_cannot_remove_their_own_access(client, db, admin_headers):
    me = client.get("/auth/me", headers=admin_headers).json()
    assert client.patch(f"/admin/users/{me['id']}", headers=admin_headers, json={"role": "user"}).status_code == 400
    assert client.patch(f"/admin/users/{me['id']}", headers=admin_headers, json={"isActive": False}).status_code == 400


def test_sole_admin_cannot_demote_themselves(client, db, admin_headers):
    other = make_user(db, "admin2@example.com", Role.ADMIN)
    # Two admins: demoting one is fine.
    assert client.patch(f"/admin/users/{other.id}", headers=admin_headers, json={"role": "user"}).status_code == 200
    # Now only one admin is left and it is the caller, so the self-protection rule applies.
    me = client.get("/auth/me", headers=admin_headers).json()
    assert client.patch(f"/admin/users/{me['id']}", headers=admin_headers, json={"role": "analyst"}).status_code == 400
