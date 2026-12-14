from __future__ import annotations

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from curriculum import get_all_modules, get_boss_by_id, get_lesson_by_id

from . import db
from .core.config import WORKSPACE_ROOT, get_frontend_dist
from .core.logging import emit_request_log, resolve_request_id
from .routers import ALL_ROUTERS
from .services import rbac_service, security

_get_frontend_dist = get_frontend_dist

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
_PUBLIC_PROBES = {"/api/health", "/api/ready"}
_PUBLIC_AUTH_API = {"/api/health", "/api/ready", "/api/auth/status", "/api/auth/login", "/api/auth/logout"}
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


def _apply_security_headers(response: Response, request: Request, request_id: str) -> Response:
    response.headers["X-Request-ID"] = request_id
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


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


def create_app() -> FastAPI:
    application = FastAPI(
        title="AI Engineer Forge 2027 API",
        version="2.0.0",
        lifespan=lifespan,
        docs_url=None if security.is_production() else "/docs",
        redoc_url=None if security.is_production() else "/redoc",
        openapi_url=None if security.is_production() else "/openapi.json",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=security.get_allowed_origins(),
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "X-Forge-Requested-With", "X-Request-ID"],
    )

    @application.middleware("http")
    async def security_perimeter_middleware(request: Request, call_next):
        start = time.perf_counter()
        req_id = resolve_request_id(request.headers.get("x-request-id"))
        request.state.request_id = req_id
        path = request.url.path

        def _finish(resp: Response) -> Response:
            actor = getattr(request.state, "actor", None)
            emit_request_log(
                request_id=req_id,
                method=request.method,
                path=path,
                status_code=resp.status_code,
                latency_ms=(time.perf_counter() - start) * 1000.0,
                actor_id=actor.user_id if isinstance(actor, rbac_service.Actor) else None,
            )
            return _apply_security_headers(resp, request, req_id)

        if _is_blocked_path(path):
            return _finish(Response(status_code=404))

        if security.is_production() and path in {"/docs", "/redoc", "/openapi.json"}:
            return _finish(Response(status_code=404))

        if path.startswith("/api/") and path not in _PUBLIC_PROBES:
            misconfig = security.check_production_readiness()
            if misconfig and path != "/api/auth/status":
                return _finish(JSONResponse({"detail": misconfig}, status_code=503))

            client_ip = security.get_client_ip(request)
            ok_api, retry_api = security.api_limiter.allow(f"api:{client_ip}", 180, 60)
            if not ok_api:
                return _finish(
                    JSONResponse(
                        {"detail": "Too many API requests. Slow down."},
                        status_code=429,
                        headers={"Retry-After": str(retry_api)},
                    )
                )

            if path not in _PUBLIC_AUTH_API:
                if path in _EXEC_API_EXACT or any(path.endswith(sfx) for sfx in _EXEC_API_SUFFIXES):
                    ok_exec, retry_exec = security.exec_limiter.allow(f"exec:{client_ip}", 25, 60)
                    if not ok_exec:
                        return _finish(
                            JSONResponse(
                                {"detail": "Execution rate limit exceeded."},
                                status_code=429,
                                headers={"Retry-After": str(retry_exec)},
                            )
                        )

                if security.is_auth_required():
                    db.init_db()
                    cookie_val = request.cookies.get(security.SESSION_COOKIE_NAME)
                    actor: rbac_service.Actor | None = None
                    with db.get_connection() as conn:
                        ctx = security.verify_session_context(conn, cookie_val)
                        if ctx is not None:
                            actor = rbac_service.load_actor(conn, ctx[1])
                    if actor is None:
                        return _finish(
                            JSONResponse({"detail": "Authentication required"}, status_code=401)
                        )
                    request.state.actor = actor
                    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
                        csrf_err = security.validate_csrf(request, security.get_allowed_origins())
                        if csrf_err:
                            return _finish(JSONResponse({"detail": csrf_err}, status_code=403))

        response = await call_next(request)
        return _finish(response)

    @application.exception_handler(Exception)
    async def global_exception_handler(request: Request, _exc: Exception):
        req_id = getattr(request.state, "request_id", resolve_request_id(None))
        resp = JSONResponse({"detail": "Internal server error", "request_id": req_id}, status_code=500)
        return _apply_security_headers(resp, request, req_id)

    for r in ALL_ROUTERS:
        application.include_router(r)

    @application.get("/{full_path:path}")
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

    return application


app = create_app()

__all__ = [
    "WORKSPACE_ROOT",
    "_get_frontend_dist",
    "app",
    "create_app",
    "get_all_modules",
    "get_boss_by_id",
    "get_lesson_by_id",
]
