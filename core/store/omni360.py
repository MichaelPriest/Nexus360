"""Import the Omni360 featured.json structure as discovery metadata only."""
import hashlib
import json
import unicodedata

from .discovery import load_discovery

PROVIDER = "omni360"
MAX_BYTES = 2 * 1024 * 1024
MAX_ITEMS = 4096


def _identity(kind, title):
    # Stable across reordering and release/URL changes. A rename is a new entry.
    key = kind + "\0" + unicodedata.normalize("NFKC", title.strip()).casefold()
    return "omni-" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:32]


def load_omni_featured(raw):
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise ValueError("invalid Omni360 size")
    doc = json.loads(raw)
    if not isinstance(doc, dict):
        raise ValueError("invalid Omni360 document")
    groups = [doc.get("homebrew"), doc.get("ports")]
    if any(not isinstance(group, list) for group in groups):
        raise ValueError("expected Omni360 homebrew and ports arrays")
    if sum(map(len, groups)) > MAX_ITEMS:
        raise ValueError("too many Omni360 items")
    items = []
    for category, group in zip(("homebrew", "port"), groups):
        for entry in group:
            if not isinstance(entry, dict):
                raise ValueError("invalid Omni360 entry")
            title = entry.get("name")
            if not isinstance(title, str) or not title.strip() or len(title) > 200:
                raise ValueError("invalid Omni360 name")
            kind = category
            if category == "homebrew" and entry.get("kind") in ("emulator", "plugin"):
                kind = entry["kind"]
            # The actual upstream schema uses one object or a list of original
            # game files; never retain its paths, URLs, checksums or filenames.
            assets = entry.get("game")
            if assets is not None and not isinstance(assets, (dict, list)):
                raise ValueError("invalid Omni360 game dependency")
            if isinstance(assets, list) and any(not isinstance(x, dict) for x in assets):
                raise ValueError("invalid Omni360 game dependency")
            state = "requires_assets" if assets else "unverified"
            items.append(dict(item_id=_identity(kind, title), title=title, kind=kind, state=state))
    # Deliberately share the Nexus validation boundary. No URL, file, author
    # description, release asset, installable flag or executable is imported.
    return load_discovery(json.dumps(
        dict(version=1, provider_id=PROVIDER, items=items)
    ).encode("utf-8"))
