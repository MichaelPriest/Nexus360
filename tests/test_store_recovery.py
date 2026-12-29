import tempfile
import unittest
from pathlib import Path
from core.store.jobs import JobQueue

class RecoveryTests(unittest.TestCase):
    def test_recovery(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/"jobs.db"
            q = JobQueue(path)
            job = q.enqueue("provider","game")
            q.claim_next()
            q = JobQueue(path)
            self.assertEqual(q.recover_interrupted(),1)
            self.assertEqual(q.recover_interrupted(),0)
            self.assertEqual(q.page()[0]["state"],"paused")
            q.transition(job["id"],"resume")
            self.assertEqual(q.claim_next()["id"],job["id"])
            q.finish_transfer(job["id"],True)
            self.assertEqual(q.page()[0]["state"],"verifying")
            self.assertEqual(q.recover_interrupted(),1)
