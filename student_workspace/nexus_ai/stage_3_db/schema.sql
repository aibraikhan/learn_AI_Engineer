-- NexusAI Stage 3 Database Schema (Starter Scaffold)
-- TODO: Add chats, messages, token_ledger tables, CHECK constraints, and indexes:
--   idx_messages_chat_id, idx_ledger_chat_id

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    plan TEXT NOT NULL DEFAULT 'free',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
