"""Competition / league code registry and validation for Transfermarkt-style exports.

The built-in table below was written from memory. Nothing here has been confirmed against Transfermarkt, so every entry starts
as `unverified`. What this module can do honestly is:

* cross-check each code against the data itself (the home country should be the most common nationality among that league's
  players), and report `data_consistent` / `conflict` / `unverified`;
* list codes that appear in the data but have no mapping (with the most common nationality as a hint, never as a name);
* let the person importing confirm or correct codes in a small CSV (`code,name,country,kind,verified_by`). Rows from that file
  are marked `confirmed` and always win over the built-in table.

Unknown codes are never guessed: they import as league "Unmapped" and are counted in the report.
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

KINDS = ("domestic_league", "continental_cup", "domestic_cup", "international")

# code -> (name, country). From memory, unverified.
BUILTIN_LEAGUES: dict[str, tuple[str, str]] = {
    "GB1": ("Premier League", "England"), "ES1": ("LaLiga", "Spain"), "L1": ("Bundesliga", "Germany"), "IT1": ("Serie A", "Italy"),
    "FR1": ("Ligue 1", "France"), "NL1": ("Eredivisie", "Netherlands"), "PO1": ("Liga Portugal", "Portugal"), "BE1": ("Jupiler Pro League", "Belgium"),
    "TR1": ("Süper Lig", "Turkey"), "RU1": ("Russian Premier League", "Russia"), "UKR1": ("Ukrainian Premier League", "Ukraine"),
    "SC1": ("Scottish Premiership", "Scotland"), "GR1": ("Super League Greece", "Greece"), "DK1": ("Superliga", "Denmark"),
    "MLS1": ("Major League Soccer", "United States"), "MEX1": ("Liga MX", "Mexico"), "BRA1": ("Série A", "Brazil"),
    "ARG1": ("Liga Profesional", "Argentina"), "JAP1": ("J1 League", "Japan"), "A1": ("Austrian Bundesliga", "Austria"),
    "PL1": ("Ekstraklasa", "Poland"), "RO1": ("Liga 1", "Romania"), "SA1": ("Saudi Pro League", "Saudi Arabia"), "SE1": ("Allsvenskan", "Sweden"),
    "NO1": ("Eliteserien", "Norway"), "COL1": ("Categoría Primera A", "Colombia"), "AUS1": ("A-League Men", "Australia"),
}
BUILTIN_CONTINENTAL = {"CL": "UEFA Champions League", "EL": "UEFA Europa League"}

# Nationality spellings that differ between a league's country and the players file.
_COUNTRY_ALIASES = {"United States": {"United States", "USA"}, "Russia": {"Russia"}, "Czech Republic": {"Czech Republic", "Czechia"}}

MIN_PLAYERS_FOR_EVIDENCE = 50
MIN_TOP_SHARE = 0.25  # the league's own country should be at least this share of its players


@dataclass(frozen=True)
class CodeInfo:
    code: str
    name: str
    country: str
    kind: str
    status: str  # confirmed | unverified


def load_overrides(path: Path | None) -> dict[str, CodeInfo]:
    """Read the person's own confirmed codes. Raises ValueError on a malformed file (never silently ignored)."""
    if path is None:
        return {}
    out: dict[str, CodeInfo] = {}
    with path.open(newline="", encoding="utf-8-sig") as fh:
        r = csv.DictReader(fh)
        need = {"code", "name", "country", "kind", "verified_by"}
        if not need <= set(r.fieldnames or []):
            raise ValueError(f"{path.name}: needs columns {sorted(need)}; found {r.fieldnames}")
        for i, row in enumerate(r, start=2):
            code = (row["code"] or "").strip()
            kind = (row["kind"] or "").strip()
            if not code or not (row["name"] or "").strip():
                raise ValueError(f"{path.name} line {i}: code and name are required")
            if kind not in KINDS:
                raise ValueError(f"{path.name} line {i}: kind must be one of {KINDS}")
            if not (row["verified_by"] or "").strip():
                raise ValueError(f"{path.name} line {i}: verified_by is required (say who or what confirmed this code)")
            out[code] = CodeInfo(code, row["name"].strip(), (row["country"] or "").strip(), kind, "confirmed")
    return out


def build_registry(overrides: dict[str, CodeInfo] | None = None) -> dict[str, CodeInfo]:
    reg: dict[str, CodeInfo] = {c: CodeInfo(c, n, ct, "domestic_league", "unverified") for c, (n, ct) in BUILTIN_LEAGUES.items()}
    reg.update({c: CodeInfo(c, n, "", "continental_cup", "unverified") for c, n in BUILTIN_CONTINENTAL.items()})
    reg.update(overrides or {})
    return reg


def _same_country(a: str, b: str) -> bool:
    return a == b or b in _COUNTRY_ALIASES.get(a, set())


def validate_players(players_csv: Path, registry: dict[str, CodeInfo]) -> dict[str, object]:
    """Cross-check league codes in a players file against the nationalities of the players in each league."""
    by_code: dict[str, Counter[str]] = defaultdict(Counter)
    with players_csv.open(newline="", encoding="utf-8-sig") as fh:
        r = csv.DictReader(fh)
        for col in ("current_club_domestic_competition_id", "country_of_citizenship"):
            if col not in (r.fieldnames or []):
                raise ValueError(f"{players_csv.name}: missing column {col!r}")
        for row in r:
            code = (row["current_club_domestic_competition_id"] or "").strip()
            by_code[code or "(blank)"][(row["country_of_citizenship"] or "").strip() or "(unknown)"] += 1

    codes: list[dict[str, object]] = []
    for code, nat in sorted(by_code.items(), key=lambda kv: -sum(kv[1].values())):
        n = sum(nat.values())
        top, top_n = nat.most_common(1)[0]
        info = registry.get(code)
        row: dict[str, object] = {"code": code, "players": n, "topNationality": top, "topShare": round(top_n / n, 3)}
        if code == "(blank)":
            row["status"] = "no_code"
        elif info is None:
            row["status"] = "unmapped"
            row["hint"] = f"most common nationality is {top}; supply the league name in the overrides file"
        else:
            row["name"], row["country"] = info.name, info.country
            if info.status == "confirmed":
                row["status"] = "confirmed"
            elif n < MIN_PLAYERS_FOR_EVIDENCE or not info.country:
                row["status"] = "unverified"
            else:
                home = sum(c for k, c in nat.items() if _same_country(info.country, k))
                row["status"] = "data_consistent" if home / n >= MIN_TOP_SHARE and _same_country(info.country, top) else "conflict"
        codes.append(row)

    counts = Counter(str(c["status"]) for c in codes)
    return {
        "codes": codes,
        "summary": dict(counts),
        "playersUnmapped": sum(int(c["players"]) for c in codes if c["status"] == "unmapped"),
        "note": "`data_consistent` means the league's country is the most common nationality in that league. It is a sanity check, not proof the code is right. Only `confirmed` rows come from your own overrides file.",
    }
