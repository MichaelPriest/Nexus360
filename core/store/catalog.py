"""Offline Nexus Store manifest validation; no network or installation."""
import re
import json

KINDS = frozenset(("xbox360", "xbox", "xbla", "xblig", "dlc", "tu", "homebrew", "emulator", "plugin", "port"))
FORMATS = frozenset(("iso", "god", "xex", "stfs", "archive"))
ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
HEX = re.compile(r"[0-9a-fA-F]{64}")

def load_catalog(raw):
    if not isinstance(raw, bytes) or len(raw) > 2 * 1024 * 1024:
        raise ValueError("invalid manifest size")
    doc = json.loads(raw)
    if not isinstance(doc, dict) or type(doc.get("version")) is not int or doc["version"] != 1:
        raise ValueError("invalid version")
    provider = doc.get("provider_id")
    if not isinstance(provider, str) or not ID.fullmatch(provider):
        raise ValueError("invalid provider")
    items = doc.get("items")
    if not isinstance(items, list) or len(items) > 4096:
        raise ValueError("invalid items")
    seen = set()
    result = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("invalid item")
        ident = item.get("item_id")
        title = item.get("title")
        digest = item.get("sha256")
        size = item.get("size_bytes")
        kind = item.get("kind")
        fmt = item.get("format")
        if not isinstance(ident, str) or not ID.fullmatch(ident) or ident in seen:
            raise ValueError("invalid or duplicate item ID")
        if not isinstance(title, str) or not title.strip() or len(title) > 200 or any(ord(c) < 32 for c in title):
            raise ValueError("invalid title")
        if not isinstance(kind, str) or kind not in KINDS or not isinstance(fmt, str) or fmt not in FORMATS:
            raise ValueError("invalid kind or format")
        if type(size) is not int or not 0 < size <= 2**40:
            raise ValueError("invalid size")
        if not isinstance(digest, str) or not HEX.fullmatch(digest):
            raise ValueError("invalid hash")
        entry = dict(provider_id=provider, item_id=ident, title=title.strip(), kind=kind, format=fmt, size_bytes=size, sha256=digest.lower())
        for key in ("title_id", "media_id"):
            if key in item:
                value = item[key]
                if not isinstance(value, str) or not re.fullmatch(r"[0-9a-fA-F]{8}", value):
                    raise ValueError("invalid title/media ID")
                entry[key] = value.upper()
        seen.add(ident)
        result.append(entry)
    return result
