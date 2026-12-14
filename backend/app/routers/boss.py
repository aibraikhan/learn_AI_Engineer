from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request

from curriculum.schema import BossSpec

from .. import db
from ..core.config import WORKSPACE_ROOT
from ..core.deps import get_curriculum_fns, require_permission
from ..repositories import progress_repo
from ..schemas import BossFileSavePayload
from ..services import audit, gamification, rbac_service, security
from ..services.sandbox import SandboxBusyError, get_sandbox_executor

router = APIRouter(prefix="/api/boss", tags=["boss"])


def _detect_language(filename: str) -> str:
    lower = filename.lower()
    if lower.endswith(".py"):
        return "python"
    if lower.endswith(".sql"):
        return "sql"
    if lower.endswith((".yml", ".yaml")):
        return "yaml"
    if lower.endswith(".json"):
        return "json"
    if lower == "dockerfile" or lower.endswith(".dockerfile"):
        return "dockerfile"
    if lower.endswith(".md"):
        return "markdown"
    return "plaintext"


def _resolve_deliverable_path(boss: BossSpec, filename: str) -> Path:
    if filename not in set(boss.deliverables):
        raise HTTPException(
            status_code=403,
            detail=f"Forbidden: '{filename}' is not an allowed deliverable for boss '{boss.id}'",
        )
    boss_dir = (WORKSPACE_ROOT / boss.workspace_dir).resolve()
    if not boss_dir.is_dir():
        raise HTTPException(status_code=404, detail=f"Boss workspace not found: {boss.workspace_dir}")

    raw_target = boss_dir / filename
    if raw_target.is_symlink():
        raise HTTPException(status_code=403, detail="Forbidden: symlink deliverable rejected")

    resolved = raw_target.resolve()
    if not resolved.is_relative_to(boss_dir):
        raise HTTPException(status_code=403, detail="Forbidden: path traversal detected")
    return resolved


@router.get("/{boss_id}/files")
def list_boss_files(
    boss_id: str,
    _actor: rbac_service.Actor = Depends(require_permission("boss:verify:self")),
) -> dict[str, Any]:
    _, _, get_boss_by_id = get_curriculum_fns()
    found = get_boss_by_id(boss_id)
    if found is None:
        raise HTTPException(status_code=404, detail=f"Boss '{boss_id}' not found")
    _, boss = found

    files_out: list[dict[str, Any]] = []
    for rel in boss.deliverables:
        path = _resolve_deliverable_path(boss, rel)
        content = path.read_text(encoding="utf-8") if path.is_file() else ""
        files_out.append(
            {
                "filename": rel,
                "language": _detect_language(rel),
                "content": content,
                "size_bytes": len(content.encode("utf-8")),
            }
        )

    return {
        "boss_id": boss.id,
        "workspace_dir": boss.workspace_dir,
        "files": files_out,
    }


@router.post("/{boss_id}/files")
def save_boss_file(
    boss_id: str,
    payload: BossFileSavePayload,
    request: Request,
    actor: rbac_service.Actor = Depends(require_permission("boss:verify:self")),
) -> dict[str, Any]:
    _, _, get_boss_by_id = get_curriculum_fns()
    found = get_boss_by_id(boss_id)
    if found is None:
        raise HTTPException(status_code=404, detail=f"Boss '{boss_id}' not found")
    _, boss = found

    target_path = _resolve_deliverable_path(boss, payload.filename)
    raw_bytes = payload.content.encode("utf-8")
    if len(raw_bytes) > 65536:
        raise HTTPException(status_code=400, detail="File exceeds 64 KB size limit")

    # Atomic write within target directory to avoid partial/corrupted files
    fd, tmp_name = tempfile.mkstemp(prefix=".forge_tmp_", dir=str(target_path.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw_bytes)
        os.replace(tmp_name, target_path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise

    client_ip = security.get_client_ip(request)
    db.init_db()
    with db.get_connection() as conn:
        audit.append_audit_event(
            conn,
            event_type="BOSS_FILE_SAVED",
            client_ip=client_ip,
            target_id=f"{boss.id}:{payload.filename}",
            payload_bytes=raw_bytes,
            actor_user_id=actor.user_id,
            actor_role=actor.primary_role,
            details={"size_bytes": len(raw_bytes)},
        )

    return {
        "ok": True,
        "boss_id": boss.id,
        "filename": payload.filename,
        "size_bytes": len(raw_bytes),
    }


@router.post("/{boss_id}/verify")
async def verify_boss(
    boss_id: str,
    request: Request,
    actor: rbac_service.Actor = Depends(require_permission("boss:verify:self")),
) -> dict[str, Any]:
    _, _, get_boss_by_id = get_curriculum_fns()
    found = get_boss_by_id(boss_id)
    if found is None:
        raise HTTPException(status_code=404, detail=f"Boss '{boss_id}' not found")
    _, boss = found

    try:
        result = await get_sandbox_executor().run_boss_stage(boss)
    except SandboxBusyError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
            headers={"Retry-After": "2"},
        ) from exc

    client_ip = security.get_client_ip(request)
    db.init_db()
    with db.get_connection() as conn:
        gamification.record_activity_streak(conn, user_id=actor.user_id)
        xp_awarded = 0

        if result["passed"]:
            xp_awarded = progress_repo.mark_boss_completed_if_new(
                conn,
                boss_id=boss_id,
                xp_reward=boss.xp_reward,
                user_id=actor.user_id,
            )
            if xp_awarded > 0:
                gamification.award_xp(conn, xp_awarded, user_id=actor.user_id)

        gamification.evaluate_and_unlock_achievements(conn, user_id=actor.user_id)
        audit.append_audit_event(
            conn,
            event_type="BOSS_VERIFY",
            client_ip=client_ip,
            target_id=boss_id,
            actor_user_id=actor.user_id,
            actor_role=actor.primary_role,
            details={"passed": bool(result["passed"]), "xp_awarded": xp_awarded},
        )
        profile = gamification.build_profile_payload(conn, user_id=actor.user_id)

    return {
        "passed": result["passed"],
        "stdout": result["stdout"],
        "stderr": result["stderr"],
        "tests": result["tests"],
        "xp_awarded": xp_awarded,
        "profile": profile,
    }
