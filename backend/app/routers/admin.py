from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request

from .. import db
from ..core.deps import require_permission
from ..repositories import progress_repo, users_repo
from ..schemas import AssignRolesPayload, CreateCohortPayload, CreateUserPayload
from ..services import audit, gamification, rbac_service, security

router = APIRouter(tags=["rbac-admin"])


@router.get("/api/admin/users")
def list_users(
    actor: rbac_service.Actor = Depends(require_permission("users:manage")),
) -> dict[str, Any]:
    db.init_db()
    with db.get_connection() as conn:
        return {"users": users_repo.list_users(conn), "actor_id": actor.user_id}


@router.post("/api/admin/users")
def create_user(
    payload: CreateUserPayload,
    request: Request,
    actor: rbac_service.Actor = Depends(require_permission("users:manage")),
) -> dict[str, Any]:
    client_ip = security.get_client_ip(request)
    pwd_hash, pwd_salt = security.hash_user_password(payload.password)
    db.init_db()
    with db.get_connection() as conn:
        try:
            created = users_repo.create_user(
                conn,
                email=payload.email,
                display_name=payload.display_name,
                password_hash=pwd_hash,
                password_salt=pwd_salt,
                role_slugs=payload.roles,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        audit.append_audit_event(
            conn,
            event_type="USER_CREATED",
            client_ip=client_ip,
            target_id=created["id"],
            actor_user_id=actor.user_id,
            actor_role=actor.primary_role,
            details={"roles": created["roles"]},
        )
    return {"user": created}


@router.post("/api/admin/users/{target_user_id}/roles")
def assign_user_roles(
    target_user_id: str,
    payload: AssignRolesPayload,
    request: Request,
    actor: rbac_service.Actor = Depends(require_permission("roles:assign")),
) -> dict[str, Any]:
    client_ip = security.get_client_ip(request)
    db.init_db()
    with db.get_connection() as conn:
        if users_repo.get_user_by_id(conn, target_user_id) is None:
            raise HTTPException(status_code=404, detail=f"User '{target_user_id}' not found")
        try:
            assigned = users_repo.assign_roles(conn, target_user_id, payload.roles)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        audit.append_audit_event(
            conn,
            event_type="ROLES_ASSIGNED",
            client_ip=client_ip,
            target_id=target_user_id,
            actor_user_id=actor.user_id,
            actor_role=actor.primary_role,
            details={"roles": list(assigned)},
        )
    return {"user_id": target_user_id, "roles": list(assigned)}


@router.post("/api/admin/cohorts")
def create_cohort(
    payload: CreateCohortPayload,
    request: Request,
    actor: rbac_service.Actor = Depends(require_permission("users:manage")),
) -> dict[str, Any]:
    client_ip = security.get_client_ip(request)
    db.init_db()
    with db.get_connection() as conn:
        try:
            cohort = users_repo.create_cohort(
                conn,
                name=payload.name,
                mentor_user_id=payload.mentor_user_id,
                student_user_ids=payload.student_user_ids,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        audit.append_audit_event(
            conn,
            event_type="COHORT_CREATED",
            client_ip=client_ip,
            target_id=cohort["id"],
            actor_user_id=actor.user_id,
            actor_role=actor.primary_role,
            details={
                "mentor_user_id": cohort["mentor_user_id"],
                "student_count": len(cohort["student_user_ids"]),
            },
        )
    return {"cohort": cohort}


@router.post("/api/admin/sessions/revoke-all")
def revoke_all_sessions(
    request: Request,
    actor: rbac_service.Actor = Depends(require_permission("sessions:revoke:any")),
) -> dict[str, Any]:
    client_ip = security.get_client_ip(request)
    db.init_db()
    with db.get_connection() as conn:
        security.revoke_all_sessions(conn)
        audit.append_audit_event(
            conn,
            event_type="SESSIONS_REVOKED_ALL",
            client_ip=client_ip,
            target_id="sessions",
            actor_user_id=actor.user_id,
            actor_role=actor.primary_role,
        )
    return {"ok": True}


@router.get("/api/mentor/students/{student_user_id}/progress")
def get_student_progress_for_mentor(
    student_user_id: str,
    actor: rbac_service.Actor = Depends(require_permission("progress:read:cohort")),
) -> dict[str, Any]:
    if not rbac_service.can_access_user_progress(actor, student_user_id):
        raise HTTPException(
            status_code=403,
            detail="Forbidden: student is outside your assigned cohort scope (ABAC)",
        )

    db.init_db()
    with db.get_connection() as conn:
        user = users_repo.get_user_by_id(conn, student_user_id)
        if user is None:
            raise HTTPException(status_code=404, detail=f"User '{student_user_id}' not found")
        profile = gamification.build_profile_payload(conn, user_id=student_user_id)
        bosses = progress_repo.get_boss_progress_map(conn, user_id=student_user_id)

    return {
        "student": {
            "id": str(user["id"]),
            "email": str(user["email"]),
            "display_name": str(user["display_name"]),
        },
        "profile": profile,
        "boss_progress": bosses,
    }
