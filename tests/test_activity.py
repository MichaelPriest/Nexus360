import unittest
from core.simulator.activity import ActivityJournal

class ActivityTest(unittest.TestCase):
    def test_retention(self):
        journal = ActivityJournal(2)
        for _ in range(3):
            journal.record("media_changed")
        page = journal.page(0, 1)
        self.assertTrue(page["gap"])
        self.assertEqual(page["next_cursor"], 2)
        self.assertEqual(journal.page(2)["items"][0]["sequence"], 3)
        self.assertFalse(journal.page(2)["gap"])

    def test_invalid(self):
        journal = ActivityJournal()
        for cursor in (-1, True, 1):
            with self.assertRaises(ValueError):
                journal.page(cursor)
        with self.assertRaises(ValueError):
            journal.record("secret")
