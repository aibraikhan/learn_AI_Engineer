from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request

from .. import db
from ..core.deps import (
    get_current_actor,
    get_curriculum_fns,
    ordered_lesson_pairs,
    require_permission,
)
from ..repositories import progress_repo
from ..schemas import CodePayload, HintPayload, NotebookPayload
from ..services import (
    audit,
    error_explainer,
    gamification,
    rbac_service,
    security,
    sql_runner,
)
from ..services.sandbox import SandboxBusyError, get_sandbox_executor

router = APIRouter(prefix="/api/lessons", tags=["lessons"])


@router.get("/{lesson_id}")
def get_lesson_detail(
    lesson_id: str,
    actor: rbac_service.Actor = Depends(get_current_actor),
) -> dict[str, Any]:
    if not rbac_service.can_read_lesson(actor, lesson_id):
        raise HTTPException(
            status_code=403,
            detail="Forbidden: upgrade from guest role to view full lesson content",
        )

    _, get_lesson_by_id, _ = get_curriculum_fns()
    found = get_lesson_by_id(lesson_id)
    if found is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found")
    mod, lesson = found

    db.init_db()
    with db.get_connection() as conn:
        prog = progress_repo.get_lesson_progress(conn, lesson_id, user_id=actor.user_id)
        nb = progress_repo.get_notebook_entry(conn, lesson_id, user_id=actor.user_id)

    unlocked_levels = sorted(set(prog["unlocked_hint_levels"]))
    unlocked_hints = [h.model_dump() for h in lesson.hints if h.level in unlocked_levels]
    multiplier, _ = gamification.compute_xp_multiplier(
        lesson, unlocked_levels, prog["solution_unlocked"]
    )
    can_unlock_solution = prog["status"] == "completed" or prog["attempts"] >= 3

    ordered = ordered_lesson_pairs()
    idx = next(i for i, (_, l) in enumerate(ordered) if l.id == lesson_id)
    prev_lesson_id = ordered[idx - 1][1].id if idx > 0 else None
    next_lesson_id = ordered[idx + 1][1].id if idx + 1 < len(ordered) else None

    return {
        "id": lesson.id,
        "module_id": mod.id,
        "module_code": mod.code,
        "module_tier": mod.tier,
        "order": lesson.order,
        "title": lesson.title,
        "lesson_type": lesson.lesson_type,
        "difficulty": lesson.difficulty,
        "xp": lesson.xp,
        "estimated_minutes": lesson.estimated_minutes,
        "theory_markdown": lesson.theory_markdown,
        "worked_example_markdown": lesson.worked_example_markdown,
        "ai_setup_required": mod.ai_setup_required,
        "official_docs": lesson.official_docs.model_dump(),
        "notebook_prompt": lesson.notebook_prompt.model_dump(),
        "interview_trap": lesson.interview_trap.model_dump(),
        "task_markdown": lesson.task_markdown,
        "starter_code": lesson.starter_code,
        "sql_tables_hint": lesson.sql_setup.tables_hint if lesson.sql_setup else None,
        "saved_code": prog["saved_code"] if prog["saved_code"] is not None else lesson.starter_code,
        "status": prog["status"],
        "attempts": prog["attempts"],
        "unlocked_hint_levels": unlocked_levels,
        "unlocked_hints": unlocked_hints,
        "total_hints": len(lesson.hints),
        "max_xp_multiplier": multiplier,
        "can_unlock_solution": can_unlock_solution,
        "solution_unlocked": prog["solution_unlocked"],
        "reference_solution": (
            lesson.reference_solution
            if (prog["solution_unlocked"] or prog["status"] == "completed")
            else None
        ),
        "clean_slate_required": prog["clean_slate_required"],
        "notebook_entry": {
            "completed": nb["completed"],
            "notebook_page": nb["notebook_page"],
            "personal_summary": nb["personal_summary"],
        },
        "prev_lesson_id": prev_lesson_id,
        "next_lesson_id": next_lesson_id,
    }


@router.post("/{lesson_id}/draft")
def save_lesson_draft(
    lesson_id: str,
    payload: CodePayload,
    actor: rbac_service.Actor = Depends(require_permission("progress:write:self")),
) -> dict[str, Any]:
    _, get_lesson_by_id, _ = get_curriculum_fns()
    if get_lesson_by_id(lesson_id) is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found")

    db.init_db()
    with db.get_connection() as conn:
        prog = progress_repo.get_lesson_progress(conn, lesson_id, user_id=actor.user_id)
        prog["saved_code"] = payload.code
        if prog["status"] == "not_started":
            prog["status"] = "in_progress"
        progress_repo.upsert_lesson_progress(conn, prog, user_id=actor.user_id)

    return {"ok": True, "lesson_id": lesson_id, "status": prog["status"]}


