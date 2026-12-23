"""Convert a Transfermarkt-style export made of `players.csv` + `transfers.csv` into the canonical Football IQ CSVs.

Built against the two real files supplied for this project (26 player columns, 10 transfer columns). What they do and do NOT contain:

* players.csv: one row per player with the CURRENT club, competition code and current market value. No history.
* transfers.csv: one row per transfer. Its `market_value_in_eur` is the player's market value on the transfer date, so each
  row with a value is a dated valuation snapshot. This is the only valuation history in these files.
* There are NO match statistics, so statistics.csv is not produced (and the stats-only model cannot be trained).

Choices (all reported by `convert`):
* Valuations = transfer-date market values (> 0, not in the future) plus each player's current market value dated `current_value_date`
  (the files do not state when they were retrieved, so the caller supplies it).
* Players without a current club, a birth date or a usable position are skipped (they cannot be shown honestly).
* Competition codes are mapped to league names/countries only where the mapping is well known; other codes stay as the raw code.
  The mapping is from memory of Transfermarkt's codes: verify it. Unmapped leagues are named after their code, country "Unmapped".
* Photos (`image_url`) are never carried over. Transfer fees are not imported (no table in the import format yet).
"""

from __future__ import annotations

import csv
from collections import Counter
from datetime import date, datetime
from pathlib import Path

LEAGUES: dict[str, tuple[str, str]] = {
    "GB1": ("Premier League", "England"), "ES1": ("LaLiga", "Spain"), "L1": ("Bundesliga", "Germany"), "IT1": ("Serie A", "Italy"),
    "FR1": ("Ligue 1", "France"), "NL1": ("Eredivisie", "Netherlands"), "PO1": ("Liga Portugal", "Portugal"), "BE1": ("Jupiler Pro League", "Belgium"),
    "TR1": ("Süper Lig", "Turkey"), "RU1": ("Russian Premier League", "Russia"), "UKR1": ("Ukrainian Premier League", "Ukraine"),
    "SC1": ("Scottish Premiership", "Scotland"), "GR1": ("Super League Greece", "Greece"), "DK1": ("Superliga", "Denmark"),
    "MLS1": ("Major League Soccer", "United States"), "MEX1": ("Liga MX", "Mexico"), "BRA1": ("Série A", "Brazil"),
    "ARG1": ("Liga Profesional", "Argentina"), "JAP1": ("J1 League", "Japan"), "A1": ("Austrian Bundesliga", "Austria"),
    "PL1": ("Ekstraklasa", "Poland"), "RO1": ("Liga 1", "Romania"), "SA1": ("Saudi Pro League", "Saudi Arabia"), "SE1": ("Allsvenskan", "Sweden"),
    "NO1": ("Eliteserien", "Norway"), "COL1": ("Categoría Primera A", "Colombia"), "AUS1": ("A-League Men", "Australia"),
}
BROAD_GROUP = {"goalkeeper": "GK", "defender": "DEF", "midfield": "MID", "attack": "FWD"}


class ConversionError(Exception):
    pass


def _day(text: str | None) -> date | None:
    try:
        return datetime.strptime((text or "").strip()[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def _num(text: str | None) -> float | None:
    try:
        return float(text) if text not in (None, "") else None
    except ValueError:
        return None


def _read(path: Path, required: list[str]):
    fh = path.open(newline="", encoding="utf-8-sig")
    r = csv.DictReader(fh)
    missing = [c for c in required if c not in (r.fieldnames or [])]
    if missing:
        fh.close()
        raise ConversionError(f"{path.name}: missing column(s) {missing}. Found: {r.fieldnames}")
    return fh, r


def convert(players_csv: Path, transfers_csv: Path, out: Path, current_value_date: date, today: date | None = None) -> dict[str, object]:
    today = today or date.today()
    if current_value_date > today:
        raise ConversionError("current_value_date is in the future")
    out.mkdir(parents=True, exist_ok=True)
    skipped: Counter[str] = Counter()
    kept: dict[str, str] = {}  # player_id -> current club name
    unmapped: Counter[str] = Counter()
    clubs: set[tuple[str, str, str]] = set()
    current_values: list[tuple[str, int, str]] = []

    fh, r = _read(players_csv, ["player_id", "name", "date_of_birth", "country_of_citizenship", "sub_position", "position", "foot", "height_in_cm",
                                "contract_expiration_date", "current_club_name", "current_club_domestic_competition_id", "market_value_in_eur"])
    with fh, (out / "players.csv").open("w", newline="", encoding="utf-8") as po:
        w = csv.writer(po)
        w.writerow(["source_player_id", "name", "date_of_birth", "nationality", "position", "position_group", "club_name", "league_name", "league_country",
                    "foot", "height_cm", "contract_expires"])
        for row in r:
            dob = _day(row["date_of_birth"])
            club = (row["current_club_name"] or "").strip()
            broad = (row["position"] or "").strip().lower()
            group = BROAD_GROUP.get(broad)
            if dob is None:
                skipped["no birth date"] += 1; continue
            if not club:
                skipped["no current club"] += 1; continue
            if group is None:
                skipped["no usable position"] += 1; continue
            code = (row["current_club_domestic_competition_id"] or "").strip()
            league, country = LEAGUES.get(code, (code or "Unmapped", "Unmapped"))
            if code not in LEAGUES:
                unmapped[code or "(blank)"] += 1
            position = (row["sub_position"] or "").strip() or row["position"].strip()
            kept[row["player_id"]] = club
            clubs.add((club, league, country))
            w.writerow([row["player_id"], row["name"].strip(), dob.isoformat(), (row["country_of_citizenship"] or "").strip(), position, group,
                        club, league, country, row["foot"], row["height_in_cm"], (_day(row["contract_expiration_date"]) or "")])
            mv = _num(row["market_value_in_eur"])
            if mv and mv > 0:
                current_values.append((row["player_id"], int(mv), club))

    with (out / "clubs.csv").open("w", newline="", encoding="utf-8") as co:
        w = csv.writer(co)
        w.writerow(["club_name", "league_name", "league_country"])
        w.writerows(sorted(clubs))

    n_transfer = n_future = n_unknown_player = 0
    fh, r = _read(transfers_csv, ["player_id", "transfer_date", "market_value_in_eur"])
    with fh, (out / "valuations.csv").open("w", newline="", encoding="utf-8") as vo:
        w = csv.writer(vo)
        w.writerow(["source_player_id", "valuation_date", "value_eur", "club_name"])
        seen: set[tuple[str, date]] = set()
        for row in r:
            mv, d = _num(row["market_value_in_eur"]), _day(row["transfer_date"])
            if not mv or mv <= 0 or d is None:
                continue
            if d > today:
                n_future += 1; continue  # announced/scheduled moves, not yet happened
            if row["player_id"] not in kept:
                n_unknown_player += 1; continue
            if (row["player_id"], d) in seen:
                continue  # a second transfer the same day carries the same value
            seen.add((row["player_id"], d))
            w.writerow([row["player_id"], d.isoformat(), int(mv), ""])
            n_transfer += 1
        for pid, mv, club in current_values:
            w.writerow([pid, current_value_date.isoformat(), mv, club])

    return {
        "players": len(kept), "clubs": len(clubs), "valuations_from_transfers": n_transfer, "valuations_current": len(current_values),
        "skipped_players": dict(skipped), "transfer_values_dated_in_future_dropped": n_future, "transfer_values_for_skipped_players": n_unknown_player,
        "unmapped_competition_codes": dict(unmapped), "current_value_date": current_value_date.isoformat(),
    }
