import unittest
from core.store.bandwidth import Bandwidth

class BandwidthTests(unittest.TestCase):
    def test_pacing(self):
        t = [0.0]
        def sleep(seconds):
            t[0] += seconds
        b = Bandwidth(64, 32, lambda: t[0], sleep)
        self.assertTrue(b.wait(65536))
        self.assertAlmostEqual(t[0], 1)
        self.assertTrue(b.wait(65536, gaming=True))
        self.assertAlmostEqual(t[0], 3)
        self.assertFalse(b.wait(65536, cancelled=lambda: True))
    def test_bounds(self):
        with self.assertRaises(ValueError):
            Bandwidth(0, 1)
