from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List

from app.memory.sqlite import SQLiteClient


@dataclass(frozen=True)
class MemoryRepository:
    """Persist and load conversation history."""

    client: SQLiteClient

    def ensure_conversation(self, conversation_id: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self.client.connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO conversations(conversation_id, created_at) VALUES(?, ?)",
                (conversation_id, now),
            )
            conn.commit()

    def add_message(self, conversation_id: str, role: str, content: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self.client.connect() as conn:
            conn.execute(
                "INSERT INTO messages(conversation_id, role, content, created_at) VALUES(?, ?, ?, ?)",
                (conversation_id, role, content, now),
            )
            conn.commit()

    def get_recent_messages(self, conversation_id: str, limit: int = 20) -> List[Dict[str, str]]:
        with self.client.connect() as conn:
            cur = conn.execute(
                "SELECT role, content, created_at FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT ?",
                (conversation_id, limit),
            )
            rows = cur.fetchall()

        # return in chronological order
        rows = list(reversed(rows))
        return [{"role": r["role"], "content": r["content"], "created_at": r["created_at"]} for r in rows]
