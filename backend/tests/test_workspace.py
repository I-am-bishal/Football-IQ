from __future__ import annotations

import pytest

from tests.conftest import bearer, login, make_user

PROTECTED = [
    ("GET", "/favorites"),
    ("PUT", "/favorites/1"),
    ("GET", "/watchlists"),
    ("POST", "/watchlists"),
    ("GET", "/watchlists/1"),
    ("DELETE", "/watchlists/1"),
    ("PUT", "/watchlists/1/items/1"),
    ("GET", "/comparisons"),
    ("POST", "/comparisons"),
    ("GET", "/comparisons/1"),
    ("DELETE", "/comparisons/1"),
]


@pytest.mark.parametrize("method,path", PROTECTED)
def test_user_content_requires_login(client, method, path):
    assert client.request(method, path, json={}).status_code == 401


@pytest.fixture
def other_headers(db, client):
    make_user(db, "other@example.com")
    return bearer(login(client, "other@example.com"))


# ---------- favourites ----------
def test_favourites_add_list_remove(client, ids, user_headers):
    assert client.get("/favorites", headers=user_headers).json() == []
    assert client.put(f"/favorites/{ids['ana']}", headers=user_headers).status_code == 204
    assert client.put(f"/favorites/{ids['ana']}", headers=user_headers).status_code == 204  # idempotent
    assert client.put(f"/favorites/{ids['bruno']}", headers=user_headers).status_code == 204
    favs = client.get("/favorites", headers=user_headers).json()
    assert {p["name"] for p in favs} == {"Ana Striker", "Bruno Wing"}
    assert favs[0]["currentValue"] > 0  # full player objects, same shape as the catalogue
    assert client.delete(f"/favorites/{ids['ana']}", headers=user_headers).status_code == 204
    assert client.delete(f"/favorites/{ids['ana']}", headers=user_headers).status_code == 204  # idempotent
    assert [p["name"] for p in client.get("/favorites", headers=user_headers).json()] == ["Bruno Wing"]


def test_favourites_are_private_and_not_shown_as_watchlists(client, ids, user_headers, other_headers):
    client.put(f"/favorites/{ids['ana']}", headers=user_headers)
    assert client.get("/favorites", headers=other_headers).json() == []
    assert client.get("/watchlists", headers=user_headers).json() == []
    assert client.put("/favorites/999999", headers=user_headers).status_code == 404


# ---------- watchlists ----------
def test_watchlist_lifecycle(client, ids, user_headers):
    created = client.post("/watchlists", headers=user_headers, json={"name": "  Summer targets  "})
    assert created.status_code == 201
    wl = created.json()
    assert wl["name"] == "Summer targets" and wl["itemCount"] == 0

    assert client.put(f"/watchlists/{wl['id']}/items/{ids['ana']}", headers=user_headers, json={"note": "Elite finisher"}).status_code == 204
    assert client.put(f"/watchlists/{wl['id']}/items/{ids['gus']}", headers=user_headers).status_code == 204
    assert client.put(f"/watchlists/{wl['id']}/items/{ids['ana']}", headers=user_headers, json={"note": "Updated"}).status_code == 204  # upsert

    detail = client.get(f"/watchlists/{wl['id']}", headers=user_headers).json()
    assert len(detail["items"]) == 2
    ana = next(i for i in detail["items"] if i["player"]["name"] == "Ana Striker")
    assert ana["note"] == "Updated" and ana["player"]["currentValue"] == 40_000_000

    assert client.get("/watchlists", headers=user_headers).json()[0]["itemCount"] == 2
    renamed = client.patch(f"/watchlists/{wl['id']}", headers=user_headers, json={"name": "Targets"})
    assert renamed.status_code == 200 and renamed.json()["name"] == "Targets" and renamed.json()["itemCount"] == 2

    assert client.delete(f"/watchlists/{wl['id']}/items/{ids['gus']}", headers=user_headers).status_code == 204
    assert len(client.get(f"/watchlists/{wl['id']}", headers=user_headers).json()["items"]) == 1
    assert client.delete(f"/watchlists/{wl['id']}", headers=user_headers).status_code == 204
    assert client.get(f"/watchlists/{wl['id']}", headers=user_headers).status_code == 404


