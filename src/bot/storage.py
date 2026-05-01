"""SQLite-based persistence for per-user chat state and message history."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import aiosqlite

Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True, slots=True)
class Message:
    role: Role
    content: str


_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    model TEXT,
    system_prompt TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('system', 'user', 'assistant')),
    content TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_messages_user_id_id ON messages(user_id, id);
"""


class Storage:
    """Async SQLite wrapper for the bot's state."""

    def __init__(self, database_path: Path | str) -> None:
        self._path = Path(database_path)

    async def init(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self._path) as db:
            await db.executescript(_SCHEMA)
            await db.commit()

    async def ensure_user(self, user_id: int) -> None:
        async with aiosqlite.connect(self._path) as db:
            await db.execute(
                "INSERT OR IGNORE INTO users(user_id) VALUES (?)",
                (user_id,),
            )
            await db.commit()

    async def get_model(self, user_id: int) -> str | None:
        async with aiosqlite.connect(self._path) as db:
            cursor = await db.execute(
                "SELECT model FROM users WHERE user_id = ?",
                (user_id,),
            )
            row = await cursor.fetchone()
            await cursor.close()
        if row is None or row[0] is None:
            return None
        return str(row[0])

    async def set_model(self, user_id: int, model: str) -> None:
        async with aiosqlite.connect(self._path) as db:
            await db.execute(
                """
                INSERT INTO users(user_id, model)
                VALUES (?, ?)
                ON CONFLICT(user_id) DO UPDATE
                  SET model = excluded.model,
                      updated_at = datetime('now')
                """,
                (user_id, model),
            )
            await db.commit()

    async def get_system_prompt(self, user_id: int) -> str | None:
        async with aiosqlite.connect(self._path) as db:
            cursor = await db.execute(
                "SELECT system_prompt FROM users WHERE user_id = ?",
                (user_id,),
            )
            row = await cursor.fetchone()
            await cursor.close()
        if row is None or row[0] is None:
            return None
        return str(row[0])

    async def set_system_prompt(self, user_id: int, prompt: str | None) -> None:
        async with aiosqlite.connect(self._path) as db:
            await db.execute(
                """
                INSERT INTO users(user_id, system_prompt)
                VALUES (?, ?)
                ON CONFLICT(user_id) DO UPDATE
                  SET system_prompt = excluded.system_prompt,
                      updated_at = datetime('now')
                """,
                (user_id, prompt),
            )
            await db.commit()

    async def append_message(self, user_id: int, message: Message) -> None:
        async with aiosqlite.connect(self._path) as db:
            await db.execute(
                "INSERT INTO messages(user_id, role, content) VALUES (?, ?, ?)",
                (user_id, message.role, message.content),
            )
            await db.commit()

    async def fetch_recent_messages(self, user_id: int, max_turns: int) -> list[Message]:
        """Return up to *max_turns* most recent (user, assistant) turns in chronological order.

        A "turn" is one user message plus the optional assistant reply, so the cap on rows is
        ``max_turns * 2``. System messages are not counted toward the limit and are not returned
        from this method (handlers manage the system prompt separately).
        """
        if max_turns <= 0:
            return []
        limit = max_turns * 2
        async with aiosqlite.connect(self._path) as db:
            cursor = await db.execute(
                """
                SELECT role, content
                FROM messages
                WHERE user_id = ? AND role IN ('user', 'assistant')
                ORDER BY id DESC
                LIMIT ?
                """,
                (user_id, limit),
            )
            rows = list(await cursor.fetchall())
            await cursor.close()
        return [Message(role=row[0], content=row[1]) for row in reversed(rows)]

    async def clear_history(self, user_id: int) -> int:
        async with aiosqlite.connect(self._path) as db:
            cursor = await db.execute(
                "DELETE FROM messages WHERE user_id = ?",
                (user_id,),
            )
            deleted = cursor.rowcount or 0
            await cursor.close()
            await db.commit()
        return int(deleted)

    async def stats(self) -> dict[str, int]:
        async with aiosqlite.connect(self._path) as db:
            users_cur = await db.execute("SELECT COUNT(*) FROM users")
            users_row = await users_cur.fetchone()
            await users_cur.close()
            msgs_cur = await db.execute("SELECT COUNT(*) FROM messages")
            msgs_row = await msgs_cur.fetchone()
            await msgs_cur.close()
        return {
            "users": int(users_row[0]) if users_row else 0,
            "messages": int(msgs_row[0]) if msgs_row else 0,
        }
