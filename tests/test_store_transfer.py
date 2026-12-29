import io
import tempfile
import unittest
from core.store.staging import Staging
from core.store.transfer import write_response

class TransferTests(unittest.TestCase):
    def test_resume(self):
        with tempfile.TemporaryDirectory() as root:
            s = Staging(root)
            p, _ = s.paths("job")
            p.write_bytes(b"abc")
            h = {"Content-Length":"3","Content-Range":"bytes 3-5/6","ETag":'"v1"'}
            self.assertEqual(write_response(s,"job",io.BytesIO(b"def"),206,h,6,'"v1"'),6)
            self.assertEqual(p.read_bytes(),b"abcdef")
    def test_truncated(self):
        with tempfile.TemporaryDirectory() as root:
            s = Staging(root)
            with self.assertRaises(IOError):
                write_response(s,"job",io.BytesIO(b"a"),200,{"Content-Length":"3"},3)
