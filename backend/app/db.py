"""SQLite metadata store for uploaded datasets. Raw files live on disk, untouched."""
import sqlite3
import time
from contextlib import contextmanager

from app.config import DATABASE_PATH


@contextmanager
def _conn():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with _conn() as c:
        c.execute(
            """CREATE TABLE IF NOT EXISTS datasets (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                rows INTEGER NOT NULL,
                columns INTEGER NOT NULL,
                size_bytes INTEGER NOT NULL,
                raw_path TEXT NOT NULL,
                clean_path TEXT,
                created_at REAL NOT NULL
            )"""
        )


def create_dataset(**fields) -> dict:
    fields = {**fields, "clean_path": None, "created_at": time.time()}
    cols = ", ".join(fields)
    marks = ", ".join("?" for _ in fields)
    with _conn() as c:
        c.execute(f"INSERT INTO datasets ({cols}) VALUES ({marks})", tuple(fields.values()))
    return fields


def get_dataset(ds_id: str) -> dict | None:
    with _conn() as c:
        row = c.execute("SELECT * FROM datasets WHERE id = ?", (ds_id,)).fetchone()
    return dict(row) if row else None


def list_datasets() -> list[dict]:
    with _conn() as c:
        rows = c.execute("SELECT * FROM datasets ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]


def set_clean_path(ds_id: str, path: str) -> None:
    with _conn() as c:
        c.execute("UPDATE datasets SET clean_path = ? WHERE id = ?", (path, ds_id))


def delete_dataset(ds_id: str) -> None:
    with _conn() as c:
        c.execute("DELETE FROM datasets WHERE id = ?", (ds_id,))


def public(record: dict) -> dict:
    """Strip server file paths before returning a record to the client."""
    hidden = {"raw_path", "clean_path"}
    out = {k: v for k, v in record.items() if k not in hidden}
    out["has_clean"] = bool(record.get("clean_path"))
    return out
