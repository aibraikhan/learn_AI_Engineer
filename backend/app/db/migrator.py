from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path
from typing import Optional

from .engine import get_connection, utc_now_iso

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


def _ensure_column(
    conn: sqlite3.Connection,
    table: str,
    column: str,
    ddl_fragment: str,
) -> None:
    cols = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl_fragment}")


def _ensure_column_upgrades(conn: sqlite3.Connection) -> None:
    _ensure_column(
        conn,
        "active_sessions",
        "user_id",
        "TEXT NOT NULL DEFAULT 'local-owner'",
    )
    _ensure_column(
        conn,
        "audit_chain",
        "actor_user_id",
        "TEXT NOT NULL DEFAULT 'local-owner'",
    )
    _ensure_column(
        conn,
        "audit_chain",
        "actor_role",
        "TEXT NOT NULL DEFAULT 'owner'",
    )


def apply_migrations(conn: sqlite3.Connection) -> list[str]:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version TEXT PRIMARY KEY,
            applied_at TEXT NOT NULL,
            checksum TEXT NOT NULL
        )
        """
    )

    applied: dict[str, str] = {
        str(row["version"]): str(row["checksum"])
        for row in conn.execute("SELECT version, checksum FROM schema_migrations").fetchall()
    }

    newly_applied: list[str] = []
    for sql_file in sorted(MIGRATIONS_DIR.glob("*.sql")):
        version = sql_file.stem
        sql_text = sql_file.read_text(encoding="utf-8")
        checksum = hashlib.sha256(sql_text.encode("utf-8")).hexdigest()

        if version in applied:
            if applied[version] != checksum:
                raise RuntimeError(
                    f"Migration checksum mismatch for '{version}': "
                    f"recorded={applied[version][:12]} actual={checksum[:12]}"
                )
            continue

        conn.executescript(sql_text)
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute(
            "INSERT INTO schema_migrations (version, applied_at, checksum) VALUES (?, ?, ?)",
            (version, utc_now_iso(), checksum),
        )
        newly_applied.append(version)

    _ensure_column_upgrades(conn)
    return newly_applied


def list_applied_migrations(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute(
        "SELECT version FROM schema_migrations ORDER BY version ASC"
    ).fetchall()
    return [str(r["version"]) for r in rows]


def init_db(db_path: Optional[Path] = None) -> list[str]:
    with get_connection(db_path) as conn:
        return apply_migrations(conn)
