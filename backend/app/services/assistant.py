"""Rule-based scouting assistant.

No language model: the message is parsed with explicit rules into one of a few intents, the answer is computed from the
database and the stored model estimates, and the text is assembled from those numbers. If a request is not understood
it says so and lists what it can do, rather than guessing.
"""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy import func, literal, select
from sqlalchemy.orm import Session

from app.core.text import normalize_text
from app.models import League, Player
from app.schemas.assistant import AssistantIn, AssistantOut, AssistantPlayer
from app.services import insights, players as players_svc, prediction as prediction_svc
from app.services.snapshot import PlayerFilters, PlayerReadModel, to_player_out

POSITION_WORDS = {
    "GK": ("goalkeeper", "goalkeepers", "keeper", "keepers", "gk"),
    "DEF": ("defender", "defenders", "centre back", "center back", "centre backs", "full back", "fullback", "full backs", "defence"),
    "MID": ("midfielder", "midfielders", "midfield"),
    "FWD": ("striker", "strikers", "forward", "forwards", "winger", "wingers", "attacker", "attackers"),
}
SUGGESTIONS = [
    "Undervalued young strikers under 23",
    "Overvalued midfielders",
    "Most valuable defenders under €20m",
    "Why is <player name> valued like this?",
    "Compare <player A> vs <player B>",
]
UNDER_WORDS = ("undervalued", "underrated", "bargain", "bargains", "hidden gem", "hidden gems", "cheap for", "value for money")
OVER_WORDS = ("overvalued", "overrated", "overpriced", "overpaid")
TOP_WORDS = ("most valuable", "highest value", "highest valued", "most expensive", "top valued", "biggest value")
VALUE_RE = re.compile(r"(?:(under|below|less than|cheaper than|max(?:imum)?|up to|over|above|more than|at least)\s*)?€\s*(\d+(?:\.\d+)?)\s*(m|mn|million|k|thousand)?|"
                      r"(?:(under|below|less than|cheaper than|max(?:imum)?|up to|over|above|more than|at least)\s*)(\d+(?:\.\d+)?)\s*(m|mn|million|k|thousand)\b")
AGE_RE = re.compile(r"\b(?:(under|below|younger than|over|older than)\s+(\d{2})|u[-\s]?(\d{2}))\b")
LIMIT_RE = re.compile(r"\b(?:top|best|first|show(?: me)?)\s+(\d{1,2})\b|\b(\d{1,2})\s+(?:players|strikers|forwards|midfielders|defenders|goalkeepers|wingers)\b")


def _position(msg: str) -> str | None:
    for group, words in POSITION_WORDS.items():
        if any(re.search(rf"\b{re.escape(w)}\b", msg) for w in words):
            return group
    return None


def _money(num: str, unit: str | None) -> int:
    v = float(num)
    u = (unit or "m").lower()  # "under €10" is read as millions: the common case
    return int(v * (1_000 if u in ("k", "thousand") else 1_000_000))


def parse_filters(msg: str, db: Session) -> tuple[PlayerFilters, dict[str, str | int], str]:
    f, used = PlayerFilters(), {}
    rest = msg
    m = VALUE_RE.search(rest)
    if m:
        cmp_, num, unit = (m.group(1), m.group(2), m.group(3)) if m.group(2) else (m.group(4), m.group(5), m.group(6))
        amount = _money(num, unit)
        if cmp_ and cmp_ in ("over", "above", "more than", "at least"):
            f.value_min = amount; used["minimum value (EUR)"] = amount
        else:
            f.value_max = amount; used["maximum value (EUR)"] = amount
        rest = rest[: m.start()] + " " + rest[m.end():]
    a = AGE_RE.search(rest)
    if a:
        if a.group(3):
            f.age_max = int(a.group(3)); used["maximum age"] = f.age_max
        elif a.group(1) in ("under", "below", "younger than"):
            f.age_max = int(a.group(2)) - 1; used["maximum age"] = f.age_max
        else:
            f.age_min = int(a.group(2)) + 1; used["minimum age"] = f.age_min
        rest = rest[: a.start()] + " " + rest[a.end():]
    pos = _position(msg)
    if pos:
        f.position = pos; used["position"] = pos
    for lid, name in db.execute(select(League.id, League.name)).all():
        if re.search(rf"\b{re.escape(normalize_text(name))}\b", msg):
            f.league_id = lid; used["league"] = name
            break
    return f, used, rest


def _find_players(db: Session, msg: str) -> list[int]:
    """Players whose full normalised name appears in the message (longest names first, at most 4)."""
    pat = func.concat("%", func.replace(func.replace(Player.name_search, "%", ""), "_", ""), "%")
    rows = db.execute(
        select(Player.id, Player.name_search).where(func.length(Player.name_search) >= 5, literal(msg).like(pat)).order_by(func.length(Player.name_search).desc()).limit(8)
    ).all()
    out: list[int] = []
    taken = msg
    for pid, name in rows:
        if name in taken:
            out.append(pid)
            taken = taken.replace(name, " ", 1)
    # keep message order
    return sorted(out, key=lambda i: msg.index(next(n for p, n in rows if p == i)))[:4]


