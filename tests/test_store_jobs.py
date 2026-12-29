import tempfile
import unittest
from pathlib import Path
from core.store.jobs import JobQueue

class JobQueueTests(unittest.TestCase):
    def test_persistence_and_lifecycle(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "jobs.sqlite"
            queue = JobQueue(path)
            job = queue.enqueue("provider", "port")
            self.assertEqual(queue.enqueue("provider", "port")["id"], job["id"])
            queue.transition(job["id"], "pause")
            queue = JobQueue(path)
            self.assertEqual(queue.page()[0]["state"], "paused")
            self.assertEqual(queue.transition(job["id"], "resume")["state"], "queued")
            queue.transition(job["id"], "cancel")
            with self.assertRaises(ValueError):
                queue.transition(job["id"], "resume")
            self.assertNotEqual(queue.enqueue("provider", "port")["id"], job["id"])
    def test_invalid_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            queue = JobQueue(Path(folder) / "jobs.sqlite")
            with self.assertRaises(ValueError):
                queue.enqueue("../bad", "port")
