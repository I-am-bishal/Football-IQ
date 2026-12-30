"""CSV ingestion: validate -> clean -> de-duplicate -> upsert, with a full audit trail.

Design rules
  * Strict by default: a row that can't be trusted is rejected with a recorded reason, never silently "fixed".
  * Unknown is NULL, never zero (blank, 'NA', 'N/A', '-' ... all mean unknown).
  * Idempotent: re-importing the same files changes nothing (rows are upserted on their source keys).
  * One transaction for the data; the audit row is committed first so failures and dry runs are still recorded.
  * Nothing is deleted: players or valuations missing from a newer file are left alone.
"""

from __future__ import annotations

import csv
import io
import logging
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any, BinaryIO, Iterator

from sqlalchemy import func, literal_column, select, tuple_
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.core.text import normalize_text
from app.ingestion import spec
from app.ingestion.cleaning import (
    RowError,
    clean_text,
    is_null,
    optional_float,
    optional_int,
    optional_text,
    parse_date,
    parse_int,
    required_text,
)
from app.models import Club, DataLabel, DataSource, IngestionRun, League, MarketValuation, Player, PlayerAchievement, PlayerStatistic, Season, Transfer

log = logging.getLogger(__name__)

ALLOWED_LABELS = {DataLabel.HISTORICAL_DATASET.value, DataLabel.VERIFIED_API.value, DataLabel.DEMO.value}
CHUNK = 2000


class IngestError(Exception):
    """A file-level problem (missing columns, not UTF-8, too many rows). Nothing is imported."""


@dataclass
class SourceMeta:
    name: str
    label: str
    license: str | None = None
    url: str | None = None
    notes: str | None = None
    retrieved_at: datetime | None = None
    images_licensed: bool = False


@dataclass
class FileStats:
    rows_in: int = 0
    rows_ok: int = 0
    rows_rejected: int = 0
    duplicates_identical: int = 0
    warnings: Counter = field(default_factory=Counter)


@dataclass
class IngestReport:
    run_id: int
    status: str
    dry_run: bool
    files: dict[str, FileStats] = field(default_factory=dict)
    created: Counter = field(default_factory=Counter)
    updated: Counter = field(default_factory=Counter)
    reject_reasons: Counter = field(default_factory=Counter)
    rejects_sample: list[dict[str, Any]] = field(default_factory=list)
    rejects_truncated: bool = False
    error: str | None = None

    @property
    def rows_in(self) -> int:
        return sum(f.rows_in for f in self.files.values())

    @property
    def rows_ok(self) -> int:
        return sum(f.rows_ok for f in self.files.values())

    @property
    def rows_rejected(self) -> int:
        return sum(f.rows_rejected for f in self.files.values())

    def to_json(self) -> dict[str, Any]:
        return {
            "dry_run": self.dry_run,
            "error": self.error,
            "files": {
                name: {
                    "rows_in": s.rows_in,
                    "rows_ok": s.rows_ok,
                    "rows_rejected": s.rows_rejected,
                    "duplicates_identical": s.duplicates_identical,
                    "warnings": dict(s.warnings),
                }
                for name, s in self.files.items()
            },
            "created": dict(self.created),
            "updated": dict(self.updated),
            "reject_reasons": dict(self.reject_reasons),
            "rejects_sample": self.rejects_sample,
            "rejects_truncated": self.rejects_truncated,
        }


# ------------------------------------------------------------------------------------------------ reading
def _norm_header(h: str) -> str:
    return clean_text(h.lstrip("\ufeff")).casefold().replace(" ", "_")


