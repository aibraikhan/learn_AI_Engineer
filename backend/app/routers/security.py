from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request

from .. import db
from ..core.deps import require_permission
from ..services import audit, gamification, rbac_service, runner, security

router = APIRouter(tags=["security"])


@router.get("/api/security/audit")
def get_security_audit(
    _actor: rbac_service.Actor = Depends(require_permission("audit:read")),
) -> dict[str, Any]:
    db.init_db()
    with db.get_connection() as conn:
        report = audit.verify_audit_chain(conn, limit=50)
    return {
        **report,
        "auth_required": security.is_auth_required(),
        "production_mode": security.is_production(),
        "sandbox_strict": runner._is_strict_sandbox(),
    }


@router.get("/api/backup/export")
def export_backup(
    request: Request,
    actor: rbac_service.Actor = Depends(require_permission("backup:export:self")),
) -> dict[str, Any]:
    client_ip = security.get_client_ip(request)
    db.init_db()
    with db.get_connection() as conn:
        envelope = audit.export_signed_backup(conn, user_id=actor.user_id)
        audit.append_audit_event(
            conn,
            event_type="PROGRESS_EXPORTED",
            client_ip=client_ip,
            target_id="backup",
            payload_bytes=str(envelope["payload_sha256"]).encode("utf-8"),
            actor_user_id=actor.user_id,
            actor_role=actor.primary_role,
        )
    return envelope


@router.post("/api/backup/import")
def import_backup(
    envelope: dict[str, Any],
    request: Request,
    actor: rbac_service.Actor = Depends(require_permission("backup:import:self")),
) -> dict[str, Any]:
    client_ip = security.get_client_ip(request)
    db.init_db()
    with db.get_connection() as conn:
        try:
            summary = audit.import_signed_backup(
                conn,
                envelope,
                client_ip=client_ip,
                user_id=actor.user_id,
                actor_role=actor.primary_role,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        profile = gamification.build_profile_payload(conn, user_id=actor.user_id)
    return {**summary, "profile": profile}
