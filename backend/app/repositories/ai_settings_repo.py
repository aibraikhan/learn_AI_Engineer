from __future__ import annotations

import sqlite3
from typing import Any

from ..db.engine import DEFAULT_OWNER_ID
from ..services import secret_box
from .users_repo import ensure_user_profile_rows


def _signing_secret(conn: sqlite3.Connection) -> bytes:
    from ..services import audit

    return audit.get_signing_secret(conn)


def get_ai_settings_row(
    conn: sqlite3.Connection,
    user_id: str = DEFAULT_OWNER_ID,
) -> dict[str, Any]:
    ensure_user_profile_rows(conn, user_id)
    row = conn.execute(
        "SELECT * FROM user_ai_settings WHERE user_id = ?", (user_id,)
    ).fetchone()
    if row is None:
        return {
            "mode": "mock",
            "gemini_api_key": "",
            "gemini_model": "gemini-2.5-flash",
            "local_base_url": "http://localhost:8080/v1",
            "local_model": "Qwen4-35B-A3B-GGUF",
        }
    d = dict(row)
    d.pop("user_id", None)
    raw_stored = d.get("gemini_api_key") or ""
    if raw_stored:
        secret = _signing_secret(conn)
        try:
            d["gemini_api_key"] = secret_box.decrypt_secret(secret, raw_stored)
        except ValueError:
            d["gemini_api_key"] = ""
    return d


def update_ai_settings_row(
    conn: sqlite3.Connection,
    updates: dict[str, Any],
    user_id: str = DEFAULT_OWNER_ID,
) -> dict[str, Any]:
    current = get_ai_settings_row(conn, user_id=user_id)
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

    secret = _signing_secret(conn)
    encrypted_key = secret_box.encrypt_secret(secret, merged["gemini_api_key"])

    conn.execute(
        """
        INSERT INTO user_ai_settings (
            user_id, mode, gemini_api_key, gemini_model, local_base_url, local_model
        ) VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            mode = excluded.mode,
            gemini_api_key = excluded.gemini_api_key,
            gemini_model = excluded.gemini_model,
            local_base_url = excluded.local_base_url,
            local_model = excluded.local_model
        """,
        (
            user_id,
            merged["mode"],
            encrypted_key,
            merged["gemini_model"],
            merged["local_base_url"],
            merged["local_model"],
        ),
    )
    return merged
