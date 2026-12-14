-- 0003: Multi-user isolated progress tables + lossless backfill from legacy single-user tables
CREATE TABLE IF NOT EXISTS user_profiles (
    user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    xp INTEGER NOT NULL DEFAULT 0,
    streak_days INTEGER NOT NULL DEFAULT 0,
    last_activity_date TEXT,
    pure_brain_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS user_lesson_progress (
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    lesson_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'not_started',
    saved_code TEXT,
    attempts INTEGER NOT NULL DEFAULT 0,
    best_xp INTEGER NOT NULL DEFAULT 0,
    unlocked_hint_levels TEXT NOT NULL DEFAULT '[]',
    solution_unlocked INTEGER NOT NULL DEFAULT 0,
    clean_slate_required INTEGER NOT NULL DEFAULT 0,
    completed_at TEXT,
    updated_at TEXT,
    PRIMARY KEY (user_id, lesson_id)
);

CREATE TABLE IF NOT EXISTS user_notebook_entries (
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    lesson_id TEXT NOT NULL,
    completed INTEGER NOT NULL DEFAULT 0,
    notebook_page TEXT NOT NULL DEFAULT '',
    personal_summary TEXT NOT NULL DEFAULT '',
    xp_awarded INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT,
    PRIMARY KEY (user_id, lesson_id)
);

CREATE TABLE IF NOT EXISTS user_reviews (
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    lesson_id TEXT NOT NULL,
    due_at TEXT NOT NULL,
    interval_days INTEGER NOT NULL DEFAULT 1,
    ease_factor REAL NOT NULL DEFAULT 2.5,
    reps INTEGER NOT NULL DEFAULT 0,
    last_reviewed_at TEXT,
    PRIMARY KEY (user_id, lesson_id)
);

CREATE TABLE IF NOT EXISTS user_boss_progress (
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    boss_id TEXT NOT NULL,
    completed INTEGER NOT NULL DEFAULT 0,
    xp_awarded INTEGER NOT NULL DEFAULT 0,
    completed_at TEXT,
    PRIMARY KEY (user_id, boss_id)
);

CREATE TABLE IF NOT EXISTS user_achievements (
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    id TEXT NOT NULL,
    unlocked_at TEXT NOT NULL,
    PRIMARY KEY (user_id, id)
);

CREATE TABLE IF NOT EXISTS user_ai_settings (
    user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    mode TEXT NOT NULL DEFAULT 'mock',
    gemini_api_key TEXT NOT NULL DEFAULT '',
    gemini_model TEXT NOT NULL DEFAULT 'gemini-2.5-flash',
    local_base_url TEXT NOT NULL DEFAULT 'http://localhost:8080/v1',
    local_model TEXT NOT NULL DEFAULT 'Qwen4-35B-A3B-GGUF'
);

-- Backfill legacy single-user rows into local-owner inside the same migration transaction
INSERT OR IGNORE INTO user_profiles (user_id, xp, streak_days, last_activity_date, pure_brain_count)
SELECT 'local-owner', xp, streak_days, last_activity_date, pure_brain_count FROM profile WHERE id = 1;

INSERT OR IGNORE INTO user_profiles (user_id, xp, streak_days, last_activity_date, pure_brain_count)
VALUES ('local-owner', 0, 0, NULL, 0);

INSERT OR IGNORE INTO user_lesson_progress (
    user_id, lesson_id, status, saved_code, attempts, best_xp,
    unlocked_hint_levels, solution_unlocked, clean_slate_required, completed_at, updated_at
)
SELECT
    'local-owner', lesson_id, status, saved_code, attempts, best_xp,
    unlocked_hint_levels, solution_unlocked, clean_slate_required, completed_at, updated_at
FROM lesson_progress;

INSERT OR IGNORE INTO user_notebook_entries (
    user_id, lesson_id, completed, notebook_page, personal_summary, xp_awarded, updated_at
)
SELECT
    'local-owner', lesson_id, completed, notebook_page, personal_summary, xp_awarded, updated_at
FROM notebook_entries;

INSERT OR IGNORE INTO user_reviews (
    user_id, lesson_id, due_at, interval_days, ease_factor, reps, last_reviewed_at
)
SELECT
    'local-owner', lesson_id, due_at, interval_days, ease_factor, reps, last_reviewed_at
FROM reviews;

INSERT OR IGNORE INTO user_boss_progress (user_id, boss_id, completed, xp_awarded, completed_at)
SELECT 'local-owner', boss_id, completed, xp_awarded, completed_at FROM boss_progress;

INSERT OR IGNORE INTO user_achievements (user_id, id, unlocked_at)
SELECT 'local-owner', id, unlocked_at FROM achievements;

INSERT OR IGNORE INTO user_ai_settings (
    user_id, mode, gemini_api_key, gemini_model, local_base_url, local_model
)
SELECT
    'local-owner', mode, gemini_api_key, gemini_model, local_base_url, local_model
FROM ai_settings WHERE id = 1;

INSERT OR IGNORE INTO user_ai_settings (
    user_id, mode, gemini_api_key, gemini_model, local_base_url, local_model
)
VALUES ('local-owner', 'mock', '', 'gemini-2.5-flash', 'http://localhost:8080/v1', 'Qwen4-35B-A3B-GGUF');
