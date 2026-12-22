"""PDF report: valid PDF, honest content, safe with unusual characters."""

from __future__ import annotations

import io

from app.services.report import eur, safe


def pdf_text(data: bytes) -> str:
    from pypdf import PdfReader

    return " ".join((page.extract_text() or "") for page in PdfReader(io.BytesIO(data)).pages)


def test_report_is_a_pdf_with_download_headers(client, ids):
    r = client.get(f"/players/{ids['ana']}/report.pdf")
    assert r.status_code == 200 and r.content.startswith(b"%PDF") and r.headers["content-type"] == "application/pdf"
    assert "attachment" in r.headers["content-disposition"] and "ana-striker" in r.headers["content-disposition"]
    assert r.headers["cache-control"] == "no-store"


def test_report_content_is_grounded_and_labelled(client, ids):
    text = pdf_text(client.get(f"/players/{ids['ana']}/report.pdf").content)
    assert "Ana Striker" in text and "EUR 40.0m" in text            # latest recorded valuation from the fixture
    assert "No trained model has produced an estimate" in text       # no model -> says so, shows nothing invented
    assert "Data label: HISTORICAL_DATASET" in text and "SYNTHETIC DEMO DATA" not in text


def test_report_demo_warning(client, db, ids):
    from app.models import Player

    db.get(Player, ids["ana"]).data_label = "DEMO"
    db.commit()
    assert "SYNTHETIC DEMO DATA" in pdf_text(client.get(f"/players/{ids['ana']}/report.pdf").content)


def test_report_404_and_accented_names(client, ids):
    assert client.get("/players/999999/report.pdf").status_code == 404
    r = client.get(f"/players/{ids['edgar']}/report.pdf")
    assert r.status_code == 200 and r.content.startswith(b"%PDF")


def test_safe_text_never_emits_unprintable_characters():
    assert safe("Édgar Ñúñez") == "Édgar Ñúñez"           # Latin-1 survives
    assert safe("Şükrü Ğüler") == "Sükrü Güler"           # Turkish letters fall back to the base letter
    assert safe("Đorđe") == "Dorde"
    assert safe("a\u2212b") == "a-b" and safe("日本") == "??"


def test_eur_formatting():
    assert eur(None) == "n/a" and eur(2_500_000) == "EUR 2.5m" and eur(750_000) == "EUR 750k"


def test_expensive_endpoints_are_rate_limited(client, ids, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "rate_limit_enabled", True)
    codes = [client.get(f"/players/{ids['ana']}/report.pdf").status_code for _ in range(12)]
    assert codes[:10] == [200] * 10 and 429 in codes[10:]
    assert client.post("/assistant/query", json={"message": "top 3 forwards"}).status_code == 200   # separate budget
