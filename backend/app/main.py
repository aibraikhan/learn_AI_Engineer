from __future__ import annotations

import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal, Optional

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field

from curriculum import get_all_modules, get_boss_by_id, get_lesson_by_id

from . import db
from .services import (
    ai_gateway,
    audit,
    boss_verifier,
    error_explainer,
    gamification,
    runner,
    security,
    sql_runner,
)

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]


def _get_frontend_dist() -> Path:
    override = os.environ.get("FORGE_FRONTEND_DIST", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return (WORKSPACE_ROOT / "frontend" / "dist").resolve()


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


app = FastAPI(
    title="AI Engineer Forge 2027 API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if security.is_production() else "/docs",
    redoc_url=None if security.is_production() else "/redoc",
    openapi_url=None if security.is_production() else "/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=security.get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Forge-Requested-With"],
)


_BLOCKED_PREFIXES = (
    "/.git",
    "/.env",
    "/.npmrc",
    "/.yarnrc",
    "/package.json",
    "/package-lock.json",
    "/pnpm-lock.yaml",
    "/yarn.lock",
    "/pyproject.toml",
    "/requirements.txt",
    "/dockerfile",
    "/docker-compose",
)
_PUBLIC_WELL_KNOWN = {"/.well-known/security.txt"}
_PUBLIC_AUTH_API = {"/api/health", "/api/auth/status", "/api/auth/login", "/api/auth/logout"}
_EXEC_API_SUFFIXES = ("/run", "/verify")
_EXEC_API_EXACT = {"/api/settings/ai/test", "/api/settings/ai/playground"}

_CSP_POLICY = (
    "default-src 'self'; "
    "base-uri 'self'; "
    "object-src 'none'; "
    "frame-ancestors 'none'; "
    "script-src 'self' https://cdn.jsdelivr.net; "
    "worker-src 'self' blob: https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.jsdelivr.net; "
    "font-src 'self' https://fonts.gstatic.com https://cdn.jsdelivr.net data:; "
    "img-src 'self' data:; "
    "connect-src 'self' https://cdn.jsdelivr.net"
)


def _apply_security_headers(response: Response, request: Request) -> Response:
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    response.headers["Content-Security-Policy"] = _CSP_POLICY
    if (
        request.url.scheme == "https"
        or request.headers.get("x-forwarded-proto", "").lower() == "https"
        or security.is_production()
    ):
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


def _is_blocked_path(path: str) -> bool:
    lower = path.lower()
    if lower in _PUBLIC_WELL_KNOWN:
        return False
    for prefix in _BLOCKED_PREFIXES:
        if lower == prefix or lower.startswith(f"{prefix}/") or lower.startswith(f"{prefix}."):
            return True
    segments = [seg for seg in lower.split("/") if seg]
    return any(seg.startswith(".") for seg in segments)


@app.middleware("http")
async def security_perimeter_middleware(request: Request, call_next):
    path = request.url.path

    if _is_blocked_path(path):
        return _apply_security_headers(Response(status_code=404), request)

    if security.is_production() and path in {"/docs", "/redoc", "/openapi.json"}:
        return _apply_security_headers(Response(status_code=404), request)

    if path.startswith("/api/") and path != "/api/health":
        misconfig = security.check_production_readiness()
        if misconfig and path != "/api/auth/status":
            return _apply_security_headers(
                JSONResponse({"detail": misconfig}, status_code=503), request
            )

        client_ip = security.get_client_ip(request)
        ok_api, retry_api = security.api_limiter.allow(f"api:{client_ip}", 180, 60)
        if not ok_api:
            return _apply_security_headers(
                JSONResponse(
                    {"detail": "Too many API requests. Slow down."},
                    status_code=429,
                    headers={"Retry-After": str(retry_api)},
                ),
                request,
            )

        if path not in _PUBLIC_AUTH_API:
            if path in _EXEC_API_EXACT or any(path.endswith(sfx) for sfx in _EXEC_API_SUFFIXES):
                ok_exec, retry_exec = security.exec_limiter.allow(f"exec:{client_ip}", 25, 60)
                if not ok_exec:
                    return _apply_security_headers(
                        JSONResponse(
                            {"detail": "Execution rate limit exceeded."},
                            status_code=429,
                            headers={"Retry-After": str(retry_exec)},
                        ),
                        request,
                    )

            if security.is_auth_required():
                db.init_db()
                cookie_val = request.cookies.get(security.SESSION_COOKIE_NAME)
                with db.get_connection() as conn:
                    sid = security.verify_session(conn, cookie_val)
                if sid is None:
                    return _apply_security_headers(
                        JSONResponse({"detail": "Authentication required"}, status_code=401),
                        request,
                    )
                if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
                    csrf_err = security.validate_csrf(request, security.get_allowed_origins())
                    if csrf_err:
                        return _apply_security_headers(
                            JSONResponse({"detail": csrf_err}, status_code=403),
                            request,
                        )

    response = await call_next(request)
    return _apply_security_headers(response, request)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, _exc: Exception):
    resp = JSONResponse({"detail": "Internal server error"}, status_code=500)
    return _apply_security_headers(resp, request)


