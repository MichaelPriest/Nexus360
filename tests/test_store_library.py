import sqlite3
import tempfile
import unittest
from pathlib import Path
from core.store.library import Library

class LibraryTests(unittest.TestCase):
    def test_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/"content"
            root.mkdir()
            item=root/"game"
            item.mkdir()
            db=Path(temp)/"library.db"
            library=Library(db,root)
            record=dict(state="prepared",kind="zip",path=str(item))
            library.register("local","game",record)
            self.assertEqual(Library(db,root).page()[0]["relative_path"],"game")
            with self.assertRaises(sqlite3.IntegrityError):
                library.register("local","game",record)
            with self.assertRaises(ValueError):
                library.register("local","outside",dict(record,path=temp))