@router.post("/{lesson_id}/run")
async def run_lesson(
    lesson_id: str,
    payload: CodePayload,
    request: Request,
    actor: rbac_service.Actor = Depends(require_permission("sandbox:execute:self")),
) -> dict[str, Any]:
    _, get_lesson_by_id, _ = get_curriculum_fns()
    found = get_lesson_by_id(lesson_id)
    if found is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found")
    _, lesson = found

    try:
        if lesson.lesson_type == "sql":
            assert lesson.sql_setup is not None
            exec_res = await asyncio.to_thread(
                sql_runner.run_sql_lesson, payload.code, lesson.sql_setup
            )
            sql_result = exec_res["sql_result"]
            event_type = "CODE_RUN_SQL"
        else:
            executor = get_sandbox_executor()
            exec_res = await executor.run_python_lesson(payload.code, lesson.test_code)
            sql_result = None
            event_type = "SANDBOX_BLOCKED" if exec_res.get("sandbox_blocked") else "CODE_RUN_PYTHON"
    except SandboxBusyError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
            headers={"Retry-After": "2"},
        ) from exc

    client_ip = security.get_client_ip(request)
    db.init_db()
    with db.get_connection() as conn:
        prog = progress_repo.get_lesson_progress(conn, lesson_id, user_id=actor.user_id)
        prog["saved_code"] = payload.code
        prog["attempts"] = int(prog["attempts"]) + 1
        if prog["status"] == "not_started":
            prog["status"] = "in_progress"

        gamification.record_activity_streak(conn, user_id=actor.user_id)

        xp_awarded = 0
        pure_brain_bonus = False
        clean_slate_cleared = False
        new_achievements: list[dict[str, Any]] = []

        if exec_res["passed"]:
            if prog["clean_slate_required"]:
                exec_res["stderr"] = (
                    f"{exec_res['stderr']}\n"
                    "Требуется режим «Чистый лист» (Clean Slate): сбросьте код и решите задачу самостоятельно."
                ).strip()
            else:
                was_completed = prog["status"] == "completed"
                multiplier, is_pure_brain = gamification.compute_xp_multiplier(
                    lesson, prog["unlocked_hint_levels"], prog["solution_unlocked"]
                )
                potential_xp = round(lesson.xp * multiplier)
                delta = max(0, potential_xp - int(prog["best_xp"]))

                if delta > 0:
                    gamification.award_xp(conn, delta, user_id=actor.user_id)
                    prog["best_xp"] = potential_xp
                    xp_awarded = delta

                if not was_completed:
                    prog["status"] = "completed"
                    prog["completed_at"] = db.utc_now_iso()
                    if is_pure_brain:
                        pure_brain_bonus = True
                        gamification.increment_pure_brain(conn, user_id=actor.user_id)
                    if prog["solution_unlocked"]:
                        clean_slate_cleared = True
                    gamification.schedule_initial_review(
                        conn, lesson_id, days=1, only_if_missing=True, user_id=actor.user_id
                    )

        progress_repo.upsert_lesson_progress(conn, prog, user_id=actor.user_id)
        new_achievements = gamification.evaluate_and_unlock_achievements(
            conn, user_id=actor.user_id
        )
        audit.append_audit_event(
            conn,
            event_type=event_type,
            client_ip=client_ip,
            target_id=lesson_id,
            payload_bytes=payload.code.encode("utf-8"),
            actor_user_id=actor.user_id,
            actor_role=actor.primary_role,
            details={
                "passed": bool(exec_res["passed"]),
                "xp_awarded": xp_awarded,
                "execution_ms": exec_res["execution_ms"],
            },
        )
        profile = gamification.build_profile_payload(conn, user_id=actor.user_id)

    can_unlock_solution = prog["status"] == "completed" or prog["attempts"] >= 3
    explanations = (
        []
        if exec_res["passed"]
        else error_explainer.explain_pytest_failure(
            tests=exec_res["tests"],
            stderr=exec_res["stderr"],
            stdout=exec_res["stdout"],
            student_code=payload.code,
            lesson_type=lesson.lesson_type,
            sql_diff_hint=sql_result.get("diff_hint") if isinstance(sql_result, dict) else None,
        )
    )
    return {
        "passed": exec_res["passed"],
        "execution_ms": exec_res["execution_ms"],
        "stdout": exec_res["stdout"],
        "stderr": exec_res["stderr"],
        "tests": exec_res["tests"],
        "error_explanations": explanations,
        "sql_result": sql_result,
        "xp_awarded": xp_awarded,
        "pure_brain_bonus": pure_brain_bonus,
        "new_achievements": new_achievements,
        "can_unlock_solution": can_unlock_solution,
        "clean_slate_cleared": clean_slate_cleared,
        "profile": profile,
    }


