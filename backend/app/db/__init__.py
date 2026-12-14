from __future__ import annotations

from ..repositories.ai_settings_repo import get_ai_settings_row, update_ai_settings_row
from ..repositories.progress_repo import (
    get_all_lesson_progress,
    get_all_notebook_entries,
    get_boss_progress_map,
    get_lesson_progress,
    get_notebook_entry,
    get_profile_row,
    mark_boss_completed_if_new,
    upsert_lesson_progress,
    upsert_notebook_entry,
)
from .engine import (
    BACKEND_DIR,
    DEFAULT_DB_PATH,
    DEFAULT_OWNER_ID,
    get_connection,
    get_db_path,
    today_utc_str,
    utc_now_iso,
)
from .migrator import apply_migrations, init_db, list_applied_migrations

__all__ = [
    "BACKEND_DIR",
    "DEFAULT_DB_PATH",
    "DEFAULT_OWNER_ID",
    "apply_migrations",
    "get_ai_settings_row",
    "get_all_lesson_progress",
    "get_all_notebook_entries",
    "get_boss_progress_map",
    "get_connection",
    "get_db_path",
    "get_lesson_progress",
    "get_notebook_entry",
    "get_profile_row",
    "init_db",
    "list_applied_migrations",
    "mark_boss_completed_if_new",
    "today_utc_str",
    "update_ai_settings_row",
    "upsert_lesson_progress",
    "upsert_notebook_entry",
    "utc_now_iso",
]
