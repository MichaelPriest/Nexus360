"""Host inventory of prepared content; not a console installation registry."""
import sqlite3
from contextlib import closing
from pathlib import Path
from core.store.catalog import ID

class Library:
    def __init__(self, db_path, root):
        self.db_path = str(db_path)
        self.root = Path(root).resolve()
        with closing(self.connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS prepared_content (
                provider_id TEXT NOT NULL, item_id TEXT NOT NULL,
                relative_path TEXT NOT NULL UNIQUE, kind TEXT NOT NULL,
                PRIMARY KEY(provider_id,item_id)
            )""")

    def connect(self):
        db = sqlite3.connect(self.db_path,timeout=5)
        db.row_factory = sqlite3.Row
        return db

    def register(self, provider_id, item_id, prepared):
        for value in (provider_id,item_id):
            if not isinstance(value,str) or not ID.fullmatch(value):
                raise ValueError("invalid identity")
        if prepared.get("state") != "prepared" or prepared.get("kind") not in ("zip","xex"):
            raise ValueError("unsupported preparation")
        path = Path(prepared["path"])
        if path.is_symlink():
            raise ValueError("unsafe path")
        path = path.resolve(strict=True)
        relative = path.relative_to(self.root)
        if not relative.parts:
            raise ValueError("invalid content path")
        with closing(self.connect()) as db, db:
            db.execute("INSERT INTO prepared_content VALUES(?,?,?,?)",
                       (provider_id,item_id,relative.as_posix(),prepared["kind"]))

    def page(self, limit=50, offset=0):
        if type(limit) is not int or not 1 <= limit <= 100 or type(offset) is not int or not 0 <= offset <= 1000000:
            raise ValueError("invalid pagination")
        with closing(self.connect()) as db:
            return [dict(row) for row in db.execute(
                "SELECT * FROM prepared_content ORDER BY provider_id,item_id LIMIT ? OFFSET ?",(limit,offset))]
