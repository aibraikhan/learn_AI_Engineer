from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, Request

from .. import db
from ..core.deps import require_permission
from ..repositories import ai_settings_repo
from ..schemas import AiSettingsPayload, PlaygroundPayload
from ..services import ai_gateway, audit, rbac_service, security

router = APIRouter(prefix="/api/settings/ai", tags=["ai"])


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


@router.get("")
def get_ai_settings(
    actor: rbac_service.Actor = Depends(require_permission("ai:settings:manage_self")),
) -> dict[str, Any]:
    db.init_db()
    with db.get_connection() as conn:
        settings = ai_settings_repo.get_ai_settings_row(conn, user_id=actor.user_id)
    return _safe_ai_settings_response(settings)


@router.post("")
def save_ai_settings(
    payload: AiSettingsPayload,
    request: Request,
    actor: rbac_service.Actor = Depends(require_permission("ai:settings:manage_self")),
) -> dict[str, Any]:
    client_ip = security.get_client_ip(request)
    db.init_db()
    with db.get_connection() as conn:
        updated = ai_settings_repo.update_ai_settings_row(
            conn, payload.model_dump(), user_id=actor.user_id
        )
        audit.append_audit_event(
            conn,
            event_type="AI_SETTINGS_UPDATED",
            client_ip=client_ip,
            target_id=updated["mode"],
            actor_user_id=actor.user_id,
            actor_role=actor.primary_role,
            details={
                "mode": updated["mode"],
                "has_gemini_key": bool(updated["gemini_api_key"].strip()),
            },
        )
    return _safe_ai_settings_response(updated)


@router.post("/test")
async def test_ai_settings(
    payload: Optional[AiSettingsPayload] = None,
    actor: rbac_service.Actor = Depends(require_permission("ai:settings:manage_self")),
) -> dict[str, Any]:
    db.init_db()
    with db.get_connection() as conn:
        settings = ai_settings_repo.get_ai_settings_row(conn, user_id=actor.user_id)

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


@router.post("/playground")
async def ai_playground(
    payload: PlaygroundPayload,
    actor: rbac_service.Actor = Depends(require_permission("ai:playground:use")),
) -> dict[str, Any]:
    db.init_db()
    with db.get_connection() as conn:
        settings = ai_settings_repo.get_ai_settings_row(conn, user_id=actor.user_id)

    return await ai_gateway.run_ai_playground(
        settings=settings,
        system_prompt=payload.system_prompt,
        user_prompt=payload.user_prompt,
        temperature=payload.temperature,
    )