class LoginPayload(BaseModel):
    password: str = Field(..., min_length=1, max_length=256)


class CodePayload(BaseModel):
    code: str = Field(..., max_length=65536)


class HintPayload(BaseModel):
    level: int = Field(..., ge=1, le=3)


class NotebookPayload(BaseModel):
    completed: bool = True
    notebook_page: str = Field(default="", max_length=64)
    personal_summary: str = Field(default="", max_length=4000)


class ReviewCompletePayload(BaseModel):
    rating: Literal["again", "hard", "good", "easy"]


class AiSettingsPayload(BaseModel):
    mode: Optional[Literal["mock", "gemini", "local_gguf"]] = None
    gemini_api_key: Optional[str] = Field(default=None, max_length=512)
    clear_gemini_key: bool = False
    gemini_model: Optional[str] = Field(default=None, max_length=128)
    local_base_url: Optional[str] = Field(default=None, max_length=512)
    local_model: Optional[str] = Field(default=None, max_length=128)


class PlaygroundPayload(BaseModel):
    system_prompt: str = Field(default="", max_length=8000)
    user_prompt: str = Field(..., max_length=16000)
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)


@app.get("/robots.txt")
def robots_txt() -> PlainTextResponse:
    return PlainTextResponse("User-agent: *\nDisallow: /api/\n")


@app.get("/.well-known/security.txt")
def security_txt() -> PlainTextResponse:
    return PlainTextResponse(
        "Contact: mailto:security@local.invalid\n"
        "Expires: 2027-12-31T23:59:59Z\n"
        "Preferred-Languages: ru, en\n"
    )


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/auth/status")
def auth_status(request: Request) -> dict[str, Any]:
    misconfig = security.check_production_readiness()
    auth_req = security.is_auth_required()
    authenticated = True
    if misconfig:
        authenticated = False
    elif auth_req:
        db.init_db()
        with db.get_connection() as conn:
            sid = security.verify_session(conn, request.cookies.get(security.SESSION_COOKIE_NAME))
        authenticated = sid is not None

    return {
        "auth_required": auth_req,
        "authenticated": authenticated,
        "production_mode": security.is_production(),
        "production_misconfigured": bool(misconfig),
        "message": misconfig,
    }


@app.post("/api/auth/login")
def auth_login(payload: LoginPayload, request: Request) -> Response:
    misconfig = security.check_production_readiness()
    if misconfig:
        raise HTTPException(status_code=503, detail=misconfig)

    if security.is_auth_required():
        csrf_err = security.validate_csrf(request, security.get_allowed_origins())
        if csrf_err:
            raise HTTPException(status_code=403, detail=csrf_err)

    client_ip = security.get_client_ip(request)
    if not security.is_auth_required():
        return JSONResponse({"authenticated": True, "auth_required": False})

    ok_login, retry_after = security.login_fail_limiter.check(f"login:{client_ip}", 5, 900)
    if not ok_login:
        db.init_db()
        with db.get_connection() as conn:
            audit.append_audit_event(
                conn,
                event_type="LOGIN_LOCKED",
                client_ip=client_ip,
                target_id="auth",
                details={"retry_after": retry_after},
            )
        return JSONResponse(
            {"detail": f"Слишком много неверных попыток. Повторите через {retry_after} сек."},
            status_code=429,
            headers={"Retry-After": str(retry_after)},
        )

    db.init_db()
    with db.get_connection() as conn:
        salt = audit.get_install_salt(conn)
        if not security.verify_owner_password(payload.password, salt):
            security.login_fail_limiter.record(f"login:{client_ip}")
            audit.append_audit_event(
                conn,
                event_type="LOGIN_FAILED",
                client_ip=client_ip,
                target_id="auth",
            )
            raise HTTPException(status_code=401, detail="Неверный мастер-пароль")

        security.login_fail_limiter.clear(f"login:{client_ip}")
        token = security.create_session(conn, client_ip, request.headers.get("user-agent", ""))
        audit.append_audit_event(
            conn,
            event_type="LOGIN_SUCCESS",
            client_ip=client_ip,
            target_id="auth",
        )

    is_https = (
        request.url.scheme == "https"
        or request.headers.get("x-forwarded-proto", "").lower() == "https"
        or os.environ.get("FORGE_COOKIE_SECURE") == "1"
    )
    resp = JSONResponse({"authenticated": True, "auth_required": True})
    resp.set_cookie(
        key=security.SESSION_COOKIE_NAME,
        value=token,
        max_age=security.SESSION_TTL_SECONDS,
        httponly=True,
        secure=is_https,
        samesite="strict",
        path="/",
    )
    return resp


