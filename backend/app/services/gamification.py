from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta, timezone
from typing import Any, Literal

from curriculum import get_all_modules
from curriculum.schema import LessonSpec

from ..db.engine import DEFAULT_OWNER_ID, today_utc_str, utc_now_iso
from ..repositories import ai_settings_repo, progress_repo

RANKS: list[tuple[str, str, int]] = [
    ("L0", "Python Apprentice", 0),
    ("L1", "Junior: Python Foundations", 500),
    ("L2", "Junior: CS, DSA & Testing", 1300),
    ("L3", "Strong Junior: Core & Async", 2300),
    ("L4", "Strong Junior: SQL & FastAPI", 3500),
    ("L5", "Middle: Infra, Queues & K8s", 4800),
    ("L6", "Middle: LLM & Hybrid RAG", 6200),
    ("L7", "Middle: Agents, MCP & LLMOps", 7700),
    ("L8", "Senior: Open-Weights & LoRA", 9200),
    ("L9", "Senior AI Engineer 2027", 10800),
]

ACHIEVEMENT_DEFS: list[tuple[str, str, str]] = [
    ("first_blood", "Первый шаг", "Пройти первый практический урок"),
    ("pure_brain_5", "Pure Brain x5", "Пройти 5 уроков без подсказок и подглядывания (x1.5)"),
    ("notebook_keeper", "Бумажный Архитектор", "Занести 5 конспектов в бумажную тетрадь"),
    ("boss_slayer", "Убийца Босса", "Пройти первый Boss Stage проекта NexusAI"),
    ("streak_3", "Серия 3 дня", "Учиться 3 дня подряд"),
    ("foundations_graduate", "Фундамент заложен", "Завершить все уроки вводных модулей M1 и M2"),
    ("sql_master", "SQL & Data Мастер", "Завершить все уроки SQL-модуля M7"),
    ("ai_engineer_2027", "AI Engineer 2027", "Достичь финального ранга L9"),
]

FSRS_INTERVALS = [1, 3, 7, 21]
NOTEBOOK_XP = 15
REVIEW_XP = 25


def compute_rank(xp: int) -> dict[str, Any]:
    current_idx = 0
    for idx, (_, _, threshold) in enumerate(RANKS):
        if xp >= threshold:
            current_idx = idx
    rank_code, rank_title, current_min = RANKS[current_idx]

    if current_idx + 1 < len(RANKS):
        next_code, next_title, next_xp = RANKS[current_idx + 1]
        next_rank_title = f"{next_code} {next_title}"
        span = max(1, next_xp - current_min)
        progress_pct = min(100, max(0, int((xp - current_min) * 100 / span)))
    else:
        next_rank_title = "Max Rank Achieved"
        next_xp = RANKS[-1][2]
        progress_pct = 100

    return {
        "rank_code": rank_code,
        "rank_title": rank_title,
        "next_rank_title": next_rank_title,
        "next_rank_xp": next_xp,
        "progress_pct": progress_pct,
    }


def compute_xp_multiplier(
    lesson: LessonSpec,
    unlocked_hint_levels: list[int],
    solution_unlocked: bool,
) -> tuple[float, bool]:
    """Return (multiplier, is_pure_brain)."""
    if solution_unlocked:
        return 0.5, False
    if not unlocked_hint_levels:
        return 1.5, True

    penalty_by_level = {h.level: h.penalty_pct for h in lesson.hints}
    default_penalties = {1: 15, 2: 30, 3: 50}
    max_penalty = max(
        penalty_by_level.get(lvl, default_penalties.get(lvl, 50))
        for lvl in unlocked_hint_levels
    )
    multiplier = max(0.1, round(1.0 - (max_penalty / 100.0), 2))
    return multiplier, False


def record_activity_streak(
    conn: sqlite3.Connection,
    user_id: str = DEFAULT_OWNER_ID,
) -> int:
    profile = progress_repo.get_profile_row(conn, user_id=user_id)
    today_str = today_utc_str()
    today_date = date.fromisoformat(today_str)
    last_str = profile.get("last_activity_date")
    streak = int(profile.get("streak_days") or 0)

    if last_str is None:
        streak = 1
    elif last_str == today_str:
        streak = max(1, streak)
    else:
        last_date = date.fromisoformat(last_str)
        if today_date - last_date == timedelta(days=1):
            streak += 1
        elif today_date > last_date:
            streak = 1

    conn.execute(
        "UPDATE user_profiles SET streak_days = ?, last_activity_date = ? WHERE user_id = ?",
        (streak, today_str, user_id),
    )
    return streak


def award_xp(
    conn: sqlite3.Connection,
    delta_xp: int,
    user_id: str = DEFAULT_OWNER_ID,
) -> int:
    progress_repo.get_profile_row(conn, user_id=user_id)
    if delta_xp > 0:
        conn.execute(
            "UPDATE user_profiles SET xp = xp + ? WHERE user_id = ?",
            (delta_xp, user_id),
        )
    row = conn.execute(
        "SELECT xp FROM user_profiles WHERE user_id = ?", (user_id,)
    ).fetchone()
    return int(row["xp"]) if row else 0


