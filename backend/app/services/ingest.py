"""File validation and parsing. Rejects unsupported, oversized, empty or unreadable files."""
import io
import os
from pathlib import Path

import pandas as pd
from fastapi import HTTPException

from app.config import ALLOWED_EXTENSIONS, MAX_UPLOAD_MB


def validate_and_parse(filename: str, content: bytes) -> pd.DataFrame:
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(415, f"Unsupported file type '{ext or 'none'}'. Use .csv, .xlsx or .xls.")
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"File exceeds the {MAX_UPLOAD_MB:g} MB limit.")
    if not content:
        raise HTTPException(400, "The uploaded file is empty.")
    try:
        if ext == ".csv":
            df = pd.read_csv(io.BytesIO(content))
        else:
            df = pd.read_excel(io.BytesIO(content))  # first sheet only
    except Exception as exc:  # parser errors vary by engine
        raise HTTPException(422, f"Could not parse the file: {exc}")
    if df.empty or len(df.columns) == 0:
        raise HTTPException(422, "The dataset has no rows or columns.")
    return df


def read_file(path: Path) -> pd.DataFrame:
    """Re-read a stored upload from disk (the original is never modified)."""
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path)
    return pd.read_excel(path)