@app.post("/api/auth/logout")
def auth_logout(request: Request) -> Response:
    if security.is_auth_required():
        csrf_err = security.validate_csrf(request, security.get_allowed_origins())
        if csrf_err:
            raise HTTPException(status_code=403, detail=csrf_err)

    client_ip = security.get_client_ip(request)
    cookie_val = request.cookies.get(security.SESSION_COOKIE_NAME)
    db.init_db()
    with db.get_connection() as conn:
        sid = security.verify_session(conn, cookie_val)
        if sid:
            security.revoke_session(conn, sid)
            audit.append_audit_event(
                conn,
                event_type="LOGOUT",
                client_ip=client_ip,
                target_id="auth",
            )

    resp = JSONResponse({"authenticated": False, "auth_required": security.is_auth_required()})
    resp.delete_cookie(key=security.SESSION_COOKIE_NAME, path="/")
    return resp


@app.get("/api/security/audit")
def get_security_audit() -> dict[str, Any]:
    db.init_db()
    with db.get_connection() as conn:
        report = audit.verify_audit_chain(conn, limit=50)
    return {
        **report,
        "auth_required": security.is_auth_required(),
        "production_mode": security.is_production(),
        "sandbox_strict": runner._is_strict_sandbox(),
    }


@app.get("/api/backup/export")
def export_backup(request: Request) -> dict[str, Any]:
    client_ip = security.get_client_ip(request)
    db.init_db()
    with db.get_connection() as conn:
        envelope = audit.export_signed_backup(conn)
        audit.append_audit_event(
            conn,
            event_type="PROGRESS_EXPORTED",
            client_ip=client_ip,
            target_id="backup",
            payload_bytes=str(envelope["payload_sha256"]).encode("utf-8"),
        )
    return envelope


@app.post("/api/backup/import")
def import_backup(envelope: dict[str, Any], request: Request) -> dict[str, Any]:
    client_ip = security.get_client_ip(request)
    db.init_db()
    with db.get_connection() as conn:
        try:
            summary = audit.import_signed_backup(conn, envelope, client_ip=client_ip)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        profile = gamification.build_profile_payload(conn)
    return {**summary, "profile": profile}


def _ordered_lesson_pairs():
    pairs = []
    for mod in get_all_modules():
        for lesson in mod.lessons:
            pairs.append((mod, lesson))
    return pairs


def _build_reviews_lists(conn) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    now = datetime.now(timezone.utc)
    rows = conn.execute("SELECT * FROM reviews ORDER BY due_at ASC").fetchall()
    due_reviews: list[dict[str, Any]] = []
    upcoming_reviews: list[dict[str, Any]] = []

    for row in rows:
        found = get_lesson_by_id(row["lesson_id"])
        if found is None:
            continue
        mod, lesson = found
        item = {
            "lesson_id": lesson.id,
            "module_code": mod.code,
            "title": lesson.title,
            "due_at": row["due_at"],
            "interval_days": int(row["interval_days"]),
            "interview_question": lesson.interview_trap.question,
            "ideal_answer": lesson.interview_trap.ideal_answer,
        }
        due_dt = datetime.fromisoformat(row["due_at"])
        if due_dt.tzinfo is None:
            due_dt = due_dt.replace(tzinfo=timezone.utc)
        if due_dt <= now:
            due_reviews.append(item)
        else:
            upcoming_reviews.append(item)

    return due_reviews, upcoming_reviews