def read_rows(name: str, fh: BinaryIO) -> Iterator[tuple[int, dict[str, str | None]]]:
    """Yield (line_number, row) after checking the header. Raises IngestError for file-level problems."""
    required, optional = spec.FILE_COLUMNS[name]
    text = io.TextIOWrapper(fh, encoding="utf-8-sig", newline="")
    reader = csv.reader(text)
    try:
        header_raw = next(reader)
    except StopIteration:
        raise IngestError(f"{name}: the file is empty") from None
    except UnicodeDecodeError:
        raise IngestError(f"{name}: the file is not valid UTF-8") from None
    header = [_norm_header(h) for h in header_raw]
    missing = [c for c in required if c not in header]
    if missing:
        raise IngestError(f"{name}: missing required column(s): {', '.join(missing)}. Found: {', '.join(header_raw)[:300]}")
    dupes = [c for c, n in Counter(header).items() if n > 1]
    if dupes:
        raise IngestError(f"{name}: duplicate column(s): {', '.join(dupes)}")
    count = 0
    try:
        for line_no, values in enumerate(reader, start=2):
            if not values or all(not v.strip() for v in values):
                continue  # blank line
            count += 1
            if count > spec.MAX_ROWS_PER_FILE:
                raise IngestError(f"{name}: more than {spec.MAX_ROWS_PER_FILE:,} rows; split the file")
            if len(values) > len(header):
                yield line_no, {"__too_many_fields__": str(len(values))}
                continue
            yield line_no, dict(zip(header, values))
    except UnicodeDecodeError:
        raise IngestError(f"{name}: the file is not valid UTF-8") from None
    except csv.Error as exc:
        raise IngestError(f"{name}: malformed CSV ({exc})") from None


