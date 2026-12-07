from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional

BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = BACKEND_DIR / "data" / "progress.db"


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
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Optional[Path] = None) -> None:
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                xp INTEGER NOT NULL DEFAULT 0,
                streak_days INTEGER NOT NULL DEFAULT 0,
                last_activity_date TEXT,
                pure_brain_count INTEGER NOT NULL DEFAULT 0
            );

            INSERT OR IGNORE INTO profile (id, xp, streak_days, last_activity_date, pure_brain_count)
            VALUES (1, 0, 0, NULL, 0);

            CREATE TABLE IF NOT EXISTS lesson_progress (
                lesson_id TEXT PRIMARY KEY,
                status TEXT NOT NULL DEFAULT 'not_started',
                saved_code TEXT,
                attempts INTEGER NOT NULL DEFAULT 0,
                best_xp INTEGER NOT NULL DEFAULT 0,
                unlocked_hint_levels TEXT NOT NULL DEFAULT '[]',
                solution_unlocked INTEGER NOT NULL DEFAULT 0,
                clean_slate_required INTEGER NOT NULL DEFAULT 0,
                completed_at TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS notebook_entries (
                lesson_id TEXT PRIMARY KEY,
                completed INTEGER NOT NULL DEFAULT 0,
                notebook_page TEXT NOT NULL DEFAULT '',
                personal_summary TEXT NOT NULL DEFAULT '',
                xp_awarded INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS reviews (
                lesson_id TEXT PRIMARY KEY,
                due_at TEXT NOT NULL,
                interval_days INTEGER NOT NULL DEFAULT 1,
                ease_factor REAL NOT NULL DEFAULT 2.5,
                reps INTEGER NOT NULL DEFAULT 0,
                last_reviewed_at TEXT
            );

            CREATE TABLE IF NOT EXISTS boss_progress (
                boss_id TEXT PRIMARY KEY,
                completed INTEGER NOT NULL DEFAULT 0,
                xp_awarded INTEGER NOT NULL DEFAULT 0,
                completed_at TEXT
            );

            CREATE TABLE IF NOT EXISTS achievements (
                id TEXT PRIMARY KEY,
                unlocked_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ai_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                mode TEXT NOT NULL DEFAULT 'mock',
                gemini_api_key TEXT NOT NULL DEFAULT '',
                gemini_model TEXT NOT NULL DEFAULT 'gemini-2.5-flash',
                local_base_url TEXT NOT NULL DEFAULT 'http://localhost:8080/v1',
                local_model TEXT NOT NULL DEFAULT 'Qwen4-35B-A3B-GGUF'
            );

            INSERT OR IGNORE INTO ai_settings (id, mode, gemini_api_key, gemini_model, local_base_url, local_model)
            VALUES (1, 'mock', '', 'gemini-2.5-flash', 'http://localhost:8080/v1', 'Qwen4-35B-A3B-GGUF');

            CREATE TABLE IF NOT EXISTS security_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS active_sessions (
                sid TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                ip_hash TEXT NOT NULL,
                user_agent TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS audit_chain (
                seq INTEGER PRIMARY KEY,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                actor_ip_hash TEXT NOT NULL,
                target_id TEXT NOT NULL,
                payload_sha256 TEXT NOT NULL,
                details_json TEXT NOT NULL,
                prev_hash TEXT NOT NULL,
                entry_hmac TEXT NOT NULL
            );
            """
        )


def get_profile_row(conn: sqlite3.Connection) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
    return dict(row) if row else {
        "id": 1,
        "xp": 0,
        "streak_days": 0,
        "last_activity_date": None,
        "pure_brain_count": 0,
    }


def get_lesson_progress(conn: sqlite3.Connection, lesson_id: str) -> dict[str, Any]:
    row = conn.execute(
        "SELECT * FROM lesson_progress WHERE lesson_id = ?", (lesson_id,)
    ).fetchone()
    if row is None:
        return {
            "lesson_id": lesson_id,
            "status": "not_started",
            "saved_code": None,
            "attempts": 0,
            "best_xp": 0,
            "unlocked_hint_levels": [],
            "solution_unlocked": False,
            "clean_slate_required": False,
            "completed_at": None,
            "updated_at": None,
        }
    d = dict(row)
    return {
        "lesson_id": d["lesson_id"],
        "status": d["status"],
        "saved_code": d["saved_code"],
        "attempts": d["attempts"],
        "best_xp": d["best_xp"],
        "unlocked_hint_levels": json.loads(d["unlocked_hint_levels"] or "[]"),
        "solution_unlocked": bool(d["solution_unlocked"]),
        "clean_slate_required": bool(d["clean_slate_required"]),
        "completed_at": d["completed_at"],
        "updated_at": d["updated_at"],
    }


def get_all_lesson_progress(conn: sqlite3.Connection) -> dict[str, dict[str, Any]]:
    rows = conn.execute("SELECT * FROM lesson_progress").fetchall()
    result: dict[str, dict[str, Any]] = {}
    for row in rows:
        d = dict(row)
        result[d["lesson_id"]] = {
            "lesson_id": d["lesson_id"],
            "status": d["status"],
            "saved_code": d["saved_code"],
            "attempts": d["attempts"],
            "best_xp": d["best_xp"],
            "unlocked_hint_levels": json.loads(d["unlocked_hint_levels"] or "[]"),
            "solution_unlocked": bool(d["solution_unlocked"]),
            "clean_slate_required": bool(d["clean_slate_required"]),
            "completed_at": d["completed_at"],
            "updated_at": d["updated_at"],
        }
    return result


def upsert_lesson_progress(conn: sqlite3.Connection, data: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO lesson_progress (
            lesson_id, status, saved_code, attempts, best_xp,
            unlocked_hint_levels, solution_unlocked, clean_slate_required,
            completed_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(lesson_id) DO UPDATE SET
            status = excluded.status,
            saved_code = excluded.saved_code,
            attempts = excluded.attempts,
            best_xp = excluded.best_xp,
            unlocked_hint_levels = excluded.unlocked_hint_levels,
            solution_unlocked = excluded.solution_unlocked,
            clean_slate_required = excluded.clean_slate_required,
            completed_at = excluded.completed_at,
            updated_at = excluded.updated_at
        """,
        (
            data["lesson_id"],
            data["status"],
            data["saved_code"],
            data["attempts"],
            data["best_xp"],
            json.dumps(sorted(set(data["unlocked_hint_levels"]))),
            1 if data["solution_unlocked"] else 0,
            1 if data["clean_slate_required"] else 0,
            data["completed_at"],
            utc_now_iso(),
        ),
    )


def get_notebook_entry(conn: sqlite3.Connection, lesson_id: str) -> dict[str, Any]:
    row = conn.execute(
        "SELECT * FROM notebook_entries WHERE lesson_id = ?", (lesson_id,)
    ).fetchone()
    if row is None:
        return {
            "lesson_id": lesson_id,
            "completed": False,
            "notebook_page": "",
            "personal_summary": "",
            "xp_awarded": 0,
        }
    d = dict(row)
    return {
        "lesson_id": d["lesson_id"],
        "completed": bool(d["completed"]),
        "notebook_page": d["notebook_page"],
        "personal_summary": d["personal_summary"],
        "xp_awarded": d["xp_awarded"],
    }


def get_all_notebook_entries(conn: sqlite3.Connection) -> dict[str, dict[str, Any]]:
    rows = conn.execute("SELECT * FROM notebook_entries").fetchall()
    return {
        row["lesson_id"]: {
            "lesson_id": row["lesson_id"],
            "completed": bool(row["completed"]),
            "notebook_page": row["notebook_page"],
            "personal_summary": row["personal_summary"],
            "xp_awarded": row["xp_awarded"],
        }
        for row in rows
    }


def get_boss_progress_map(conn: sqlite3.Connection) -> dict[str, bool]:
    rows = conn.execute("SELECT boss_id, completed FROM boss_progress").fetchall()
    return {row["boss_id"]: bool(row["completed"]) for row in rows}


def get_ai_settings_row(conn: sqlite3.Connection) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM ai_settings WHERE id = 1").fetchone()
    if row is None:
        return {
            "mode": "mock",
            "gemini_api_key": "",
            "gemini_model": "gemini-2.5-flash",
            "local_base_url": "http://localhost:8080/v1",
            "local_model": "Qwen4-35B-A3B-GGUF",
        }
    d = dict(row)
    d.pop("id", None)
    return d


def update_ai_settings_row(conn: sqlite3.Connection, updates: dict[str, Any]) -> dict[str, Any]:
    current = get_ai_settings_row(conn)
    clear_key = bool(updates.get("clear_gemini_key", False))
    incoming_key = updates.get("gemini_api_key")
    if clear_key:
        resolved_key = ""
    elif isinstance(incoming_key, str) and incoming_key.strip():
        resolved_key = incoming_key.strip()
    else:
        resolved_key = current["gemini_api_key"]

    merged = {
        "mode": updates.get("mode") or current["mode"],
        "gemini_api_key": resolved_key,
        "gemini_model": updates.get("gemini_model") or current["gemini_model"],
        "local_base_url": updates.get("local_base_url") or current["local_base_url"],
        "local_model": updates.get("local_model") or current["local_model"],
    }
    conn.execute(
        """
        UPDATE ai_settings
        SET mode = ?, gemini_api_key = ?, gemini_model = ?, local_base_url = ?, local_model = ?
        WHERE id = 1
        """,
        (
            merged["mode"],
            merged["gemini_api_key"],
            merged["gemini_model"],
            merged["local_base_url"],
            merged["local_model"],
        ),
    )
    return merged
