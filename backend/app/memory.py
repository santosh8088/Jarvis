import json
import math
import re
import sqlite3
from pathlib import Path
from typing import Any


_SECRET_PATTERNS = (
    re.compile(r"(?i)\b(password|passwd|api[_ -]?key|access[_ -]?token|secret)\b\s*[:=]\s*\S+"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b"),
)


def is_safe_memory(value: str) -> bool:
    text = value.strip()
    return bool(text) and not any(pattern.search(text) for pattern in _SECRET_PATTERNS)


class ConversationStore:
    """Local SQLite conversation history and user-approved/useful long-term memories."""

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
            db.execute("""CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                content TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'user',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(category, content)
            )""")
            db.execute("""CREATE INDEX IF NOT EXISTS idx_memories_category
                ON memories(category, updated_at)""")
            db.execute("""CREATE TABLE IF NOT EXISTS memory_embeddings (
                memory_id INTEGER PRIMARY KEY REFERENCES memories(id) ON DELETE CASCADE,
                model TEXT NOT NULL,
                vector_json TEXT NOT NULL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")

    def add_message(self, conversation_id: str, role: str, content: str) -> None:
        if role not in {"user", "assistant"}:
            raise ValueError("Unsupported message role")
        with self._connect() as db:
            db.execute(
                "INSERT INTO messages(conversation_id, role, content) VALUES (?, ?, ?)",
                (conversation_id, role, content),
            )

    def get_messages(self, conversation_id: str, limit: int = 100) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute(
                """SELECT role, content, created_at FROM messages
                   WHERE conversation_id = ? ORDER BY id DESC LIMIT ?""",
                (conversation_id, max(1, min(limit, 500))),
            ).fetchall()
        return [dict(row) for row in reversed(rows)]

    def add_memory(self, category: str, content: str, source: str = "user") -> dict[str, Any]:
        category = category.strip().lower()
        content = content.strip()
        if not category or len(category) > 40:
            raise ValueError("Category must contain 1-40 characters")
        if not content or len(content) > 2000:
            raise ValueError("Memory content must contain 1-2000 characters")
        if not is_safe_memory(content):
            raise ValueError("Memory appears to contain a credential and was rejected")
        with self._connect() as db:
            db.execute(
                """INSERT INTO memories(category, content, source) VALUES (?, ?, ?)
                   ON CONFLICT(category, content) DO UPDATE SET
                   source=excluded.source, updated_at=CURRENT_TIMESTAMP""",
                (category, content, source[:80]),
            )
            row = db.execute(
                "SELECT * FROM memories WHERE category = ? AND content = ?",
                (category, content),
            ).fetchone()
        return dict(row)

    def get_memory(self, memory_id: int) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM memories WHERE id = ?", (memory_id,)).fetchone()
        return dict(row) if row else None

    def list_memories(self, query: str | None = None, category: str | None = None,
                      limit: int = 100) -> list[dict[str, Any]]:
        sql = "SELECT * FROM memories WHERE 1=1"
        params: list[Any] = []
        if category:
            sql += " AND category = ?"
            params.append(category.strip().lower())
        if query and query.strip():
            sql += " AND content LIKE ?"
            params.append(f"%{query.strip()[:100]}%")
        sql += " ORDER BY updated_at DESC, id DESC LIMIT ?"
        params.append(max(1, min(limit, 500)))
        with self._connect() as db:
            rows = db.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def update_memory(self, memory_id: int, category: str, content: str) -> dict[str, Any] | None:
        category, content = category.strip().lower(), content.strip()
        if not category or len(category) > 40 or not content or len(content) > 2000:
            raise ValueError("Invalid memory category or content length")
        if not is_safe_memory(content):
            raise ValueError("Memory appears to contain a credential and was rejected")
        with self._connect() as db:
            db.execute("DELETE FROM memory_embeddings WHERE memory_id = ?", (memory_id,))
            db.execute(
                """UPDATE memories SET category = ?, content = ?,
                   updated_at = CURRENT_TIMESTAMP WHERE id = ?""",
                (category, content, memory_id),
            )
        return self.get_memory(memory_id)

    def delete_memory(self, memory_id: int) -> bool:
        with self._connect() as db:
            db.execute("DELETE FROM memory_embeddings WHERE memory_id = ?", (memory_id,))
            cursor = db.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        return cursor.rowcount > 0


    def save_embedding(self, memory_id: int, model: str, vector: list[float]) -> None:
        if not vector or len(vector) > 16384:
            return
        encoded = json.dumps([float(value) for value in vector])
        with self._connect() as db:
            db.execute(
                """INSERT INTO memory_embeddings(memory_id, model, vector_json)
                   VALUES (?, ?, ?)
                   ON CONFLICT(memory_id) DO UPDATE SET model=excluded.model,
                   vector_json=excluded.vector_json, updated_at=CURRENT_TIMESTAMP""",
                (memory_id, model, encoded),
            )

    def semantic_memories(
        self, vector: list[float], model: str, limit: int = 8, threshold: float = 0.35
    ) -> list[dict[str, Any]]:
        if not vector:
            return []
        with self._connect() as db:
            rows = db.execute(
                """SELECT m.*, e.vector_json FROM memories m
                   JOIN memory_embeddings e ON e.memory_id = m.id
                   WHERE e.model = ?""",
                (model,),
            ).fetchall()
        query_norm = math.sqrt(sum(value * value for value in vector))
        if query_norm == 0:
            return []
        ranked: list[tuple[float, dict[str, Any]]] = []
        for row in rows:
            item = dict(row)
            try:
                candidate = json.loads(item.pop("vector_json"))
                if len(candidate) != len(vector):
                    continue
                candidate_norm = math.sqrt(sum(value * value for value in candidate))
                if candidate_norm == 0:
                    continue
                score = sum(a * b for a, b in zip(vector, candidate)) / (query_norm * candidate_norm)
                if score >= threshold:
                    item["similarity"] = round(score, 4)
                    ranked.append((score, item))
            except (TypeError, ValueError, json.JSONDecodeError):
                continue
        ranked.sort(key=lambda pair: pair[0], reverse=True)
        return [item for _, item in ranked[:max(1, min(limit, 20))]]

    def relevant_memories(self, message: str, limit: int = 8) -> list[dict[str, Any]]:
        """Rank memories by lexical relevance without requiring an embedding model."""
        stop_words = {
            "about", "after", "again", "also", "and", "are", "can", "could",
            "did", "does", "for", "from", "how", "into", "just", "like",
            "more", "most", "that", "the", "then", "there", "these", "they",
            "this", "those", "what", "when", "where", "which", "who", "will",
            "with", "would", "your", "you",
        }
        tokens = set(re.findall(r"[a-z0-9_]{2,}", message.lower())) - stop_words
        if not tokens:
            return []

        with self._connect() as db:
            rows = db.execute("SELECT * FROM memories").fetchall()

        ranked: list[tuple[float, dict[str, Any]]] = []
        for row in rows:
            item = dict(row)
            content_tokens = set(re.findall(r"[a-z0-9_]{2,}", item["content"].lower()))
            category_tokens = set(re.findall(r"[a-z0-9_]{2,}", item["category"].lower()))
            overlap = tokens & (content_tokens | category_tokens)
            if not overlap:
                continue
            score = len(overlap) / max(1, len(tokens))
            score += 0.15 * len(tokens & content_tokens) / max(1, len(content_tokens))
            if message.strip().lower() in item["content"].lower():
                score += 1.0
            ranked.append((score, item))

        ranked.sort(
            key=lambda pair: (pair[0], pair[1]["updated_at"], pair[1]["id"]),
            reverse=True,
        )
        return [item for _, item in ranked[:max(1, min(limit, 20))]]

    def remember_from_message(self, message: str) -> dict[str, Any] | None:
        """Save only explicit first-person memory requests and clear preference/project statements."""
        text = message.strip()
        patterns = (
            (r"(?i)^remember(?: that)?\s+(.+)$", "user_fact"),
            (r"(?i)^please remember(?: that)?\s+(.+)$", "user_fact"),
            (r"(?i)^my preference is\s+(.+)$", "preference"),
            (r"(?i)^i prefer\s+(.+)$", "preference"),
            (r"(?i)^i am working on\s+(.+)$", "project"),
            (r"(?i)^i(?:'m| am) building\s+(.+)$", "project"),
            (r"(?i)^my current project is\s+(.+)$", "project"),
        )
        for pattern, category in patterns:
            match = re.match(pattern, text)
            if match:
                content = match.group(1).strip().rstrip(".")
                if len(content) >= 3 and is_safe_memory(content):
                    return self.add_memory(category, content, source="conversation")
        return None
