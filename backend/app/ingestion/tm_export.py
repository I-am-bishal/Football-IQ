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

from app.ingestion.competitions import BUILTIN_CONTINENTAL, BUILTIN_LEAGUES, CodeInfo, build_registry

LEAGUES = BUILTIN_LEAGUES  # kept for existing imports; use competitions.build_registry for validated lookups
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


def convert(players_csv: Path, transfers_csv: Path, out: Path, current_value_date: date, today: date | None = None, include_images: bool = False,
            registry: dict[str, CodeInfo] | None = None, strict_codes: bool = False) -> dict[str, object]:
    """registry: validated league codes (see competitions.py). strict_codes: refuse to convert when a league code has no mapping.
    include_images: carry `image_url` over. Only pass True when the person importing has the right to hotlink those images."""
    today = today or date.today()
    registry = registry if registry is not None else build_registry()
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
                    "foot", "height_cm", "contract_expires", "full_name", "image_url"])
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
            info = registry.get(code)
            league, country = (info.name, info.country or "Unmapped") if info and info.kind == "domestic_league" else (code or "Unmapped", "Unmapped")
            if not (info and info.kind == "domestic_league"):
                unmapped[code or "(blank)"] += 1
            position = (row["sub_position"] or "").strip() or row["position"].strip()
            first, last = (row.get("first_name") or "").strip(), (row.get("last_name") or "").strip()
            full_name = f"{first} {last}".strip() if first and last else ""
            kept[row["player_id"]] = club
            clubs.add((club, league, country))
            w.writerow([row["player_id"], row["name"].strip(), dob.isoformat(), (row["country_of_citizenship"] or "").strip(), position, group,
                        club, league, country, row["foot"], row["height_in_cm"], (_day(row["contract_expiration_date"]) or ""),
                        full_name, (row.get("image_url") or "").strip() if include_images else ""])
            mv = _num(row["market_value_in_eur"])
            if mv and mv > 0:
                current_values.append((row["player_id"], int(mv), club))

    with (out / "clubs.csv").open("w", newline="", encoding="utf-8") as co:
        w = csv.writer(co)
        w.writerow(["club_name", "league_name", "league_country"])
        w.writerows(sorted(clubs))

    n_transfer = n_future = n_unknown_player = n_moves = 0
    fh, r = _read(transfers_csv, ["player_id", "transfer_date", "market_value_in_eur"])
    with fh, (out / "valuations.csv").open("w", newline="", encoding="utf-8") as vo, (out / "transfers.csv").open("w", newline="", encoding="utf-8") as to:
        tw = csv.writer(to)
        tw.writerow(["source_player_id", "transfer_date", "from_club_name", "to_club_name", "fee_eur"])
        moves: set[tuple[str, date, str, str]] = set()
        w = csv.writer(vo)
        w.writerow(["source_player_id", "valuation_date", "value_eur", "club_name"])
        seen: set[tuple[str, date]] = set()
        for row in r:
            mv, d = _num(row["market_value_in_eur"]), _day(row["transfer_date"])
            if d is not None and d <= today and row["player_id"] in kept:
                src, dst = (row.get("from_club_name") or "").strip(), (row.get("to_club_name") or "").strip()
                fee = _num(row.get("transfer_fee"))
                if (src or dst) and (row["player_id"], d, src, dst) not in moves:
                    moves.add((row["player_id"], d, src, dst))
                    # A zero or blank fee is left blank: the file does not say whether it was free, undisclosed or a loan.
                    tw.writerow([row["player_id"], d.isoformat(), src, dst, int(fee) if fee and fee > 0 else ""])
                    n_moves += 1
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

    if strict_codes and unmapped:
        raise ConversionError(f"strict_codes: {len(unmapped)} league code(s) have no mapping {dict(unmapped)}. Confirm them in a competition-codes file (see `validate-codes`) and rerun. Do not import this folder.")
    return {
        "players": len(kept), "clubs": len(clubs), "valuations_from_transfers": n_transfer, "valuations_current": len(current_values), "transfers": n_moves, "images_carried_over": include_images,
        "skipped_players": dict(skipped), "transfer_values_dated_in_future_dropped": n_future, "transfer_values_for_skipped_players": n_unknown_player,
        "unmapped_competition_codes": dict(unmapped), "current_value_date": current_value_date.isoformat(),
    }


# Competition codes seen in appearances files. Only codes we are confident about are named; anything else keeps its raw code.
# Like LEAGUES above this comes from memory and should be verified.
EXTRA_COMPETITIONS = BUILTIN_CONTINENTAL


def season_of(d: date) -> str:
    """European season label for a match date: 1 Jul - 30 Jun. 2025-03-01 -> 2024/25."""
    y = d.year if d.month >= 7 else d.year - 1
    return f"{y}/{(y + 1) % 100:02d}"


