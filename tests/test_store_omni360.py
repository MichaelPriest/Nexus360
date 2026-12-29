import json
from pathlib import Path
import tempfile
import unittest

from core.store.omni360 import load_omni_featured
from core.store.discovery_registry import DiscoveryRegistry


def featured():
    return dict(events=[], rotation=[], homebrew=[
        dict(name="Example App", kind="app", url="https://example.invalid/app", installable=True)
    ], ports=[
        dict(name="Example Port", repo="example/port", game={"url": "https://example.invalid/game"}),
        dict(name="Multi Asset Port", game=[{}, {}], xex="custom.xex"),
        dict(name="Standalone Port", url="https://example.invalid/release"),
    ])


def encode(doc):
    return json.dumps(doc).encode()


class OmniTests(unittest.TestCase):
    def test_real_shape_is_metadata_only(self):
        entries = load_omni_featured(encode(featured()))
        self.assertEqual([e["kind"] for e in entries], ["homebrew", "port", "port", "port"])
        self.assertEqual([e["state"] for e in entries],
                         ["unverified", "requires_assets", "requires_assets", "unverified"])
        for e in entries:
            self.assertEqual(set(e), {"provider_id", "item_id", "title", "kind", "state", "installable"})
            self.assertEqual(e["provider_id"], "omni360")
            self.assertIs(e["installable"], False)

    def test_ids_stable_on_update_and_reordering(self):
        doc = featured()
        before = {e["title"]: e["item_id"] for e in load_omni_featured(encode(doc))}
        doc["ports"].reverse()
        doc["ports"][0]["url"] = "https://example.invalid/new"
        self.assertEqual(before, {e["title"]: e["item_id"] for e in load_omni_featured(encode(doc))})

    def test_rejects_bad_schema_and_duplicate(self):
        for doc in ({}, {"homebrew": [], "ports": "x"},
                    {"homebrew": [], "ports": [{"name":"a", "game":"x"}]},
                    {"homebrew": [], "ports": [{"name":"a", "game":[1]}]},
                    {"homebrew": [], "ports": [{"name":"a"}, {"name":"A"}]},
                    {"homebrew": [], "ports": [{"name":"\n"}]},
                    {"homebrew": [], "ports": [{}]*4097}):
            with self.subTest(doc_type=type(doc).__name__), self.assertRaises(ValueError):
                load_omni_featured(encode(doc))
        with self.assertRaises(ValueError):
            load_omni_featured(b"x"*(2*1024*1024+1))

    def test_registry_filters_pages_and_is_immutable(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d)/"featured.json"
            source.write_bytes(encode(featured()))
            manifest = Path(d)/"other.json"
            manifest.write_bytes(encode(dict(version=1, provider_id="other", items=[
                dict(item_id="port", title="Alternate Port", kind="port", state="requires_pc")
            ])))
            registry = DiscoveryRegistry([manifest], [source])
            first = registry.page(limit=2, kind="port")
            self.assertEqual(first["total"], 4)
            self.assertEqual(first["next_offset"], 2)
            self.assertEqual(registry.page(2, 2, kind="port")["next_offset"], None)
            result = registry.page(provider="omni360", query="EXAMPLE", kind="port")
            self.assertEqual(result["total"], 1)
            result["items"][0]["installable"] = True
            self.assertFalse(registry.page(provider="omni360", query="example", kind="port")["items"][0]["installable"])
            with self.assertRaises(ValueError):
                DiscoveryRegistry(omni_featured=[source, source])
            for kwargs in ({"limit":0}, {"offset":-1}, {"kind":"invalid"}, {"query":"\n"}, {"provider":"../bad"}):
                with self.assertRaises(ValueError):
                    registry.page(**kwargs)
