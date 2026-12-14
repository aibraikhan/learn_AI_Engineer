from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from .. import db
from ..core.deps import (
    build_reviews_lists,
    get_curriculum_fns,
    ordered_lesson_pairs,
    require_permission,
)
from ..repositories import progress_repo
from ..services import gamification, rbac_service

router = APIRouter(tags=["roadmap"])


@router.get("/api/dashboard")
def get_dashboard(
    actor: rbac_service.Actor = Depends(require_permission("curriculum:read:public")),
) -> dict[str, Any]:
    db.init_db()
    with db.get_connection() as conn:
        profile = gamification.build_profile_payload(conn, user_id=actor.user_id)
        due_reviews, _ = build_reviews_lists(conn, user_id=actor.user_id)
        progress_map = progress_repo.get_all_lesson_progress(conn, user_id=actor.user_id)

        recommended_next = None
        for mod, lesson in ordered_lesson_pairs():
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


@router.get("/api/roadmap")
def get_roadmap(
    actor: rbac_service.Actor = Depends(require_permission("curriculum:read:public")),
) -> dict[str, Any]:
    get_all_modules, _, _ = get_curriculum_fns()
    db.init_db()
    with db.get_connection() as conn:
        progress_map = progress_repo.get_all_lesson_progress(conn, user_id=actor.user_id)
        notebook_map = progress_repo.get_all_notebook_entries(conn, user_id=actor.user_id)
        boss_map = progress_repo.get_boss_progress_map(conn, user_id=actor.user_id)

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
                    "tier": mod.tier,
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
