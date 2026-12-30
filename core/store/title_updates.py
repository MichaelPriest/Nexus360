"""Offline normalization of a user-supplied XboxUnity TU metadata response.

No network, binary package, URL, authentication or installation support.
Request context is supplied by the operator, not trusted as package identity.
"""
import json
import re

MAX_BYTES = 512 * 1024
MAX_ROWS = 256
HEX32 = re.compile(r"[0-9a-fA-F]{8}")
DECIMAL = re.compile(r"[0-9]{1,10}")


def hex32(value, *, nonzero=False):
    if not isinstance(value, str) or not HEX32.fullmatch(value):
        raise ValueError("expected eight hexadecimal digits")
    number = int(value, 16)
    if nonzero and not number:
        raise ValueError("identity cannot be zero")
    return value.upper()


def uint(value, minimum, maximum):
    if isinstance(value, str) and DECIMAL.fullmatch(value):
        value = int(value)
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError("invalid bounded integer")
    return value


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError("invalid JSON constant")


def normalize(raw, *, title_id, base_version, media_id=None):
    """Project only factual fields; do not carry provider URLs or file paths."""
    title = hex32(title_id, nonzero=True)
    base = hex32(base_version)
    media = hex32(media_id, nonzero=True) if media_id is not None else None
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("invalid metadata size")
    try:
        rows = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                          parse_constant=reject_constant)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("invalid metadata encoding or nesting") from exc
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise ValueError("expected bounded array of TU records")
    items = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("invalid TU record")
        identity = uint(row.get("TitleUpdateID"), 1, 0xffffffff)
        version = uint(row.get("version"), 0, 0xffffffff)
        size = uint(row.get("filesize"), 1, 0xffffffff)
        if identity in items:
            raise ValueError("duplicate TU ID")
        items[identity] = {
            "update_id": identity,
            "version": version,
            "size_bytes": size,
            "compatibility": "unverified",
        }
    return {
        "format": "nexus-tu-review-v1",
        "source": "xboxunity-user-supplied-metadata",
        "request_context": {"title_id": title, "base_version": base,
                            "media_id": media},
        "source_authenticated": False,
        "install_allowed": False,
        "items": sorted(items.values(), key=lambda item: (item["version"], item["update_id"]), reverse=True),
    }
