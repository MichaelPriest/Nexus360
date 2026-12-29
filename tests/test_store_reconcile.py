import tempfile
import unittest
from pathlib import Path
from core.store.library import Library
from core.store.reconcile import audit_library

class ReconcileTests(unittest.TestCase):
    def test_audit(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/"content"
            provider=root/"local"
            provider.mkdir(parents=True)
            library=Library(Path(temp)/"library.db",root)
            item=provider/"game.package"
            item.write_bytes(b"fixture")
            library.register("local","game",dict(state="prepared",kind="xex",path=str(item)))
            orphan=provider/"nexus-extract-orphan"
            orphan.mkdir()
            item.unlink()
            self.assertEqual(audit_library(library),dict(missing=["local/game.package"],unregistered_candidates=["local/nexus-extract-orphan"]))
            self.assertTrue(orphan.exists())
