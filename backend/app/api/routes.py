"""REST endpoints under /api. Business logic lives in app/services."""
import json
import logging
import uuid
from pathlib import Path
from typing import Optional

import pandas as pd
from fastapi import APIRouter, File, HTTPException, Query, Response, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app import db
from app.config import APP_NAME, CLEAN_DIR, UPLOAD_DIR
from app.services import analytics, ingest, llm, profiling, qa

router = APIRouter(prefix="/api")
log = logging.getLogger(__name__)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)


def _dataset_or_404(ds_id: str) -> dict:
    ds = db.get_dataset(ds_id)
    if not ds:
        raise HTTPException(404, "Dataset not found.")
    return ds


def _raw_frame(ds: dict) -> pd.DataFrame:
    df = ingest.read_file(Path(ds["raw_path"]))
    df, _ = profiling.coerce_types(df)
    return df


def _working_frame(ds: dict) -> pd.DataFrame:
    """The cleaned version if cleaning has been run, otherwise the untouched original (typed)."""
    if ds["clean_path"] and Path(ds["clean_path"]).exists():
        df, _ = profiling.coerce_types(pd.read_csv(ds["clean_path"]))
        return df
    return _raw_frame(ds)


def _records(df: pd.DataFrame, n: int | None = None) -> list[dict]:
    frame = df.head(n) if n else df
    return json.loads(frame.to_json(orient="records", date_format="iso"))


@router.get("/health")
def health():
    return {"status": "ok", "app": APP_NAME, "llm_configured": llm.is_configured()}


@router.post("/datasets/upload", status_code=201)
async def upload_dataset(file: UploadFile = File(...)):
    name = file.filename or ""
    content = await file.read()
    df = ingest.validate_and_parse(name, content)
    ext = Path(name).suffix.lower()
    ds_id = uuid.uuid4().hex[:12]
    raw_path = UPLOAD_DIR / f"{ds_id}{ext}"
    raw_path.write_bytes(content)
    record = db.create_dataset(
        id=ds_id, filename=name, rows=len(df), columns=len(df.columns),
        size_bytes=len(content), raw_path=str(raw_path),
    )
    log.info("Uploaded dataset %s (%s rows)", ds_id, len(df))
    return db.public(record)


@router.get("/datasets")
def list_datasets():
    return [db.public(d) for d in db.list_datasets()]


@router.get("/datasets/{ds_id}/preview")
def preview(ds_id: str):
    ds = _dataset_or_404(ds_id)
    df = _working_frame(ds)
    return {
        "columns": list(df.columns),
        "rows_total": len(df),
        "preview": _records(df, 25),
        "source": "cleaned" if ds["clean_path"] else "original",
    }


@router.get("/datasets/{ds_id}/profile")
def get_profile(ds_id: str):
    return profiling.profile(_raw_frame(_dataset_or_404(ds_id)))


@router.post("/datasets/{ds_id}/clean")
def clean_dataset(ds_id: str):
    ds = _dataset_or_404(ds_id)
    raw = _raw_frame(ds)
    cleaned, actions = profiling.clean(raw)
    path = CLEAN_DIR / f"{ds_id}_cleaned.csv"
    cleaned.to_csv(path, index=False)
    db.set_clean_path(ds_id, str(path))
    return {
        "actions": actions,
        "rows_before": len(raw),
        "rows_after": len(cleaned),
        "profile_after": profiling.profile(cleaned),
        "preview": _records(cleaned, 25),
    }


@router.get("/datasets/{ds_id}/cleaned")
def download_cleaned(ds_id: str, fmt: str = Query("csv", pattern="^(csv|xlsx)$")):
    ds = _dataset_or_404(ds_id)
    if not ds["clean_path"]:
        raise HTTPException(409, "Run cleaning before downloading the cleaned dataset.")
    stem = Path(ds["filename"]).stem
    if fmt == "csv":
        return FileResponse(ds["clean_path"], media_type="text/csv", filename=f"{stem}_cleaned.csv")
    xlsx_path = CLEAN_DIR / f"{ds_id}_cleaned.xlsx"
    pd.read_csv(ds["clean_path"]).to_excel(xlsx_path, index=False)
    return FileResponse(
        xlsx_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=f"{stem}_cleaned.xlsx",
    )


@router.get("/datasets/{ds_id}/dashboard")
def dashboard(
    ds_id: str,
    category: Optional[str] = None,
    region: Optional[str] = None,
    start: Optional[str] = None,
    end: Optional[str] = None,
):
    ds = _dataset_or_404(ds_id)
    full = _working_frame(ds)
    roles = analytics.detect_roles(full)
    filtered = analytics.apply_filters(full, roles, category, region, start, end)
    dash = analytics.dashboard(filtered, roles, full)
    dash["empty"] = bool(filtered.empty)
    dash["roles"] = roles
    return dash


@router.post("/datasets/{ds_id}/ask")
def ask(ds_id: str, body: AskRequest):
    ds = _dataset_or_404(ds_id)
    df = _working_frame(ds)
    roles = analytics.detect_roles(df)
    result = qa.answer(df, roles, body.question)
    result["interpretation"] = None
    if result["supported"] and llm.is_configured():
        result["interpretation"] = llm.interpret(
            body.question, {"answer": result["answer"], "calculation": result["calculation"]}
        )
    result["source_note"] = (
        "Numbers are calculated with pandas from your data. Any AI interpretation is generated "
        "only from those calculated results."
    )
    return result


@router.get("/datasets/{ds_id}/insights")
def insights(ds_id: str):
    ds = _dataset_or_404(ds_id)
    quality = profiling.profile(_raw_frame(ds))
    roles = analytics.detect_roles(_working_frame(ds))
    return {"insights": analytics.insights(_working_frame(ds), roles, quality)}


@router.delete("/datasets/{ds_id}", status_code=204)
def delete_dataset(ds_id: str):
    ds = _dataset_or_404(ds_id)
    for key in ("raw_path", "clean_path"):
        if ds.get(key):
            Path(ds[key]).unlink(missing_ok=True)
    db.delete_dataset(ds_id)
    return Response(status_code=204)
