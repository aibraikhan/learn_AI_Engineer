from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Callable

from fastapi import Depends, HTTPException, Request

from .. import db
from ..services import rbac_service, security


def get_curriculum_fns():
    """Read curriculum lookup functions via app.main so test monkeypatches apply cleanly."""
    from .. import main as main_mod

    return main_mod.get_all_modules, main_mod.get_lesson_by_id, main_mod.get_boss_by_id


def ordered_lesson_pairs():
    get_all_modules, _, _ = get_curriculum_fns()
    pairs = []
    for mod in get_all_modules():
        for lesson in mod.lessons:
            pairs.append((mod, lesson))
    return pairs


def build_reviews_lists(
    conn,
    *,
    user_id: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    _, get_lesson_by_id, _ = get_curriculum_fns()
    now = datetime.now(timezone.utc)
    rows = conn.execute(
        "SELECT * FROM user_reviews WHERE user_id = ? ORDER BY due_at ASC",
        (user_id,),
    ).fetchall()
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


def get_current_actor(request: Request) -> rbac_service.Actor:
    cached = getattr(request.state, "actor", None)
    if isinstance(cached, rbac_service.Actor):
        return cached

    db.init_db()
    cookie_val = request.cookies.get(security.SESSION_COOKIE_NAME)
    with db.get_connection() as conn:
        if cookie_val:
            ctx = security.verify_session_context(conn, cookie_val)
            if ctx is not None:
                _, user_id = ctx
                actor = rbac_service.load_actor(conn, user_id)
                if actor is not None:
                    request.state.actor = actor
                    return actor
            if security.is_auth_required():
                raise HTTPException(status_code=401, detail="Authentication required")

        if security.is_auth_required():
            raise HTTPException(status_code=401, detail="Authentication required")

        actor = rbac_service.load_local_owner(conn)
        request.state.actor = actor
        return actor


def require_permission(permission_code: str) -> Callable[..., rbac_service.Actor]:
    def _checker(
        actor: rbac_service.Actor = Depends(get_current_actor),
    ) -> rbac_service.Actor:
        if not rbac_service.has_permission(actor, permission_code):
            raise HTTPException(
                status_code=403,
                detail=f"Forbidden: missing required permission '{permission_code}'",
            )
        return actor

    return _checker
