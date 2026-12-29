import json
import unittest
from core.store.discovery import load_discovery

class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.item = dict(item_id="zelda-port", title="Example port", kind="port", state="requires_assets")
    def load(self, items):
        return load_discovery(json.dumps(dict(version=1, provider_id="example", items=items)).encode())
    def test_metadata_only(self):
        self.item["source"] = "https://example.invalid/file"
        self.item["installable"] = True
        result = self.load([self.item])[0]
        self.assertFalse(result["installable"])
        self.assertNotIn("source", result)
        self.assertEqual(result["state"], "requires_assets")
    def test_duplicate(self):
        with self.assertRaises(ValueError):
            self.load([self.item, self.item])
    def test_invalid_state(self):
        self.item["state"] = "available"
        with self.assertRaises(ValueError):
            self.load([self.item])