@app.get("/api/dashboard")
def get_dashboard() -> dict[str, Any]:
    db.init_db()
    with db.get_connection() as conn:
        profile = gamification.build_profile_payload(conn)
        due_reviews, _ = _build_reviews_lists(conn)
        progress_map = db.get_all_lesson_progress(conn)

        recommended_next = None
        for mod, lesson in _ordered_lesson_pairs():
            status = progress_map.get(lesson.id, {}).get("status", "not_started")
            if status != "completed":
                recommended_next = {
                    "lesson_id": lesson.id,
                    "module_code": mod.code,
                    "title": lesson.title,
                    "estimated_minutes": lesson.estimated_minutes,
                }
                break

        return {
            "profile": profile,
            "due_reviews": due_reviews,
            "recommended_next": recommended_next,
        }


@app.get("/api/roadmap")
def get_roadmap() -> dict[str, Any]:
    db.init_db()
    with db.get_connection() as conn:
        progress_map = db.get_all_lesson_progress(conn)
        notebook_map = db.get_all_notebook_entries(conn)
        boss_map = db.get_boss_progress_map(conn)

        modules_out = []
        for mod in get_all_modules():
            lessons_out = []
            completed_count = 0
            for lesson in mod.lessons:
                prog = progress_map.get(lesson.id, {})
                status = prog.get("status", "not_started")
                if status == "completed":
                    completed_count += 1
                nb = notebook_map.get(lesson.id, {})
                lessons_out.append(
                    {
                        "id": lesson.id,
                        "order": lesson.order,
                        "title": lesson.title,
                        "lesson_type": lesson.lesson_type,
                        "difficulty": lesson.difficulty,
                        "xp": lesson.xp,
                        "estimated_minutes": lesson.estimated_minutes,
                        "status": status,
                        "best_xp": int(prog.get("best_xp", 0)),
                        "hints_used": len(prog.get("unlocked_hint_levels", [])),
                        "notebook_done": bool(nb.get("completed", False)),
                    }
                )

            modules_out.append(
                {
                    "id": mod.id,
                    "order": mod.order,
                    "code": mod.code,
                    "title": mod.title,
                    "subtitle": mod.subtitle,
                    "grade_unlocked": mod.grade_unlocked,
                    "skills": mod.skills,
                    "ai_setup_required": mod.ai_setup_required,
                    "completed_lessons": completed_count,
                    "total_lessons": len(mod.lessons),
                    "boss_completed": bool(boss_map.get(mod.boss.id, False)),
                    "lessons": lessons_out,
                    "boss": {
                        "id": mod.boss.id,
                        "title": mod.boss.title,
                        "xp_reward": mod.boss.xp_reward,
                        "completed": bool(boss_map.get(mod.boss.id, False)),
                        "workspace_dir": mod.boss.workspace_dir,
                        "deliverables": mod.boss.deliverables,
                        "description_markdown": mod.boss.description_markdown,
                        "notebook_blueprint": mod.boss.notebook_blueprint,
                    },
                }
            )

        return {"modules": modules_out}


@app.get("/api/lessons/{lesson_id}")
def get_lesson_detail(lesson_id: str) -> dict[str, Any]:
    found = get_lesson_by_id(lesson_id)
    if found is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found")
    mod, lesson = found

    db.init_db()
    with db.get_connection() as conn:
        prog = db.get_lesson_progress(conn, lesson_id)
        nb = db.get_notebook_entry(conn, lesson_id)

    unlocked_levels = sorted(set(prog["unlocked_hint_levels"]))
    unlocked_hints = [
        h.model_dump() for h in lesson.hints if h.level in unlocked_levels
    ]
    multiplier, _ = gamification.compute_xp_multiplier(
        lesson, unlocked_levels, prog["solution_unlocked"]
    )
    can_unlock_solution = prog["status"] == "completed" or prog["attempts"] >= 3

    ordered = _ordered_lesson_pairs()
    idx = next(i for i, (_, l) in enumerate(ordered) if l.id == lesson_id)
    prev_lesson_id = ordered[idx - 1][1].id if idx > 0 else None
    next_lesson_id = ordered[idx + 1][1].id if idx + 1 < len(ordered) else None

    return {
        "id": lesson.id,
        "module_id": mod.id,
        "module_code": mod.code,
        "ai_setup_required": mod.ai_setup_required,
        "order": lesson.order,
        "title": lesson.title,
        "lesson_type": lesson.lesson_type,
        "difficulty": lesson.difficulty,
        "xp": lesson.xp,
        "estimated_minutes": lesson.estimated_minutes,
        "theory_markdown": lesson.theory_markdown,
        "worked_example_markdown": lesson.worked_example_markdown,
        "official_docs": lesson.official_docs.model_dump(),
        "notebook_prompt": lesson.notebook_prompt.model_dump(),
        "interview_trap": lesson.interview_trap.model_dump(),
        "task_markdown": lesson.task_markdown,
        "starter_code": lesson.starter_code,
        "sql_tables_hint": lesson.sql_setup.tables_hint if lesson.sql_setup else None,
        "saved_code": prog["saved_code"] if prog["saved_code"] is not None else lesson.starter_code,
        "status": prog["status"],
        "attempts": prog["attempts"],
        "unlocked_hint_levels": unlocked_levels,
        "unlocked_hints": unlocked_hints,
        "total_hints": len(lesson.hints),
        "max_xp_multiplier": multiplier,
        "can_unlock_solution": can_unlock_solution,
        "solution_unlocked": prog["solution_unlocked"],
        "reference_solution": (
            lesson.reference_solution
            if (prog["solution_unlocked"] or prog["status"] == "completed")
            else None
        ),
        "clean_slate_required": prog["clean_slate_required"],
        "notebook_entry": {
            "completed": nb["completed"],
            "notebook_page": nb["notebook_page"],
            "personal_summary": nb["personal_summary"],
        },
        "prev_lesson_id": prev_lesson_id,
        "next_lesson_id": next_lesson_id,
    }


