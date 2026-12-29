import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path
from core.store.staging import Staging
from core.store.install_plan import prepare_install

class InstallPlanTests(unittest.TestCase):
    def test_zip(self):
        with tempfile.TemporaryDirectory() as root:
            root=Path(root)
            staging=Staging(root/"stage")
            source=staging.paths("job")[1]
            with zipfile.ZipFile(source,"w") as z:
                z.writestr("Game/default.xex",b"fixture")
            data=source.read_bytes()
            args=(staging,"job",root/"dest","item",len(data),hashlib.sha256(data).hexdigest())
            with self.assertRaises(ValueError):
                prepare_install(*args,"xex")
            result=prepare_install(*args,"archive")
            self.assertEqual(result["state"],"prepared")
            self.assertEqual((Path(result["path"])/"Game/default.xex").read_bytes(),b"fixture")
