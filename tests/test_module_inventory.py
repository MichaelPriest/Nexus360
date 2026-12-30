import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import review_module_inventory as inventory
from resident_preflight import check_map
from verify_resident_xex import BASE, inspect
from test_resident_xex import fixture


def row(name, base, size):
    # Artificial listing text matching only the documented format.
    return (f"{name}\n"
            f"    BaseAddress: 0x{base:016X}\n"
            f"    Size:        0x{size:X}\n"
            "    Timestamp:   December 30, 2026 (10:00:00)\n"
            "    Checksum:    0x0\n"
            "    DataAddress: 0x0000000000000000\n"
            "    DataSize:    0x0\n\n")


class Inventory(unittest.TestCase):
    def setUp(self):
        self.image = inspect(fixture())

    def test_boundary_and_encoding(self):
        text = row("left.xex", BASE-4096, 4096) + row("right.xex", BASE+8192, 4096)
        for raw in (text.encode(), text.replace("\n", "\r\n").encode("utf-16"), text.encode("utf-8-sig")):
            report = inventory.review(raw, self.image)
            self.assertEqual(report["collisions"], [])
            self.assertFalse(report["installation_authorized"])
            self.assertIn("loaded-modules-only", report["coverage"])
        report = inventory.review(row("other.xex", BASE-4096,4097).encode(), self.image)
        self.assertEqual(report["collisions"], ["other.xex"])

    def test_errors_and_ambiguity(self):
        good = row("other.xex", BASE, 4096)
        for text in (good + "[Error]: connection failed\n", good.replace("Size:", "Unknown:"),
                     good.split("    DataSize")[0], good + good,
                     row("A", BASE, 4096)+row("B",BASE+1,4096),
                     row("A", 0xfffffffe, 4), row("A", BASE,0),
                     row("A", 0x100000000,1), good.replace("0x0000000091440000","0xZZ"),
                     "", good + "extra\n", good.replace("    Checksum:", "    DataSize:")):
            with self.subTest(text=text[:60]), self.assertRaises(ValueError):
                inventory.review(text.encode(), self.image)

    def test_not_a_complete_map(self):
        modules = inventory.parse_listing(row("other.xex", BASE-4096,4096).encode())
        partial = {"schema":"nexus-module-map-v1", "kernel":"2.0.17559.0",
                   "captured_utc":"2026-12-30T10:00:00Z", "scope":"loaded-modules-only", "modules":modules}
        with self.assertRaises(ValueError):
            check_map(partial,self.image)


if __name__ == "__main__":
    unittest.main()