@app.post("/api/lessons/{lesson_id}/draft")
def save_lesson_draft(lesson_id: str, payload: CodePayload) -> dict[str, Any]:
    if get_lesson_by_id(lesson_id) is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found")

    db.init_db()
    with db.get_connection() as conn:
        prog = db.get_lesson_progress(conn, lesson_id)
        prog["saved_code"] = payload.code
        if prog["status"] == "not_started":
            prog["status"] = "in_progress"
        db.upsert_lesson_progress(conn, prog)

    return {"ok": True, "lesson_id": lesson_id, "status": prog["status"]}


@app.post("/api/lessons/{lesson_id}/run")
def run_lesson(lesson_id: str, payload: CodePayload, request: Request) -> dict[str, Any]:
    found = get_lesson_by_id(lesson_id)
    if found is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found")
    _, lesson = found

    if lesson.lesson_type == "sql":
        assert lesson.sql_setup is not None
        exec_res = sql_runner.run_sql_lesson(payload.code, lesson.sql_setup)
        sql_result = exec_res["sql_result"]
        event_type = "CODE_RUN_SQL"
    else:
        exec_res = runner.run_python_lesson(payload.code, lesson.test_code)
        sql_result = None
        event_type = "SANDBOX_BLOCKED" if exec_res.get("sandbox_blocked") else "CODE_RUN_PYTHON"

    client_ip = security.get_client_ip(request)
    db.init_db()
    with db.get_connection() as conn:
        prog = db.get_lesson_progress(conn, lesson_id)
        prog["saved_code"] = payload.code
        prog["attempts"] = int(prog["attempts"]) + 1
        if prog["status"] == "not_started":
            prog["status"] = "in_progress"

        gamification.record_activity_streak(conn)

        xp_awarded = 0
        pure_brain_bonus = False
        clean_slate_cleared = False
        new_achievements: list[dict[str, Any]] = []

        if exec_res["passed"]:
            if prog["clean_slate_required"]:
                exec_res["stderr"] = (
                    f"{exec_res['stderr']}\n"
                    "Требуется режим «Чистый лист» (Clean Slate): сбросьте код и решите задачу самостоятельно."
                ).strip()
            else:
                was_completed = prog["status"] == "completed"
                multiplier, is_pure_brain = gamification.compute_xp_multiplier(
                    lesson, prog["unlocked_hint_levels"], prog["solution_unlocked"]
                )
                potential_xp = round(lesson.xp * multiplier)
                delta = max(0, potential_xp - int(prog["best_xp"]))

                if delta > 0:
                    gamification.award_xp(conn, delta)
                    prog["best_xp"] = potential_xp
                    xp_awarded = delta

                if not was_completed:
                    prog["status"] = "completed"
                    prog["completed_at"] = db.utc_now_iso()
                    if is_pure_brain:
                        pure_brain_bonus = True
                        conn.execute(
                            "UPDATE profile SET pure_brain_count = pure_brain_count + 1 WHERE id = 1"
                        )
                    if prog["solution_unlocked"]:
                        clean_slate_cleared = True
                    gamification.schedule_initial_review(conn, lesson_id, days=1, only_if_missing=True)

        db.upsert_lesson_progress(conn, prog)
        new_achievements = gamification.evaluate_and_unlock_achievements(conn)
        audit.append_audit_event(
            conn,
            event_type=event_type,
            client_ip=client_ip,
            target_id=lesson_id,
            payload_bytes=payload.code.encode("utf-8"),
            details={
                "passed": bool(exec_res["passed"]),
                "xp_awarded": xp_awarded,
                "execution_ms": exec_res["execution_ms"],
            },
        )
        profile = gamification.build_profile_payload(conn)

    can_unlock_solution = prog["status"] == "completed" or prog["attempts"] >= 3
    sql_diff_hint = sql_result.get("diff_hint") if sql_result else None
    error_explanations = (
        []
        if exec_res["passed"]
        else error_explainer.explain_pytest_failure(
            tests=exec_res["tests"],
            stderr=exec_res["stderr"],
            stdout=exec_res["stdout"],
            student_code=payload.code,
            lesson_type=lesson.lesson_type,
            sql_diff_hint=sql_diff_hint,
        )
    )
    return {
        "passed": exec_res["passed"],
        "execution_ms": exec_res["execution_ms"],
        "stdout": exec_res["stdout"],
        "stderr": exec_res["stderr"],
        "tests": exec_res["tests"],
        "error_explanations": error_explanations,
        "sql_result": sql_result,
        "xp_awarded": xp_awarded,
        "pure_brain_bonus": pure_brain_bonus,
        "new_achievements": new_achievements,
        "can_unlock_solution": can_unlock_solution,
        "clean_slate_cleared": clean_slate_cleared,
        "profile": profile,
    }


