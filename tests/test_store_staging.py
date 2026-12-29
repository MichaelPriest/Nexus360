import hashlib
import tempfile
import unittest
from core.store.staging import Staging

class StagingTests(unittest.TestCase):
    def test_promotion(self):
        with tempfile.TemporaryDirectory() as root:
            staging = Staging(root)
            partial, verified = staging.paths("job")
            partial.write_bytes(b"abc")
            with self.assertRaises(ValueError):
                staging.promote("job", 3, hashlib.sha256(b"xyz").hexdigest())
            self.assertTrue(partial.exists())
            self.assertFalse(verified.exists())
            self.assertEqual(staging.promote("job", 3, hashlib.sha256(b"abc").hexdigest()), verified)
            self.assertFalse(partial.exists())
            self.assertEqual(verified.read_bytes(), b"abc")
    def test_path(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                Staging(root).paths("../escape")