def increment_pure_brain(
    conn: sqlite3.Connection,
    user_id: str = DEFAULT_OWNER_ID,
) -> None:
    progress_repo.get_profile_row(conn, user_id=user_id)
    conn.execute(
        "UPDATE user_profiles SET pure_brain_count = pure_brain_count + 1 WHERE user_id = ?",
        (user_id,),
    )


def schedule_initial_review(
    conn: sqlite3.Connection,
    lesson_id: str,
    days: int = 1,
    only_if_missing: bool = True,
    user_id: str = DEFAULT_OWNER_ID,
) -> None:
    if only_if_missing:
        existing = conn.execute(
            "SELECT lesson_id FROM user_reviews WHERE user_id = ? AND lesson_id = ?",
            (user_id, lesson_id),
        ).fetchone()
        if existing is not None:
            return

    due_at = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
    conn.execute(
        """
        INSERT INTO user_reviews (user_id, lesson_id, due_at, interval_days, ease_factor, reps, last_reviewed_at)
        VALUES (?, ?, ?, ?, 2.5, 1, NULL)
        ON CONFLICT(user_id, lesson_id) DO UPDATE SET
            due_at = excluded.due_at,
            interval_days = excluded.interval_days
        """,
        (user_id, lesson_id, due_at, days),
    )


def apply_fsrs_rating(
    conn: sqlite3.Connection,
    lesson_id: str,
    rating: Literal["again", "hard", "good", "easy"],
    user_id: str = DEFAULT_OWNER_ID,
) -> dict[str, Any]:
    row = conn.execute(
        "SELECT * FROM user_reviews WHERE user_id = ? AND lesson_id = ?",
        (user_id, lesson_id),
    ).fetchone()
    now = datetime.now(timezone.utc)

    if row is None:
        current_interval = 1
        ease = 2.5
        reps = 0
    else:
        current_interval = int(row["interval_days"])
        ease = float(row["ease_factor"])
        reps = int(row["reps"])

    if rating == "again":
        next_interval = 1
        ease = max(1.3, round(ease - 0.2, 2))
        reps = 0
    elif rating == "hard":
        next_interval = max(1, current_interval)
        ease = max(1.3, round(ease - 0.1, 2))
        reps += 1
    elif rating == "good":
        if current_interval < FSRS_INTERVALS[-1]:
            higher = [d for d in FSRS_INTERVALS if d > current_interval]
            next_interval = higher[0] if higher else FSRS_INTERVALS[-1]
        else:
            next_interval = min(60, max(21, round(current_interval * ease)))
        reps += 1
    else:  # easy
        if current_interval < FSRS_INTERVALS[-1]:
            higher = [d for d in FSRS_INTERVALS if d > current_interval]
            next_interval = higher[1] if len(higher) > 1 else FSRS_INTERVALS[-1]
        else:
            next_interval = min(90, max(21, round(current_interval * ease * 1.2)))
        ease = min(3.0, round(ease + 0.15, 2))
        reps += 1

    due_at = (now + timedelta(days=next_interval)).isoformat()
    conn.execute(
        """
        INSERT INTO user_reviews (user_id, lesson_id, due_at, interval_days, ease_factor, reps, last_reviewed_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id, lesson_id) DO UPDATE SET
            due_at = excluded.due_at,
            interval_days = excluded.interval_days,
            ease_factor = excluded.ease_factor,
            reps = excluded.reps,
            last_reviewed_at = excluded.last_reviewed_at
        """,
        (user_id, lesson_id, due_at, next_interval, ease, reps, now.isoformat()),
    )
    return {
        "lesson_id": lesson_id,
        "due_at": due_at,
        "interval_days": next_interval,
        "ease_factor": ease,
        "reps": reps,
    }


