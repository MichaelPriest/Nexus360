import hashlib
import tempfile
import unittest
from pathlib import Path
from core.store.staging import Staging
from core.store.installer import install_file

class InstallerTests(unittest.TestCase):
    def test_install(self):
        with tempfile.TemporaryDirectory() as root:
            s=Staging(Path(root)/"stage")
            s.paths("job")[1].write_bytes(b"abc")
            dest=Path(root)/"installed"
            digest=hashlib.sha256(b"abc").hexdigest()
            with self.assertRaises(ValueError):
                install_file(s,"job",dest,"item",3,"0"*64)
            target=install_file(s,"job",dest,"item",3,digest)
            self.assertEqual(target.read_bytes(),b"abc")
            with self.assertRaises(FileExistsError):
                install_file(s,"job",dest,"item",3,digest)
