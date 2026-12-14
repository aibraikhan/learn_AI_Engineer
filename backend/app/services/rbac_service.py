from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from ..db.engine import DEFAULT_OWNER_ID
from ..repositories import users_repo

DEMO_LESSON_ID = "m1-l1-variables-types-conversion"


@dataclass(frozen=True)
class Actor:
    user_id: str
    email: str
    display_name: str
    roles: tuple[str, ...]
    permissions: frozenset[str]
    cohort_student_ids: frozenset[str]
    is_local_bypass: bool = False

    @property
    def primary_role(self) -> str:
        for preferred in ("admin", "mentor", "content_author", "student", "guest"):
            if preferred in self.roles:
                return preferred
        return self.roles[0] if self.roles else "guest"


def load_actor(
    conn: sqlite3.Connection,
    user_id: str,
    *,
    is_local_bypass: bool = False,
) -> Actor | None:
    user = users_repo.get_user_by_id(conn, user_id)
    if user is None or not bool(user["is_active"]):
        return None
    roles = users_repo.get_user_roles(conn, user_id)
    permissions = users_repo.get_user_permissions(conn, user_id)
    cohort_students = users_repo.get_mentor_student_ids(conn, user_id)
    return Actor(
        user_id=str(user["id"]),
        email=str(user["email"]),
        display_name=str(user["display_name"]),
        roles=roles,
        permissions=permissions,
        cohort_student_ids=cohort_students,
        is_local_bypass=is_local_bypass,
    )


def load_local_owner(conn: sqlite3.Connection) -> Actor:
    actor = load_actor(conn, DEFAULT_OWNER_ID, is_local_bypass=True)
    if actor is None:
        raise RuntimeError("Default local-owner account missing; ensure DB migrations ran.")
    return actor


def has_permission(actor: Actor, permission_code: str) -> bool:
    return permission_code in actor.permissions


def can_read_lesson(actor: Actor, lesson_id: str) -> bool:
    if has_permission(actor, "lesson:read:content"):
        return True
    return lesson_id == DEMO_LESSON_ID and has_permission(actor, "curriculum:read:public")


def can_access_user_progress(actor: Actor, target_user_id: str) -> bool:
    if target_user_id == actor.user_id:
        return True
    if has_permission(actor, "users:manage"):
        return True
    return (
        has_permission(actor, "progress:read:cohort")
        and target_user_id in actor.cohort_student_ids
    )


def can_review_boss(actor: Actor, target_user_id: str) -> bool:
    if has_permission(actor, "users:manage"):
        return True
    return (
        has_permission(actor, "boss:review:cohort")
        and target_user_id in actor.cohort_student_ids
    )
