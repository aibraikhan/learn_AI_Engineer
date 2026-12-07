from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import db
from app.main import app
from app.services import audit, runner, security
from curriculum import get_all_modules


@pytest.fixture(autouse=True)
def reset_rate_limiters():
    security.login_fail_limiter.reset_all()
    security.exec_limiter.reset_all()
    security.api_limiter.reset_all()
    yield
    security.login_fail_limiter.reset_all()
    security.exec_limiter.reset_all()
    security.api_limiter.reset_all()


@pytest.fixture()
def prod_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    test_db = tmp_path / "prod_progress.db"
    monkeypatch.setenv("FORGE_DB_PATH", str(test_db))
    monkeypatch.setenv("FORGE_ENV", "production")
    monkeypatch.setenv("FORGE_OWNER_PASSWORD", "MyStrongForgePass#2027")
    monkeypatch.setenv("FORGE_SECRET_KEY", "a" * 64)
    db.init_db(test_db)
    with TestClient(app) as c:
        yield c


def _first_python_lesson_id(client: TestClient) -> str:
    roadmap = client.get("/api/roadmap").json()
    for mod in roadmap["modules"]:
        for lesson in mod["lessons"]:
            if lesson["lesson_type"] == "python":
                return lesson["id"]
    raise AssertionError("No python lessons found")