def convert_appearances(appearances_csv: Path, players_csv: Path, transfers_csv: Path, out: Path, today: date | None = None,
                        registry: dict[str, CodeInfo] | None = None) -> dict[str, object]:
    """appearances.csv (one row per player per match) -> statistics.csv (one row per player, season, club, competition).

    Club names come from the club ids in players.csv / transfers.csv; an appearance whose club id has no known name is skipped and counted.
    Minutes, goals, assists and cards are real sums over the rows present; nothing is estimated. Only the seasons and competitions that
    appear in the file are covered, which the app shows as the dataset's coverage, not as a full career."""
    today = today or date.today()
    registry = registry if registry is not None else build_registry()
    unmapped_comps: Counter[str] = Counter()
    names: dict[str, str] = {}
    fh, r = _read(players_csv, ["player_id", "current_club_id", "current_club_name"])
    with fh:
        for row in r:
            if row["current_club_id"] and (row["current_club_name"] or "").strip():
                names[row["current_club_id"].split(".")[0]] = row["current_club_name"].strip()
    fh, r = _read(transfers_csv, ["from_club_id", "to_club_id", "from_club_name", "to_club_name"])
    with fh:
        for row in r:
            for k in ("from", "to"):
                cid, nm = (row[f"{k}_club_id"] or "").split(".")[0], (row[f"{k}_club_name"] or "").strip()
                if cid and nm:
                    names.setdefault(cid, nm)
    known_players: set[str] = set()
    fh, r = _read(players_csv, ["player_id"])
    with fh:
        known_players = {row["player_id"] for row in r}

    agg: dict[tuple[str, str, str, str], list[int]] = {}
    skipped: Counter[str] = Counter()
    fh, r = _read(appearances_csv, ["player_id", "date", "player_club_id", "competition_id", "yellow_cards", "red_cards", "goals", "assists", "minutes_played"])
    with fh:
        for row in r:
            d = _day(row["date"])
            if d is None or d > today:
                skipped["bad or future date"] += 1; continue
            if row["player_id"] not in known_players:
                skipped["player not in players file"] += 1; continue
            club = names.get((row["player_club_id"] or "").split(".")[0])
            if not club:
                skipped["club id has no known name"] += 1; continue
            vals = [_num(row[c]) for c in ("minutes_played", "goals", "assists", "yellow_cards", "red_cards")]
            if any(v is None or v < 0 for v in vals):
                skipped["missing or negative number"] += 1; continue
            code = (row["competition_id"] or "").strip()
            info = registry.get(code)
            if info:
                comp = info.name
            else:
                comp = code or "Unknown competition"  # raw code kept as-is: never guessed
                unmapped_comps[code or "(blank)"] += 1
            a = agg.setdefault((row["player_id"], season_of(d), club, comp), [0, 0, 0, 0, 0, 0])
            a[0] += 1
            for i, v in enumerate(vals, start=1):
                a[i] += int(v or 0)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "statistics.csv").open("w", newline="", encoding="utf-8") as so:
        w = csv.writer(so)
        w.writerow(["source_player_id", "season", "club_name", "competition", "appearances", "minutes", "goals", "assists", "yellow_cards", "red_cards"])
        for (pid, season, club, comp), a in sorted(agg.items()):
            w.writerow([pid, season, club, comp, a[0], a[1], a[2], a[3], a[4], a[5]])
    return {"statistics_rows": len(agg), "skipped_appearances": dict(skipped), "unmapped_competition_codes": dict(unmapped_comps)}


def merge_player_valuations(valuations_csv: Path, out: Path, today: date | None = None) -> dict[str, object]:
    """player_valuations.csv (player_id, date, market_value_in_eur) -> extra rows in out/valuations.csv, skipping dates already present
    for that player and players that were not kept by `convert`. Run after `convert` into the same workdir."""
    today = today or date.today()
    kept: set[str] = set()
    with (out / "players.csv").open(newline="", encoding="utf-8") as f:
        kept = {row["source_player_id"] for row in csv.DictReader(f)}
    seen: set[tuple[str, str]] = set()
    with (out / "valuations.csv").open(newline="", encoding="utf-8") as f:
        seen = {(row["source_player_id"], row["valuation_date"]) for row in csv.DictReader(f)}
    added = skipped = 0
    fh, r = _read(valuations_csv, ["player_id", "date", "market_value_in_eur"])
    with fh, (out / "valuations.csv").open("a", newline="", encoding="utf-8") as vo:
        w = csv.writer(vo)
        for row in r:
            d, mv = _day(row["date"]), _num(row["market_value_in_eur"])
            if d is None or d > today or not mv or mv <= 0 or row["player_id"] not in kept or (row["player_id"], d.isoformat()) in seen:
                skipped += 1; continue
            seen.add((row["player_id"], d.isoformat()))
            w.writerow([row["player_id"], d.isoformat(), int(mv), ""])
            added += 1
    return {"valuations_added": added, "valuations_skipped": skipped}
