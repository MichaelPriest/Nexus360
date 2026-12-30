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



    def test_maintenance_preserves_pending_jobs_and_survives_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "jobs.sqlite"
            queue = JobQueue(path)
            paused = queue.enqueue("provider", "first")
            queue.transition(paused["id"], "pause")
            waiting = queue.enqueue("provider", "second")
            self.assertTrue(queue.begin_maintenance())
            self.assertFalse(queue.begin_maintenance())
            self.assertIsNone(queue.claim_next())
            reopened = JobQueue(path)
            self.assertIsNone(reopened.claim_next())
            self.assertEqual({r["id"]:r["state"] for r in reopened.page()},
                             {paused["id"]:"paused", waiting["id"]:"queued"})
            self.assertTrue(reopened.end_maintenance())
            self.assertFalse(reopened.end_maintenance())
            self.assertEqual(reopened.claim_next()["id"], waiting["id"])

    def test_maintenance_rejects_active_transfer_and_verification(self):
        with tempfile.TemporaryDirectory() as folder:
            queue = JobQueue(Path(folder) / "jobs.sqlite")
            job = queue.enqueue("provider", "first")
            queue.claim_next()
            self.assertFalse(queue.begin_maintenance())
            queue.finish_transfer(job["id"], True)
            self.assertFalse(queue.begin_maintenance())
            queue.finish_verification(job["id"], True)
            self.assertTrue(queue.begin_maintenance())

    def test_maintenance_rejects_unknown_state(self):
        from contextlib import closing
        with tempfile.TemporaryDirectory() as folder:
            queue = JobQueue(Path(folder) / "jobs.sqlite")
            job = queue.enqueue("provider", "first")
            with closing(queue.connect()) as db, db:
                db.execute("UPDATE jobs SET state='unexpected' WHERE id=?", (job["id"],))
            self.assertFalse(queue.begin_maintenance())

    def test_maintenance_claim_race_has_one_winner(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        with tempfile.TemporaryDirectory() as folder:
            queue = JobQueue(Path(folder) / "jobs.sqlite")
            queue.enqueue("provider", "first")
            barrier = Barrier(2)
            def claim():
                barrier.wait()
                return queue.claim_next() is not None
            def hold():
                barrier.wait()
                return queue.begin_maintenance()
            with ThreadPoolExecutor(max_workers=2) as pool:
                a, b = pool.submit(claim), pool.submit(hold)
                self.assertNotEqual(a.result(), b.result())
