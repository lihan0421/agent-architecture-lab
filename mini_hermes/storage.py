"""SQLite WAL session persistence + FTS5 cross-session full-text search.

Mirrors Hermes Agent's ``persistence/sqlite/`` principles:
- WAL mode for concurrent readers without blocking writers.
- ``system_prompts`` deduplicated by SHA-256 hash so repeated sessions never bloat storage.
- ``messages_fts`` virtual table kept synchronized via SQLite triggers.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any, Optional

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS system_prompts (
    hash TEXT PRIMARY KEY,
    prompt TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    mode TEXT NOT NULL,
    model TEXT NOT NULL,
    parent_session_id TEXT,
    system_prompt_hash TEXT REFERENCES system_prompts(hash),
    started_at REAL NOT NULL,
    ended_at REAL,
    message_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL REFERENCES sessions(id),
    role TEXT NOT NULL,
    content TEXT NOT NULL DEFAULT '',
    tool_call_id TEXT,
    tool_calls_json TEXT,
    tool_name TEXT,
    compacted INTEGER NOT NULL DEFAULT 0,
    is_summary INTEGER NOT NULL DEFAULT 0,
    timestamp REAL NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(
    content,
    session_id UNINDEXED,
    role UNINDEXED,
    content='messages',
    content_rowid='id'
);

CREATE TRIGGER IF NOT EXISTS messages_ai AFTER INSERT ON messages BEGIN
    INSERT INTO messages_fts(rowid, content, session_id, role)
    VALUES (new.id, new.content, new.session_id, new.role);
END;

CREATE TRIGGER IF NOT EXISTS messages_ad AFTER DELETE ON messages BEGIN
    INSERT INTO messages_fts(messages_fts, rowid, content, session_id, role)
    VALUES ('delete', old.id, old.content, old.session_id, old.role);
END;

CREATE TRIGGER IF NOT EXISTS messages_au AFTER UPDATE ON messages BEGIN
    INSERT INTO messages_fts(messages_fts, rowid, content, session_id, role)
    VALUES ('delete', old.id, old.content, old.session_id, old.role);
    INSERT INTO messages_fts(rowid, content, session_id, role)
    VALUES (new.id, new.content, new.session_id, new.role);
END;
"""


class SessionStore:
    """Lightweight SQLite WAL + FTS5 session store."""

    def __init__(self, db_path: Path | str):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.execute("PRAGMA foreign_keys=ON;")
        self.conn.executescript(SCHEMA_SQL)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def ensure_session(
        self,
        *,
        mode: str,
        model: str,
        system_prompt: str,
        session_id: Optional[str] = None,
        parent_session_id: Optional[str] = None,
    ) -> str:
        sid = session_id or f"sess_{uuid.uuid4().hex[:12]}"
        sp_hash = hashlib.sha256(system_prompt.encode("utf-8")).hexdigest()
        with self.conn:
            self.conn.execute(
                "INSERT OR IGNORE INTO system_prompts(hash, prompt) VALUES (?, ?)",
                (sp_hash, system_prompt),
            )
            self.conn.execute(
                """
                INSERT OR IGNORE INTO sessions(id, mode, model, parent_session_id, system_prompt_hash, started_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (sid, mode, model, parent_session_id, sp_hash, time.time()),
            )
        return sid

    def append_message(self, session_id: str, message: dict[str, Any], *, is_summary: bool = False) -> int:
        role = message["role"]
        content = message.get("content") or ""
        if not isinstance(content, str):
            content = json.dumps(content, ensure_ascii=False)
        tc_json = json.dumps(message["tool_calls"], ensure_ascii=False) if message.get("tool_calls") else None
        with self.conn:
            cur = self.conn.execute(
                """
                INSERT INTO messages(session_id, role, content, tool_call_id, tool_calls_json, tool_name, is_summary, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    role,
                    content,
                    message.get("tool_call_id"),
                    tc_json,
                    message.get("name"),
                    1 if is_summary else 0,
                    time.time(),
                ),
            )
            self.conn.execute(
                "UPDATE sessions SET message_count = message_count + 1 WHERE id = ?",
                (session_id,),
            )
        return int(cur.lastrowid)

    def get_messages(self, session_id: str, include_compacted: bool = False) -> list[dict[str, Any]]:
        clause = "" if include_compacted else "AND compacted = 0"
        rows = self.conn.execute(
            f"SELECT * FROM messages WHERE session_id = ? {clause} ORDER BY id ASC",
            (session_id,),
        ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            msg: dict[str, Any] = {"role": r["role"], "content": r["content"]}
            if r["tool_call_id"]:
                msg["tool_call_id"] = r["tool_call_id"]
            if r["tool_calls_json"]:
                msg["tool_calls"] = json.loads(r["tool_calls_json"])
            if r["tool_name"]:
                msg["name"] = r["tool_name"]
            out.append(msg)
        return out

    def list_sessions(self, limit: int = 20) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT id, mode, model, parent_session_id, message_count, started_at, ended_at FROM sessions ORDER BY started_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

    def fts_search(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        cleaned = query.strip()
        if not cleaned:
            return []
        # Quote tokens safely so punctuation never breaks FTS5 MATCH syntax.
        tokens = [t.replace('"', '""') for t in cleaned.split() if t.strip()]
        fts_query = " ".join(f'"{t}"' for t in tokens)
        rows = self.conn.execute(
            """
            SELECT m.session_id, m.role, m.content, m.timestamp,
                   bm25(messages_fts) AS rank
            FROM messages_fts
            JOIN messages m ON m.id = messages_fts.rowid
            WHERE messages_fts MATCH ?
            ORDER BY rank
            LIMIT ?
            """,
            (fts_query, limit),
        ).fetchall()
        return [
            {
                "session_id": r["session_id"],
                "role": r["role"],
                "snippet": r["content"][:220],
                "rank": round(float(r["rank"]), 4),
            }
            for r in rows
        ]