@app.post("/api/lessons/{lesson_id}/hint")
def unlock_hint(lesson_id: str, payload: HintPayload) -> dict[str, Any]:
    found = get_lesson_by_id(lesson_id)
    if found is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found")
    _, lesson = found

    valid_levels = {h.level for h in lesson.hints}
    if payload.level not in valid_levels:
        raise HTTPException(status_code=400, detail=f"Invalid hint level {payload.level}")

    db.init_db()
    with db.get_connection() as conn:
        prog = db.get_lesson_progress(conn, lesson_id)
        levels = set(prog["unlocked_hint_levels"])
        levels.add(payload.level)
        prog["unlocked_hint_levels"] = sorted(levels)
        if prog["status"] == "not_started":
            prog["status"] = "in_progress"
        db.upsert_lesson_progress(conn, prog)

    unlocked_hints = [
        h.model_dump() for h in lesson.hints if h.level in prog["unlocked_hint_levels"]
    ]
    multiplier, _ = gamification.compute_xp_multiplier(
        lesson, prog["unlocked_hint_levels"], prog["solution_unlocked"]
    )
    return {
        "unlocked_hints": unlocked_hints,
        "max_xp_multiplier": multiplier,
    }


@app.post("/api/lessons/{lesson_id}/solution")
def unlock_solution(lesson_id: str) -> dict[str, Any]:
    found = get_lesson_by_id(lesson_id)
    if found is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found")
    _, lesson = found

    db.init_db()
    with db.get_connection() as conn:
        prog = db.get_lesson_progress(conn, lesson_id)
        can_unlock = (
            prog["status"] == "completed"
            or prog["attempts"] >= 3
            or prog["solution_unlocked"]
        )
        if not can_unlock:
            raise HTTPException(
                status_code=403,
                detail="Эталон откроется после 3 попыток запуска или успешного прохождения урока.",
            )

        if prog["status"] != "completed":
            prog["solution_unlocked"] = True
            prog["clean_slate_required"] = True
            db.upsert_lesson_progress(conn, prog)
            gamification.schedule_initial_review(
                conn, lesson_id, days=1, only_if_missing=False
            )
            msg = (
                "Эталон открыт! Режим «Чистый лист» активирован: изучите решение, "
                "нажмите «Чистый лист» и воспроизведите по памяти. Повтор назначен на +1 день."
            )
        else:
            msg = "Урок уже пройден — эталон доступен для сравнения."

    return {
        "reference_solution": lesson.reference_solution,
        "clean_slate_required": prog["clean_slate_required"],
        "message": msg,
    }


@app.post("/api/lessons/{lesson_id}/reset-clean-slate")
def reset_clean_slate(lesson_id: str) -> dict[str, Any]:
    found = get_lesson_by_id(lesson_id)
    if found is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found")
    _, lesson = found

    db.init_db()
    with db.get_connection() as conn:
        prog = db.get_lesson_progress(conn, lesson_id)
        prog["saved_code"] = lesson.starter_code
        prog["clean_slate_required"] = False
        if prog["status"] == "not_started":
            prog["status"] = "in_progress"
        db.upsert_lesson_progress(conn, prog)

    return {
        "saved_code": lesson.starter_code,
        "clean_slate_required": False,
        "message": "Редактор очищен. Напишите решение самостоятельно без подглядывания!",
    }