def evaluate_and_unlock_achievements(
    conn: sqlite3.Connection,
    user_id: str = DEFAULT_OWNER_ID,
) -> list[dict[str, Any]]:
    """Unlock any newly satisfied achievements for user_id and return them."""
    modules = get_all_modules()
    active_lesson_ids = {l.id for m in modules for l in m.lessons}
    active_boss_ids = {m.boss.id for m in modules}

    progress_map = progress_repo.get_all_lesson_progress(conn, user_id=user_id)
    notebook_map = progress_repo.get_all_notebook_entries(conn, user_id=user_id)
    boss_map = progress_repo.get_boss_progress_map(conn, user_id=user_id)
    profile_row = progress_repo.get_profile_row(conn, user_id=user_id)

    completed_lessons = sum(
        1
        for lid, p in progress_map.items()
        if lid in active_lesson_ids and p["status"] == "completed"
    )
    notebooks_logged = sum(
        1
        for lid, n in notebook_map.items()
        if lid in active_lesson_ids and n["completed"]
    )
    bosses_completed = sum(
        1
        for bid, done in boss_map.items()
        if bid in active_boss_ids and done
    )
    pure_brain_count = int(profile_row["pure_brain_count"])
    streak_days = int(profile_row["streak_days"])
    rank_info = compute_rank(int(profile_row["xp"]))

    m1_mod = next((m for m in modules if m.code == "M1" or m.id == "m1-python-functions-lists"), None)
    m2_mod = next((m for m in modules if m.code == "M2" or m.id == "m2-python-dicts-files-oop"), None)
    foundations_done = (
        bool(m1_mod)
        and bool(m2_mod)
        and all(progress_map.get(l.id, {}).get("status") == "completed" for l in m1_mod.lessons)
        and all(progress_map.get(l.id, {}).get("status") == "completed" for l in m2_mod.lessons)
    )

    sql_mod = (
        next((m for m in modules if m.id == "m7-sql-postgres"), None)
        or next(
            (m for m in modules if sum(1 for l in m.lessons if l.lesson_type == "sql") >= 3),
            None,
        )
        or next(
            (m for m in modules if any(l.lesson_type == "sql" for l in m.lessons)),
            None,
        )
    )
    sql_all_done = bool(sql_mod) and all(
        progress_map.get(l.id, {}).get("status") == "completed" for l in sql_mod.lessons
    )

    conditions = {
        "first_blood": completed_lessons >= 1,
        "pure_brain_5": pure_brain_count >= 5,
        "notebook_keeper": notebooks_logged >= 5,
        "boss_slayer": bosses_completed >= 1,
        "streak_3": streak_days >= 3,
        "foundations_graduate": foundations_done,
        "sql_master": sql_all_done,
        "ai_engineer_2027": rank_info["rank_code"] == RANKS[-1][0],
    }

    existing = {
        row["id"]
        for row in conn.execute(
            "SELECT id FROM user_achievements WHERE user_id = ?", (user_id,)
        ).fetchall()
    }
    newly_unlocked: list[dict[str, Any]] = []
    now_iso = utc_now_iso()

    for ach_id, title, description in ACHIEVEMENT_DEFS:
        if conditions.get(ach_id) and ach_id not in existing:
            conn.execute(
                "INSERT OR IGNORE INTO user_achievements (user_id, id, unlocked_at) VALUES (?, ?, ?)",
                (user_id, ach_id, now_iso),
            )
            newly_unlocked.append(
                {
                    "id": ach_id,
                    "title": title,
                    "description": description,
                    "unlocked": True,
                }
            )

    return newly_unlocked


def build_profile_payload(
    conn: sqlite3.Connection,
    user_id: str = DEFAULT_OWNER_ID,
) -> dict[str, Any]:
    modules = get_all_modules()
    active_lesson_ids = {l.id for m in modules for l in m.lessons}
    active_boss_ids = {m.boss.id for m in modules}

    total_lessons = sum(len(m.lessons) for m in modules)
    total_bosses = len(modules)
    total_notebooks = total_lessons

    profile_row = progress_repo.get_profile_row(conn, user_id=user_id)
    progress_map = progress_repo.get_all_lesson_progress(conn, user_id=user_id)
    notebook_map = progress_repo.get_all_notebook_entries(conn, user_id=user_id)
    boss_map = progress_repo.get_boss_progress_map(conn, user_id=user_id)
    ai_settings = ai_settings_repo.get_ai_settings_row(conn, user_id=user_id)

    lessons_completed = sum(
        1
        for lid, p in progress_map.items()
        if lid in active_lesson_ids and p["status"] == "completed"
    )
    bosses_completed = sum(
        1
        for bid, done in boss_map.items()
        if bid in active_boss_ids and done
    )
    notebooks_logged = sum(
        1
        for lid, n in notebook_map.items()
        if lid in active_lesson_ids and n["completed"]
    )

    xp = int(profile_row["xp"])
    rank = compute_rank(xp)

    unlocked_ids = {
        row["id"]
        for row in conn.execute(
            "SELECT id FROM user_achievements WHERE user_id = ?", (user_id,)
        ).fetchall()
    }
    achievements = [
        {
            "id": ach_id,
            "title": title,
            "description": desc,
            "unlocked": ach_id in unlocked_ids,
        }
        for ach_id, title, desc in ACHIEVEMENT_DEFS
    ]

    return {
        "xp": xp,
        **rank,
        "streak_days": int(profile_row["streak_days"]),
        "lessons_completed": lessons_completed,
        "total_lessons": total_lessons,
        "bosses_completed": bosses_completed,
        "total_bosses": total_bosses,
        "notebooks_logged": notebooks_logged,
        "total_notebooks": total_notebooks,
        "pure_brain_count": int(profile_row["pure_brain_count"]),
        "ai_mode": ai_settings["mode"],
        "achievements": achievements,
    }