def _money_text(v: int) -> str:
    return f"€{v / 1e6:.1f}m" if v >= 1e6 else f"€{v / 1e3:.0f}k"


def _describe(used: dict[str, Any]) -> str:
    return ", ".join(f"{k}: {v}" for k, v in used.items()) or "no filters"


def answer(db: Session, body: AssistantIn) -> AssistantOut:
    msg = normalize_text(body.message)
    names = _find_players(db, msg)
    filters, used, rest = parse_filters(msg, db)
    lm = LIMIT_RE.search(rest)
    limit = min(int(lm.group(1) or lm.group(2)), 20) if lm else 5

    if len(names) >= 2 and re.search(r"\b(vs|versus|compare|against|or)\b", msg):
        got = players_svc.get_players_by_ids(db, names[:4])
        ids = [i for i in names[:4] if i in got]
        parts = [f"{got[i].name} ({got[i].position}, {got[i].club}, age {got[i].age}): recorded {_money_text(got[i].current_value)}" for i in ids]
        return AssistantOut(intent="compare", answer="Recorded valuations: " + "; ".join(parts) + ". Open the comparison for stats and percentiles.",
                            players=[AssistantPlayer(player=got[i], recorded_eur=got[i].current_value) for i in ids], compare_ids=ids)

    if names:
        pid = names[0]
        p = players_svc.get_player(db, pid)
        pred = prediction_svc.player_prediction(db, pid)
        text = f"{p.name} is a {p.age}-year-old {p.position} at {p.club}. Latest recorded valuation: {_money_text(p.current_value)} ({p.valuation_date})."
        players = []
        caveats = []
        if pred.estimates:
            e = pred.estimates[0]
            s = next((x for x in pred.estimates if x.variant == "S"), e)
            text += f" The stats-only model estimates {_money_text(s.estimate_eur)} (80% range {_money_text(s.low_eur)} to {_money_text(s.high_eur)})."
            top = [f"{f.label} ({'+' if f.effect >= 1 else '−'}{abs(f.effect - 1) * 100:.0f}%)" for f in s.factors[:3]]
            if top:
                text += " Biggest factors: " + ", ".join(top) + "."
            if s.trained_on_demo_data:
                caveats.append("The model was trained on synthetic demo data: this is a pipeline demonstration, not a real valuation.")
            players = [AssistantPlayer(player=p, recorded_eur=p.current_value, estimate_eur=s.estimate_eur, low_eur=s.low_eur, high_eur=s.high_eur)]
        else:
            text += " No model estimate is available for this player."
            players = [AssistantPlayer(player=p, recorded_eur=p.current_value)]
        return AssistantOut(intent="player", answer=text, players=players, caveats=caveats)

    direction = "over" if any(w in msg for w in OVER_WORDS) else "under" if any(w in msg for w in UNDER_WORDS) else None
    if direction:
        out = insights.discover(db, insights.DiscoveryParams(filters, direction, None, False, limit, 0))
        if not out.available:
            return AssistantOut(intent=f"{direction}valued", answer="I can't compare estimates with recorded values right now. " + (out.caveats[0] if out.caveats else "No valuation model is available yet."), filters_used=used)
        rows = [AssistantPlayer(player=r.player, recorded_eur=r.recorded_eur, estimate_eur=r.estimate_eur, low_eur=r.low_eur, high_eur=r.high_eur, ves=r.ves) for r in out.rows]
        word = "undervalued" if direction == "under" else "overvalued"
        if not rows:
            text = f"No players match ({_describe(used)})."
        else:
            first = out.rows[0]
            text = (f"{len(rows)} of {out.total} matching players ({_describe(used)}), ranked by how far the stats-only model sits "
                    f"{'above' if direction == 'under' else 'below'} the recorded value. Largest gap: {first.player.name} recorded {_money_text(first.recorded_eur)} vs estimate {_money_text(first.estimate_eur)}.")
        caveats = list(out.caveats)
        if out.trained_on_demo_data:
            caveats.insert(0, "The model was trained on synthetic demo data: these names illustrate the feature, they are not real scouting leads.")
        return AssistantOut(intent=f"{direction}valued", answer=text, players=rows, filters_used=used, caveats=caveats)

    if any(w in msg for w in TOP_WORDS) or lm:
        page = players_svc.list_players(db, filters, "currentValue", "desc", 1, limit)
        text = f"Top {len(page.items)} of {page.total} players by latest recorded valuation ({_describe(used)})." if page.items else f"No players match ({_describe(used)})."
        return AssistantOut(intent="top_value", answer=text, players=[AssistantPlayer(player=p, recorded_eur=p.current_value) for p in page.items], filters_used=used,
                            caveats=["Recorded valuations, not model estimates."])

    return AssistantOut(intent="help", answer="I can answer a few kinds of question using the data in this database. I don't guess beyond that.", suggestions=SUGGESTIONS, filters_used=used)
