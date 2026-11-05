from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from .database import connect

def _one(row: Any) -> dict[str, Any] | None:
    return dict(row) if row else None

def create_user(name: str, email: str) -> dict[str, Any]:
    with connect() as db:
        cursor = db.execute("INSERT INTO users(name, email) VALUES (?, ?)", (name, email))
        return _one(db.execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone())  # type: ignore[return-value]

def get_user(user_id: int) -> dict[str, Any] | None:
    with connect() as db:
        return _one(db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone())

def list_users() -> list[dict[str, Any]]:
    with connect() as db:
        return [dict(row) for row in db.execute("SELECT * FROM users ORDER BY id DESC")]

def create_task(payload: dict[str, Any]) -> dict[str, Any]:
    fields = ("user_id", "title", "description", "task_type", "scheduled_at")
    with connect() as db:
        cursor = db.execute(f"INSERT INTO tasks({','.join(fields)}) VALUES ({','.join('?' * len(fields))})", tuple(payload.get(field) for field in fields))
        return _one(db.execute("SELECT * FROM tasks WHERE id = ?", (cursor.lastrowid,)).fetchone())  # type: ignore[return-value]

def get_task(task_id: int, user_id: int | None = None) -> dict[str, Any] | None:
    query, params = "SELECT * FROM tasks WHERE id = ?", [task_id]
    if user_id is not None:
        query += " AND user_id = ?"; params.append(user_id)
    with connect() as db:
        return _one(db.execute(query, params).fetchone())

def list_tasks(user_id: int, status: str | None = None, scope: str | None = None) -> list[dict[str, Any]]:
    query, params = "SELECT * FROM tasks WHERE user_id = ?", [user_id]
    if status:
        query += " AND status = ?"; params.append(status)
    if scope == "this_week":
        now = datetime.now(UTC); start = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        query += " AND scheduled_at >= ? AND scheduled_at < ?"; params.extend([start.isoformat(), (start + timedelta(days=7)).isoformat()])
    elif scope == "upcoming":
        query += " AND scheduled_at >= ?"; params.append(datetime.now(UTC).isoformat())
    query += " ORDER BY CASE WHEN scheduled_at IS NULL THEN 1 ELSE 0 END, scheduled_at, created_at DESC"
    with connect() as db:
        return [dict(row) for row in db.execute(query, params)]

def update_task(task_id: int, user_id: int, changes: dict[str, Any]) -> dict[str, Any] | None:
    if not changes:
        return get_task(task_id, user_id)
    if "status" in changes:
        changes["completed_at"] = datetime.now(UTC).isoformat() if changes["status"] == "completed" else None
    changes["updated_at"] = datetime.now(UTC).isoformat()
    with connect() as db:
        result = db.execute(f"UPDATE tasks SET {', '.join(f'{key} = ?' for key in changes)} WHERE id = ? AND user_id = ?", [*changes.values(), task_id, user_id])
        return _one(db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()) if result.rowcount else None

def delete_task(task_id: int, user_id: int) -> bool:
    with connect() as db:
        return bool(db.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id)).rowcount)

def add_message(user_id: int, role: str, content: str) -> dict[str, Any]:
    with connect() as db:
        cursor = db.execute("INSERT INTO chat_messages(user_id, role, content) VALUES (?, ?, ?)", (user_id, role, content))
        return _one(db.execute("SELECT * FROM chat_messages WHERE id = ?", (cursor.lastrowid,)).fetchone())  # type: ignore[return-value]

def recent_messages(user_id: int, limit: int = 10) -> list[dict[str, Any]]:
    with connect() as db:
        rows = db.execute("SELECT * FROM chat_messages WHERE user_id = ? ORDER BY id DESC LIMIT ?", (user_id, limit)).fetchall()
        return [dict(row) for row in reversed(rows)]
