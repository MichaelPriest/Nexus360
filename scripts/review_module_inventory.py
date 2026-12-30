"""Review an existing verbose ModuleLoader listing offline; never run that tool."""
import argparse
import hashlib
import json
import pathlib
import re

from resident_preflight import inspect_intervals, read, require, verify_package

SOURCE = "ClementDreptin/ModuleLoader@5d30106be7a2049cd5d4584d4a208b6366ef5667"
LIMIT = 1024 * 1024
FIELDS = ("BaseAddress", "Size", "Timestamp", "Checksum", "DataAddress", "DataSize")


def hex_value(text):
    require(re.fullmatch(r"0x[0-9a-fA-F]{1,16}", text) is not None, "invalid hex field")
    value = int(text, 16)
    require(value <= 0xffffffff, "value exceeds console address space")
    return value


def parse_listing(raw):
    require(isinstance(raw, bytes) and 0 < len(raw) <= LIMIT, "empty or oversized listing")
    # Windows PowerShell 5 can redirect native output as UTF-16 with BOM.
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    text = raw.decode(encoding)
    require(all(c.isprintable() or c in "\r\n\t" for c in text), "invalid listing characters")
    # Source's verbose format has exactly a name and six named fields per block.
    rows = text.splitlines()
    result = []
    i = 0
    while i < len(rows):
        if not rows[i].strip():
            i += 1
            continue
        name = rows[i]
        require(name == name.strip() and 0 < len(name) <= 128 and name.isprintable()
                and not name.startswith("[") and ":" not in name, "invalid module name or diagnostic")
        require(i + len(FIELDS) < len(rows), "truncated module record")
        parsed = {}
        for offset, field in enumerate(FIELDS, 1):
            match = re.fullmatch(r"\s+" + field + r":\s+(.+)", rows[i + offset])
            require(match is not None, f"expected {field}")
            value = match[1].strip()
            require(bool(value) and len(value) <= 128 and value.isprintable(), "invalid field value")
            parsed[field] = value if field == "Timestamp" else hex_value(value)
        result.append({"name": name, "base": f"0x{parsed['BaseAddress']:08X}", "size_bytes": parsed["Size"]})
        require(len(result) <= 4096, "too many modules")
        i += len(FIELDS)+1
        require(i == len(rows) or not rows[i].strip(), "missing record separator")
    require(bool(result), "listing contains no modules")
    return result


def review(raw, image):
    rows = parse_listing(raw)
    observation = inspect_intervals(rows, image)
    return {"format": "nexus-module-listing-review-v1", "source_format": SOURCE,
            "listing_sha256": hashlib.sha256(raw).hexdigest(), "image_sha256": image["sha256"],
            **observation, "coverage": "loaded-modules-only; reservations and other mappings not represented",
            "installation_authorized": False,
            "scope": "offline interpretation of supplied text; origin, completeness, capture time and current memory unverified"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=pathlib.Path)
    parser.add_argument("--build", required=True, help="commit SHA from independently checked CI run")
    parser.add_argument("--listing", required=True, type=pathlib.Path)
    parser.add_argument("--output", required=True, type=pathlib.Path)
    args = parser.parse_args()
    try:
        image = verify_package(args.package, args.build)
        result = review(read(args.listing, LIMIT), image)
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
    except (ValueError, OSError, UnicodeError, RecursionError) as exc:
        print(f"Listing rejected: {exc}")
        return 2
    print("Offline review only. No authorization to install or load.")
    return 1 if result["collisions"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
