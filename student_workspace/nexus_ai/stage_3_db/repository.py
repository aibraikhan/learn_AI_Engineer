from __future__ import annotations

from pathlib import Path
import sqlite3


class NexusStorage:
    """Repository for NexusAI chat history and token billing."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self.conn.row_factory = sqlite3.Row

    def apply_schema(self, schema_path: str | Path) -> None:
        raise NotImplementedError("Apply schema.sql and enable PRAGMA foreign_keys = ON")

    def create_user(self, email: str, plan: str = "free") -> int:
        raise NotImplementedError

    def create_chat(self, user_id: int, title: str) -> int:
        raise NotImplementedError

    def record_turn(
        self,
        chat_id: int,
        user_text: str,
        assistant_text: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        cost_usd: float,
    ) -> dict:
        raise NotImplementedError("Must insert user msg, assistant msg, and ledger atomically")

    def get_user_usage_summary(self, user_id: int) -> dict:
        raise NotImplementedError

    def get_latest_message_per_chat(self, user_id: int) -> list[dict]:
        raise NotImplementedError("Use ROW_NUMBER() OVER (PARTITION BY chat_id ORDER BY id DESC)")