# ------------------------------------------------------------------------------------------------ ingestor
class Ingestor:
    def __init__(self, db: Session, meta: SourceMeta, report: IngestReport) -> None:
        self.db = db
        self.meta = meta
        self.report = report
        self.today = datetime.now(UTC).date()
        self.source_id: int = 0
        self.club_by_key: dict[tuple[str, str, str], int] = {}  # (club, league, country) -> id
        self.clubs_by_name: dict[str, set[int]] = defaultdict(set)  # casefolded club name -> ids
        self.league_ids: dict[tuple[str, str], int] = {}
        self.players: dict[str, tuple[int, date]] = {}  # source_player_id -> (player id, dob)

    # ---- bookkeeping
    def _stats(self, name: str) -> FileStats:
        return self.report.files.setdefault(name, FileStats())

    def _reject(self, file: str, line: int, reason: str, row: dict[str, Any]) -> None:
        s = self._stats(file)
        s.rows_rejected += 1
        self.report.reject_reasons[f"{file}: {reason}"] += 1
        if len(self.report.rejects_sample) < spec.MAX_REJECT_SAMPLES:
            data = {k: (v if v is None or len(str(v)) <= 80 else str(v)[:80] + "…") for k, v in list(row.items())[:14]}
            self.report.rejects_sample.append({"file": file, "line": line, "reason": reason, "data": data})
        else:
            self.report.rejects_truncated = True

    def _warn(self, file: str, message: str) -> None:
        self._stats(file).warnings[message] += 1

    # ---- source, leagues, clubs
    def ensure_source(self) -> None:
        src = self.db.scalar(select(DataSource).where(DataSource.name == self.meta.name))
        if src is None:
            src = DataSource(name=self.meta.name, data_label=self.meta.label)
            self.db.add(src)
        elif src.data_label != self.meta.label:
            raise IngestError(f"source '{self.meta.name}' already exists with label {src.data_label}; refusing to relabel it as {self.meta.label}")
        for attr in ("license", "url", "notes"):
            value = getattr(self.meta, attr)
            if value:
                setattr(src, attr, value)
        src.retrieved_at = self.meta.retrieved_at or datetime.now(UTC)
        self.db.flush()
        self.source_id = src.id

    def _league(self, name: str, country: str) -> int:
        key = (name, country)
        if key not in self.league_ids:
            found = self.db.scalar(select(League.id).where(League.name == name, League.country == country))
            if found is None:
                found = self.db.scalar(insert_returning(League, {"name": name, "country": country, "tier": 1}))
                self.report.created["leagues"] += 1
            self.league_ids[key] = found
        return self.league_ids[key]

    def _club(self, name: str, league: str, country: str) -> int:
        key = (name, league, country)
        if key not in self.club_by_key:
            league_id = self._league(league, country)
            found = self.db.scalar(select(Club.id).where(Club.name == name, Club.league_id == league_id))
            if found is None:
                found = self.db.scalar(
                    insert_returning(Club, {"name": name, "name_search": normalize_text(name), "league_id": league_id, "country": country})
                )
                self.report.created["clubs"] += 1
            self.club_by_key[key] = found
            self.clubs_by_name[name.casefold()].add(found)
        return self.club_by_key[key]

    def _load_existing_club_names(self) -> None:
        for cid, name in self.db.execute(select(Club.id, Club.name)):
            self.clubs_by_name[name.casefold()].add(cid)

    def _club_by_name(self, name: str | None) -> int | None | str:
        """id, None if unknown, or 'ambiguous' when two clubs share the name."""
        if name is None:
            return None
        ids = self.clubs_by_name.get(name.casefold(), set())
        if not ids:
            return None
        return next(iter(ids)) if len(ids) == 1 else "ambiguous"

    # ---- clubs.csv
    def load_clubs(self, fh: BinaryIO) -> None:
        for line, raw in read_rows("clubs", fh):
            s = self._stats("clubs")
            s.rows_in += 1
            try:
                if "__too_many_fields__" in raw:
                    raise RowError("row has more fields than the header")
                name = required_text(raw.get("club_name"), "club_name", 160)
                league = required_text(raw.get("league_name"), "league_name", 120)
                country = required_text(raw.get("league_country"), "league_country", 80)
                self._club(name, league, country)
                s.rows_ok += 1
            except RowError as exc:
                self._reject("clubs", line, str(exc), raw)

    # ---- players.csv
    def _validate_player(self, raw: dict[str, str | None]) -> dict[str, Any]:
        f = "players"
        if "__too_many_fields__" in raw:
            raise RowError("row has more fields than the header")
        spid = required_text(raw.get("source_player_id"), "source_player_id", 64)
        name = required_text(raw.get("name"), "name", 160)
        dob = parse_date(raw.get("date_of_birth"), "date_of_birth")
        if dob.year < spec.MIN_BIRTH_YEAR:
            raise RowError(f"date_of_birth before {spec.MIN_BIRTH_YEAR}")
        age = (self.today - dob).days / 365.25
        if age < spec.MIN_PLAYER_AGE:
            raise RowError(f"player would be {age:.0f} years old (minimum {spec.MIN_PLAYER_AGE}); date of birth is probably wrong")
        nationality = required_text(raw.get("nationality"), "nationality", 80)

        position = required_text(raw.get("position"), "position", 40)
        group = spec.POSITION_GROUPS.get(position.casefold())
        given = optional_text(raw.get("position_group"), 3)
        if given:
            g = given.upper()
            if g not in spec.VALID_GROUPS:
                raise RowError(f"position_group '{given}' is not one of GK, DEF, MID, FWD")
            if group and group != g:
                raise RowError(f"position_group {g} contradicts position '{position}'")
            group = g
        if group is None:
            raise RowError(f"unrecognised position '{position}' (add a position_group column to map it)")

        foot = None
        foot_raw = optional_text(raw.get("foot"), 20)
        if foot_raw:
            foot = spec.FEET.get(foot_raw.casefold())
            if foot is None:
                self._warn(f, "unrecognised foot value ignored")

        height = None
        try:
            height = optional_int(raw.get("height_cm"), "height_cm", *spec.HEIGHT_RANGE)
        except RowError:
            self._warn(f, "height missing or implausible: dropped")

        contract = None
        if not is_null(raw.get("contract_expires")):
            try:
                contract = parse_date(raw.get("contract_expires"), "contract_expires")
                if not spec.CONTRACT_RANGE[0] <= contract <= spec.CONTRACT_RANGE[1]:
                    raise RowError("range")
            except RowError:
                contract = None
                self._warn(f, "contract_expires invalid: dropped")

        image = optional_text(raw.get("image_url"), 500)
        if image and not self.meta.images_licensed:
            image = None
            self._warn(f, "image_url ignored (source not marked as image-licensed)")
        elif image and not image.lower().startswith("https://"):
            image = None
            self._warn(f, "image_url must be https: dropped")

        full_name = optional_text(raw.get("full_name"), 200)
        nickname = optional_text(raw.get("nickname"), 80)
        shirt = None
        if not is_null(raw.get("shirt_number")):
            try:
                shirt = parse_int(raw.get("shirt_number"), "shirt_number", 1, 99)
            except RowError:
                self._warn(f, "shirt_number invalid: dropped")

        club = required_text(raw.get("club_name"), "club_name", 160)
        league = required_text(raw.get("league_name"), "league_name", 120)
        country = required_text(raw.get("league_country"), "league_country", 80)
        return {
            "source_player_id": spid, "name": name, "name_search": normalize_text(name), "dob": dob, "nationality": nationality,
            "position": position, "position_group": group, "foot": foot, "height_cm": height, "contract_expires": contract,
            "image_url": image, "full_name": full_name, "nickname": nickname, "shirt_number": shirt, "_club": (club, league, country),
        }

    def load_players(self, fh: BinaryIO) -> None:
        f = "players"
        stats = self._stats(f)
        accepted: dict[str, dict[str, Any]] = {}
        seen_identity: dict[tuple[str, date], str] = {}
        for line, raw in read_rows(f, fh):
            stats.rows_in += 1
            try:
                row = self._validate_player(raw)
                spid = row["source_player_id"]
                if spid in accepted:
                    raise RowError(f"duplicate source_player_id {spid} in this file (first occurrence kept)")
                ident = (row["name_search"], row["dob"])
                if ident in seen_identity:
                    raise RowError(f"same name and date of birth as source_player_id {seen_identity[ident]}: possible duplicate")
                seen_identity[ident] = spid
                accepted[spid] = row
            except RowError as exc:
                self._reject(f, line, str(exc), raw)

        # Players already stored under a DIFFERENT source with the same name and date of birth are duplicates.
        idents = list(seen_identity)
        for i in range(0, len(idents), 1000):
            chunk = idents[i : i + 1000]
            for pid, ns, dob in self.db.execute(
                select(Player.id, Player.name_search, Player.dob).where(tuple_(Player.name_search, Player.dob).in_(chunk), Player.source_id != self.source_id)
            ):
                spid = seen_identity[(ns, dob)]
                if spid in accepted:
                    row = accepted.pop(spid)
                    self._reject(f, 0, f"duplicate of existing player id {pid} from another source (same name and date of birth)", {"source_player_id": spid, "name": row["name"]})

        existing = {spid for (spid,) in self.db.execute(select(Player.source_player_id).where(Player.source_id == self.source_id))}
        rows = []
        for spid, row in accepted.items():
            club = self._club(*row.pop("_club"))
            rows.append({**row, "current_club_id": club, "source_id": self.source_id, "data_label": self.meta.label})
        self._upsert_players(rows, existing)
        stats.rows_ok += len(rows)

    def _upsert_players(self, rows: list[dict[str, Any]], existing: set[str]) -> None:
        cols = ["name", "name_search", "dob", "nationality", "position", "position_group", "foot", "height_cm", "current_club_id", "contract_expires", "image_url", "full_name", "nickname", "shirt_number", "data_label"]
        for i in range(0, len(rows), CHUNK):
            chunk = rows[i : i + CHUNK]
            stmt = pg_insert(Player).values(chunk)
            stmt = stmt.on_conflict_do_update(
                constraint="uq_players_source_player",
                set_={**{c: stmt.excluded[c] for c in cols}, "updated_at": func.now()},
            ).returning(literal_column("(xmax = 0)").label("inserted"))
            for (inserted,) in self.db.execute(stmt):
                if inserted:
                    self.report.created["players"] += 1
                else:
                    self.report.updated["players"] += 1

    def load_player_index(self) -> None:
        """All players of this source (including ones from earlier imports), so valuation/statistics files can be imported alone."""
        self.players = {
            spid: (pid, dob)
            for pid, spid, dob in self.db.execute(select(Player.id, Player.source_player_id, Player.dob).where(Player.source_id == self.source_id))
        }

    # ---- valuations.csv
    def load_valuations(self, fh: BinaryIO) -> None:
        f = "valuations"
        stats = self._stats(f)
        keep: dict[tuple[int, date], dict[str, Any]] = {}
        for line, raw in read_rows(f, fh):
            stats.rows_in += 1
            try:
                if "__too_many_fields__" in raw:
                    raise RowError("row has more fields than the header")
                spid = required_text(raw.get("source_player_id"), "source_player_id", 64)
                if spid not in self.players:
                    raise RowError("unknown player (not in players.csv or earlier imports of this source)")
                pid, dob = self.players[spid]
                d = parse_date(raw.get("valuation_date"), "valuation_date")
                if d > self.today:
                    raise RowError("valuation_date is in the future")
                if d < spec.MIN_VALUATION_DATE:
                    raise RowError(f"valuation_date before {spec.MIN_VALUATION_DATE.year}")
                age = (d - dob).days / 365.25
                if age < spec.MIN_VALUATION_AGE:
                    raise RowError(f"valuation dated when the player was {age:.0f}: before the minimum age {spec.MIN_VALUATION_AGE}")
                if age > spec.MAX_PLAYER_AGE:
                    raise RowError(f"valuation dated when the player was {age:.0f}: implausible")
                value = parse_int(raw.get("value_eur"), "value_eur", 1, spec.MAX_VALUE_EUR)
                if value < spec.SUSPICIOUSLY_SMALL_VALUE:
                    self._warn(f, f"value below €{spec.SUSPICIOUSLY_SMALL_VALUE:,} accepted (check units)")
                club_name = optional_text(raw.get("club_name"), 160)
                club_id = self._club_by_name(club_name)
                if club_id == "ambiguous" or (club_name and club_id is None):
                    club_id = None
                    self._warn(f, "club not recognised: valuation kept without a club")
                prev = keep.get((pid, d))
                if prev is not None:
                    if prev["value_eur"] == value:
                        stats.duplicates_identical += 1
                        continue
                    raise RowError(f"conflicting duplicate: {d} already has value {prev['value_eur']} for this player")
                keep[(pid, d)] = {"player_id": pid, "valuation_date": d, "value_eur": value, "club_id": club_id, "source_id": self.source_id, "data_label": self.meta.label}
            except RowError as exc:
                self._reject(f, line, str(exc), raw)
        self._upsert(MarketValuation, list(keep.values()), "uq_market_valuations_snapshot", ["value_eur", "club_id", "data_label"], "valuations")
        stats.rows_ok += len(keep) + stats.duplicates_identical

    # ---- statistics.csv
    def _ensure_seasons(self, labels: set[str]) -> dict[str, int]:
        have = dict(self.db.execute(select(Season.label, Season.id)).all())
        for label in sorted(labels - set(have)):
            y = int(label[:4])
            have[label] = self.db.scalar(insert_returning(Season, {"label": label, "start_date": date(y, 7, 1), "end_date": date(y + 1, 6, 30)}))
            self.report.created["seasons"] += 1
        return have

    def load_statistics(self, fh: BinaryIO) -> None:
        f = "statistics"
        stats = self._stats(f)
        keep: dict[tuple, dict[str, Any]] = {}
        season_re = re.compile(spec.SEASON_PATTERN)
        for line, raw in read_rows(f, fh):
            stats.rows_in += 1
            try:
                if "__too_many_fields__" in raw:
                    raise RowError("row has more fields than the header")
                spid = required_text(raw.get("source_player_id"), "source_player_id", 64)
                if spid not in self.players:
                    raise RowError("unknown player (not in players.csv or earlier imports of this source)")
                pid, _ = self.players[spid]
                season = required_text(raw.get("season"), "season", 16)
                m = season_re.match(season)
                if not m or (int(m.group(1)) + 1) % 100 != int(m.group(2)):
                    raise RowError(f"season '{season}' must look like 2024/25")
                club_name = required_text(raw.get("club_name"), "club_name", 160)
                club_id = self._club_by_name(club_name)
                # A club outside the tracked set (or a name shared by several clubs) is kept by name only: the season still counts.
                if club_id == "ambiguous" or club_id is None:
                    club_id, club_key = None, club_name
                else:
                    club_key = None
                competition = required_text(raw.get("competition"), "competition", 80)
                appearances = parse_int(raw.get("appearances"), "appearances", 0, spec.MAX_APPEARANCES)
                minutes = parse_int(raw.get("minutes"), "minutes", 0, spec.MAX_MINUTES)
                goals = parse_int(raw.get("goals"), "goals", 0, spec.MAX_GOALS)
                assists = parse_int(raw.get("assists"), "assists", 0, spec.MAX_ASSISTS)
                if appearances and minutes / appearances > spec.MAX_MINUTES_PER_APPEARANCE:
                    raise RowError(f"{minutes} minutes in {appearances} appearances is impossible")
                if appearances > 0 and minutes == 0:
                    self._warn(f, "appearances with 0 minutes accepted")
                row = {
                    "player_id": pid, "club_id": club_id, "competition": competition, "appearances": appearances, "minutes": minutes,
                    "goals": goals, "assists": assists,
                    "xg": optional_float(raw.get("xg"), "xg", 0, spec.MAX_XG),
                    "xa": optional_float(raw.get("xa"), "xa", 0, spec.MAX_XG),
                    "key_passes": optional_int(raw.get("key_passes"), "key_passes", 0, 5000),
                    "pass_pct": optional_float(raw.get("pass_pct"), "pass_pct", 0, 100),
                    "tackles": optional_int(raw.get("tackles"), "tackles", 0, 5000),
                    "interceptions": optional_int(raw.get("interceptions"), "interceptions", 0, 5000),
                    "yellow_cards": optional_int(raw.get("yellow_cards"), "yellow_cards", 0, spec.MAX_YELLOWS),
                    "red_cards": optional_int(raw.get("red_cards"), "red_cards", 0, spec.MAX_REDS),
                    "clean_sheets": optional_int(raw.get("clean_sheets"), "clean_sheets", 0, spec.MAX_CLEAN_SHEETS),
                    "rating": optional_float(raw.get("rating"), "rating", 0, 10),
                    "is_international": _parse_bool(raw.get("is_international")),
                    "club_name": club_key,
                    "season": season, "source_id": self.source_id, "data_label": self.meta.label,
                }
                key = (pid, season, club_id, club_key, competition)
                prev = keep.get(key)
                if prev is not None:
                    if all(prev[k] == row[k] for k in row):
                        stats.duplicates_identical += 1
                        continue
                    raise RowError("conflicting duplicate for the same player, season, club and competition")
                keep[key] = row
            except RowError as exc:
                self._reject(f, line, str(exc), raw)
        season_ids = self._ensure_seasons({r["season"] for r in keep.values()})
        rows = []
        for r in keep.values():
            r = dict(r)
            r["season_id"] = season_ids[r.pop("season")]
            rows.append(r)
        cols = ["appearances", "minutes", "goals", "assists", "xg", "xa", "key_passes", "pass_pct", "tackles", "interceptions",
                "yellow_cards", "red_cards", "clean_sheets", "rating", "is_international", "data_label"]
        self._upsert(PlayerStatistic, rows, "uq_player_statistics_grain", cols, "statistics")
        stats.rows_ok += len(rows) + stats.duplicates_identical

    # ---- transfers.csv
    def load_transfers(self, fh: BinaryIO) -> None:
        f = "transfers"
        stats = self._stats(f)
        keep: dict[tuple, dict[str, Any]] = {}
        for line, raw in read_rows(f, fh):
            stats.rows_in += 1
            try:
                if "__too_many_fields__" in raw:
                    raise RowError("row has more fields than the header")
                spid = required_text(raw.get("source_player_id"), "source_player_id", 64)
                if spid not in self.players:
                    raise RowError("unknown player (not in players.csv or earlier imports of this source)")
                pid, dob = self.players[spid]
                d = parse_date(raw.get("transfer_date"), "transfer_date")
                if d > self.today:
                    raise RowError("transfer_date is in the future (scheduled moves are not history)")
                if d < spec.FIRST_TRANSFER_DATE:
                    raise RowError(f"transfer_date before {spec.FIRST_TRANSFER_DATE.year}")
                if (d - dob).days / 365.25 < spec.MIN_TRANSFER_AGE:
                    raise RowError(f"transfer dated before the player was {spec.MIN_TRANSFER_AGE}: date error")
                src = optional_text(raw.get("from_club_name"), 160) or ""
                dst = optional_text(raw.get("to_club_name"), 160) or ""
                if not src and not dst:
                    raise RowError("transfer has neither a from-club nor a to-club")
                fee = optional_int(raw.get("fee_eur"), "fee_eur", 0, spec.MAX_FEE_EUR)
                row = {
                    "player_id": pid, "transfer_date": d, "from_club_name": src, "to_club_name": dst,
                    "from_club_id": self._known_club(src), "to_club_id": self._known_club(dst),
                    "fee_eur": fee, "type": optional_text(raw.get("type"), 24), "source_id": self.source_id, "data_label": self.meta.label,
                }
                key = (pid, d, src, dst)
                prev = keep.get(key)
                if prev is not None:
                    if prev["fee_eur"] == fee:
                        stats.duplicates_identical += 1
                        continue
                    raise RowError("conflicting duplicate: same player, date and clubs with a different fee")
                keep[key] = row
            except RowError as exc:
                self._reject(f, line, str(exc), raw)
        self._upsert(Transfer, list(keep.values()), "uq_transfers_event", ["from_club_id", "to_club_id", "fee_eur", "type", "data_label"], "transfers")
        stats.rows_ok += len(keep) + stats.duplicates_identical

    def _known_club(self, name: str) -> int | None:
        cid = self._club_by_name(name) if name else None
        return cid if isinstance(cid, int) else None

    # ---- achievements.csv
    def load_achievements(self, fh: BinaryIO) -> None:
        f = "achievements"
        stats = self._stats(f)
        keep: dict[tuple, dict[str, Any]] = {}
        for line, raw in read_rows(f, fh):
            stats.rows_in += 1
            try:
                if "__too_many_fields__" in raw:
                    raise RowError("row has more fields than the header")
                spid = required_text(raw.get("source_player_id"), "source_player_id", 64)
                if spid not in self.players:
                    raise RowError("unknown player (not in players.csv or earlier imports of this source)")
                pid, _ = self.players[spid]
                category = required_text(raw.get("category"), "category", 24).casefold()
                if category not in spec.ACHIEVEMENT_CATEGORIES:
                    raise RowError(f"category '{category}' must be one of: {', '.join(spec.ACHIEVEMENT_CATEGORIES)}")
                title = required_text(raw.get("title"), "title", 200)
                as_of = parse_date(raw.get("as_of"), "as_of")  # mandatory: when the source was checked
                if as_of > self.today:
                    raise RowError("as_of is in the future")
                season = optional_text(raw.get("season"), 16) or ""
                team = optional_text(raw.get("team"), 160) or ""
                count = optional_int(raw.get("count"), "count", 1, spec.MAX_ACHIEVEMENT_COUNT) or 1
                ref = optional_text(raw.get("reference_url"), 500)
                if ref and not ref.lower().startswith(("https://", "http://")):
                    ref = None
                    self._warn(f, "reference_url must be http(s): dropped")
                row = {
                    "player_id": pid, "category": category, "title": title, "season": season, "team": team, "count": count,
                    "detail": optional_text(raw.get("detail"), 500), "reference_url": ref, "as_of": as_of,
                    "source_id": self.source_id, "data_label": self.meta.label,
                }
                key = (pid, category, title, season, team)
                prev = keep.get(key)
                if prev is not None:
                    if prev["count"] == count and prev["as_of"] == as_of:
                        stats.duplicates_identical += 1
                        continue
                    raise RowError("conflicting duplicate achievement for the same player, category, title, season and team")
                keep[key] = row
            except RowError as exc:
                self._reject(f, line, str(exc), raw)
        self._upsert(PlayerAchievement, list(keep.values()), "uq_player_achievements_item", ["count", "detail", "reference_url", "as_of", "data_label"], "achievements")
        stats.rows_ok += len(keep) + stats.duplicates_identical

    # ---- shared upsert with created/updated counts (xmax = 0 means the row was freshly inserted)
    def _upsert(self, model: Any, rows: list[dict[str, Any]], constraint: str, update_cols: list[str], label: str) -> None:
        for i in range(0, len(rows), CHUNK):
            stmt = pg_insert(model).values(rows[i : i + CHUNK])
            stmt = stmt.on_conflict_do_update(constraint=constraint, set_={c: stmt.excluded[c] for c in update_cols}).returning(literal_column("(xmax = 0)"))
            for (inserted,) in self.db.execute(stmt):
                self.report.created[label] += 1 if inserted else 0
                self.report.updated[label] += 0 if inserted else 1


