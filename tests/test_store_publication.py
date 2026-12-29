import hashlib
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from core.store.staging import Staging
from core.store.library import Library
from core.store.publication import prepare_and_register

class PublicationTests(unittest.TestCase):
    def test_publish(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            staging=Staging(root/"stage")
            source=staging.paths("job")[1]
            with zipfile.ZipFile(source,"w") as z:
                z.writestr("default.xex",b"fixture")
            data=source.read_bytes()
            library=Library(root/"library.db",root/"content")
            args=(staging,library,"job","local","game",len(data),hashlib.sha256(data).hexdigest(),"archive")
            result=prepare_and_register(*args)
            self.assertEqual(len(library.page()),1)
            with self.assertRaises(sqlite3.IntegrityError):
                prepare_and_register(*args)
            self.assertEqual(list((library.root/"local").iterdir()),[Path(result["path"])])
