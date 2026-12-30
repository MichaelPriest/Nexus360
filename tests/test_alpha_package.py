import copy
import json
import pathlib
import struct
import sys
import tempfile
import unittest
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import package_alpha as alpha


class AlphaPackage(unittest.TestCase):
    def setUp(self):
        self.sources = json.loads((ROOT / "release/alpha1-sources.json").read_text())

    def test_source_run_binding(self):
        entry = self.sources["artifacts"]["xex"]
        run = dict(id=entry["run"], name=entry["workflow"], head_sha=self.sources["source_commit"],
                   event="push", status="completed", conclusion="success")
        artifact = dict(id=entry["id"], name=entry["name"], expired=False, workflow_run={"id": entry["run"]})
        alpha.verify_run(self.sources, "xex", run, artifact)
        for change in ({"conclusion": "failure"}, {"head_sha": "0" * 40}, {"event": "pull_request"}, {"status": "queued"}):
            with self.assertRaises(ValueError):
                alpha.verify_run(self.sources, "xex", run | change, artifact)
        for change in ({"expired": True}, {"id": 1}, {"workflow_run": {"id": 2}}):
            with self.assertRaises(ValueError):
                alpha.verify_run(self.sources, "xex", run, artifact | change)
        invalid = copy.deepcopy(self.sources)
        invalid["artifacts"]["xex"]["id"] = True
        with self.assertRaises(ValueError):
            alpha.check_sources(invalid)

    def test_formats_reject_substitutions(self):
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            xex = root / "test.xex"
            xex.write_bytes(b"XEX2" + struct.pack(">I", 1) + bytes(5000))
            alpha.check_xex(xex)
            xex.write_bytes(b"XEX2" + struct.pack(">I", 8) + bytes(5000))
            with self.assertRaises(ValueError):
                alpha.check_xex(xex)
            exe = root / "test.exe"
            data = bytearray(256)
            data[:2] = b"MZ"
            struct.pack_into("<I", data, 60, 64)
            data[64:68] = b"PE\0\0"
            struct.pack_into("<H", data, 68, 0x8664)
            struct.pack_into("<H", data, 88, 0x20b)
            exe.write_bytes(data)
            alpha.check_exe(exe)
            struct.pack_into("<H", data, 68, 0x14c)
            exe.write_bytes(data)
            with self.assertRaises(ValueError):
                alpha.check_exe(exe)
            apk = root / "test.apk"
            with zipfile.ZipFile(apk, "w") as archive:
                archive.writestr("AndroidManifest.xml", b"manifest fixture")
                archive.writestr("classes.dex", b"dex fixture")
            alpha.check_apk(apk)
            with zipfile.ZipFile(apk, "w") as archive:
                archive.writestr("classes.dex", b"dex fixture")
            with self.assertRaises(ValueError):
                alpha.check_apk(apk)
            with self.assertRaises(ValueError):
                alpha.stage(self.sources, root, root)


if __name__ == "__main__":
    unittest.main()
