import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import read_map_probe as probe


def fixture(mapped=()):
    rows = [probe.HEADER]
    rows += [f"NEXUS_MAP_PAGE {probe.BASE+i*4096:08X} {int(i in mapped)}" for i in range(32)]
    rows.append(f"NEXUS_MAP_END mapped={len(mapped)}")
    return ("\n".join(rows) + "\n").encode()


class AddressProbe(unittest.TestCase):
    @unittest.skipUnless(shutil.which("gcc"), "host compiler required")
    def test_c_iteration(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = pathlib.Path(tmp) / "test"
            subprocess.run(["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror",
                            str(ROOT/"xbox360/xsdk-map-probe/test_address_probe.c"),
                            "-o", str(exe)], check=True)
            subprocess.run([str(exe)], check=True)

    def test_map_report(self):
        self.assertFalse(probe.parse(fixture())["installation_authorized"])
        self.assertEqual(probe.parse(fixture((0,31)))["mapped"], ["0x91440000","0x9145F000"])
        self.assertEqual(probe.parse(fixture((1,)))["observation"], "mapped-pages-observed")

    def test_bad_report(self):
        raw = fixture()
        for bad in [raw[:-8], raw+raw, raw.replace(b"91441000", b"91440000"),
                    raw.replace(b"mapped=0", b"mapped=1"), raw.replace(b"17559", b"17558"),
                    raw.replace(b"91440000 0", b"91440000 2"), b"\xff", bytes(4097)]:
            with self.subTest(bad=bad[:60]), self.assertRaises(ValueError):
                probe.parse(bad)


if __name__ == "__main__":
    unittest.main()
