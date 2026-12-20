"""Convert the public 'Football Data from Transfermarkt' (dcaribou) CSVs into the canonical Football IQ format.

!! UNVERIFIED AGAINST THE REAL FILES !!  This converter was written from memory of that dataset's published schema,
because the build environment cannot download it. Column names live in COLUMN_MAP below. If a real file differs, the
converter stops with a message naming the missing column; fix COLUMN_MAP rather than editing the logic.

Licensing: check the dataset's own licence (and Transfermarkt's terms) before using or redistributing it.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

COLUMN_MAP = {
    "players": {
        "id": "player_id", "name": "name", "dob": "date_of_birth", "country": "country_of_citizenship", "position": "sub_position",
        "foot": "foot", "height": "height_in_cm", "contract": "contract_expiration_date", "club_id": "current_club_id",
    },
    "valuations": {"id": "player_id", "date": "date", "value": "market_value_in_eur", "club_id": "current_club_id"},
    "clubs": {"id": "club_id", "name": "name", "competition": "domestic_competition_id"},
    "competitions": {"id": "competition_id", "name": "name", "country": "country_name"},
    "appearances": {
        "player_id": "player_id", "date": "date", "club_id": "player_club_id", "competition": "competition_id",
        "goals": "goals", "assists": "assists", "minutes": "minutes_played",
    },
}
# Domestic league competition ids covered by default (big five).
DEFAULT_LEAGUES = ("GB1", "ES1", "L1", "IT1", "FR1")
SEASON_START_MONTH = 7  # July 1 starts a season


class ConversionError(Exception):
    pass


def _rows(path: Path, kind: str):
    mapping = COLUMN_MAP[kind]
    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in mapping.values() if c not in (reader.fieldnames or [])]
        if missing:
            raise ConversionError(f"{path.name}: expected column(s) not found: {missing}. Found: {reader.fieldnames}. Update COLUMN_MAP in transfermarkt.py.")
        yield from reader


def _season(d: date) -> str:
    y = d.year if d.month >= SEASON_START_MONTH else d.year - 1
    return f"{y}/{str(y + 1)[2:]}"


def _day(text: str) -> date | None:
    text = (text or "").strip()[:10]
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return None


def convert(src: Path, out: Path, leagues: tuple[str, ...] = DEFAULT_LEAGUES) -> dict[str, int]:
    """Write clubs/players/valuations/statistics CSVs into `out`. Only players whose current club is in `leagues` are kept."""
    out.mkdir(parents=True, exist_ok=True)
    cm = COLUMN_MAP
    comp = {r[cm["competitions"]["id"]]: (r[cm["competitions"]["name"]], r[cm["competitions"]["country"]]) for r in _rows(src / "competitions.csv", "competitions")}
    clubs: dict[str, tuple[str, str, str]] = {}
    for r in _rows(src / "clubs.csv", "clubs"):
        cid = r[cm["clubs"]["competition"]]
        if cid in leagues and cid in comp:
            clubs[r[cm["clubs"]["id"]]] = (r[cm["clubs"]["name"]], comp[cid][0], comp[cid][1])

    with (out / "clubs.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["club_name", "league_name", "league_country"])
        for name, league, country in sorted(set(clubs.values())):
            w.writerow([name, league, country])

    kept: dict[str, str] = {}
    n_players = 0
    with (out / "players.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["source_player_id", "name", "date_of_birth", "nationality", "position", "club_name", "league_name", "league_country", "foot", "height_cm", "contract_expires"])
        for r in _rows(src / "players.csv", "players"):
            m = cm["players"]
            club = clubs.get(r[m["club_id"]])
            dob = _day(r[m["dob"]])
            if club is None or dob is None:
                continue  # no usable club/birth date: cannot be imported honestly
            kept[r[m["id"]]] = club[0]
            w.writerow([r[m["id"]], r[m["name"]], dob.isoformat(), r[m["country"]], r[m["position"]], club[0], club[1], club[2],
                        r[m["foot"]], r[m["height"]], (_day(r[m["contract"]]) or "")])
            n_players += 1

    n_vals = 0
    with (out / "valuations.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["source_player_id", "valuation_date", "value_eur"])
        for r in _rows(src / "valuations.csv" if (src / "valuations.csv").exists() else src / "player_valuations.csv", "valuations"):
            m = cm["valuations"]
            d = _day(r[m["date"]])
            if r[m["id"]] in kept and d and r[m["value"]].strip():
                w.writerow([r[m["id"]], d.isoformat(), int(float(r[m["value"]]))])
                n_vals += 1

    # Appearances are match-level: aggregate to player-season-club-competition. xG and advanced stats are NOT in this dataset.
    agg: dict[tuple, list[int]] = defaultdict(lambda: [0, 0, 0, 0])
    for r in _rows(src / "appearances.csv", "appearances"):
        m = cm["appearances"]
        pid, d = r[m["player_id"]], _day(r[m["date"]])
        if pid not in kept or d is None or r[m["competition"]] not in leagues:
            continue
        key = (pid, _season(d), r[m["competition"]])
        a = agg[key]
        try:
            a[0] += 1
            a[1] += int(float(r[m["minutes"]] or 0))
            a[2] += int(float(r[m["goals"]] or 0))
            a[3] += int(float(r[m["assists"]] or 0))
        except ValueError:
            continue
    with (out / "statistics.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["source_player_id", "season", "club_name", "competition", "appearances", "minutes", "goals", "assists"])
        for (pid, season, cid), (apps, mins, goals, assists) in sorted(agg.items()):
            w.writerow([pid, season, kept[pid], comp[cid][0], apps, mins, goals, assists])
    return {"players": n_players, "valuations": n_vals, "statistics": len(agg)}