@app.post("/api/lessons/{lesson_id}/notebook")
def save_notebook_entry(lesson_id: str, payload: NotebookPayload) -> dict[str, Any]:
    if get_lesson_by_id(lesson_id) is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found")

    db.init_db()
    with db.get_connection() as conn:
        existing = db.get_notebook_entry(conn, lesson_id)
        xp_awarded = 0
        total_entry_xp = int(existing["xp_awarded"])

        if payload.completed and total_entry_xp == 0:
            xp_awarded = gamification.NOTEBOOK_XP
            total_entry_xp = gamification.NOTEBOOK_XP
            gamification.award_xp(conn, xp_awarded)
            gamification.record_activity_streak(conn)

        conn.execute(
            """
            INSERT INTO notebook_entries (
                lesson_id, completed, notebook_page, personal_summary, xp_awarded, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(lesson_id) DO UPDATE SET
                completed = excluded.completed,
                notebook_page = excluded.notebook_page,
                personal_summary = excluded.personal_summary,
                xp_awarded = excluded.xp_awarded,
                updated_at = excluded.updated_at
            """,
            (
                lesson_id,
                1 if payload.completed else 0,
                payload.notebook_page,
                payload.personal_summary,
                total_entry_xp,
                db.utc_now_iso(),
            ),
        )
        gamification.evaluate_and_unlock_achievements(conn)
        profile = gamification.build_profile_payload(conn)

    return {
        "notebook_entry": {
            "completed": payload.completed,
            "notebook_page": payload.notebook_page,
            "personal_summary": payload.personal_summary,
        },
        "xp_awarded": xp_awarded,
        "profile": profile,
    }


@app.get("/api/notebook")
def get_notebook() -> dict[str, Any]:
    db.init_db()
    with db.get_connection() as conn:
        nb_map = db.get_all_notebook_entries(conn)

    entries = []
    for mod, lesson in _ordered_lesson_pairs():
        saved = nb_map.get(lesson.id, {})
        entries.append(
            {
                "note_number": lesson.notebook_prompt.note_number,
                "lesson_id": lesson.id,
                "module_code": mod.code,
                "lesson_title": lesson.title,
                "title": lesson.notebook_prompt.title,
                "what_to_draw": lesson.notebook_prompt.what_to_draw,
                "why_it_matters": lesson.notebook_prompt.why_it_matters,
                "completed": bool(saved.get("completed", False)),
                "notebook_page": saved.get("notebook_page", ""),
                "personal_summary": saved.get("personal_summary", ""),
            }
        )
    return {"entries": entries}


@app.get("/api/reviews")
def get_reviews() -> dict[str, Any]:
    db.init_db()
    with db.get_connection() as conn:
        due_reviews, upcoming_reviews = _build_reviews_lists(conn)
    return {
        "due_reviews": due_reviews,
        "upcoming_reviews": upcoming_reviews,
        "total_due": len(due_reviews),
    }


@app.post("/api/reviews/{lesson_id}/complete")
def complete_review(lesson_id: str, payload: ReviewCompletePayload) -> dict[str, Any]:
    if get_lesson_by_id(lesson_id) is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found")

    db.init_db()
    with db.get_connection() as conn:
        review = gamification.apply_fsrs_rating(conn, lesson_id, payload.rating)
        gamification.award_xp(conn, gamification.REVIEW_XP)
        gamification.record_activity_streak(conn)
        gamification.evaluate_and_unlock_achievements(conn)
        profile = gamification.build_profile_payload(conn)

    return {
        "review": review,
        "xp_awarded": gamification.REVIEW_XP,
        "profile": profile,
    }


