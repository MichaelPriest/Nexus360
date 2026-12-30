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
            db.execute("BEGIN IMMEDIATE")
            if "priority" not in [row["name"] for row in db.execute("PRAGMA table_info(jobs)")]:
                db.execute("ALTER TABLE jobs ADD COLUMN priority INTEGER NOT NULL DEFAULT 0")
            db.execute("""CREATE TABLE IF NOT EXISTS queue_control (
                singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                maintenance_hold INTEGER NOT NULL CHECK(maintenance_hold IN (0,1))
            )""")
            db.execute("INSERT OR IGNORE INTO queue_control(singleton,maintenance_hold) VALUES(1,0)")
            db.execute("DROP INDEX IF EXISTS active_item")
            db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS active_item
                ON jobs(provider_id,item_id) WHERE state IN ('queued','paused','transferring','verifying','installing')""")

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
            row = db.execute("SELECT * FROM jobs WHERE provider_id=? AND item_id=? AND state IN ('queued','paused','transferring','verifying','installing')", (provider_id,item_id)).fetchone()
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

    def set_priority(self, ident, priority):
        if type(priority) is not int or not 0 <= priority <= 2:
            raise ValueError("invalid priority")
        with closing(self.connect()) as db, db:
            cursor = db.execute("UPDATE jobs SET priority=? WHERE id=? AND state IN ('queued','paused')", (priority,ident))
            if cursor.rowcount != 1:
                raise ValueError("job not editable")

    def claim_next(self, gaming=False, allow_during_games=True):
        if gaming and not allow_during_games:
            return None
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            control = db.execute("SELECT maintenance_hold FROM queue_control WHERE singleton=1").fetchone()
            if control is None or control["maintenance_hold"] != 0:
                return None
            if db.execute("SELECT 1 FROM jobs WHERE state IN ('transferring','verifying','installing') LIMIT 1").fetchone():
                return None
            row = db.execute("SELECT id FROM jobs WHERE state='queued' ORDER BY priority DESC,created_at,id LIMIT 1").fetchone()
            if row is None:
                return None
            db.execute("UPDATE jobs SET state='transferring' WHERE id=?", (row["id"],))
            return dict(db.execute("SELECT * FROM jobs WHERE id=?", (row["id"],)).fetchone())

    def begin_maintenance(self):
        """Persist a claim barrier only when there is no active or unknown work.

        No restart, shutdown, update or file action is performed. A paused or
        queued job is preserved. The caller must separately own the operation.
        """
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            control = db.execute("SELECT maintenance_hold FROM queue_control WHERE singleton=1").fetchone()
            if control is None or control["maintenance_hold"] != 0:
                return False
            busy = db.execute("""SELECT 1 FROM jobs WHERE state NOT IN
                ('queued','paused','cancelled','verified','failed') LIMIT 1""").fetchone()
            if busy:
                return False
            db.execute("UPDATE queue_control SET maintenance_hold=1 WHERE singleton=1")
            return True

    def end_maintenance(self):
        """Explicitly release a previously acquired barrier; never auto on boot."""
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            cursor = db.execute("UPDATE queue_control SET maintenance_hold=0 WHERE singleton=1 AND maintenance_hold=1")
            return cursor.rowcount == 1

    def recover_interrupted(self):
        """Call only after acquiring exclusive worker ownership and before starting transfers."""
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            cursor = db.execute("UPDATE jobs SET state='paused' WHERE state IN ('transferring','verifying')")
            return cursor.rowcount

    def finish_transfer(self, ident, success):
        if type(success) is not bool:
            raise ValueError("invalid outcome")
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            cursor = db.execute("UPDATE jobs SET state=? WHERE id=? AND state='transferring'", ("verifying" if success else "paused",ident))
            if cursor.rowcount != 1:
                raise ValueError("invalid transfer state")

    def finish_verification(self, ident, success):
        if type(success) is not bool:
            raise ValueError("invalid outcome")
        with closing(self.connect()) as db, db:
            cursor = db.execute("UPDATE jobs SET state=? WHERE id=? AND state='verifying'", ("verified" if success else "failed",ident))
            if cursor.rowcount != 1:
                raise ValueError("invalid verification state")

