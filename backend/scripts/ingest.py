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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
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
    e.add_argument("--current-value-date", required=True, help="YYYY-MM-DD the current market values were retrieved (files do not say)")
    a = ap.parse_args(argv)

    directory = a.dir if a.cmd == "canonical" else a.workdir
    if a.cmd == "tm-export":
        from datetime import date

        from app.ingestion.tm_export import ConversionError as TmError
        from app.ingestion.tm_export import convert as tm_convert

        try:
            summary = tm_convert(a.players, a.transfers, a.workdir, date.fromisoformat(a.current_value_date))
        except (TmError, FileNotFoundError, ValueError) as exc:
            print(f"conversion failed: {exc}", file=sys.stderr)
            return 2
        print("converted:", json.dumps(summary, indent=2, default=str))
    if a.cmd == "transfermarkt":
        from app.ingestion.transfermarkt import ConversionError, convert

        try:
            print("converted:", convert(a.raw, a.workdir, tuple(a.leagues.split(","))))
        except (ConversionError, FileNotFoundError) as exc:
            print(f"conversion failed: {exc}", file=sys.stderr)
            return 2
    handles = {k: (directory / f"{k}.csv").open("rb") for k in ("clubs", "players", "valuations", "statistics") if (directory / f"{k}.csv").exists()}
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
