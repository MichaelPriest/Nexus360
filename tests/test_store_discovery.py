import json
import unittest
from pathlib import Path
from core.store.catalog import load_catalog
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

    def test_reviewed_community_ports_are_discovery_only(self):
        raw = (Path(__file__).resolve().parents[1] / "release" / "community-ports-discovery.json").read_bytes()
        items = load_discovery(raw)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["item_id"], "dusklight-xenon")
        self.assertEqual(items[0]["state"], "requires_assets")
        self.assertFalse(items[0]["installable"])
        with self.assertRaises(ValueError):
            load_catalog(raw)
