import sqlite3
from pathlib import Path
from typing import Any

class ConversationStore:
    """Local SQLite conversation history; credentials are never stored here."""
    def __init__(self, db_path: str):
        self.db_path = db_path
        if db_path != ":memory:":
            Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.db_path, check_same_thread=False)
        db.row_factory = sqlite3.Row
        return db

    def _initialize(self) -> None:
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            db.execute("""CREATE INDEX IF NOT EXISTS idx_messages_conversation
                ON messages(conversation_id, id)""")

    def add_message(self, conversation_id: str, role: str, content: str) -> None:
        if role not in {"user", "assistant"}:
            raise ValueError("Unsupported message role")
        with self._connect() as db:
            db.execute("INSERT INTO messages(conversation_id, role, content) VALUES (?, ?, ?)",
                       (conversation_id, role, content))

    def get_messages(self, conversation_id: str, limit: int = 100) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("""SELECT role, content, created_at FROM messages
                WHERE conversation_id = ? ORDER BY id DESC LIMIT ?""",
                (conversation_id, max(1, min(limit, 500)))).fetchall()
        return [dict(row) for row in reversed(rows)]
