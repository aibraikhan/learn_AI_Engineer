from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from .. import db
from ..core.deps import ordered_lesson_pairs, require_permission
from ..repositories import progress_repo
from ..services import rbac_service

router = APIRouter(tags=["notebook"])


@router.get("/api/notebook")
def get_notebook(
    actor: rbac_service.Actor = Depends(require_permission("notebook:manage:self")),
) -> dict[str, Any]:
    db.init_db()
    with db.get_connection() as conn:
        nb_map = progress_repo.get_all_notebook_entries(conn, user_id=actor.user_id)

    entries = []
    for mod, lesson in ordered_lesson_pairs():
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