@router.post("/{lesson_id}/hint")
def unlock_hint(
    lesson_id: str,
    payload: HintPayload,
    actor: rbac_service.Actor = Depends(require_permission("progress:write:self")),
) -> dict[str, Any]:
    _, get_lesson_by_id, _ = get_curriculum_fns()
    found = get_lesson_by_id(lesson_id)
    if found is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found")
    _, lesson = found

    valid_levels = {h.level for h in lesson.hints}
    if payload.level not in valid_levels:
        raise HTTPException(status_code=400, detail=f"Invalid hint level {payload.level}")

    db.init_db()
    with db.get_connection() as conn:
        prog = progress_repo.get_lesson_progress(conn, lesson_id, user_id=actor.user_id)
        levels = set(prog["unlocked_hint_levels"])
        levels.add(payload.level)
        prog["unlocked_hint_levels"] = sorted(levels)
        if prog["status"] == "not_started":
            prog["status"] = "in_progress"
        progress_repo.upsert_lesson_progress(conn, prog, user_id=actor.user_id)

    unlocked_hints = [
        h.model_dump() for h in lesson.hints if h.level in prog["unlocked_hint_levels"]
    ]
    multiplier, _ = gamification.compute_xp_multiplier(
        lesson, prog["unlocked_hint_levels"], prog["solution_unlocked"]
    )
    return {
        "unlocked_hints": unlocked_hints,
        "max_xp_multiplier": multiplier,
    }


@router.post("/{lesson_id}/solution")
def unlock_solution(
    lesson_id: str,
    actor: rbac_service.Actor = Depends(require_permission("progress:write:self")),
) -> dict[str, Any]:
    _, get_lesson_by_id, _ = get_curriculum_fns()
    found = get_lesson_by_id(lesson_id)
    if found is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found")
    _, lesson = found

    db.init_db()
    with db.get_connection() as conn:
        prog = progress_repo.get_lesson_progress(conn, lesson_id, user_id=actor.user_id)
        can_unlock = (
            prog["status"] == "completed"
            or prog["attempts"] >= 3
            or prog["solution_unlocked"]
        )
        if not can_unlock:
            raise HTTPException(
                status_code=403,
                detail="Эталон откроется после 3 попыток запуска или успешного прохождения урока.",
            )

        if prog["status"] != "completed":
            prog["solution_unlocked"] = True
            prog["clean_slate_required"] = True
            progress_repo.upsert_lesson_progress(conn, prog, user_id=actor.user_id)
            gamification.schedule_initial_review(
                conn, lesson_id, days=1, only_if_missing=False, user_id=actor.user_id
            )
            msg = (
                "Эталон открыт! Режим «Чистый лист» активирован: изучите решение, "
                "нажмите «Чистый лист» и воспроизведите по памяти. Повтор назначен на +1 день."
            )
        else:
            msg = "Урок уже пройден — эталон доступен для сравнения."

    return {
        "reference_solution": lesson.reference_solution,
        "clean_slate_required": prog["clean_slate_required"],
        "message": msg,
    }


@router.post("/{lesson_id}/reset-clean-slate")
def reset_clean_slate(
    lesson_id: str,
    actor: rbac_service.Actor = Depends(require_permission("progress:write:self")),
) -> dict[str, Any]:
    _, get_lesson_by_id, _ = get_curriculum_fns()
    found = get_lesson_by_id(lesson_id)
    if found is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found")
    _, lesson = found

    db.init_db()
    with db.get_connection() as conn:
        prog = progress_repo.get_lesson_progress(conn, lesson_id, user_id=actor.user_id)
        prog["saved_code"] = lesson.starter_code
        prog["clean_slate_required"] = False
        if prog["status"] == "not_started":
            prog["status"] = "in_progress"
        progress_repo.upsert_lesson_progress(conn, prog, user_id=actor.user_id)

    return {
        "saved_code": lesson.starter_code,
        "clean_slate_required": False,
        "message": "Редактор очищен. Напишите решение самостоятельно без подглядывания!",
    }


@router.post("/{lesson_id}/notebook")
def save_notebook_entry(
    lesson_id: str,
    payload: NotebookPayload,
    actor: rbac_service.Actor = Depends(require_permission("notebook:manage:self")),
) -> dict[str, Any]:
    _, get_lesson_by_id, _ = get_curriculum_fns()
    if get_lesson_by_id(lesson_id) is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found")

    db.init_db()
    with db.get_connection() as conn:
        existing = progress_repo.get_notebook_entry(conn, lesson_id, user_id=actor.user_id)
        xp_awarded = 0
        total_entry_xp = int(existing["xp_awarded"])

        if payload.completed and total_entry_xp == 0:
            xp_awarded = gamification.NOTEBOOK_XP
            total_entry_xp = gamification.NOTEBOOK_XP
            gamification.award_xp(conn, xp_awarded, user_id=actor.user_id)
            gamification.record_activity_streak(conn, user_id=actor.user_id)

        progress_repo.upsert_notebook_entry(
            conn,
            lesson_id=lesson_id,
            completed=payload.completed,
            notebook_page=payload.notebook_page,
            personal_summary=payload.personal_summary,
            xp_awarded=total_entry_xp,
            user_id=actor.user_id,
        )
        gamification.evaluate_and_unlock_achievements(conn, user_id=actor.user_id)
        profile = gamification.build_profile_payload(conn, user_id=actor.user_id)

    return {
        "notebook_entry": {
            "completed": payload.completed,
            "notebook_page": payload.notebook_page,
            "personal_summary": payload.personal_summary,
        },
        "xp_awarded": xp_awarded,
        "profile": profile,
    }
