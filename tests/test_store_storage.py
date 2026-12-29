import tempfile
import unittest
from collections import namedtuple
from core.store.staging import Staging
from core.store.storage import check_capacity

class StorageTests(unittest.TestCase):
    def test_capacity(self):
        with tempfile.TemporaryDirectory() as root:
            s = Staging(root)
            usage = lambda path: namedtuple("Usage", "free")(90)
            self.assertFalse(check_capacity(s,"job",100,10,usage)["allowed"])
            s.paths("job")[0].write_bytes(b"x"*20)
            self.assertTrue(check_capacity(s,"job",100,10,usage)["allowed"])
            self.assertFalse(check_capacity(s,"job",100,11,usage)["allowed"])
