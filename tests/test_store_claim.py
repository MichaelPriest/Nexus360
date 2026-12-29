import tempfile
import unittest
from pathlib import Path
from core.store.jobs import JobQueue

class ClaimTests(unittest.TestCase):
    def test_claim(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/"jobs.db"
            q = JobQueue(path)
            a = q.enqueue("provider","a")
            b = q.enqueue("provider","b")
            q.set_priority(b["id"],2)
            q = JobQueue(path)
            self.assertIsNone(q.claim_next(True,False))
            self.assertEqual(q.claim_next()["id"],b["id"])
            self.assertIsNone(q.claim_next())
            self.assertEqual(q.enqueue("provider","b")["id"],b["id"])
