from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from typing import Any

from ..db.engine import DEFAULT_OWNER_ID, utc_now_iso
from ..repositories import progress_repo

GENESIS_HASH = "0" * 64


def _get_or_create_meta(conn: sqlite3.Connection, key: str, default_factory) -> str:
    row = conn.execute("SELECT value FROM security_meta WHERE key = ?", (key,)).fetchone()
    if row is not None and row["value"]:
        return str(row["value"])
    val = default_factory()
    conn.execute(
        "INSERT OR REPLACE INTO security_meta (key, value) VALUES (?, ?)",
        (key, val),
    )
    return val


def get_install_salt(conn: sqlite3.Connection) -> bytes:
    salt_hex = _get_or_create_meta(conn, "install_salt", lambda: secrets.token_hex(16))
    return bytes.fromhex(salt_hex)


def get_signing_secret(conn: sqlite3.Connection) -> bytes:
    env_secret = os.environ.get("FORGE_SECRET_KEY", "").strip()
    if env_secret:
        return hashlib.sha256(env_secret.encode("utf-8")).digest()

    password = os.environ.get("FORGE_OWNER_PASSWORD", "").strip()
    if password:
        salt = get_install_salt(conn)
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)

    local_hex = _get_or_create_meta(conn, "local_hmac_key", lambda: secrets.token_hex(32))
    return bytes.fromhex(local_hex)


def hash_actor_ip(secret: bytes, client_ip: str) -> str:
    ip_str = (client_ip or "unknown").strip() or "unknown"
    return hmac.new(secret, ip_str.encode("utf-8"), hashlib.sha256).hexdigest()[:16]


