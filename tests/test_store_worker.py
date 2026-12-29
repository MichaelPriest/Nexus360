import hashlib
import tempfile
import unittest
from pathlib import Path
from core.store.jobs import JobQueue
from core.store.staging import Staging
from core.store.worker import run_once

class WorkerTests(unittest.TestCase):
    def test_verified(self):
        with tempfile.TemporaryDirectory() as root:
            q = JobQueue(Path(root)/"jobs.db")
            s = Staging(Path(root)/"staging")
            job = q.enqueue("local","fixture")
            def resolve(provider,item):
                return dict(url="https://example.org/fixture",size_bytes=3,sha256=hashlib.sha256(b"abc").hexdigest())
            def transport(staging,ident,*args):
                staging.paths(ident)[0].write_bytes(b"abc")
                return 3
            self.assertEqual(run_once(q,s,resolve,{"example.org"},transport=transport),"verified")
            self.assertEqual(q.page()[0]["state"],"verified")
            self.assertEqual(s.paths(job["id"])[1].read_bytes(),b"abc")
