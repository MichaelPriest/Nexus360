"""Structural checks for the pinned XSDK system-DLL output, not loader certification."""
import argparse
import hashlib
import json
import pathlib
import re
import struct

BASE = 0x91440000
MAX_IMAGE = 0x20000
BUILD_PREFIX = b"NexusConnect build "
NETWORK_MARKER = b"NexusConnect network observation v1\0"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def u32(data, offset):
    return struct.unpack_from(">I", data, offset)[0]


def inspect(data, base=BASE, expected_build=None):
    require(len(data) <= 2 * MAX_IMAGE and len(data) >= 0x1000, "unexpected file size")
    magic, flags, payload, reserved, security, count = struct.unpack_from(">4s5I", data)
    require(magic == b"XEX2" and flags == 0xA and reserved == 0, "not XSDK system DLL")
    require(0x90000000 <= base < 0xA0000000 and base % 4096 == 0, "invalid base")
    require(1 <= count <= 32 and 24 + count * 8 <= security and
            security + 0x184 <= payload < len(data) and payload % 4096 == 0,
            "invalid header bounds")
    table = {}
    for i in range(count):
        key, value = struct.unpack_from(">II", data, 24 + i * 8)
        require(key not in table, "duplicate optional header")
        table[key] = value
    require(set(table) == {0x10100, 0x10201, 0x103FF, 0x3FF}, "unexpected DLL headers")
    require(table[0x10201] == base, "wrong image base")
    size, image = struct.unpack_from(">II", data, security)
    pages = u32(data, security + 0x180)
    require(size == 0x184 + 24 * pages and pages > 0 and security + size <= payload,
            "invalid security table")
    require(4096 <= image <= MAX_IMAGE and image % 4096 == 0 and base + image <= 0xA0000000 and pages == image // 4096,
            "invalid image extent")
    require(u32(data, security + 0x10C) == 0x10000000 and
            u32(data, security + 0x110) == base, "wrong system-DLL page flag or base")
    require(base + 4096 <= table[0x10100] < base + image and table[0x10100] % 4 == 0,
            "entry outside image")
    digest = hashlib.sha1(data[security + 0x17C:payload] + data[:security + 8]).digest()
    require(data[security + 0x164:security + 0x178] == digest, "header digest mismatch")
    fmt, imports = table[0x3FF], table[0x103FF]
    require(security + size <= fmt and fmt + 8 <= imports and imports + 12 <= payload,
            "invalid format/import positions")
    length, encryption, compression = struct.unpack_from(">IHH", data, fmt)
    require(encryption == 0 and compression == 1 and length >= 16 and
            (length - 8) % 8 == 0 and fmt + length <= imports, "unexpected compression")
    require(u32(data, imports) == payload - imports, "invalid import table extent")
    mapped = encoded = 0
    expanded = bytearray()
    for offset in range(fmt + 8, fmt + length, 8):
        raw, zeros = struct.unpack_from(">II", data, offset)
        require(raw > 0 and raw % 4096 == 0 and zeros % 4096 == 0 and encoded + raw <= len(data) - payload
                and mapped + raw + zeros <= image, "invalid compression block")
        expanded.extend(data[payload + encoded:payload + encoded + raw])
        expanded.extend(bytes(zeros))
        mapped += raw + zeros
        encoded += raw
    require(4096 <= mapped <= image and payload + encoded == len(data), "image length mismatch")
    expanded.extend(bytes(image - mapped))
    # XSDK uses one descriptor per 4 KB page, with a digest chain.
    next_digest = bytes(20)
    for page in reversed(range(pages)):
        at = security + 0x184 + page * 24
        desc = data[at:at+24]
        require(u32(desc, 0) in (0x11, 0x12, 0x13) and desc[4:] == next_digest,
                "invalid page descriptor")
        next_digest = hashlib.sha1(expanded[page*4096:(page+1)*4096] + desc).digest()
    require(next_digest == data[security+0x114:security+0x128], "image digest mismatch")
    entry_page = (table[0x10100] - base) // 4096
    require(u32(data, security + 0x184 + entry_page * 24) == 0x11, "entry not in code page")
    require(expanded[:4] == b"MZ\x90\0", "missing PE header")
    pe = struct.unpack_from("<I", expanded, 0x3C)[0]
    require(64 <= pe <= 4096-248 and expanded[pe:pe+4] == b"PE\0\0"
            and struct.unpack_from("<H", expanded, pe+4)[0] == 0x1F2
            and struct.unpack_from("<H", expanded, pe+24)[0] == 0x10B,
            "not PowerPC BE PE32")
    require(struct.unpack_from("<I", expanded, pe+24+16)[0] == table[0x10100]-base
            and struct.unpack_from("<I", expanded, pe+24+28)[0] == base,
            "PE and XEX entry/base disagree")
    report = {"module_flags": hex(flags), "base": hex(base), "entry": hex(table[0x10100]),
            "image_bytes": image, "image_end_exclusive": hex(base+image),
            "sha256": hashlib.sha256(data).hexdigest(),
            "scope": "structural checks only; fixed address availability and runtime unverified"}
    # Optional on legacy binaries. New builds require exactly one NUL-terminated
    # marker in the hash-verified expanded image; this is not a signature.
    count = expanded.count(BUILD_PREFIX)
    if count:
        require(count == 1, "duplicate diagnostic build marker")
        tail = expanded[expanded.index(BUILD_PREFIX) + len(BUILD_PREFIX):]
        match = re.match(rb"([0-9a-f]{40})\x00", tail)
        require(match is not None, "malformed diagnostic build marker")
        report["diagnostic_build"] = match[1].decode("ascii")
    if expected_build is not None:
        require(isinstance(expected_build, str) and re.fullmatch(r"[0-9a-f]{40}", expected_build),
                "invalid expected build")
        require(report.get("diagnostic_build") == expected_build, "diagnostic build mismatch or missing marker")
    network_count = expanded.count(NETWORK_MARKER)
    if network_count:
        require(network_count == 1 and "diagnostic_build" in report, "invalid network diagnostic marker")
        report["network_observation_protocol"] = 1
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xex", type=pathlib.Path)
    parser.add_argument("--base", type=lambda s: int(s, 0), default=BASE)
    parser.add_argument("--build", help="require a matching embedded build commit")
    parser.add_argument("--require-network-probe", action="store_true")
    args = parser.parse_args()
    result = inspect(args.xex.read_bytes(), args.base, args.build)
    require(not args.require_network_probe or result.get("network_observation_protocol") == 1,
            "missing network diagnostic protocol")
    print(json.dumps(result, indent=2))
