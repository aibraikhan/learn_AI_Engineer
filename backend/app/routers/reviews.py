from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from .. import db
from ..core.deps import build_reviews_lists, get_curriculum_fns, require_permission
from ..schemas import ReviewCompletePayload
from ..services import gamification, rbac_service

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


@router.get("")
def get_reviews(
    actor: rbac_service.Actor = Depends(require_permission("progress:write:self")),
) -> dict[str, Any]:
    db.init_db()
    with db.get_connection() as conn:
        due_reviews, upcoming_reviews = build_reviews_lists(conn, user_id=actor.user_id)
    return {
        "due_reviews": due_reviews,
        "upcoming_reviews": upcoming_reviews,
        "total_due": len(due_reviews),
    }


@router.post("/{lesson_id}/complete")
def complete_review(
    lesson_id: str,
    payload: ReviewCompletePayload,
    actor: rbac_service.Actor = Depends(require_permission("progress:write:self")),
) -> dict[str, Any]:
    _, get_lesson_by_id, _ = get_curriculum_fns()
    if get_lesson_by_id(lesson_id) is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found")

    db.init_db()
    with db.get_connection() as conn:
        review = gamification.apply_fsrs_rating(
            conn, lesson_id, payload.rating, user_id=actor.user_id
        )
        gamification.award_xp(conn, gamification.REVIEW_XP, user_id=actor.user_id)
        gamification.record_activity_streak(conn, user_id=actor.user_id)
        gamification.evaluate_and_unlock_achievements(conn, user_id=actor.user_id)
        profile = gamification.build_profile_payload(conn, user_id=actor.user_id)

    return {
        "review": review,
        "xp_awarded": gamification.REVIEW_XP,
        "profile": profile,
    }
