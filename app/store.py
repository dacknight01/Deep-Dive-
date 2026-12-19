import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path.home() / ".local" / "share" / "personal-ai-agent" / "agent.sqlite3"

def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection

def initialize_database() -> None:
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'queued',
                created_at TEXT NOT NULL
            )
        """)

def create_task(description: str) -> dict:
    created_at = datetime.now(timezone.utc).isoformat()
    with connect() as db:
        cursor = db.execute(
            "INSERT INTO tasks(description, status, created_at) VALUES (?, 'queued', ?)",
            (description, created_at))
        task_id = cursor.lastrowid
    return {"id":task_id,"description":description,"status":"queued","created_at":created_at}

def list_tasks() -> list[dict]:
    with connect() as db:
        rows = db.execute(
            "SELECT id, description, status, created_at FROM tasks ORDER BY id DESC"
        ).fetchall()
    return [dict(row) for row in rows]
