import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path.home() / ".local" / "share" / "personal-ai-agent" / "agent.sqlite3"

def now():
    return datetime.now(timezone.utc).isoformat()

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db

def initialize_database():
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, description TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'queued', created_at TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS memories (id INTEGER PRIMARY KEY AUTOINCREMENT, content TEXT NOT NULL, category TEXT NOT NULL DEFAULT 'general', created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS plans (id INTEGER PRIMARY KEY AUTOINCREMENT, goal TEXT NOT NULL, summary TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS actions (id INTEGER PRIMARY KEY AUTOINCREMENT, plan_id INTEGER NOT NULL, tool TEXT NOT NULL, arguments TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', approved_at TEXT, result TEXT, created_at TEXT NOT NULL, FOREIGN KEY(plan_id) REFERENCES plans(id))""")

def create_task(description):
    stamp = now()
    with connect() as db:
        cur = db.execute("INSERT INTO tasks(description,status,created_at) VALUES (?,'queued',?)", (description,stamp))
        return {"id":cur.lastrowid,"description":description,"status":"queued","created_at":stamp}

def list_tasks():
    with connect() as db:
        return [dict(x) for x in db.execute("SELECT * FROM tasks ORDER BY id DESC")]

def add_memory(content, category="general"):
    stamp = now()
    with connect() as db:
        cur = db.execute("INSERT INTO memories(content,category,created_at,updated_at) VALUES (?,?,?,?)", (content,category,stamp,stamp))
        return {"id":cur.lastrowid,"content":content,"category":category,"created_at":stamp,"updated_at":stamp}

def get_memories(query=""):
    with connect() as db:
        rows = db.execute("SELECT * FROM memories WHERE content LIKE ? OR category LIKE ? ORDER BY id DESC", (f"%{query}%",f"%{query}%")).fetchall() if query else db.execute("SELECT * FROM memories ORDER BY id DESC").fetchall()
        return [dict(x) for x in rows]

def delete_memory(memory_id):
    with connect() as db:
        return db.execute("DELETE FROM memories WHERE id=?", (memory_id,)).rowcount > 0

def create_plan(goal, summary, actions):
    stamp = now()
    with connect() as db:
        cur = db.execute("INSERT INTO plans(goal,summary,status,created_at) VALUES (?,?,?,?)", (goal,summary,"pending" if actions else "no_actions",stamp))
        plan_id = cur.lastrowid
        for action in actions:
            db.execute("INSERT INTO actions(plan_id,tool,arguments,created_at) VALUES (?,?,?,?)", (plan_id,action["tool"],json.dumps(action["arguments"]),stamp))
    return get_plan(plan_id)

def get_plan(plan_id):
    with connect() as db:
        plan = db.execute("SELECT * FROM plans WHERE id=?", (plan_id,)).fetchone()
        if not plan: return None
        result = dict(plan)
        result["actions"] = []
        for row in db.execute("SELECT * FROM actions WHERE plan_id=? ORDER BY id", (plan_id,)):
            item = dict(row); item["arguments"] = json.loads(item["arguments"]); result["actions"].append(item)
        return result

def list_plans():
    with connect() as db: ids = [r["id"] for r in db.execute("SELECT id FROM plans ORDER BY id DESC")]
    return [get_plan(i) for i in ids]

def get_action(action_id):
    with connect() as db: row = db.execute("SELECT * FROM actions WHERE id=?", (action_id,)).fetchone()
    if not row: return None
    item = dict(row); item["arguments"] = json.loads(item["arguments"]); return item

def set_action_status(action_id, status, result=None):
    with connect() as db:
        db.execute("UPDATE actions SET status=?, result=?, approved_at=? WHERE id=?", (status,result,now() if status == "approved" else None,action_id))

def refresh_plan_status(plan_id):
    with connect() as db:
        statuses = [r["status"] for r in db.execute("SELECT status FROM actions WHERE plan_id=?", (plan_id,))]
        status = ("completed" if all(x == "completed" for x in statuses) else "completed_with_rejections") if statuses and all(x in {"completed","rejected","failed"} for x in statuses) else "pending"
        db.execute("UPDATE plans SET status=? WHERE id=?", (status,plan_id))
