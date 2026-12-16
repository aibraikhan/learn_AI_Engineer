from __future__ import annotations

import asyncio
import sqlite3
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import db
from app.main import app
from app.repositories import ai_settings_repo
from app.services import audit, rbac_service, secret_box, security
from app.services.sandbox import DockerSandboxExecutor, LocalSubprocessExecutor, SandboxBusyError

CSRF = {"X-Forge-Requested-With": "ForgeStudio"}


@pytest.fixture(autouse=True)
def reset_limiters():
    security.login_fail_limiter.reset_all()
    security.exec_limiter.reset_all()
    security.api_limiter.reset_all()
    yield
    security.login_fail_limiter.reset_all()
    security.exec_limiter.reset_all()
    security.api_limiter.reset_all()


def test_legacy_single_user_db_migrates_losslessly_and_preserves_v1_audit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    legacy_db = tmp_path / "legacy_progress.db"
    monkeypatch.setenv("FORGE_DB_PATH", str(legacy_db))
    monkeypatch.setenv("FORGE_SECRET_KEY", "b" * 64)

    # Build a pre-Phase-2 single-user SQLite DB with legacy rows and a v1 HMAC audit entry
    conn = sqlite3.connect(str(legacy_db))
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE profile (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            xp INTEGER NOT NULL DEFAULT 0,
            streak_days INTEGER NOT NULL DEFAULT 0,
            last_activity_date TEXT,
            pure_brain_count INTEGER NOT NULL DEFAULT 0
        );
        INSERT INTO profile VALUES (1, 420, 4, '2026-12-10', 3);

        CREATE TABLE lesson_progress (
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
        INSERT INTO lesson_progress VALUES (
            'm1-l1-variables-types-conversion', 'completed', 'def f(): pass', 1, 120, '[]', 0, 0,
            '2026-12-10T10:00:00+00:00', '2026-12-10T10:00:00+00:00'
        );

        CREATE TABLE notebook_entries (
            lesson_id TEXT PRIMARY KEY,
            completed INTEGER NOT NULL DEFAULT 0,
            notebook_page TEXT NOT NULL DEFAULT '',
            personal_summary TEXT NOT NULL DEFAULT '',
            xp_awarded INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT
        );
        INSERT INTO notebook_entries VALUES (
            'm1-l1-variables-types-conversion', 1, 'p.7', 'Floor div', 15, '2026-12-10T10:00:00+00:00'
        );

        CREATE TABLE reviews (
            lesson_id TEXT PRIMARY KEY, due_at TEXT NOT NULL, interval_days INTEGER NOT NULL DEFAULT 1,
            ease_factor REAL NOT NULL DEFAULT 2.5, reps INTEGER NOT NULL DEFAULT 0, last_reviewed_at TEXT
        );
        CREATE TABLE boss_progress (
            boss_id TEXT PRIMARY KEY, completed INTEGER NOT NULL DEFAULT 0,
            xp_awarded INTEGER NOT NULL DEFAULT 0, completed_at TEXT
        );
        INSERT INTO boss_progress VALUES ('boss-m1', 1, 250, '2026-12-10T11:00:00+00:00');
        CREATE TABLE achievements (id TEXT PRIMARY KEY, unlocked_at TEXT NOT NULL);
        INSERT INTO achievements VALUES ('first_blood', '2026-12-10T10:00:00+00:00');
        CREATE TABLE ai_settings (
            id INTEGER PRIMARY KEY CHECK (id = 1), mode TEXT NOT NULL DEFAULT 'mock',
            gemini_api_key TEXT NOT NULL DEFAULT '', gemini_model TEXT NOT NULL DEFAULT 'gemini-2.5-flash',
            local_base_url TEXT NOT NULL DEFAULT 'http://localhost:8080/v1',
            local_model TEXT NOT NULL DEFAULT 'Qwen4-35B-A3B-GGUF'
        );
        INSERT INTO ai_settings VALUES (1, 'gemini', 'AIzaLegacyPlain1234', 'gemini-2.5-flash', 'http://localhost:8080/v1', 'Qwen');
        CREATE TABLE security_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE active_sessions (
            sid TEXT PRIMARY KEY, created_at TEXT NOT NULL, expires_at TEXT NOT NULL,
            ip_hash TEXT NOT NULL, user_agent TEXT NOT NULL
        );
        CREATE TABLE audit_chain (
            seq INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, event_type TEXT NOT NULL,
            actor_ip_hash TEXT NOT NULL, target_id TEXT NOT NULL, payload_sha256 TEXT NOT NULL,
            details_json TEXT NOT NULL, prev_hash TEXT NOT NULL, entry_hmac TEXT NOT NULL
        );
        """
    )
    secret = audit.get_signing_secret(conn)
    v1_mac = audit._compute_entry_hmac_v1(
        secret,
        seq=1,
        timestamp="2026-12-10T10:00:00+00:00",
        event_type="LOGIN_SUCCESS",
        actor_ip_hash="deadbeef01234567",
        target_id="auth",
        payload_sha256="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        details_json="{}",
        prev_hash=audit.GENESIS_HASH,
    )
    conn.execute(
        "INSERT INTO audit_chain VALUES (1, ?, 'LOGIN_SUCCESS', 'deadbeef01234567', 'auth', ?, '{}', ?, ?)",
        ("2026-12-10T10:00:00+00:00", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", audit.GENESIS_HASH, v1_mac),
    )
    conn.commit()
    conn.close()

    # Apply Phase 2 migrations
    applied = db.init_db(legacy_db)
    assert len(applied) == 3
    # Idempotent second run applies nothing
    assert db.init_db(legacy_db) == []

    with db.get_connection(legacy_db) as c2:
        prof = db.get_profile_row(c2)
        assert prof["xp"] == 420
        assert prof["streak_days"] == 4
        assert prof["pure_brain_count"] == 3

        lp = db.get_lesson_progress(c2, "m1-l1-variables-types-conversion")
        assert lp["status"] == "completed"
        assert lp["best_xp"] == 120

        nb = db.get_notebook_entry(c2, "m1-l1-variables-types-conversion")
        assert nb["completed"] is True
        assert nb["notebook_page"] == "p.7"

        assert db.get_boss_progress_map(c2).get("boss-m1") is True

        # Legacy plaintext BYOK key still reads transparently
        ai_cfg = ai_settings_repo.get_ai_settings_row(c2)
        assert ai_cfg["gemini_api_key"] == "AIzaLegacyPlain1234"

        # Legacy v1 audit chain entry remains valid after appending a v2 event
        audit.append_audit_event(
            c2,
            event_type="POST_MIGRATION_CHECK",
            client_ip="127.0.0.1",
            target_id="system",
            actor_user_id="local-owner",
            actor_role="admin",
        )
        report = audit.verify_audit_chain(c2)
        assert report["chain_valid"] is True
        assert report["total_entries"] == 2


def test_byok_api_key_encrypted_at_rest_and_tamper_detected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    test_db = tmp_path / "byok.db"
    monkeypatch.setenv("FORGE_DB_PATH", str(test_db))
    monkeypatch.setenv("FORGE_SECRET_KEY", "c" * 64)
    db.init_db(test_db)

    with TestClient(app) as client:
        resp = client.post(
            "/api/settings/ai",
            json={"mode": "gemini", "gemini_api_key": "AIzaSuperSecretBYOK9876"},
        )
        assert resp.status_code == 200
        assert resp.json()["gemini_api_key_masked"] == "AIza••••9876"

    with db.get_connection(test_db) as conn:
        raw_row = conn.execute(
            "SELECT gemini_api_key FROM user_ai_settings WHERE user_id = 'local-owner'"
        ).fetchone()
        stored = str(raw_row["gemini_api_key"])
        assert stored.startswith("enc:v1:")
        assert "AIzaSuperSecretBYOK9876" not in stored

        decrypted = ai_settings_repo.get_ai_settings_row(conn)["gemini_api_key"]
        assert decrypted == "AIzaSuperSecretBYOK9876"

        # Tampering ciphertext fails MAC verification
        secret = audit.get_signing_secret(conn)
        tampered = stored[:-4] + ("AAAA" if not stored.endswith("AAAA") else "BBBB")
        with pytest.raises(ValueError):
            secret_box.decrypt_secret(secret, tampered)


def test_rbac_5_roles_abac_cohort_and_multi_user_isolation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    test_db = tmp_path / "rbac.db"
    monkeypatch.setenv("FORGE_DB_PATH", str(test_db))
    monkeypatch.setenv("FORGE_ENV", "production")
    monkeypatch.setenv("FORGE_OWNER_PASSWORD", "OwnerMasterPass#2027")
    monkeypatch.setenv("FORGE_SECRET_KEY", "d" * 64)
    db.init_db(test_db)

    # Admin client logs in as owner
    with TestClient(app) as admin_c:
        assert admin_c.post(
            "/api/auth/login",
            json={"password": "OwnerMasterPass#2027"},
            headers=CSRF,
        ).status_code == 200

        me = admin_c.get("/api/auth/me").json()
        assert "admin" in me["roles"]
        assert "audit:read" in me["permissions"]

        # Create 5 distinct role accounts
        def _mk_user(email: str, name: str, pwd: str, roles: list[str]) -> str:
            r = admin_c.post(
                "/api/admin/users",
                json={"email": email, "display_name": name, "password": pwd, "roles": roles},
                headers=CSRF,
            )
            assert r.status_code == 200, r.text
            return r.json()["user"]["id"]

        guest_id = _mk_user("guest@forge.dev", "Guest", "GuestPass#1234", ["guest"])
        stud_a_id = _mk_user("alice@forge.dev", "Alice", "AlicePass#1234", ["student"])
        stud_b_id = _mk_user("bob@forge.dev", "Bob", "BobPass#1234", ["student"])
        mentor_id = _mk_user("mentor@forge.dev", "Mentor", "MentorPass#1234", ["mentor"])
        author_id = _mk_user("author@forge.dev", "Author", "AuthorPass#1234", ["content_author"])
        assert len({guest_id, stud_a_id, stud_b_id, mentor_id, author_id}) == 5

        # Assign ONLY Alice (stud_a) to Mentor's cohort (ABAC boundary)
        cohort_resp = admin_c.post(
            "/api/admin/cohorts",
            json={"name": "Cohort Alpha", "mentor_user_id": mentor_id, "student_user_ids": [stud_a_id]},
            headers=CSRF,
        )
        assert cohort_resp.status_code == 200

    # 1. Guest permissions: roadmap + demo M1-01 allowed; non-demo lesson, /run, audit -> 403
    with TestClient(app) as guest_c:
        assert guest_c.post(
            "/api/auth/login",
            json={"email": "guest@forge.dev", "password": "GuestPass#1234"},
            headers=CSRF,
        ).status_code == 200
        assert guest_c.get("/api/roadmap").status_code == 200
        assert guest_c.get(f"/api/lessons/{rbac_service.DEMO_LESSON_ID}").status_code == 200
        assert guest_c.get("/api/lessons/m1-l2-def-return-vs-print").status_code == 403
        assert guest_c.post(
            f"/api/lessons/{rbac_service.DEMO_LESSON_ID}/run",
            json={"code": "x = 1"},
            headers=CSRF,
        ).status_code == 403
        assert guest_c.get("/api/security/audit").status_code == 403

    # 2. Student A (Alice) writes progress & notebook; forbidden from audit/admin/mentor routes
    with TestClient(app) as alice_c:
        assert alice_c.post(
            "/api/auth/login",
            json={"email": "alice@forge.dev", "password": "AlicePass#1234"},
            headers=CSRF,
        ).status_code == 200
        assert alice_c.post(
            f"/api/lessons/{rbac_service.DEMO_LESSON_ID}/draft",
            json={"code": "# Alice private draft"},
            headers=CSRF,
        ).status_code == 200
        nb_r = alice_c.post(
            f"/api/lessons/{rbac_service.DEMO_LESSON_ID}/notebook",
            json={"completed": True, "notebook_page": "11", "personal_summary": "Alice note"},
            headers=CSRF,
        )
        assert nb_r.status_code == 200
        assert nb_r.json()["xp_awarded"] == 15
        assert alice_c.get("/api/security/audit").status_code == 403
        assert alice_c.get("/api/admin/users").status_code == 403
        assert alice_c.get(f"/api/mentor/students/{stud_b_id}/progress").status_code == 403

    # 3. Student B (Bob) sees completely isolated 0 XP & starter code (zero IDOR / cross-leakage)
    with TestClient(app) as bob_c:
        assert bob_c.post(
            "/api/auth/login",
            json={"email": "bob@forge.dev", "password": "BobPass#1234"},
            headers=CSRF,
        ).status_code == 200
        bob_dash = bob_c.get("/api/dashboard").json()
        assert bob_dash["profile"]["xp"] == 0
        bob_lesson = bob_c.get(f"/api/lessons/{rbac_service.DEMO_LESSON_ID}").json()
        assert "Alice private draft" not in (bob_lesson["saved_code"] or "")

    # 4. Mentor ABAC: can read Alice (in cohort), blocked 403 from Bob (outside cohort), blocked from audit
    with TestClient(app) as mentor_c:
        assert mentor_c.post(
            "/api/auth/login",
            json={"email": "mentor@forge.dev", "password": "MentorPass#1234"},
            headers=CSRF,
        ).status_code == 200
        alice_view = mentor_c.get(f"/api/mentor/students/{stud_a_id}/progress")
        assert alice_view.status_code == 200
        assert alice_view.json()["profile"]["xp"] == 15
        assert mentor_c.get(f"/api/mentor/students/{stud_b_id}/progress").status_code == 403
        assert mentor_c.get("/api/security/audit").status_code == 403
        assert mentor_c.post("/api/backup/import", json={}, headers=CSRF).status_code == 403

    # 5. Content author: Separation of Duties (no audit:read, no users:manage)
    with TestClient(app) as author_c:
        assert author_c.post(
            "/api/auth/login",
            json={"email": "author@forge.dev", "password": "AuthorPass#1234"},
            headers=CSRF,
        ).status_code == 200
        me_author = author_c.get("/api/auth/me").json()
        assert "curriculum:publish" in me_author["permissions"]
        assert author_c.get("/api/security/audit").status_code == 403
        assert author_c.get("/api/admin/users").status_code == 403

    # 6. Admin audit verification & emergency revoke-all
    with TestClient(app) as admin_c:
        assert admin_c.post(
            "/api/auth/login",
            json={"password": "OwnerMasterPass#2027"},
            headers=CSRF,
        ).status_code == 200
        audit_rep = admin_c.get("/api/security/audit").json()
        assert audit_rep["chain_valid"] is True
        assert any(e["actor_user_id"] == stud_a_id for e in audit_rep["recent_events"])

        # Reassign guest -> student works & logs audit
        upd_roles = admin_c.post(
            f"/api/admin/users/{guest_id}/roles",
            json={"roles": ["student"]},
            headers=CSRF,
        )
        assert upd_roles.status_code == 200
        assert upd_roles.json()["roles"] == ["student"]

        # Emergency revoke-all invalidates active sessions immediately
        assert admin_c.post("/api/admin/sessions/revoke-all", headers=CSRF).status_code == 200
        assert admin_c.get("/api/dashboard").status_code == 401


def test_readiness_request_id_and_sandbox_executors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    test_db = tmp_path / "ready.db"
    monkeypatch.setenv("FORGE_DB_PATH", str(test_db))
    monkeypatch.setenv("FORGE_ENV", "local")
    monkeypatch.delenv("FORGE_OWNER_PASSWORD", raising=False)
    db.init_db(test_db)

    with TestClient(app) as client:
        ready = client.get("/api/ready", headers={"X-Request-ID": "req-trace-1234"})
        assert ready.status_code == 200
        assert ready.headers.get("x-request-id") == "req-trace-1234"
        body = ready.json()
        assert body["status"] == "ready"
        assert body["migrations_applied"] >= 3
        assert body["modules_loaded"] == 15
        assert body["lessons_loaded"] == 103

        # Unsafe request id header is replaced with a freshly generated ID
        unsafe = client.get("/api/health", headers={"X-Request-ID": "bad\r\nid/../../"})
        assert unsafe.status_code == 200
        gen_id = unsafe.headers.get("x-request-id", "")
        assert len(gen_id) == 16 and "bad" not in gen_id

    # Verify DockerSandboxExecutor hardening flags
    docker_exec = DockerSandboxExecutor(image="forge-sandbox:test")
    cmd = docker_exec.build_docker_command(work_dir=tmp_path, test_filename="test_solution.py")
    for required_flag in (
        "--rm",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges:true",
        "--pids-limit=64",
        "--memory=256m",
        "--cpus=0.5",
        "1001:1001",
    ):
        assert required_flag in cmd

    # Verify LocalSubprocessExecutor bounded semaphore raises SandboxBusyError when saturated
    async def _check_busy():
        executor = LocalSubprocessExecutor(max_concurrent=1, acquire_timeout_s=0.5)
        sem = executor._get_semaphore()
        await sem.acquire()
        try:
            with pytest.raises(SandboxBusyError):
                await executor.run_python_lesson("x = 1", "def test_x(): assert True")
        finally:
            sem.release()

    asyncio.run(_check_busy())


def test_boss_files_editor_path_traversal_and_audit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    from app.routers import boss as boss_router

    test_db = tmp_path / "boss_editor.db"
    monkeypatch.setenv("FORGE_DB_PATH", str(test_db))
    monkeypatch.setenv("FORGE_ENV", "production")
    monkeypatch.setenv("FORGE_OWNER_PASSWORD", "OwnerBossEditor#2027")
    monkeypatch.setenv("FORGE_SECRET_KEY", "c" * 64)
    db.init_db(test_db)

    fake_ws = tmp_path / "student_workspace"
    boss_dir = fake_ws / "foundations_m2_notes_cli"
    boss_dir.mkdir(parents=True)
    deliverable = boss_dir / "notes_manager.py"
    deliverable.write_text("# starter\n", encoding="utf-8")
    outside_secret = fake_ws / "secret.txt"
    outside_secret.write_text("TOP_SECRET", encoding="utf-8")

    monkeypatch.setattr(boss_router, "WORKSPACE_ROOT", tmp_path)

    with TestClient(app) as owner_c:
        assert owner_c.post(
            "/api/auth/login",
            json={"password": "OwnerBossEditor#2027"},
            headers=CSRF,
        ).status_code == 200

        # Create a guest user to verify RBAC blocks boss file access
        assert owner_c.post(
            "/api/admin/users",
            json={
                "email": "boss-guest@forge.dev",
                "display_name": "Boss Guest",
                "password": "GuestPassword#123",
                "roles": ["guest"],
            },
            headers=CSRF,
        ).status_code == 200

        # 1. Owner reads allowed deliverables
        listing = owner_c.get("/api/boss/boss-m2/files")
        assert listing.status_code == 200
        listing_data = listing.json()
        assert listing_data["boss_id"] == "boss-m2"
        assert len(listing_data["files"]) == 1
        assert listing_data["files"][0]["filename"] == "notes_manager.py"
        assert listing_data["files"][0]["language"] == "python"
        assert listing_data["files"][0]["content"] == "# starter\n"

        # 2. Owner atomically saves valid deliverable & audit chain records BOSS_FILE_SAVED
        updated_code = "def add_note(text: str) -> str:\n    return text.strip()\n"
        save_resp = owner_c.post(
            "/api/boss/boss-m2/files",
            json={"filename": "notes_manager.py", "content": updated_code},
            headers=CSRF,
        )
        assert save_resp.status_code == 200
        assert save_resp.json()["ok"] is True
        assert deliverable.read_text(encoding="utf-8") == updated_code

        audit_rep = owner_c.get("/api/security/audit").json()
        assert audit_rep["chain_valid"] is True
        assert any(
            e["event_type"] == "BOSS_FILE_SAVED" and e["target_id"] == "boss-m2:notes_manager.py"
            for e in audit_rep["recent_events"]
        )

        # 3. Path traversal & non-deliverable files are rejected with 403
        for bad_name in ("../secret.txt", "../../backend/app/main.py", "README.md", ".env"):
            bad_resp = owner_c.post(
                "/api/boss/boss-m2/files",
                json={"filename": bad_name, "content": "pwned"},
                headers=CSRF,
            )
            assert bad_resp.status_code == 403

        # 4. UTF-8 byte cap (>64 KB) rejected with 400
        oversized = owner_c.post(
            "/api/boss/boss-m2/files",
            json={"filename": "notes_manager.py", "content": "я" * 40000},
            headers=CSRF,
        )
        assert oversized.status_code == 400

        # 5. Symlink deliverable pointing outside boss_dir rejected with 403 on read & write
        deliverable.unlink()
        deliverable.symlink_to(outside_secret)
        assert owner_c.get("/api/boss/boss-m2/files").status_code == 403
        assert owner_c.post(
            "/api/boss/boss-m2/files",
            json={"filename": "notes_manager.py", "content": "overwrite"},
            headers=CSRF,
        ).status_code == 403
        assert outside_secret.read_text(encoding="utf-8") == "TOP_SECRET"

    # 6. Guest receives 403 on both GET and POST /api/boss/{id}/files
    deliverable.unlink()
    deliverable.write_text("# clean\n", encoding="utf-8")
    with TestClient(app) as guest_c:
        assert guest_c.post(
            "/api/auth/login",
            json={"email": "boss-guest@forge.dev", "password": "GuestPassword#123"},
            headers=CSRF,
        ).status_code == 200
        assert guest_c.get("/api/boss/boss-m2/files").status_code == 403
        assert guest_c.post(
            "/api/boss/boss-m2/files",
            json={"filename": "notes_manager.py", "content": "nope"},
            headers=CSRF,
        ).status_code == 403