def _parse_bool(value: str | None) -> bool:
    """Blank means False (the column is optional); anything other than a clear yes/no is rejected rather than guessed."""
    if is_null(value):
        return False
    v = (value or "").strip().casefold()
    if v in {"true", "1", "yes", "y"}:
        return True
    if v in {"false", "0", "no", "n"}:
        return False
    raise RowError(f"is_international '{value}' must be true or false")


def insert_returning(model: Any, values: dict[str, Any]) -> Any:
    return pg_insert(model).values(**values).returning(model.id)


# ------------------------------------------------------------------------------------------------ entry point
def run_ingest(
    db: Session,
    files: dict[str, BinaryIO],
    meta: SourceMeta,
    *,
    started_by: int | None = None,
    dry_run: bool = False,
) -> IngestReport:
    """Import the given CSV files (keys: clubs, players, valuations, statistics, transfers, achievements). Always returns a report; never raises for bad data."""
    if meta.label not in ALLOWED_LABELS:
        raise ValueError(f"label must be one of {sorted(ALLOWED_LABELS)}")
    if not meta.name.strip():
        raise ValueError("source name is required")

    run = IngestionRun(filename=", ".join(f"{k}" for k in files), status="running", started_by=started_by)
    db.add(run)
    db.commit()  # the audit row survives any later rollback
    report = IngestReport(run_id=run.id, status="running", dry_run=dry_run)

    try:
        if "players" not in files and not any(k in files for k in ("valuations", "statistics", "transfers", "achievements")):
            raise IngestError("nothing to import: provide at least a players file")
        ing = Ingestor(db, meta, report)
        ing.ensure_source()
        ing._load_existing_club_names()
        if "clubs" in files:
            ing.load_clubs(files["clubs"])
        if "players" in files:
            ing.load_players(files["players"])
        ing.load_player_index()
        if "valuations" in files:
            ing.load_valuations(files["valuations"])
        if "statistics" in files:
            ing.load_statistics(files["statistics"])
        if "transfers" in files:
            ing.load_transfers(files["transfers"])
        if "achievements" in files:
            ing.load_achievements(files["achievements"])
        if dry_run:
            db.rollback()
            report.status = "dry_run"
        else:
            db.commit()
            report.status = "completed"
    except IngestError as exc:
        db.rollback()
        report.status, report.error = "rejected", str(exc)
    except Exception as exc:  # unexpected: record it, then let the caller see the failure
        db.rollback()
        report.status, report.error = "failed", f"{type(exc).__name__}: {exc}"
        log.exception("ingestion run %s failed", run.id)
        _finish(db, run.id, report)
        raise
    _finish(db, run.id, report)
    return report


def _finish(db: Session, run_id: int, report: IngestReport) -> None:
    run = db.get(IngestionRun, run_id)
    assert run is not None
    run.status = report.status
    run.rows_in, run.rows_ok, run.rows_rejected = report.rows_in, report.rows_ok, report.rows_rejected
    run.report = report.to_json()
    run.finished_at = datetime.now(UTC)
    db.commit()