def test_production_fail_closed_without_password(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    test_db = tmp_path / "fail_closed.db"
    monkeypatch.setenv("FORGE_DB_PATH", str(test_db))
    monkeypatch.setenv("FORGE_ENV", "production")
    monkeypatch.delenv("FORGE_OWNER_PASSWORD", raising=False)
    db.init_db(test_db)

    with TestClient(app) as c:
        health = c.get("/api/health")
        assert health.status_code == 200

        st = c.get("/api/auth/status").json()
        assert st["production_misconfigured"] is True
        assert st["authenticated"] is False

        dash = c.get("/api/dashboard")
        assert dash.status_code == 503


def test_auth_csrf_bruteforce_and_logout_revocation(prod_client: TestClient):
    # Unauthenticated access is blocked
    assert prod_client.get("/api/dashboard").status_code == 401
    assert prod_client.get("/api/roadmap").status_code == 401

    # CSRF check rejects login without X-Forge-Requested-With
    no_csrf = prod_client.post("/api/auth/login", json={"password": "MyStrongForgePass#2027"})
    assert no_csrf.status_code == 403

    # 5 bad passwords lock out the 6th attempt (429)
    csrf_headers = {"X-Forge-Requested-With": "ForgeStudio"}
    for _ in range(5):
        bad = prod_client.post(
            "/api/auth/login",
            json={"password": "wrong-password"},
            headers=csrf_headers,
        )
        assert bad.status_code == 401

    locked = prod_client.post(
        "/api/auth/login",
        json={"password": "MyStrongForgePass#2027"},
        headers=csrf_headers,
    )
    assert locked.status_code == 429

    # Reset login limiter (simulate window expiry) and perform valid login
    security.login_fail_limiter.reset_all()
    ok = prod_client.post(
        "/api/auth/login",
        json={"password": "MyStrongForgePass#2027"},
        headers=csrf_headers,
    )
    assert ok.status_code == 200
    assert ok.json()["authenticated"] is True
    set_cookie = ok.headers.get("set-cookie", "")
    assert "HttpOnly" in set_cookie
    assert "SameSite=strict" in set_cookie or "samesite=strict" in set_cookie.lower()

    # Authenticated GET works
    assert prod_client.get("/api/dashboard").status_code == 200
    lesson_id = _first_python_lesson_id(prod_client)

    # Mutating POST without CSRF header is rejected with 403
    assert (
        prod_client.post(f"/api/lessons/{lesson_id}/draft", json={"code": "# x"}).status_code
        == 403
    )

    # Mutating POST with CSRF header succeeds
    assert (
        prod_client.post(
            f"/api/lessons/{lesson_id}/draft",
            json={"code": "# x"},
            headers=csrf_headers,
        ).status_code
        == 200
    )

    # Logout revokes session on server side
    out = prod_client.post("/api/auth/logout", headers=csrf_headers)
    assert out.status_code == 200
    assert prod_client.get("/api/dashboard").status_code == 401


def test_sandbox_env_scrubbing_and_strict_ast(prod_client: TestClient):
    csrf_headers = {"X-Forge-Requested-With": "ForgeStudio"}
    assert (
        prod_client.post(
            "/api/auth/login",
            json={"password": "MyStrongForgePass#2027"},
            headers=csrf_headers,
        ).status_code
        == 200
    )

    # Verify student subprocess cannot see host secrets even using os.environ
    leak_probe = (
        "import os\n"
        "assert 'FORGE_OWNER_PASSWORD' not in os.environ\n"
        "assert 'FORGE_SECRET_KEY' not in os.environ\n"
        "assert 'FORGE_DB_PATH' not in os.environ\n"
    )
    res_env = runner.run_python_lesson(leak_probe, "import solution\ndef test_ok(): pass\n")
    assert res_env["passed"] is True

    # Production AST policy blocks subprocess / socket / eval
    lesson_id = _first_python_lesson_id(prod_client)
    blocked = prod_client.post(
        f"/api/lessons/{lesson_id}/run",
        json={"code": "import subprocess\nsubprocess.run(['id'])\n"},
        headers=csrf_headers,
    )
    assert blocked.status_code == 200
    data = blocked.json()
    assert data["passed"] is False
    assert "blocked restricted module" in data["stderr"].lower()

    # Confirm all curriculum lessons (M1-M10) pass strict AST check cleanly
    for mod in get_all_modules():
        for lesson in mod.lessons:
            if lesson.lesson_type == "python":
                assert runner.validate_sandbox_ast(lesson.reference_solution) is None
                assert runner.validate_sandbox_ast(lesson.starter_code) is None


def test_owasp_perimeter_headers_ssrf_and_secret_masking(prod_client: TestClient):
    csrf_headers = {"X-Forge-Requested-With": "ForgeStudio"}
    prod_client.post(
        "/api/auth/login",
        json={"password": "MyStrongForgePass#2027"},
        headers=csrf_headers,
    )

    # Sensitive dotfiles & supply chain artifacts must return 404
    for path in ["/.git/HEAD", "/.git/config", "/.env", "/package.json", "/package-lock.json", "/docs", "/openapi.json"]:
        resp = prod_client.get(path)
        assert resp.status_code == 404, f"Expected 404 for {path}, got {resp.status_code}"

    # CORS must NOT reflect arbitrary evil origin
    evil_resp = prod_client.get("/api/health", headers={"Origin": "https://evil-probe.invalid"})
    assert evil_resp.headers.get("access-control-allow-origin") != "https://evil-probe.invalid"

    # Security headers present, CSP has no unsafe-eval and no unsafe-inline in script-src
    assert evil_resp.headers.get("x-frame-options") == "DENY"
    assert evil_resp.headers.get("x-content-type-options") == "nosniff"
    assert evil_resp.headers.get("cache-control") == "no-store"
    csp = evil_resp.headers.get("content-security-policy", "")
    assert "object-src 'none'" in csp
    assert "unsafe-eval" not in csp
    script_directive = [d for d in csp.split(";") if "script-src" in d][0]
    assert "unsafe-inline" not in script_directive

    # Public security.txt & robots.txt work
    assert prod_client.get("/.well-known/security.txt").status_code == 200
    assert prod_client.get("/robots.txt").status_code == 200

    # Gemini API key is masked and never echoed raw
    saved = prod_client.post(
        "/api/settings/ai",
        json={"mode": "gemini", "gemini_api_key": "AIzaSySecretKey9999"},
        headers=csrf_headers,
    ).json()
    assert saved["gemini_api_key"] == ""
    assert saved["has_gemini_key"] is True
    assert "AIzaSySecretKey9999" not in json.dumps(saved)
    assert saved["gemini_api_key_masked"] == "AIza••••9999"

    # SSRF guard blocks cloud metadata & localhost in production
    prod_client.post(
        "/api/settings/ai",
        json={"mode": "local_gguf", "local_base_url": "http://169.254.169.254/latest/meta-data"},
        headers=csrf_headers,
    )
    ssrf_test = prod_client.post("/api/settings/ai/test", headers=csrf_headers).json()
    assert ssrf_test["ok"] is False
    assert "ssrf" in ssrf_test["message"].lower()


def test_chain_of_custody_and_signed_backup(prod_client: TestClient):
    csrf_headers = {"X-Forge-Requested-With": "ForgeStudio"}
    prod_client.post(
        "/api/auth/login",
        json={"password": "MyStrongForgePass#2027"},
        headers=csrf_headers,
    )

    # Trigger a code run + notebook update + audit check
    lesson_id = _first_python_lesson_id(prod_client)
    prod_client.post(
        f"/api/lessons/{lesson_id}/run",
        json={"code": "x = 1\n"},
        headers=csrf_headers,
    )
    prod_client.post(
        f"/api/lessons/{lesson_id}/notebook",
        json={"completed": True, "notebook_page": "42", "personal_summary": "Hash contract"},
        headers=csrf_headers,
    )

    audit_resp = prod_client.get("/api/security/audit").json()
    assert audit_resp["chain_valid"] is True
    assert audit_resp["total_entries"] >= 2
    assert audit_resp["broken_at_seq"] is None

    # Export signed backup
    backup = prod_client.get("/api/backup/export").json()
    assert backup["payload"]["profile"]["xp"] >= 15

    # Tampering with backup payload fails HMAC verification (400)
    tampered = json.loads(json.dumps(backup))
    tampered["payload"]["profile"]["xp"] = 999999
    bad_import = prod_client.post("/api/backup/import", json=tampered, headers=csrf_headers)
    assert bad_import.status_code == 400

    # Valid backup restores cleanly
    good_import = prod_client.post("/api/backup/import", json=backup, headers=csrf_headers)
    assert good_import.status_code == 200
    assert good_import.json()["ok"] is True

    # Tampering directly with an audit_chain row in SQLite is detected immediately
    with db.get_connection() as conn:
        conn.execute("UPDATE audit_chain SET target_id = 'tampered' WHERE seq = 1")
        broken_report = audit.verify_audit_chain(conn)
    assert broken_report["chain_valid"] is False
    assert broken_report["broken_at_seq"] == 1


def test_spa_static_serving_from_dist(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from app import main as main_mod

    monkeypatch.setenv("FORGE_DB_PATH", str(tmp_path / "spa_progress.db"))
    monkeypatch.setenv("FORGE_ENV", "local")
    monkeypatch.delenv("FORGE_OWNER_PASSWORD", raising=False)
    monkeypatch.delenv("FORGE_FRONTEND_DIST", raising=False)

    expected_dist = (BACKEND_DIR.parent / "frontend" / "dist").resolve()
    assert main_mod.WORKSPACE_ROOT == BACKEND_DIR.parent.resolve()
    assert main_mod._get_frontend_dist() == expected_dist
    if (expected_dist / "index.html").is_file():
        with TestClient(app) as c:
            default_root = c.get("/")
            assert default_root.status_code == 200
            assert "<html" in default_root.text.lower()

    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<html><body>Forge SPA</body></html>", encoding="utf-8")
    (dist / "theme-init.js").write_text("console.log('ok');", encoding="utf-8")
    monkeypatch.setenv("FORGE_FRONTEND_DIST", str(dist))

    with TestClient(app) as c:
        root = c.get("/")
        assert root.status_code == 200
        assert "Forge SPA" in root.text
        js = c.get("/theme-init.js")
        assert js.status_code == 200
        assert "console.log" in js.text
        missing_api = c.get("/api/nonexistent-route")
        assert missing_api.status_code == 404
