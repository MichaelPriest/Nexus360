"""Repository-owned distribution metadata: no upstream download or arbitrary URL."""
import json
from pathlib import Path
import re
import unittest
from urllib.parse import urlsplit


class DirectStoreManifest(unittest.TestCase):
    def test_curated_manifest(self):
        root = Path(__file__).resolve().parents[1]
        manifest = json.loads((root / "release/direct-store.json").read_text())
        self.assertEqual(manifest["version"], 1)
        self.assertTrue(0 < len(manifest["items"]) <= 32)
        seen = set()
        for item in manifest["items"]:
            self.assertNotIn(item["id"], seen)
            seen.add(item["id"])
            self.assertRegex(item["filename"], r"^[A-Za-z0-9_-][A-Za-z0-9_.-]{0,123}\.zip$")
            self.assertTrue(re.fullmatch(r"[0-9a-f]{64}", item["sha256"]))
            self.assertTrue(0 < item["size_bytes"] <= 32 * 1024 * 1024)
            url = urlsplit(item["url"])
            self.assertEqual((url.scheme, url.netloc), ("https", "github.com"))
            self.assertFalse(url.query or url.fragment)
            self.assertIn("/releases/download/", url.path)
            self.assertEqual(url.path.rsplit("/", 1)[1], item["filename"])
            self.assertIs(type(item["requires_assets"]), bool)
        self.assertTrue(manifest["items"][0]["requires_assets"])


if __name__ == "__main__":
    unittest.main()
