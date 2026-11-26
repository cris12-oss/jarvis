import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path


class Store:
    def __init__(self):
        self.dsn = os.getenv("DATABASE_URL")
        self.private_schema = bool(self.dsn) and os.getenv("JARVIS_PRIVATE_SCHEMA") == "1"
        self.path = Path(os.getenv("JARVIS_DATABASE", "data/jarvis.sqlite3"))

    @contextmanager
    def connection(self):
        if self.dsn:
            import psycopg
            db = psycopg.connect(self.dsn, connect_timeout=5)
        else:
            db = sqlite3.connect(self.path)
        try:
            with db:
                if self.private_schema:
                    db.execute("SET LOCAL search_path TO jarvis_private, pg_catalog")
                yield db
        finally:
            db.close()

    def query(self, db, sql, args=()):
        if self.dsn:
            sql = sql.replace("?", "%s")
        return db.execute(sql, args)

    def initialize(self):
        if not self.dsn:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        identity = "BIGINT GENERATED ALWAYS AS IDENTITY" if self.dsn else "INTEGER"
        with self.connection() as db:
            if self.private_schema:
                db.execute("CREATE SCHEMA IF NOT EXISTS jarvis_private")
                db.execute("REVOKE ALL ON SCHEMA jarvis_private FROM PUBLIC")
            self.query(db, f"""CREATE TABLE IF NOT EXISTS messages (
                id {identity} PRIMARY KEY, role TEXT NOT NULL, content TEXT NOT NULL
            )""")
            self.query(db, """CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY, mode TEXT NOT NULL, prompt TEXT NOT NULL,
                status TEXT NOT NULL, result TEXT, created TEXT NOT NULL
            )""")

    def history(self, limit=30):
        with self.connection() as db:
            rows = self.query(db, """SELECT role, content FROM (
                SELECT id, role, content FROM messages ORDER BY id DESC LIMIT ?
                ) AS recent ORDER BY id""", (limit,)).fetchall()
        return [{"role": role, "content": content} for role, content in rows]

    def save_turn(self, question, answer):
        with self.connection() as db:
            for role, content in (("user", question), ("assistant", answer)):
                self.query(db, "INSERT INTO messages (role, content) VALUES (?, ?)", (role, content))

    def clear(self):
        with self.connection() as db:
            self.query(db, "DELETE FROM messages")

    def submit(self, task_id, mode, prompt, created):
        with self.connection() as db:
            self.query(db, """INSERT INTO tasks (id, mode, prompt, status, created)
                VALUES (?, ?, ?, 'queued', ?)""", (task_id, mode, prompt, created))

    def fail_interrupted(self):
        with self.connection() as db:
            self.query(db, """UPDATE tasks SET status='failed', result=?
                WHERE status='running'""", ("Servicio reiniciado durante la tarea. Puedes volver a enviarla.",))

    def claim(self):
        with self.connection() as db:
            return self.query(db, """UPDATE tasks SET status='running'
                WHERE id=(SELECT id FROM tasks WHERE status='queued' ORDER BY created LIMIT 1)
                AND status='queued' RETURNING id, mode, prompt""").fetchone()

    def finish(self, task_id, status, result):
        with self.connection() as db:
            self.query(db, "UPDATE tasks SET status=?, result=? WHERE id=?",
                       (status, result, task_id))

    def tasks(self):
        with self.connection() as db:
            rows = self.query(db, """SELECT id, mode, prompt, status, result, created
                 FROM tasks ORDER BY created DESC LIMIT 30""").fetchall()
        fields = ("id", "mode", "prompt", "status", "result", "created")
        return [dict(zip(fields, row)) for row in rows]
