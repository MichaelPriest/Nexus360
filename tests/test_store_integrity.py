import hashlib
import io
import unittest
from core.store.integrity import verify_stream

class IntegrityTests(unittest.TestCase):
    def test_valid(self):
        data = b"authorized fixture"
        self.assertTrue(verify_stream(io.BytesIO(data), len(data), hashlib.sha256(data).hexdigest()))
    def test_mismatch(self):
        digest = hashlib.sha256(b"abc").hexdigest()
        for data in (b"ab", b"abcd", b"xyz"):
            self.assertFalse(verify_stream(io.BytesIO(data), 3, digest))
    def test_invalid_metadata(self):
        with self.assertRaises(ValueError):
            verify_stream(io.BytesIO(b"a"), 1, "bad")
