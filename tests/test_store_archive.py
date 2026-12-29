import tempfile
import unittest
import zipfile
from pathlib import Path
from core.store.archive import inspect_zip

class ArchiveTests(unittest.TestCase):
    def test_layout(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"test.zip"
            for names in (["../escape"],["Game.xex","game.xex"],["a","a/b"],["C:/game"]):
                with zipfile.ZipFile(p,"w") as z:
                    for name in names:
                        z.writestr(name,b"abc")
                with self.assertRaises(ValueError):
                    inspect_zip(p)
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("Game/default.xex",b"abc")
            self.assertEqual(inspect_zip(p)["expanded_bytes"],3)
            with self.assertRaises(ValueError):
                inspect_zip(p,max_bytes=2)
