from __future__ import annotations

import sqlite3
import uuid
from typing import Any, Iterable

from ..db.engine import utc_now_iso


def ensure_user_profile_rows(conn: sqlite3.Connection, user_id: str) -> None:
    conn.execute(
        """
        INSERT OR IGNORE INTO user_profiles (user_id, xp, streak_days, last_activity_date, pure_brain_count)
        VALUES (?, 0, 0, NULL, 0)
        """,
        (user_id,),
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO user_ai_settings (
            user_id, mode, gemini_api_key, gemini_model, local_base_url, local_model
        ) VALUES (?, 'mock', '', 'gemini-2.5-flash', 'http://localhost:8080/v1', 'Qwen4-35B-A3B-GGUF')
        """,
        (user_id,),
    )


def get_user_by_id(conn: sqlite3.Connection, user_id: str) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row) if row is not None else None


def get_user_by_email(conn: sqlite3.Connection, email: str) -> dict[str, Any] | None:
    normalized = (email or "").strip().lower()
    if not normalized:
        return None
    row = conn.execute(
        "SELECT * FROM users WHERE lower(email) = ?", (normalized,)
    ).fetchone()
    return dict(row) if row is not None else None


def list_users(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT id, email, display_name, is_active, created_at FROM users ORDER BY created_at ASC"
    ).fetchall()
    result: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        item["is_active"] = bool(item["is_active"])
        item["roles"] = list(get_user_roles(conn, item["id"]))
        result.append(item)
    return result


def get_user_roles(conn: sqlite3.Connection, user_id: str) -> tuple[str, ...]:
    rows = conn.execute(
        """
        SELECT r.slug
        FROM roles r
        JOIN user_roles ur ON ur.role_id = r.id
        WHERE ur.user_id = ?
        ORDER BY r.slug ASC
        """,
        (user_id,),
    ).fetchall()
    return tuple(str(r["slug"]) for r in rows)


def get_user_permissions(conn: sqlite3.Connection, user_id: str) -> frozenset[str]:
    rows = conn.execute(
        """
        SELECT DISTINCT p.code
        FROM permissions p
        JOIN role_permissions rp ON rp.permission_id = p.id
        JOIN user_roles ur ON ur.role_id = rp.role_id
        WHERE ur.user_id = ?
        """,
        (user_id,),
    ).fetchall()
    return frozenset(str(r["code"]) for r in rows)


def get_mentor_student_ids(conn: sqlite3.Connection, mentor_user_id: str) -> frozenset[str]:
    rows = conn.execute(
        """
        SELECT DISTINCT cm.student_user_id
        FROM cohort_members cm
        JOIN cohorts c ON c.id = cm.cohort_id
        WHERE c.mentor_user_id = ?
        """,
        (mentor_user_id,),
    ).fetchall()
    return frozenset(str(r["student_user_id"]) for r in rows)


def assign_roles(conn: sqlite3.Connection, user_id: str, role_slugs: Iterable[str]) -> tuple[str, ...]:
    slugs = sorted({s.strip().lower() for s in role_slugs if s and s.strip()})
    if not slugs:
        raise ValueError("At least one valid role is required")

    placeholders = ",".join("?" for _ in slugs)
    found = conn.execute(
        f"SELECT id, slug FROM roles WHERE slug IN ({placeholders})", slugs
    ).fetchall()
    found_map = {str(r["slug"]): str(r["id"]) for r in found}
    unknown = [s for s in slugs if s not in found_map]
    if unknown:
        raise ValueError(f"Unknown role(s): {', '.join(unknown)}")

    conn.execute("DELETE FROM user_roles WHERE user_id = ?", (user_id,))
    for slug in slugs:
        conn.execute(
            "INSERT INTO user_roles (user_id, role_id) VALUES (?, ?)",
            (user_id, found_map[slug]),
        )
    return tuple(slugs)


def create_user(
    conn: sqlite3.Connection,
    *,
    email: str,
    display_name: str,
    password_hash: str,
    password_salt: str,
    role_slugs: Iterable[str],
    user_id: str | None = None,
) -> dict[str, Any]:
    normalized_email = email.strip().lower()
    if get_user_by_email(conn, normalized_email) is not None:
        raise ValueError(f"User with email '{normalized_email}' already exists")

    uid = user_id or f"usr-{uuid.uuid4().hex[:12]}"
    created_at = utc_now_iso()
    conn.execute(
        """
        INSERT INTO users (id, email, display_name, password_hash, password_salt, is_active, created_at)
        VALUES (?, ?, ?, ?, ?, 1, ?)
        """,
        (uid, normalized_email, display_name.strip(), password_hash, password_salt, created_at),
    )
    assigned = assign_roles(conn, uid, role_slugs)
    ensure_user_profile_rows(conn, uid)
    return {
        "id": uid,
        "email": normalized_email,
        "display_name": display_name.strip(),
        "roles": list(assigned),
        "is_active": True,
        "created_at": created_at,
    }


def create_cohort(
    conn: sqlite3.Connection,
    *,
    name: str,
    mentor_user_id: str,
    student_user_ids: Iterable[str] = (),
) -> dict[str, Any]:
    if get_user_by_id(conn, mentor_user_id) is None:
        raise ValueError(f"Mentor user '{mentor_user_id}' not found")

    cid = f"coh-{uuid.uuid4().hex[:10]}"
    created_at = utc_now_iso()
    conn.execute(
        "INSERT INTO cohorts (id, name, mentor_user_id, created_at) VALUES (?, ?, ?, ?)",
        (cid, name.strip(), mentor_user_id, created_at),
    )

    added: list[str] = []
    for sid in sorted(set(student_user_ids)):
        if get_user_by_id(conn, sid) is None:
            raise ValueError(f"Student user '{sid}' not found")
        conn.execute(
            "INSERT OR IGNORE INTO cohort_members (cohort_id, student_user_id) VALUES (?, ?)",
            (cid, sid),
        )
        added.append(sid)

    return {
        "id": cid,
        "name": name.strip(),
        "mentor_user_id": mentor_user_id,
        "student_user_ids": added,
        "created_at": created_at,
    }
