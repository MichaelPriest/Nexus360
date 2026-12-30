"""Parse the foreground page-mapping observation; never certify address availability."""
import argparse
import hashlib
import json
import pathlib
import re

HEADER = "NEXUS_MAP_PROBE_V1 kernel=2.0.17559.0 base=91440000 pages=32"
BASE = 0x91440000
PAGES = 32


def parse(raw):
    if len(raw) > 4096:
        raise ValueError("oversized report")
    rows = raw.decode("ascii").splitlines()
    if len(rows) != PAGES + 2 or rows[0] != HEADER:
        raise ValueError("missing or incomplete probe header/pages")
    mapped = []
    for i, line in enumerate(rows[1:-1]):
        match = re.fullmatch(r"NEXUS_MAP_PAGE ([0-9A-F]{8}) ([01])", line)
        expected = BASE + i*4096
        if not match or int(match[1], 16) != expected:
            raise ValueError("invalid page order or address")
        if match[2] == "1":
            mapped.append(f"0x{expected:08X}")
    if rows[-1] != f"NEXUS_MAP_END mapped={len(mapped)}":
        raise ValueError("invalid final count")
    return {"schema": "nexus-page-observation-v1", "kernel_label": "2.0.17559.0",
            "pages": PAGES, "mapped": mapped, "report_sha256": hashlib.sha256(raw).hexdigest(),
            "observation": "mapped-pages-observed" if mapped else "no-mapped-pages-reported",
            "installation_authorized": False,
            "scope": "foreground report only; not a complete module map, reservation check or proof of physical origin"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=pathlib.Path)
    parser.add_argument("--output", required=True, type=pathlib.Path)
    args = parser.parse_args()
    try:
        with args.report.open("rb") as f:
            result = parse(f.read(4097))
        with args.output.open("x", encoding="utf-8") as out:
            json.dump(result, out, indent=2)
            out.write("\n")
    except (ValueError, OSError, UnicodeError) as exc:
        print(f"Rejected: {exc}")
        return 2
    print(result["observation"] + "; do not load a plugin based on this report")
    return 1 if result["mapped"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