def test_watchlist_validation(client, ids, user_headers):
    assert client.post("/watchlists", headers=user_headers, json={"name": "  "}).status_code == 422
    assert client.post("/watchlists", headers=user_headers, json={"name": "x" * 81}).status_code == 422
    assert client.post("/watchlists", headers=user_headers, json={"name": "Dup"}).status_code == 201
    assert client.post("/watchlists", headers=user_headers, json={"name": "Dup"}).status_code == 409
    other = client.post("/watchlists", headers=user_headers, json={"name": "Other"}).json()
    assert client.patch(f"/watchlists/{other['id']}", headers=user_headers, json={"name": "Dup"}).status_code == 409
    assert client.put(f"/watchlists/{other['id']}/items/999999", headers=user_headers).status_code == 404
    long_note = client.put(f"/watchlists/{other['id']}/items/{ids['ana']}", headers=user_headers, json={"note": "n" * 501})
    assert long_note.status_code == 422


def test_users_cannot_see_or_touch_each_others_watchlists(client, ids, user_headers, other_headers):
    wl = client.post("/watchlists", headers=user_headers, json={"name": "Mine"}).json()
    client.put(f"/watchlists/{wl['id']}/items/{ids['ana']}", headers=user_headers)
    # Same status as a missing list, so ids can't be probed.
    assert client.get(f"/watchlists/{wl['id']}", headers=other_headers).status_code == 404
    assert client.patch(f"/watchlists/{wl['id']}", headers=other_headers, json={"name": "Hacked"}).status_code == 404
    assert client.put(f"/watchlists/{wl['id']}/items/{ids['bruno']}", headers=other_headers).status_code == 404
    assert client.delete(f"/watchlists/{wl['id']}/items/{ids['ana']}", headers=other_headers).status_code == 404
    assert client.delete(f"/watchlists/{wl['id']}", headers=other_headers).status_code == 404
    assert client.get("/watchlists", headers=other_headers).json() == []
    assert len(client.get(f"/watchlists/{wl['id']}", headers=user_headers).json()["items"]) == 1  # untouched


def test_different_users_may_reuse_a_watchlist_name(client, user_headers, other_headers):
    assert client.post("/watchlists", headers=user_headers, json={"name": "Shortlist"}).status_code == 201
    assert client.post("/watchlists", headers=other_headers, json={"name": "Shortlist"}).status_code == 201


# ---------- saved comparisons ----------
def test_saved_comparison_lifecycle(client, ids, user_headers, other_headers):
    body = {"title": " Strikers ", "playerIds": [ids["ana"], ids["bruno"]], "season": "2025/26"}
    created = client.post("/comparisons", headers=user_headers, json=body)
    assert created.status_code == 201
    c = created.json()
    assert c["title"] == "Strikers" and c["playerIds"] == [ids["ana"], ids["bruno"]] and c["season"] == "2025/26"
    assert client.get("/comparisons", headers=user_headers).json()[0]["id"] == c["id"]
    assert client.get(f"/comparisons/{c['id']}", headers=user_headers).json()["season"] == "2025/26"
    assert client.get(f"/comparisons/{c['id']}", headers=other_headers).status_code == 404
    assert client.delete(f"/comparisons/{c['id']}", headers=other_headers).status_code == 404
    assert client.get("/comparisons", headers=other_headers).json() == []
    assert client.delete(f"/comparisons/{c['id']}", headers=user_headers).status_code == 204
    assert client.get(f"/comparisons/{c['id']}", headers=user_headers).status_code == 404


@pytest.mark.parametrize(
    "mutate,status",
    [
        ({"playerIds": [1]}, 422),
        ({"playerIds": [1, 2, 3, 4, 5]}, 422),
        ({"playerIds": [1, 1]}, 422),
        ({"title": " "}, 422),
        ({"season": "1999/00"}, 422),
        ({"playerIds": [1, 999999]}, 404),
    ],
)
def test_saved_comparison_validation(client, ids, user_headers, mutate, status):
    body = {"title": "T", "playerIds": [ids["ana"], ids["bruno"]], "season": "2025/26", **mutate}
    if mutate.get("playerIds") == [1, 2, 3, 4, 5]:
        body["playerIds"] = [ids["ana"], ids["bruno"], ids["carl"], ids["dani"], ids["edgar"]]
    elif mutate.get("playerIds") == [1, 1]:
        body["playerIds"] = [ids["ana"], ids["ana"]]
    elif mutate.get("playerIds") == [1]:
        body["playerIds"] = [ids["ana"]]
    elif mutate.get("playerIds") == [1, 999999]:
        body["playerIds"] = [ids["ana"], 999999]
    assert client.post("/comparisons", headers=user_headers, json=body).status_code == status
