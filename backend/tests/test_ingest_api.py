"""Admin ingestion API: access control, upload, dry-run, label rules, meta sources."""

from __future__ import annotations

from tests.test_ingestion import PLAYERS, STATS, VALUATIONS


def files(**kw):
    data = {"players": PLAYERS, "valuations": VALUATIONS, "statistics": STATS}
    data.update(kw)
    return {k: (f"{k}.csv", v, "text/csv") for k, v in data.items()}


def form(**kw):
    base = {"source_name": "Unit test dataset", "label": "HISTORICAL_DATASET", "dry_run": "false", "license": "CC0-1.0"}
    base.update(kw)
    return base


def test_requires_admin(client, user_headers):
    assert client.post("/admin/ingest", data=form(), files=files()).status_code == 401
    assert client.post("/admin/ingest", data=form(), files=files(), headers=user_headers).status_code == 403
    assert client.get("/admin/ingest/runs", headers=user_headers).status_code == 403


def test_upload_dry_run_then_real(client, admin_headers):
    r = client.post("/admin/ingest", data=form(dry_run="true"), files=files(), headers=admin_headers)
    assert r.status_code == 200 and r.json()["status"] == "dry_run"
    assert client.get("/players").json()["total"] == 0
    r = client.post("/admin/ingest", data=form(), files=files(), headers=admin_headers)
    assert r.json()["status"] == "completed" and r.json()["rowsRejected"] == 0
    assert client.get("/players").json()["total"] == 2  # the keeper has no valuation, so is not listed


def test_demo_and_ai_labels_refused(client, admin_headers):
    for label in ("DEMO", "AI_ESTIMATE", "nonsense"):
        r = client.post("/admin/ingest", data=form(label=label), files=files(), headers=admin_headers)
        assert r.status_code == 422


def test_meta_lists_sources_and_labels(client, admin_headers):
    client.post("/admin/ingest", data=form(), files=files(), headers=admin_headers)
    m = client.get("/meta").json()
    assert m["labels"] == {"HISTORICAL_DATASET": 3}
    assert m["sources"][0]["name"] == "Unit test dataset" and m["sources"][0]["license"] == "CC0-1.0"


def test_bad_file_is_reported_not_500(client, admin_headers):
    r = client.post("/admin/ingest", data=form(), files=files(players="a,b\n1,2\n"), headers=admin_headers)
    assert r.status_code == 200 and r.json()["status"] == "rejected"
    assert "missing required column" in r.json()["report"]["error"]


def test_rejects_csv_neutralises_formulas(client, admin_headers):
    bad = PLAYERS + "9,=HYPERLINK(\"http://x\"),2000-01-01,Spain,Nonsense,A,B,C,,\n"
    r = client.post("/admin/ingest", data=form(), files=files(players=bad), headers=admin_headers).json()
    csvtext = client.get(f"/admin/ingest/runs/{r['id']}/rejects.csv", headers=admin_headers).text
    assert "'=HYPERLINK" in csvtext and ",=HYPERLINK" not in csvtext
    assert client.get("/admin/ingest/runs/99999", headers=admin_headers).status_code == 404
