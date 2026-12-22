"""PDF scouting report for one player. Everything printed comes from the database or the stored model outputs."""

from __future__ import annotations

import io
import re
from datetime import UTC, datetime
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Line, PolyLine, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.core.text import normalize_text
from app.services import insights, players as players_svc, prediction as prediction_svc
from app.services.modelserving import ModelUnavailable
from app.services.season_stats import player_seasons

INK, MUTED, ACCENT, WARN = colors.HexColor("#1f2937"), colors.HexColor("#6b7280"), colors.HexColor("#0f766e"), colors.HexColor("#b45309")


def safe(text: object) -> str:
    """The built-in PDF fonts cover Latin-1 only. Map anything else to its nearest ASCII form instead of printing boxes."""
    s = str(text).replace("\u2212", "-").replace("\u2248", "~").replace("\u2265", ">=")
    out = []
    for ch in s:
        try:
            ch.encode("cp1252")
            out.append(ch)
        except UnicodeEncodeError:
            base = normalize_text(ch)  # handles stroked/special letters (đ, ł, ø...) as well as accents
            base = base.upper() if ch.isupper() else base
            out.append(base if base and base.isascii() else "?")
    return "".join(out)


def eur(v: int | float | None) -> str:
    if v is None:
        return "n/a"
    return f"EUR {v / 1e6:.1f}m" if v >= 1e6 else f"EUR {v / 1e3:.0f}k"


def num(v: object, nd: int = 0) -> str:
    return "n/a" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def _factor_value(f) -> str:  # noqa: ANN001
    if not f.known or f.value is None:
        return "unknown"
    if f.feature.startswith("log_lag"):
        return eur(float(f.value))
    return safe(round(f.value, 2) if isinstance(f.value, float) else f.value)


def _styles() -> dict[str, ParagraphStyle]:
    b = getSampleStyleSheet()
    return {
        "h1": ParagraphStyle("h1", parent=b["Title"], fontName="Helvetica-Bold", fontSize=20, leading=24, alignment=0, textColor=INK, spaceAfter=2),
        "h2": ParagraphStyle("h2", parent=b["Heading2"], fontName="Helvetica-Bold", fontSize=12, textColor=ACCENT, spaceBefore=12, spaceAfter=4),
        "p": ParagraphStyle("p", parent=b["BodyText"], fontName="Helvetica", fontSize=9, leading=12.5, textColor=INK),
        "small": ParagraphStyle("small", parent=b["BodyText"], fontName="Helvetica", fontSize=7.5, leading=10, textColor=MUTED),
        "warn": ParagraphStyle("warn", parent=b["BodyText"], fontName="Helvetica-Bold", fontSize=8.5, leading=11.5, textColor=WARN, borderColor=WARN, borderWidth=0.8, borderPadding=5, spaceBefore=4, spaceAfter=6),
    }


