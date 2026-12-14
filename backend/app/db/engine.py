from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional

BACKEND_DIR = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = BACKEND_DIR / "data" / "progress.db"
DEFAULT_OWNER_ID = "local-owner"


def get_db_path() -> Path:
    override = os.environ.get("FORGE_DB_PATH")
    if override:
        return Path(override).expanduser().resolve()
    return DEFAULT_DB_PATH


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def today_utc_str() -> str:
    return datetime.now(timezone.utc).date().isoformat()


@contextmanager
def get_connection(db_path: Optional[Path] = None) -> Iterator[sqlite3.Connection]:
    path = db_path or get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    # shortcut: sqlite3 per-request connection keeps zero-setup local UX; swap to SQLAlchemy/asyncpg pool when moving to PostgreSQL 17
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
