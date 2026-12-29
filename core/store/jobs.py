"""Host-side persistent queue model. No network or installation side effects."""
import sqlite3
import uuid
from contextlib import closing
from core.store.catalog import ID

TRANSITIONS = {
    "pause": {"queued": "paused"},
    "resume": {"paused": "queued"},
    "cancel": {"queued": "cancelled", "paused": "cancelled"},
}

class JobQueue:
    def __init__(self, path):
        self.path = str(path)
        with closing(self.connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, provider_id TEXT NOT NULL,
                item_id TEXT NOT NULL, state TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS active_item
                ON jobs(provider_id,item_id) WHERE state IN ('queued','paused')""")

    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        return db

    def enqueue(self, provider_id, item_id):
        for value in (provider_id, item_id):
            if not isinstance(value, str) or not ID.fullmatch(value):
                raise ValueError("invalid catalog identity")
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM jobs WHERE provider_id=? AND item_id=? AND state IN ('queued','paused')", (provider_id,item_id)).fetchone()
            if row is None:
                ident = uuid.uuid4().hex
                db.execute("INSERT INTO jobs(id,provider_id,item_id,state) VALUES(?,?,?,'queued')", (ident,provider_id,item_id))
                row = db.execute("SELECT * FROM jobs WHERE id=?", (ident,)).fetchone()
            return dict(row)

    def page(self, limit=50, offset=0):
        if type(limit) is not int or not 1 <= limit <= 100 or type(offset) is not int or not 0 <= offset <= 1000000:
            raise ValueError("invalid pagination")
        with closing(self.connect()) as db:
            return [dict(row) for row in db.execute("SELECT * FROM jobs ORDER BY created_at,id LIMIT ? OFFSET ?", (limit,offset))]

    def transition(self, ident, action):
        if action not in TRANSITIONS:
            raise ValueError("invalid action")
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM jobs WHERE id=?", (ident,)).fetchone()
            if row is None:
                raise KeyError(ident)
            state = TRANSITIONS[action].get(row["state"])
            if state is None:
                raise ValueError("invalid transition")
            db.execute("UPDATE jobs SET state=? WHERE id=?", (state,ident))
            return dict(db.execute("SELECT * FROM jobs WHERE id=?", (ident,)).fetchone())
