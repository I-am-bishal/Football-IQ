"""Command-line data import.

  python -m scripts.ingest canonical --dir data/my_csvs --source "My dataset" --label HISTORICAL_DATASET [--dry-run]
  python -m scripts.ingest transfermarkt --raw ~/Downloads/transfermarkt --workdir /tmp/tm --source "Transfermarkt (Kaggle)" ...

Always run with --dry-run first and read the report.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from app.database import SessionLocal
from app.ingestion.pipeline import ALLOWED_LABELS, SourceMeta, run_ingest


def _registry(path):  # noqa: ANN001
    from app.ingestion.competitions import build_registry, load_overrides

    return build_registry(load_overrides(path))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate-codes", help="Check league/competition codes in a players file (and optionally appearances) before importing")
    v.add_argument("--players", type=Path, required=True)
    v.add_argument("--appearances", type=Path)
    v.add_argument("--codes-file", type=Path, help="CSV of codes you have confirmed: code,name,country,kind,verified_by")
    v.add_argument("--report", type=Path)
    for name in ("canonical", "transfermarkt", "tm-export"):
        p = sub.add_parser(name)
        p.add_argument("--source", required=True, help="Source name shown in the UI")
        p.add_argument("--label", default="HISTORICAL_DATASET", choices=sorted(ALLOWED_LABELS - {"DEMO"}))
        p.add_argument("--license", dest="license_")
        p.add_argument("--url")
        p.add_argument("--images-licensed", action="store_true")
        p.add_argument("--dry-run", action="store_true")
        p.add_argument("--report", type=Path, help="Write the full JSON report here")
    c = sub.choices["canonical"]
    c.add_argument("--dir", type=Path, required=True)
    t = sub.choices["transfermarkt"]
    t.add_argument("--raw", type=Path, required=True)
    t.add_argument("--workdir", type=Path, required=True)
    t.add_argument("--leagues", default="GB1,ES1,L1,IT1,FR1")
    e = sub.choices["tm-export"]
    e.add_argument("--players", type=Path, required=True)
    e.add_argument("--transfers", type=Path, required=True)
    e.add_argument("--workdir", type=Path, required=True)
    e.add_argument("--appearances", type=Path, help="appearances.csv (one row per match) -> season statistics")
    e.add_argument("--valuations", type=Path, help="player_valuations.csv -> a denser valuation history")
    e.add_argument("--codes-file", type=Path, help="CSV of confirmed competition codes (code,name,country,kind,verified_by)")
    e.add_argument("--strict-codes", action="store_true", help="fail if any league code has no mapping")
    e.add_argument("--current-value-date", required=True, help="YYYY-MM-DD the current market values were retrieved (files do not say)")
    a = ap.parse_args(argv)

    if a.cmd == "validate-codes":
        from app.ingestion.competitions import build_registry, load_overrides, validate_players

        try:
            reg = build_registry(load_overrides(a.codes_file))
            rep = validate_players(a.players, reg)
        except (ValueError, FileNotFoundError) as exc:
            print(f"validation failed: {exc}", file=sys.stderr)
            return 2
        text = json.dumps(rep, indent=2, ensure_ascii=False)
        if a.report:
            a.report.write_text(text, encoding="utf-8")
        for c in rep["codes"]:  # type: ignore[union-attr]
            print(f"{c['code']:8} {c['status']:16} players={c['players']:6} top={c['topNationality']} ({c['topShare']:.0%})  {c.get('name', '')}")
        print("summary:", rep["summary"], "| players with an unmapped code:", rep["playersUnmapped"])
        return 1 if rep["summary"].get("unmapped") or rep["summary"].get("conflict") else 0  # type: ignore[union-attr]

    directory = a.dir if a.cmd == "canonical" else a.workdir
    if a.cmd == "tm-export":
        from datetime import date

        from app.ingestion.tm_export import ConversionError as TmError
        from app.ingestion.tm_export import convert as tm_convert

        try:
            summary = tm_convert(a.players, a.transfers, a.workdir, date.fromisoformat(a.current_value_date), include_images=a.images_licensed,
                                 registry=_registry(a.codes_file), strict_codes=a.strict_codes)
        except (TmError, FileNotFoundError, ValueError) as exc:
            print(f"conversion failed: {exc}", file=sys.stderr)
            return 2
        print("converted:", json.dumps(summary, indent=2, default=str))
        if a.valuations or a.appearances:
            from app.ingestion.tm_export import convert_appearances, merge_player_valuations

            today = date.today()
            try:
                if a.valuations:
                    print("valuations:", merge_player_valuations(a.valuations, a.workdir, today))
                if a.appearances:
                    print("appearances:", convert_appearances(a.appearances, a.players, a.transfers, a.workdir, today, registry=_registry(a.codes_file)))
            except (TmError, FileNotFoundError, ValueError) as exc:
                print(f"conversion failed: {exc}", file=sys.stderr)
                return 2
    if a.cmd == "transfermarkt":
        from app.ingestion.transfermarkt import ConversionError, convert

        try:
            print("converted:", convert(a.raw, a.workdir, tuple(a.leagues.split(","))))
        except (ConversionError, FileNotFoundError) as exc:
            print(f"conversion failed: {exc}", file=sys.stderr)
            return 2
    handles = {k: (directory / f"{k}.csv").open("rb") for k in ("clubs", "players", "valuations", "statistics", "transfers", "achievements") if (directory / f"{k}.csv").exists()}
    try:
        with SessionLocal() as db:
            rep = run_ingest(db, handles, SourceMeta(name=a.source, label=a.label, license=a.license_, url=a.url, images_licensed=a.images_licensed), dry_run=a.dry_run)
    finally:
        for h in handles.values():
            h.close()
    body = rep.to_json()
    if a.report:
        a.report.write_text(json.dumps(body, indent=2, default=str))
    print(f"status={rep.status} in={rep.rows_in} ok={rep.rows_ok} rejected={rep.rows_rejected}")
    print("created:", dict(rep.created), "updated:", dict(rep.updated))
    for reason, n in rep.reject_reasons.most_common(10):
        print(f"  {n:>7}  {reason}")
    if rep.error:
        print("error:", rep.error, file=sys.stderr)
    return 0 if rep.status in ("completed", "dry_run") else 1


if __name__ == "__main__":
    raise SystemExit(main())
