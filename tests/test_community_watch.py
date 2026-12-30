import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import community_watch as watch


class Watch(unittest.TestCase):
    def test_changes_and_failure_not_unchanged(self):
        entries = [{"repo": f"owner/{n}", "branch": "main", "reviewed": "a"*40}
                   for n in ("same", "new", "bad")]
        def lookup(repo, branch):
            if repo.endswith("bad"):
                raise OSError("offline")
            return "a"*40 if repo.endswith("same") else "b"*40
        result = watch.compare({"sources": entries}, lookup)
        self.assertEqual([r["status"] for r in result["results"]],
                         ["unchanged", "review-required", "lookup-failed"])
        self.assertIsNone(result["results"][-1]["observed"])

    def test_invalid_registry(self):
        row = {"repo": "owner/repo", "branch": "main", "reviewed": "a"*40}
        for entries in ([row,row], [row | {"repo": "../bad/path"}],
                        [row | {"branch": "--flag"}], [row | {"reviewed": "123"}]):
            with self.assertRaises(ValueError):
                watch.compare({"sources":entries}, lambda *_:"a"*40)


if __name__ == "__main__":
    unittest.main()
