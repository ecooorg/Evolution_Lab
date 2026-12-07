import os
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
DB_PATH=Path(os.getenv("AETHER_DB_PATH",str(ROOT/"aether/memory/memory.db")))


@contextmanager
def connect():
    DB_PATH.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(DB_PATH,timeout=15)
    db.row_factory=sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript("""
        CREATE TABLE IF NOT EXISTS episodes(id INTEGER PRIMARY KEY,content TEXT NOT NULL,source TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS reflections(id INTEGER PRIMARY KEY,content TEXT NOT NULL,outcome TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS issue_conversations(id INTEGER PRIMARY KEY,issue_number INTEGER,role TEXT,content TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS evolution_log(id INTEGER PRIMARY KEY,target TEXT,hypothesis TEXT,status TEXT,details TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS budget(day TEXT PRIMARY KEY,calls INTEGER DEFAULT 0,tokens INTEGER DEFAULT 0);
        """)
        yield db
        db.commit()
    finally:
        db.close()


def remember(content,source="internal"):
    with connect() as db: db.execute("INSERT INTO episodes(content,source) VALUES(?,?)",(content,source))


def reflect(content,outcome="observed"):
    with connect() as db: db.execute("INSERT INTO reflections(content,outcome) VALUES(?,?)",(content,outcome))


def recall(query,limit=10):
    terms=[term for term in query.split() if len(term)>2][:8]
    if not terms: return []
    where=" OR ".join("content LIKE ?" for _ in terms)
    with connect() as db:
        rows=db.execute(f"SELECT content,source,created_at FROM episodes WHERE {where} ORDER BY id DESC LIMIT ?",
                        [f"%{term}%" for term in terms]+[max(1,min(int(limit),50))]).fetchall()
    return [dict(row) for row in rows]


def recent_reflections(limit=20):
    with connect() as db:
        rows=db.execute("SELECT content,outcome,created_at FROM reflections ORDER BY id DESC LIMIT ?",
                        (max(1,min(int(limit),50)),)).fetchall()
    return [dict(row) for row in rows]


def budget_snapshot():
    with connect() as db:
        row=db.execute("SELECT calls,tokens FROM budget WHERE day=?",(date.today().isoformat(),)).fetchone()
    return dict(row) if row else {"calls":0,"tokens":0}


def reserve_api_call(max_calls,max_tokens):
    today=date.today().isoformat()
    with connect() as db:
        row=db.execute("SELECT calls,tokens FROM budget WHERE day=?",(today,)).fetchone()
        calls,tokens=(row["calls"],row["tokens"]) if row else (0,0)
        if calls>=max_calls or tokens>=max_tokens: return False
        db.execute("INSERT INTO budget(day,calls,tokens) VALUES(?,?,0) ON CONFLICT(day) DO UPDATE SET calls=excluded.calls",
                   (today,calls+1))
        return True


def record_tokens(tokens):
    with connect() as db:
        db.execute("UPDATE budget SET tokens=tokens+? WHERE day=?",(max(0,int(tokens)),date.today().isoformat()))


def checkpoint():
    if not DB_PATH.exists(): return
    db=sqlite3.connect(DB_PATH,timeout=15)
    try: db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally: db.close()


def record_api_call():
    with connect() as db:
        db.execute(
            "INSERT INTO budget(day,calls,tokens) VALUES(?,1,0) "
            "ON CONFLICT(day) DO UPDATE SET calls=calls+1",
            (date.today().isoformat(),)
        )


def recent_episodes(limit=20):
    with connect() as db:
        rows=db.execute("SELECT content,source,created_at FROM episodes ORDER BY id DESC LIMIT ?",
                        (max(1,min(int(limit),50)),)).fetchall()
    return [dict(row) for row in rows]