def _table(rows: list[list[str]], widths: list[float], header: bool = True) -> Table:
    t = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
    st = [("FONTNAME", (0, 0), (-1, -1), "Helvetica"), ("FONTSIZE", (0, 0), (-1, -1), 8), ("TEXTCOLOR", (0, 0), (-1, -1), INK),
          ("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
          ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
    if header:
        st += [("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("LINEBELOW", (0, 0), (-1, 0), 0.6, ACCENT)]
    t.setStyle(TableStyle(st))
    return t


def _history_chart(points: list[tuple[str, int]], width: float = 170 * mm, height: float = 45 * mm) -> Drawing:
    d = Drawing(width, height)
    if len(points) < 2:
        d.add(String(0, height / 2, "Fewer than two recorded valuations: no history to plot.", fontName="Helvetica", fontSize=8, fillColor=MUTED))
        return d
    left, bottom, top = 38, 14, height - 6
    xs = [datetime.fromisoformat(p[0]).toordinal() for p in points]
    ys = [p[1] for p in points]
    x0, x1, y1 = min(xs), max(xs), max(ys) * 1.08
    sx = lambda x: left + (x - x0) / ((x1 - x0) or 1) * (width - left - 6)  # noqa: E731
    sy = lambda y: bottom + y / (y1 or 1) * (top - bottom)  # noqa: E731
    d.add(Line(left, bottom, width - 6, bottom, strokeColor=MUTED, strokeWidth=0.5))
    d.add(Line(left, bottom, left, top, strokeColor=MUTED, strokeWidth=0.5))
    for frac in (0.5, 1.0):
        yv = max(ys) * frac
        d.add(String(left - 3, sy(yv) - 2, eur(yv).replace("EUR ", ""), fontName="Helvetica", fontSize=6.5, fillColor=MUTED, textAnchor="end"))
        d.add(Line(left, sy(yv), width - 6, sy(yv), strokeColor=colors.HexColor("#e5e7eb"), strokeWidth=0.4))
    flat = [c for x, y in zip(xs, ys, strict=True) for c in (sx(x), sy(y))]
    d.add(PolyLine(flat, strokeColor=ACCENT, strokeWidth=1.4))
    d.add(String(left, 3, points[0][0], fontName="Helvetica", fontSize=6.5, fillColor=MUTED))
    d.add(String(width - 6, 3, points[-1][0], fontName="Helvetica", fontSize=6.5, fillColor=MUTED, textAnchor="end"))
    return d


def build_pdf(db: Session, player_id: int) -> tuple[bytes, str]:
    p = players_svc.get_player(db, player_id)
    if p is None:
        raise LookupError(player_id)
    st = _styles()
    P = lambda t, s="p": Paragraph(safe(escape(str(t))), st[s])  # noqa: E731
    vals = players_svc.player_valuations(db, player_id)
    seasons = [t.to_out() for t in player_seasons(db, player_id)]
    pred = prediction_svc.player_prediction(db, player_id)
    meta = players_svc.meta(db)
    now = datetime.now(UTC)

    story: list = [P(p.name, "h1"), P(f"{p.position} - {p.club} ({p.league}) - age {p.age} - {p.nationality}", "p"), Spacer(1, 4)]
    if p.data_label == "DEMO" or meta.labels.get("DEMO", 0) > 0:
        story.append(P("SYNTHETIC DEMO DATA: this player and every number in this report are generated for demonstration. Nothing here describes a real person.", "warn"))
    story.append(P(f"Data label: {p.data_label}. Generated {now:%Y-%m-%d %H:%M} UTC by Football IQ.", "small"))

    story.append(P("Profile", "h2"))
    story.append(_table([["Foot", num(p.foot), "Height", f"{p.height_cm} cm" if p.height_cm else "n/a", "Contract expires", str(p.contract_expires) if p.contract_expires else "n/a"]],
                        [18 * mm, 27 * mm, 20 * mm, 27 * mm, 32 * mm, 30 * mm], header=False))

    chg = f"{p.value_change_12m * 100:+.0f}% over ~12 months" if p.value_change_12m is not None else "no comparable valuation ~12 months earlier"
    story.append(P("Recorded valuation (not a model output)", "h2"))
    story.append(P(f"Latest recorded: {eur(p.current_value)} on {p.valuation_date}; {chg}.", "p"))
    story.append(_history_chart([(v.date.isoformat(), v.value) for v in vals]))

    story.append(P("Model estimate (AI_ESTIMATE)", "h2"))
    if not pred.estimates:
        story.append(P("No trained model has produced an estimate for this player. Nothing is shown in its place.", "p"))
    for e in pred.estimates:
        block = [P(f"{'With valuation history' if e.variant == 'H' else 'Stats only'}: {eur(e.estimate_eur)}  (80% range {eur(e.low_eur)} to {eur(e.high_eur)})"
                   + (f"; {e.gap_pct * 100:+.0f}% vs recorded" if e.gap_pct is not None else ""), "p")]
        if e.trained_on_demo_data:
            block.append(P("Model trained on synthetic demo data: accuracy figures do not describe real players.", "warn"))
        if e.factors:
            block.append(_table([["Factor", "Value", "Effect on estimate"]] + [
                [safe(f.label), "unknown" if not f.known else safe(f.value if not isinstance(f.value, float) else round(f.value, 2)), f"{(f.effect - 1) * 100:+.0f}%"] for f in e.factors],
                [85 * mm, 45 * mm, 35 * mm]))
        m = e.model
        if m.test_median_abs_pct_error is not None:
            block.append(P(f"On a held-out later period this model was typically off by {m.test_median_abs_pct_error * 100:.0f}%"
                           + (f" (naive baseline {m.baseline_median_abs_pct_error * 100:.0f}%)" if m.baseline_median_abs_pct_error is not None else "")
                           + (f"; its 80% range contained {m.interval_test_coverage * 100:.0f}% of recorded values there" if m.interval_test_coverage is not None else "") + f". Model {e.model_version}.", "small"))
        story.append(KeepTogether(block + [Spacer(1, 4)]))

    try:
        sc = insights.scenarios(db, player_id)
    except ModelUnavailable:
        sc = None
    if sc and sc.available:
        story.append(P("What-if scenarios (stats-only model)", "h2"))
        cell = {(c.years_ahead, c.performance_change): c for c in sc.cells}
        rows = [["Years ahead"] + [f"output {int(c * 100):+d}%" if c else "output unchanged" for c in sc.performance_changes]]
        rows += [[f"{y} (age {cell[(y, 0.0)].age:.1f})"] + [eur(cell[(y, c)].estimate_eur) for c in sc.performance_changes] for y in sc.years]
        story += [_table(rows, [35 * mm, 40 * mm, 40 * mm, 40 * mm]), P(sc.method, "small")]

    story.append(P("Recent seasons", "h2"))
    if seasons:
        story.append(_table([["Season", "Club", "Apps", "Min", "G", "A", "xG", "xA"]] + [
            [s.season, safe(s.club), s.appearances, s.minutes, s.goals, s.assists, num(s.xg, 1), num(s.xa, 1)] for s in seasons[-5:]],
            [22 * mm, 55 * mm, 15 * mm, 18 * mm, 12 * mm, 12 * mm, 16 * mm, 16 * mm]))
        story.append(P("n/a means the source did not provide the statistic; it is not zero.", "small"))
    else:
        story.append(P("No season statistics on record.", "p"))

    story.append(P("Limitations", "h2"))
    for l in pred.limitations:
        story.append(P(f"- {l}", "small"))
    story.append(P("This report is analysis support, not financial or transfer advice.", "small"))
    story.append(P("Sources", "h2"))
    for s in meta.sources:
        story.append(P(f"- {s.name} ({s.label})" + (f", licence: {s.license}" if s.license else "") + (f", {s.url}" if s.url else ""), "small"))

    def footer(canvas, doc):  # noqa: ANN001
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(MUTED)
        canvas.drawString(18 * mm, 10 * mm, "Football IQ - model estimates are never verified valuations")
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=18 * mm,
                      title=safe(f"Football IQ report: {p.name}"), author="Football IQ").build(story, onFirstPage=footer, onLaterPages=footer)
    slug = re.sub(r"[^a-z0-9]+", "-", normalize_text(p.name)).strip("-") or "player"  # ASCII only: it goes into an HTTP header
    return buf.getvalue(), f"football-iq-{slug}-{now:%Y%m%d}.pdf"