def _compute_entry_hmac_v1(
    secret: bytes,
    *,
    seq: int,
    timestamp: str,
    event_type: str,
    actor_ip_hash: str,
    target_id: str,
    payload_sha256: str,
    details_json: str,
    prev_hash: str,
) -> str:
    canonical = (
        f"{seq}|{timestamp}|{event_type}|{actor_ip_hash}|"
        f"{target_id}|{payload_sha256}|{details_json}|{prev_hash}"
    )
    return hmac.new(secret, canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def _compute_entry_hmac(
    secret: bytes,
    *,
    seq: int,
    timestamp: str,
    event_type: str,
    actor_user_id: str,
    actor_role: str,
    actor_ip_hash: str,
    target_id: str,
    payload_sha256: str,
    details_json: str,
    prev_hash: str,
) -> str:
    canonical = (
        f"v2|{seq}|{timestamp}|{event_type}|{actor_user_id}|{actor_role}|{actor_ip_hash}|"
        f"{target_id}|{payload_sha256}|{details_json}|{prev_hash}"
    )
    return hmac.new(secret, canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def append_audit_event(
    conn: sqlite3.Connection,
    *,
    event_type: str,
    client_ip: str = "local",
    target_id: str = "",
    payload_bytes: bytes = b"",
    details: dict[str, Any] | None = None,
    actor_user_id: str = DEFAULT_OWNER_ID,
    actor_role: str = "owner",
) -> dict[str, Any]:
    secret = get_signing_secret(conn)
    row = conn.execute(
        "SELECT seq, entry_hmac FROM audit_chain ORDER BY seq DESC LIMIT 1"
    ).fetchone()
    next_seq = (int(row["seq"]) + 1) if row is not None else 1
    prev_hash = str(row["entry_hmac"]) if row is not None else GENESIS_HASH

    timestamp = utc_now_iso()
    actor_ip_hash = hash_actor_ip(secret, client_ip)
    payload_sha256 = hashlib.sha256(payload_bytes).hexdigest()
    details_json = json.dumps(details or {}, sort_keys=True, ensure_ascii=False)
    entry_hmac = _compute_entry_hmac(
        secret,
        seq=next_seq,
        timestamp=timestamp,
        event_type=event_type,
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        actor_ip_hash=actor_ip_hash,
        target_id=target_id,
        payload_sha256=payload_sha256,
        details_json=details_json,
        prev_hash=prev_hash,
    )

    conn.execute(
        """
        INSERT INTO audit_chain (
            seq, timestamp, event_type, actor_user_id, actor_role, actor_ip_hash,
            target_id, payload_sha256, details_json, prev_hash, entry_hmac
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            next_seq,
            timestamp,
            event_type,
            actor_user_id,
            actor_role,
            actor_ip_hash,
            target_id,
            payload_sha256,
            details_json,
            prev_hash,
            entry_hmac,
        ),
    )

    return {
        "seq": next_seq,
        "timestamp": timestamp,
        "event_type": event_type,
        "actor_user_id": actor_user_id,
        "actor_role": actor_role,
        "actor_ip_hash": actor_ip_hash,
        "target_id": target_id,
        "payload_sha256": payload_sha256,
        "details": details or {},
        "prev_hash": prev_hash,
        "entry_hmac": entry_hmac,
    }


def verify_audit_chain(conn: sqlite3.Connection, limit: int = 50) -> dict[str, Any]:
    secret = get_signing_secret(conn)
    rows = conn.execute("SELECT * FROM audit_chain ORDER BY seq ASC").fetchall()

    chain_valid = True
    broken_at_seq: int | None = None
    expected_prev = GENESIS_HASH
    head_hmac = GENESIS_HASH
    parsed_events: list[dict[str, Any]] = []

    for expected_seq, row in enumerate(rows, start=1):
        row_keys = set(row.keys())
        seq = int(row["seq"])
        timestamp = str(row["timestamp"])
        event_type = str(row["event_type"])
        actor_user_id = str(row["actor_user_id"]) if "actor_user_id" in row_keys else DEFAULT_OWNER_ID
        actor_role = str(row["actor_role"]) if "actor_role" in row_keys else "owner"
        actor_ip_hash = str(row["actor_ip_hash"])
        target_id = str(row["target_id"])
        payload_sha256 = str(row["payload_sha256"])
        details_json = str(row["details_json"])
        prev_hash = str(row["prev_hash"])
        entry_hmac = str(row["entry_hmac"])

        expected_v2 = _compute_entry_hmac(
            secret,
            seq=seq,
            timestamp=timestamp,
            event_type=event_type,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            actor_ip_hash=actor_ip_hash,
            target_id=target_id,
            payload_sha256=payload_sha256,
            details_json=details_json,
            prev_hash=prev_hash,
        )
        mac_ok = hmac.compare_digest(entry_hmac, expected_v2)
        if not mac_ok and actor_user_id == DEFAULT_OWNER_ID and actor_role == "owner":
            # Backward-compatible verification for pre-Phase-2 audit rows
            expected_v1 = _compute_entry_hmac_v1(
                secret,
                seq=seq,
                timestamp=timestamp,
                event_type=event_type,
                actor_ip_hash=actor_ip_hash,
                target_id=target_id,
                payload_sha256=payload_sha256,
                details_json=details_json,
                prev_hash=prev_hash,
            )
            mac_ok = hmac.compare_digest(entry_hmac, expected_v1)

        link_ok = seq == expected_seq and hmac.compare_digest(prev_hash, expected_prev)
        if chain_valid and (not link_ok or not mac_ok):
            chain_valid = False
            broken_at_seq = seq

        expected_prev = entry_hmac
        head_hmac = entry_hmac

        try:
            details_obj = json.loads(details_json) if details_json else {}
        except json.JSONDecodeError:
            details_obj = {}

        parsed_events.append(
            {
                "seq": seq,
                "timestamp": timestamp,
                "event_type": event_type,
                "actor_user_id": actor_user_id,
                "actor_role": actor_role,
                "actor_ip_hash": actor_ip_hash,
                "target_id": target_id,
                "payload_sha256": payload_sha256,
                "details": details_obj,
                "prev_hash": prev_hash,
                "entry_hmac": entry_hmac,
            }
        )

    recent_events = list(reversed(parsed_events[-max(1, limit) :]))
    return {
        "chain_valid": chain_valid,
        "total_entries": len(rows),
        "head_hmac": head_hmac,
        "broken_at_seq": broken_at_seq,
        "recent_events": recent_events,
    }


def export_signed_backup(
    conn: sqlite3.Connection,
    *,
    user_id: str = DEFAULT_OWNER_ID,
) -> dict[str, Any]:
    secret = get_signing_secret(conn)
    payload = {
        "profile": progress_repo.get_profile_row(conn, user_id=user_id),
        "lesson_progress": [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM user_lesson_progress WHERE user_id = ? ORDER BY lesson_id ASC",
                (user_id,),
            ).fetchall()
        ],
        "notebook_entries": [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM user_notebook_entries WHERE user_id = ? ORDER BY lesson_id ASC",
                (user_id,),
            ).fetchall()
        ],
        "reviews": [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM user_reviews WHERE user_id = ? ORDER BY lesson_id ASC",
                (user_id,),
            ).fetchall()
        ],
        "boss_progress": [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM user_boss_progress WHERE user_id = ? ORDER BY boss_id ASC",
                (user_id,),
            ).fetchall()
        ],
        "achievements": [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM user_achievements WHERE user_id = ? ORDER BY id ASC",
                (user_id,),
            ).fetchall()
        ],
    }
    canonical_bytes = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    payload_sha256 = hashlib.sha256(canonical_bytes).hexdigest()
    signature_hmac = hmac.new(secret, canonical_bytes, hashlib.sha256).hexdigest()

    return {
        "version": "1.0",
        "exported_at": utc_now_iso(),
        "key_fingerprint": hashlib.sha256(secret).hexdigest()[:12],
        "payload": payload,
        "payload_sha256": payload_sha256,
        "signature_hmac": signature_hmac,
    }


def import_signed_backup(
    conn: sqlite3.Connection,
    envelope: dict[str, Any],
    *,
    client_ip: str = "local",
    user_id: str = DEFAULT_OWNER_ID,
    actor_role: str = "owner",
) -> dict[str, Any]:
    if not isinstance(envelope, dict):
        raise ValueError("Invalid backup envelope format.")
    payload = envelope.get("payload")
    claimed_sha = str(envelope.get("payload_sha256") or "")
    claimed_hmac = str(envelope.get("signature_hmac") or "")
    if not isinstance(payload, dict) or not claimed_sha or not claimed_hmac:
        raise ValueError("Backup envelope is missing payload or cryptographic signature fields.")

    canonical_bytes = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    actual_sha = hashlib.sha256(canonical_bytes).hexdigest()
    if not hmac.compare_digest(actual_sha, claimed_sha):
        raise ValueError("Backup integrity check failed: payload SHA-256 mismatch.")

    secret = get_signing_secret(conn)
    expected_hmac = hmac.new(secret, canonical_bytes, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_hmac, claimed_hmac):
        raise ValueError("Backup authenticity check failed: invalid HMAC signature.")

    profile = payload.get("profile")
    if not isinstance(profile, dict):
        raise ValueError("Backup payload missing valid profile object.")

    conn.execute("DELETE FROM user_lesson_progress WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM user_notebook_entries WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM user_reviews WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM user_boss_progress WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM user_achievements WHERE user_id = ?", (user_id,))

    conn.execute(
        """
        INSERT INTO user_profiles (user_id, xp, streak_days, last_activity_date, pure_brain_count)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            xp = excluded.xp,
            streak_days = excluded.streak_days,
            last_activity_date = excluded.last_activity_date,
            pure_brain_count = excluded.pure_brain_count
        """,
        (
            user_id,
            int(profile.get("xp", 0)),
            int(profile.get("streak_days", 0)),
            profile.get("last_activity_date"),
            int(profile.get("pure_brain_count", 0)),
        ),
    )

    lessons = payload.get("lesson_progress") or []
    for row in lessons:
        conn.execute(
            """
            INSERT INTO user_lesson_progress (
                user_id, lesson_id, status, saved_code, attempts, best_xp,
                unlocked_hint_levels, solution_unlocked, clean_slate_required,
                completed_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                row["lesson_id"],
                row.get("status", "not_started"),
                row.get("saved_code"),
                int(row.get("attempts", 0)),
                int(row.get("best_xp", 0)),
                row.get("unlocked_hint_levels", "[]"),
                int(row.get("solution_unlocked", 0)),
                int(row.get("clean_slate_required", 0)),
                row.get("completed_at"),
                row.get("updated_at"),
            ),
        )

    notebooks = payload.get("notebook_entries") or []
    for row in notebooks:
        conn.execute(
            """
            INSERT INTO user_notebook_entries (
                user_id, lesson_id, completed, notebook_page, personal_summary, xp_awarded, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                row["lesson_id"],
                int(row.get("completed", 0)),
                row.get("notebook_page", ""),
                row.get("personal_summary", ""),
                int(row.get("xp_awarded", 0)),
                row.get("updated_at"),
            ),
        )

    reviews = payload.get("reviews") or []
    for row in reviews:
        conn.execute(
            """
            INSERT INTO user_reviews (user_id, lesson_id, due_at, interval_days, ease_factor, reps, last_reviewed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                row["lesson_id"],
                row["due_at"],
                int(row.get("interval_days", 1)),
                float(row.get("ease_factor", 2.5)),
                int(row.get("reps", 0)),
                row.get("last_reviewed_at"),
            ),
        )

    bosses = payload.get("boss_progress") or []
    for row in bosses:
        conn.execute(
            """
            INSERT INTO user_boss_progress (user_id, boss_id, completed, xp_awarded, completed_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                row["boss_id"],
                int(row.get("completed", 0)),
                int(row.get("xp_awarded", 0)),
                row.get("completed_at"),
            ),
        )

    achievements = payload.get("achievements") or []
    for row in achievements:
        conn.execute(
            "INSERT INTO user_achievements (user_id, id, unlocked_at) VALUES (?, ?, ?)",
            (user_id, row["id"], row["unlocked_at"]),
        )

    append_audit_event(
        conn,
        event_type="PROGRESS_IMPORTED",
        client_ip=client_ip,
        target_id="backup",
        payload_bytes=canonical_bytes,
        actor_user_id=user_id,
        actor_role=actor_role,
        details={
            "lessons_restored": len(lessons),
            "notebooks_restored": len(notebooks),
            "bosses_restored": len(bosses),
        },
    )

    return {
        "ok": True,
        "lessons_restored": len(lessons),
        "notebooks_restored": len(notebooks),
        "bosses_restored": len(bosses),
    }
