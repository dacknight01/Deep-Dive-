import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone, timedelta
from app.config import DB_PATH

def now():
    return datetime.now(timezone.utc).isoformat()

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=30)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA busy_timeout=30000")
    return db

def initialize_database():
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, description TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'queued', created_at TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS memories (id INTEGER PRIMARY KEY AUTOINCREMENT, content TEXT NOT NULL, category TEXT NOT NULL DEFAULT 'general', created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS plans (id INTEGER PRIMARY KEY AUTOINCREMENT, goal TEXT NOT NULL, summary TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS actions (id INTEGER PRIMARY KEY AUTOINCREMENT, plan_id INTEGER NOT NULL, tool TEXT NOT NULL, arguments TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', approved_at TEXT, result TEXT, created_at TEXT NOT NULL, FOREIGN KEY(plan_id) REFERENCES plans(id))""")
        db.execute("""CREATE TABLE IF NOT EXISTS response_cache (cache_key TEXT PRIMARY KEY, response TEXT NOT NULL, created_at TEXT NOT NULL, expires_at TEXT NOT NULL, hits INTEGER NOT NULL DEFAULT 0)""")
        db.execute("CREATE INDEX IF NOT EXISTS idx_response_cache_expiry ON response_cache(expires_at)")

def get_cached_response(cache_key):
    with connect() as db:
        row = db.execute("SELECT response FROM response_cache WHERE cache_key=? AND expires_at>?", (cache_key, now())).fetchone()
        if row:
            db.execute("UPDATE response_cache SET hits=hits+1 WHERE cache_key=?", (cache_key,))
            return row["response"]
        db.execute("DELETE FROM response_cache WHERE cache_key=? AND expires_at<=?", (cache_key, now()))
        return None

def save_cached_response(cache_key, response, ttl_seconds):
    if ttl_seconds <= 0:
        return
    stamp = datetime.now(timezone.utc)
    with connect() as db:
        db.execute("INSERT OR REPLACE INTO response_cache(cache_key,response,created_at,expires_at,hits) VALUES (?,?,?,?,0)",
                   (cache_key, response, stamp.isoformat(), (stamp + timedelta(seconds=ttl_seconds)).isoformat()))
        db.execute("DELETE FROM response_cache WHERE expires_at<=?", (stamp.isoformat(),))

def cache_stats():
    with connect() as db:
        row = db.execute("SELECT COUNT(*) AS entries, COALESCE(SUM(hits),0) AS hits FROM response_cache WHERE expires_at>?", (now(),)).fetchone()
        return {"entries": row["entries"], "hits": row["hits"]}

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

def claim_action(action_id):
    """Atomically claim a pending action so concurrent approval requests cannot run it twice."""
    with connect() as db:
        cur = db.execute(
            "UPDATE actions SET status='approved', approved_at=? WHERE id=? AND status='pending'",
            (now(), action_id),
        )
        return cur.rowcount == 1

def set_action_status(action_id, status, result=None):
    with connect() as db:
        db.execute(
            "UPDATE actions SET status=?, result=?, approved_at=CASE WHEN ?='approved' THEN COALESCE(approved_at, ?) ELSE approved_at END WHERE id=?",
            (status, result, status, now(), action_id),
        )

def refresh_plan_status(plan_id):
    with connect() as db:
        statuses = [r["status"] for r in db.execute("SELECT status FROM actions WHERE plan_id=?", (plan_id,))]
        status = ("completed" if all(x == "completed" for x in statuses) else "completed_with_rejections") if statuses and all(x in {"completed","rejected","failed"} for x in statuses) else "pending"
        db.execute("UPDATE plans SET status=? WHERE id=?", (status,plan_id))
