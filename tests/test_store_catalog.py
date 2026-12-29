import json
import unittest
from core.store.catalog import load_catalog

class StoreCatalogTest(unittest.TestCase):
    def setUp(self):
        self.item = dict(item_id="demo", title="Homebrew demo", kind="homebrew", format="xex", size_bytes=123, sha256="A"*64)
        self.doc = dict(version=1, provider_id="local", items=[self.item])

    def load(self):
        return load_catalog(json.dumps(self.doc).encode())

    def test_valid(self):
        self.assertEqual(self.load()[0]["sha256"], "a"*64)

    def test_port(self):
        self.item['kind'] = 'port'
        self.assertEqual(self.load()[0]['kind'], 'port')

    def test_duplicate(self):
        self.doc["items"].append(self.item.copy())
        with self.assertRaises(ValueError):
            self.load()

    def test_invalid_fields(self):
        for key, value in (("size_bytes", True), ("sha256", "bad"), ("item_id", "../bad"), ("kind", []), ("format", "exe"), ("title_id", "123"), ("title", " ")):
            with self.subTest(key=key):
                original = self.item.copy()
                self.item[key] = value
                with self.assertRaises(ValueError):
                    self.load()
                self.item.clear()
                self.item.update(original)

    def test_untrusted_source_not_forwarded(self):
        self.item["source"] = "https://example.invalid/file"
        self.assertNotIn("source", self.load()[0])

if __name__ == "__main__":
    unittest.main()
