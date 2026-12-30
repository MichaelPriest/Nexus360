import sqlite3
import tempfile
import unittest
from pathlib import Path
import json

from scripts.import_godsend_library import convert
from core.store.catalog import load_catalog
from core.store.discovery import load_discovery


class GodsendLibrary(unittest.TestCase):
    def test_local_metadata_only(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "content.db"
            with sqlite3.connect(path) as con:
                con.execute("CREATE TABLE ContentItems(TitleId INTEGER, TitleName TEXT, Directory TEXT)")
                con.executemany("INSERT INTO ContentItems VALUES(?,?,?)", [
                    (1, "Local title", "private path"), (1, "Local title", "private path2"),
                    (-1, "Unsigned title", "private path3"), (0, "Invalid", "private")])
            before = path.read_bytes()
            out = convert(path)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(out["provider_id"], "godsend-local")
            self.assertEqual([x["item_id"] for x in out["items"]], ["godsend-00000001", "godsend-ffffffff"])
            self.assertNotIn("private", json.dumps(out))
            raw = json.dumps(out).encode()
            self.assertTrue(all(not x["installable"] for x in load_discovery(raw)))
            with self.assertRaises(ValueError):
                load_catalog(raw)

    def test_reject_view_and_invalid_title(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "content.db"
            with sqlite3.connect(path) as con:
                con.execute("CREATE VIEW ContentItems AS SELECT 1 TitleId, 'x' TitleName")
            with self.assertRaises(ValueError):
                convert(path)
            with sqlite3.connect(path) as con:
                con.execute("DROP VIEW ContentItems")
                con.execute("CREATE TABLE ContentItems(TitleId TEXT,TitleName TEXT)")
                con.execute("INSERT INTO ContentItems VALUES('invalid','x')")
            with self.assertRaises(ValueError):
                convert(path)

    def test_omni_snapshot_discovery_only(self):
        raw = (Path(__file__).resolve().parents[1]/"release"/"omni360-discovery.json").read_bytes()
        rows = load_discovery(raw)
        self.assertEqual(len(rows), 46)
        self.assertTrue(all(not r["installable"] and r["provider_id"]=="omni360" for r in rows))
        self.assertTrue(all(set(r)=={"item_id","title","kind","state"} for r in json.loads(raw)["items"]))
        with self.assertRaises(ValueError):
            load_catalog(raw)


    def test_auto_publish_godsend_snapshot_without_manifest(self):
        from core.store.discovery_registry import DiscoveryRegistry
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "content.db"
            with sqlite3.connect(path) as con:
                con.execute("CREATE TABLE ContentItems(TitleId INTEGER, TitleName TEXT)")
                con.execute("INSERT INTO ContentItems VALUES(1,'Local title')")
            before = path.read_bytes()
            registry = DiscoveryRegistry(godsend_database=path)
            result = registry.page(provider="godsend-local")
            self.assertEqual(result["total"], 1)
            self.assertEqual(result["items"][0]["title"], "Local title")
            self.assertFalse(result["items"][0]["installable"])
            self.assertEqual(registry.page(provider="godstix")["total"], 0)
            self.assertEqual(path.read_bytes(), before)
