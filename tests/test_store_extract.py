import tempfile
import unittest
import zipfile
from pathlib import Path
from core.store.archive import extract_zip

class ExtractTests(unittest.TestCase):
    def test_extract(self):
        with tempfile.TemporaryDirectory() as root:
            root=Path(root)
            archive=root/"game.zip"
            stage=root/"stage"
            with zipfile.ZipFile(archive,"w") as z:
                z.writestr("Game/default.xex",b"fixture")
            result=extract_zip(archive,stage)
            self.assertEqual((result/"Game/default.xex").read_bytes(),b"fixture")
            with zipfile.ZipFile(archive,"w") as z:
                z.writestr("../escape",b"bad")
            with self.assertRaises(ValueError):
                extract_zip(archive,stage)
            self.assertEqual(list(stage.iterdir()),[result])
