from __future__ import annotations

import json
import sqlite3
from typing import Any

from ..db.engine import DEFAULT_OWNER_ID, utc_now_iso
from .users_repo import ensure_user_profile_rows


def get_profile_row(
    conn: sqlite3.Connection,
    user_id: str = DEFAULT_OWNER_ID,
) -> dict[str, Any]:
    ensure_user_profile_rows(conn, user_id)
    row = conn.execute(
        "SELECT * FROM user_profiles WHERE user_id = ?", (user_id,)
    ).fetchone()
    if row is None:
        return {
            "user_id": user_id,
            "xp": 0,
            "streak_days": 0,
            "last_activity_date": None,
            "pure_brain_count": 0,
        }
    return dict(row)


def get_lesson_progress(
    conn: sqlite3.Connection,
    lesson_id: str,
    user_id: str = DEFAULT_OWNER_ID,
) -> dict[str, Any]:
    row = conn.execute(
        "SELECT * FROM user_lesson_progress WHERE user_id = ? AND lesson_id = ?",
        (user_id, lesson_id),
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


def get_all_lesson_progress(
    conn: sqlite3.Connection,
    user_id: str = DEFAULT_OWNER_ID,
) -> dict[str, dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM user_lesson_progress WHERE user_id = ?", (user_id,)
    ).fetchall()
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


def upsert_lesson_progress(
    conn: sqlite3.Connection,
    data: dict[str, Any],
    user_id: str = DEFAULT_OWNER_ID,
) -> None:
    conn.execute(
        """
        INSERT INTO user_lesson_progress (
            user_id, lesson_id, status, saved_code, attempts, best_xp,
            unlocked_hint_levels, solution_unlocked, clean_slate_required,
            completed_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id, lesson_id) DO UPDATE SET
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
            user_id,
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


def get_notebook_entry(
    conn: sqlite3.Connection,
    lesson_id: str,
    user_id: str = DEFAULT_OWNER_ID,
) -> dict[str, Any]:
    row = conn.execute(
        "SELECT * FROM user_notebook_entries WHERE user_id = ? AND lesson_id = ?",
        (user_id, lesson_id),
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


def upsert_notebook_entry(
    conn: sqlite3.Connection,
    *,
    lesson_id: str,
    completed: bool,
    notebook_page: str,
    personal_summary: str,
    xp_awarded: int,
    user_id: str = DEFAULT_OWNER_ID,
) -> None:
    conn.execute(
        """
        INSERT INTO user_notebook_entries (
            user_id, lesson_id, completed, notebook_page, personal_summary, xp_awarded, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id, lesson_id) DO UPDATE SET
            completed = excluded.completed,
            notebook_page = excluded.notebook_page,
            personal_summary = excluded.personal_summary,
            xp_awarded = excluded.xp_awarded,
            updated_at = excluded.updated_at
        """,
        (
            user_id,
            lesson_id,
            1 if completed else 0,
            notebook_page,
            personal_summary,
            xp_awarded,
            utc_now_iso(),
        ),
    )


def get_all_notebook_entries(
    conn: sqlite3.Connection,
    user_id: str = DEFAULT_OWNER_ID,
) -> dict[str, dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM user_notebook_entries WHERE user_id = ?", (user_id,)
    ).fetchall()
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


def get_boss_progress_map(
    conn: sqlite3.Connection,
    user_id: str = DEFAULT_OWNER_ID,
) -> dict[str, bool]:
    rows = conn.execute(
        "SELECT boss_id, completed FROM user_boss_progress WHERE user_id = ?",
        (user_id,),
    ).fetchall()
    return {row["boss_id"]: bool(row["completed"]) for row in rows}


def mark_boss_completed_if_new(
    conn: sqlite3.Connection,
    *,
    boss_id: str,
    xp_reward: int,
    user_id: str = DEFAULT_OWNER_ID,
) -> int:
    row = conn.execute(
        "SELECT completed FROM user_boss_progress WHERE user_id = ? AND boss_id = ?",
        (user_id, boss_id),
    ).fetchone()
    if row is not None and bool(row["completed"]):
        return 0
    conn.execute(
        """
        INSERT INTO user_boss_progress (user_id, boss_id, completed, xp_awarded, completed_at)
        VALUES (?, ?, 1, ?, ?)
        ON CONFLICT(user_id, boss_id) DO UPDATE SET
            completed = 1,
            xp_awarded = excluded.xp_awarded,
            completed_at = excluded.completed_at
        """,
        (user_id, boss_id, xp_reward, utc_now_iso()),
    )
    return xp_reward
