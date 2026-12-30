"""Administrator-only CSV ingestion: upload, dry-run, audit trail."""

from __future__ import annotations

import csv
import io
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.responses import Response
from sqlalchemy import select

from app.deps import AdminUser, DbSession
from app.ingestion.pipeline import ALLOWED_LABELS, SourceMeta, run_ingest
from app.models import IngestionRun
from app.schemas.common import CamelModel

router = APIRouter(prefix="/admin/ingest", tags=["admin", "ingestion"])
MAX_FILE_BYTES = 50 * 1024 * 1024
REAL_LABELS = sorted(ALLOWED_LABELS - {"DEMO"})


class IngestRunOut(CamelModel):
    id: int
    filename: str | None
    status: str
    rows_in: int
    rows_ok: int
    rows_rejected: int
    started_at: datetime
    finished_at: datetime | None
    report: dict[str, Any] | None


async def _read_limited(upload: UploadFile | None, name: str) -> io.BytesIO | None:
    if upload is None or not upload.filename:
        return None
    data = await upload.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, f"{name}: file larger than {MAX_FILE_BYTES // (1024 * 1024)} MB.")
    return io.BytesIO(data)


@router.post("", response_model=IngestRunOut, summary="Import CSV files (admin)")
async def ingest(
    admin: AdminUser,
    db: DbSession,
    source_name: Annotated[str, Form(min_length=2, max_length=160)],
    label: Annotated[str, Form()],
    dry_run: Annotated[bool, Form()] = True,
    license: Annotated[str | None, Form(max_length=255)] = None,
    url: Annotated[str | None, Form(max_length=500)] = None,
    notes: Annotated[str | None, Form(max_length=2000)] = None,
    images_licensed: Annotated[bool, Form()] = False,
    clubs: Annotated[UploadFile | None, File()] = None,
    players: Annotated[UploadFile | None, File()] = None,
    valuations: Annotated[UploadFile | None, File()] = None,
    statistics: Annotated[UploadFile | None, File()] = None,
    transfers: Annotated[UploadFile | None, File()] = None,
    achievements: Annotated[UploadFile | None, File()] = None,
) -> IngestRunOut:
    if label not in REAL_LABELS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"label must be one of {REAL_LABELS}. DEMO data is created only by the seed script.")
    files: dict[str, io.BytesIO] = {}
    for key, up in (("clubs", clubs), ("players", players), ("valuations", valuations), ("statistics", statistics), ("transfers", transfers), ("achievements", achievements)):
        buf = await _read_limited(up, key)
        if buf is not None:
            files[key] = buf
    if not files:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Upload at least one CSV file.")
    report = run_ingest(
        db, files, SourceMeta(name=source_name.strip(), label=label, license=license, url=url, notes=notes, images_licensed=images_licensed),
        started_by=admin.id, dry_run=dry_run,
    )
    run = db.get(IngestionRun, report.run_id)
    assert run is not None
    return IngestRunOut.model_validate(run, from_attributes=True)


@router.get("/runs", response_model=list[IngestRunOut], summary="Recent import runs (admin)")
def list_runs(_: AdminUser, db: DbSession) -> list[IngestRunOut]:
    rows = db.scalars(select(IngestionRun).order_by(IngestionRun.id.desc()).limit(50)).all()
    return [IngestRunOut.model_validate(r, from_attributes=True) for r in rows]


def _get(db: DbSession, run_id: int) -> IngestionRun:
    run = db.get(IngestionRun, run_id)
    if run is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Import run not found.")
    return run


@router.get("/runs/{run_id}", response_model=IngestRunOut)
def get_run(run_id: int, _: AdminUser, db: DbSession) -> IngestRunOut:
    return IngestRunOut.model_validate(_get(db, run_id), from_attributes=True)


def _csv_safe(v: Any) -> str:
    s = "" if v is None else str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s  # block spreadsheet formula injection


@router.get("/runs/{run_id}/rejects.csv", summary="Sampled rejected rows with reasons")
def rejects_csv(run_id: int, _: AdminUser, db: DbSession) -> Response:
    sample = (_get(db, run_id).report or {}).get("rejects_sample", [])
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["file", "line", "reason", "row"])
    for r in sample:
        w.writerow([_csv_safe(r.get("file")), r.get("line"), _csv_safe(r.get("reason")), _csv_safe(r.get("data"))])
    return Response(out.getvalue(), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="rejects-{run_id}.csv"'})
