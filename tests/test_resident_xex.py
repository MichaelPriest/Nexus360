import hashlib
import pathlib
import struct
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from verify_resident_xex import BASE, inspect


def fixture(marker=b""):
    # Synthetic structural unit-test fixture; never shipped as an XEX.
    data = bytearray(4096 + 4096)
    security, payload, fmt, imports = 56, 4096, 496, 4084
    struct.pack_into(">4s5I", data, 0, b"XEX2", 0xA, payload, 0, security, 4)
    for i, pair in enumerate(((0x10100, BASE + 4096), (0x10201, BASE),
                              (0x3FF, fmt), (0x103FF, imports))):
        struct.pack_into(">II", data, 24 + 8*i, *pair)
    struct.pack_into(">II", data, security, 0x184+48, 8192)
    struct.pack_into(">II", data, security + 0x10C, 0x10000000, BASE)
    struct.pack_into(">I", data, security + 0x180, 2)
    struct.pack_into(">IHHII", data, fmt, 16, 0, 1, 4096, 0)
    struct.pack_into(">III", data, imports, 12, 0, 0)
    data[payload:payload+4] = b"MZ\x90\0"
    struct.pack_into("<I", data, payload+0x3C, 64)
    data[payload+64:payload+68] = b"PE\0\0"
    struct.pack_into("<H", data, payload+68, 0x1F2)
    struct.pack_into("<H", data, payload+88, 0x10B)
    struct.pack_into("<I", data, payload+104, 4096)
    struct.pack_into("<I", data, payload+116, BASE)
    data[payload+512:payload+512+len(marker)] = marker
    # The zero-filled second page is only a synthetic test input.
    next_digest = bytes(20)
    for page, page_type in ((1, 0x11), (0, 0x13)):
        at = security + 0x184 + page*24
        desc = struct.pack(">I", page_type) + next_digest
        data[at:at+24] = desc
        block = data[payload:payload+4096] if page == 0 else bytes(4096)
        next_digest = hashlib.sha1(block+desc).digest()
    data[security+0x114:security+0x128] = next_digest
    refresh(data)
    return data


def refresh(data):
    data[56+0x164:56+0x178] = hashlib.sha1(data[56+0x17C:4096]+data[:64]).digest()


class ResidentXex(unittest.TestCase):
    def test_system_dll(self):
        self.assertEqual(inspect(fixture())["module_flags"], "0xa")

    def test_diagnostic_build_stamp(self):
        prefix = b"NexusConnect build "
        sha = "a" * 40
        marker = prefix + sha.encode() + b"\0"
        self.assertEqual(inspect(fixture(marker), expected_build=sha)["diagnostic_build"], sha)
        self.assertNotIn("diagnostic_build", inspect(fixture()))
        for data, expected in ((fixture(), sha), (fixture(marker), "b"*40),
                               (fixture(marker), "a"*39),
                               (fixture(prefix + b"a"*41 + b"\0"), None),
                               (fixture(marker + marker), None)):
            with self.subTest(expected=expected), self.assertRaises(ValueError):
                inspect(data, expected_build=expected)

    def test_network_protocol_marker(self):
        marker = b"NexusConnect network observation v1\0"
        build = b"NexusConnect build " + b"a" * 40 + b"\0"
        self.assertEqual(inspect(fixture(build + marker))["network_observation_protocol"], 1)
        self.assertNotIn("network_observation_protocol", inspect(fixture(build)))
        for value in (marker, build + marker + marker):
            with self.assertRaises(ValueError):
                inspect(fixture(value))

    def test_reject_invalid(self):
        for offset, value in ((4, 1), (4, 8), (8, 1), (20, 500),
                              (28, BASE), (36, BASE+4096), (56+0x10C, 0),
                              (56+4, 0x40000), (496+8, 0xffffffff), (4084, 8)):
            data = fixture()
            struct.pack_into(">I", data, offset, value)
            refresh(data)
            with self.subTest(offset=offset, value=value), self.assertRaises(ValueError):
                inspect(data)
        data = fixture()
        data[56+0x164] ^= 1
        with self.assertRaises(ValueError):
            inspect(data)
        data = fixture()
        data[-1] ^= 1
        with self.assertRaises(ValueError):
            inspect(data)
        with self.assertRaises(ValueError):
            inspect(fixture()[:-1])
        with self.assertRaises(ValueError):
            inspect(fixture(), BASE + 4096)


if __name__ == "__main__":
    unittest.main()
