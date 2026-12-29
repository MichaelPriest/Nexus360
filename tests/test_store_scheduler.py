import unittest
from core.store.scheduler import select_job

class SchedulerTests(unittest.TestCase):
    def test_selection(self):
        jobs = [dict(id="a",state="queued",created_at=1),dict(id="b",state="queued",created_at=2,priority=2)]
        self.assertEqual(select_job(jobs),"b")
        self.assertIsNone(select_job(jobs,True,False))
        jobs[1]["priority"]=0
        self.assertEqual(select_job(jobs),"a")
        jobs[1]["state"]="transferring"
        self.assertIsNone(select_job(jobs))
        jobs[1]["state"]="paused"
        self.assertEqual(select_job(jobs),"a")
