import json
import unittest
from core.store.title_updates import normalize, MAX_BYTES


class TitleUpdatesTest(unittest.TestCase):
    def review(self, rows, **kwargs):
        context = dict(title_id="1234abcd", base_version="00010002",
                       media_id="abcdef12")
        context.update(kwargs)
        return normalize(json.dumps(rows).encode(), **context)

    def test_metadata_projection(self):
        report = self.review([
            {"TitleUpdateID": 1, "version": "2", "filesize": 1024,
             "url": "https://invalid.example/file", "filename": "../unsafe",
             "media_id": "ffffffff"},
            {"TitleUpdateID": 2, "version": 3, "filesize": "2048"},
        ])
        self.assertEqual(report["request_context"]["title_id"], "1234ABCD")
        self.assertEqual(report["request_context"]["media_id"], "ABCDEF12")
        self.assertEqual(report["items"][0]["update_id"], 2)
        self.assertFalse(report["source_authenticated"])
        self.assertFalse(report["install_allowed"])
        self.assertNotIn("url", str(report))
        self.assertNotIn("filename", str(report))
        self.assertTrue(all(x["compatibility"] == "unverified" for x in report["items"]))

    def test_empty(self):
        self.assertEqual(self.review([])["items"], [])

    def test_invalid_identity(self):
        for args in ({"title_id": "00000000"}, {"title_id": "../12345"},
                     {"base_version": "1"}, {"media_id": "00000000"}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.review([], **args)

    def test_invalid_rows(self):
        valid = {"TitleUpdateID": 1, "version": 2, "filesize": 1}
        for rows in ({}, [None], [dict(valid, version=True)],
                     [dict(valid, filesize=-1)], [dict(valid, TitleUpdateID=0)],
                     [valid, valid], [valid] * 257):
            with self.subTest(rows=str(rows)[:80]), self.assertRaises(ValueError):
                self.review(rows)

    def test_reject_duplicate_fields_and_limits(self):
        for raw in (b'[{"version":1,"version":2}]', b'[NaN]', b'\xff',
                    b' ' * (MAX_BYTES + 1)):
            with self.subTest(raw=raw[:50]), self.assertRaises(ValueError):
                normalize(raw, title_id="12345678", base_version="00010002")


if __name__ == "__main__":
    unittest.main()
