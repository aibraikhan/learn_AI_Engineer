from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from fastapi.responses import JSONResponse, PlainTextResponse

from .. import db
from ..core.deps import get_curriculum_fns

router = APIRouter(tags=["health"])


@router.get("/robots.txt")
def robots_txt() -> PlainTextResponse:
    return PlainTextResponse("User-agent: *\nDisallow: /api/\n")


@router.get("/.well-known/security.txt")
def security_txt() -> PlainTextResponse:
    return PlainTextResponse(
        "Contact: mailto:security@local.invalid\n"
        "Expires: 2027-12-31T23:59:59Z\n"
        "Preferred-Languages: ru, en\n"
    )


@router.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/api/ready")
def readiness_check() -> Any:
    try:
        db.init_db()
        with db.get_connection() as conn:
            migrations = db.list_applied_migrations(conn)
        get_all_modules, _, _ = get_curriculum_fns()
        modules = get_all_modules()
        return {
            "status": "ready",
            "migrations_applied": len(migrations),
            "modules_loaded": len(modules),
            "lessons_loaded": sum(len(m.lessons) for m in modules),
        }
    except Exception as exc:
        return JSONResponse(
            {"status": "not_ready", "detail": str(exc)},
            status_code=503,
        )