@app.post("/api/boss/{boss_id}/verify")
def verify_boss(boss_id: str, request: Request) -> dict[str, Any]:
    found = get_boss_by_id(boss_id)
    if found is None:
        raise HTTPException(status_code=404, detail=f"Boss '{boss_id}' not found")
    _, boss = found

    result = boss_verifier.verify_boss_stage(boss)
    client_ip = security.get_client_ip(request)

    db.init_db()
    with db.get_connection() as conn:
        gamification.record_activity_streak(conn)
        xp_awarded = 0

        if result["passed"]:
            row = conn.execute(
                "SELECT completed FROM boss_progress WHERE boss_id = ?", (boss_id,)
            ).fetchone()
            already_completed = bool(row["completed"]) if row else False
            if not already_completed:
                xp_awarded = boss.xp_reward
                gamification.award_xp(conn, xp_awarded)
                conn.execute(
                    """
                    INSERT INTO boss_progress (boss_id, completed, xp_awarded, completed_at)
                    VALUES (?, 1, ?, ?)
                    ON CONFLICT(boss_id) DO UPDATE SET
                        completed = 1,
                        xp_awarded = excluded.xp_awarded,
                        completed_at = excluded.completed_at
                    """,
                    (boss_id, xp_awarded, db.utc_now_iso()),
                )

        gamification.evaluate_and_unlock_achievements(conn)
        audit.append_audit_event(
            conn,
            event_type="BOSS_VERIFY",
            client_ip=client_ip,
            target_id=boss_id,
            details={"passed": bool(result["passed"]), "xp_awarded": xp_awarded},
        )
        profile = gamification.build_profile_payload(conn)

    return {
        "passed": result["passed"],
        "stdout": result["stdout"],
        "stderr": result["stderr"],
        "tests": result["tests"],
        "xp_awarded": xp_awarded,
        "profile": profile,
    }


def _safe_ai_settings_response(settings: dict[str, Any]) -> dict[str, Any]:
    raw_key = settings.get("gemini_api_key", "") or ""
    return {
        "mode": settings.get("mode", "mock"),
        "gemini_api_key": "",
        "gemini_api_key_masked": security.mask_secret(raw_key),
        "gemini_model": settings.get("gemini_model", "gemini-2.5-flash"),
        "local_base_url": settings.get("local_base_url", "http://localhost:8080/v1"),
        "local_model": settings.get("local_model", "Qwen4-35B-A3B-GGUF"),
        "has_gemini_key": bool(raw_key.strip()),
    }


@app.get("/api/settings/ai")
def get_ai_settings() -> dict[str, Any]:
    db.init_db()
    with db.get_connection() as conn:
        settings = db.get_ai_settings_row(conn)
    return _safe_ai_settings_response(settings)


@app.post("/api/settings/ai")
def save_ai_settings(payload: AiSettingsPayload, request: Request) -> dict[str, Any]:
    client_ip = security.get_client_ip(request)
    db.init_db()
    with db.get_connection() as conn:
        updated = db.update_ai_settings_row(conn, payload.model_dump())
        audit.append_audit_event(
            conn,
            event_type="AI_SETTINGS_UPDATED",
            client_ip=client_ip,
            target_id=updated["mode"],
            details={
                "mode": updated["mode"],
                "has_gemini_key": bool(updated["gemini_api_key"].strip()),
            },
        )
    return _safe_ai_settings_response(updated)


@app.post("/api/settings/ai/test")
async def test_ai_settings(payload: Optional[AiSettingsPayload] = None) -> dict[str, Any]:
    db.init_db()
    with db.get_connection() as conn:
        settings = db.get_ai_settings_row(conn)

    if payload is not None:
        overrides = {
            k: v
            for k, v in payload.model_dump().items()
            if v is not None and k != "clear_gemini_key"
        }
        if overrides.get("gemini_api_key") == "":
            overrides.pop("gemini_api_key", None)
        settings = {**settings, **overrides}

    return await ai_gateway.test_ai_connection(settings)


@app.post("/api/settings/ai/playground")
async def ai_playground(payload: PlaygroundPayload) -> dict[str, Any]:
    db.init_db()
    with db.get_connection() as conn:
        settings = db.get_ai_settings_row(conn)

    return await ai_gateway.run_ai_playground(
        settings=settings,
        system_prompt=payload.system_prompt,
        user_prompt=payload.user_prompt,
        temperature=payload.temperature,
    )


@app.get("/{full_path:path}")
def serve_spa(full_path: str):
    if full_path == "api" or full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not found")

    dist_dir = _get_frontend_dist()
    index_file = dist_dir / "index.html"
    if not dist_dir.is_dir() or not index_file.is_file():
        raise HTTPException(
            status_code=404,
            detail="Frontend build not found. Run 'npm run build' or access Vite dev server.",
        )

    cleaned = full_path.lstrip("/")
    if cleaned:
        candidate = (dist_dir / cleaned).resolve()
        if candidate.is_relative_to(dist_dir) and candidate.is_file():
            return FileResponse(candidate)

    return FileResponse(index_file)
