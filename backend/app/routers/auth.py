from __future__ import annotations

import os
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse

from .. import db
from ..core.deps import get_current_actor
from ..repositories import users_repo
from ..schemas import LoginPayload
from ..services import audit, rbac_service, security

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.get("/status")
def auth_status(request: Request) -> dict[str, Any]:
    misconfig = security.check_production_readiness()
    auth_req = security.is_auth_required()
    authenticated = True
    actor_payload: dict[str, Any] | None = None

    if misconfig:
        authenticated = False
    else:
        db.init_db()
        cookie_val = request.cookies.get(security.SESSION_COOKIE_NAME)
        with db.get_connection() as conn:
            if cookie_val:
                ctx = security.verify_session_context(conn, cookie_val)
                if ctx is not None:
                    actor = rbac_service.load_actor(conn, ctx[1])
                    if actor is not None:
                        authenticated = True
                        actor_payload = {
                            "user_id": actor.user_id,
                            "email": actor.email,
                            "display_name": actor.display_name,
                            "roles": list(actor.roles),
                        }
                elif auth_req:
                    authenticated = False
            elif auth_req:
                authenticated = False
            else:
                owner = rbac_service.load_local_owner(conn)
                actor_payload = {
                    "user_id": owner.user_id,
                    "email": owner.email,
                    "display_name": owner.display_name,
                    "roles": list(owner.roles),
                }

    return {
        "auth_required": auth_req,
        "authenticated": authenticated,
        "production_mode": security.is_production(),
        "production_misconfigured": bool(misconfig),
        "message": misconfig,
        "actor": actor_payload,
    }


@router.get("/me")
def auth_me(actor: rbac_service.Actor = Depends(get_current_actor)) -> dict[str, Any]:
    return {
        "user_id": actor.user_id,
        "email": actor.email,
        "display_name": actor.display_name,
        "roles": list(actor.roles),
        "permissions": sorted(actor.permissions),
        "is_local_bypass": actor.is_local_bypass,
    }


@router.post("/login")
def auth_login(payload: LoginPayload, request: Request) -> Response:
    misconfig = security.check_production_readiness()
    if misconfig:
        raise HTTPException(status_code=503, detail=misconfig)

    if security.is_auth_required():
        csrf_err = security.validate_csrf(request, security.get_allowed_origins())
        if csrf_err:
            raise HTTPException(status_code=403, detail=csrf_err)

    client_ip = security.get_client_ip(request)
    email = (payload.email or "").strip().lower()

    if not email and not security.is_auth_required():
        return JSONResponse({"authenticated": True, "auth_required": False})

    limiter_key = f"login:{client_ip}:{email}" if email else f"login:{client_ip}"
    ok_login, retry_after = security.login_fail_limiter.check(limiter_key, 5, 900)
    if not ok_login:
        db.init_db()
        with db.get_connection() as conn:
            audit.append_audit_event(
                conn,
                event_type="LOGIN_LOCKED",
                client_ip=client_ip,
                target_id=email or "auth",
                details={"retry_after": retry_after},
            )
        return JSONResponse(
            {"detail": f"Слишком много неверных попыток. Повторите через {retry_after} сек."},
            status_code=429,
            headers={"Retry-After": str(retry_after)},
        )

    db.init_db()
    with db.get_connection() as conn:
        if email:
            user = users_repo.get_user_by_email(conn, email)
            valid = (
                user is not None
                and bool(user["is_active"])
                and security.verify_user_password(
                    payload.password,
                    str(user["password_hash"]),
                    str(user["password_salt"]),
                )
            )
            if not valid:
                security.login_fail_limiter.record(limiter_key)
                audit.append_audit_event(
                    conn,
                    event_type="LOGIN_FAILED",
                    client_ip=client_ip,
                    target_id=email,
                )
                raise HTTPException(status_code=401, detail="Неверный email или пароль")
            assert user is not None
            target_user_id = str(user["id"])
        else:
            salt = audit.get_install_salt(conn)
            if not security.verify_owner_password(payload.password, salt):
                security.login_fail_limiter.record(limiter_key)
                audit.append_audit_event(
                    conn,
                    event_type="LOGIN_FAILED",
                    client_ip=client_ip,
                    target_id="auth",
                )
                raise HTTPException(status_code=401, detail="Неверный мастер-пароль")
            target_user_id = db.DEFAULT_OWNER_ID

        security.login_fail_limiter.clear(limiter_key)
        actor = rbac_service.load_actor(conn, target_user_id)
        if actor is None:
            raise HTTPException(status_code=403, detail="Account is disabled")

        token = security.create_session(
            conn,
            client_ip,
            request.headers.get("user-agent", ""),
            user_id=actor.user_id,
        )
        audit.append_audit_event(
            conn,
            event_type="LOGIN_SUCCESS",
            client_ip=client_ip,
            target_id=actor.user_id,
            actor_user_id=actor.user_id,
            actor_role=actor.primary_role,
        )

    is_https = (
        request.url.scheme == "https"
        or request.headers.get("x-forwarded-proto", "").lower() == "https"
        or os.environ.get("FORGE_COOKIE_SECURE") == "1"
    )
    resp = JSONResponse(
        {
            "authenticated": True,
            "auth_required": security.is_auth_required(),
            "user_id": actor.user_id,
            "roles": list(actor.roles),
        }
    )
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


@router.post("/logout")
def auth_logout(request: Request) -> Response:
    if security.is_auth_required():
        csrf_err = security.validate_csrf(request, security.get_allowed_origins())
        if csrf_err:
            raise HTTPException(status_code=403, detail=csrf_err)

    client_ip = security.get_client_ip(request)
    cookie_val = request.cookies.get(security.SESSION_COOKIE_NAME)
    db.init_db()
    with db.get_connection() as conn:
        ctx = security.verify_session_context(conn, cookie_val)
        if ctx is not None:
            sid, uid = ctx
            actor = rbac_service.load_actor(conn, uid)
            security.revoke_session(conn, sid)
            audit.append_audit_event(
                conn,
                event_type="LOGOUT",
                client_ip=client_ip,
                target_id=uid,
                actor_user_id=uid,
                actor_role=actor.primary_role if actor else "unknown",
            )

    resp = JSONResponse({"authenticated": False, "auth_required": security.is_auth_required()})
    resp.delete_cookie(key=security.SESSION_COOKIE_NAME, path="/")
    return resp
