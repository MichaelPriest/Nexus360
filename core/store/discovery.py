"""Normalize reviewed discovery metadata separately from installable manifests."""
import json
import re

from core.store.catalog import KINDS, ID

STATES = frozenset(("unverified", "requires_pc", "requires_assets", "no_release"))

def load_discovery(raw):
    if not isinstance(raw, bytes) or len(raw) > 2 * 1024 * 1024:
        raise ValueError("invalid discovery size")
    doc = json.loads(raw)
    if not isinstance(doc, dict) or type(doc.get("version")) is not int or doc["version"] != 1:
        raise ValueError("invalid discovery version")
    provider = doc.get("provider_id")
    if not isinstance(provider, str) or not ID.fullmatch(provider):
        raise ValueError("invalid provider")
    items = doc.get("items")
    if not isinstance(items, list) or len(items) > 4096:
        raise ValueError("invalid items")
    result = []
    seen = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("invalid item")
        ident, title = item.get("item_id"), item.get("title")
        kind, state = item.get("kind"), item.get("state", "unverified")
        if not isinstance(ident, str) or not ID.fullmatch(ident) or ident in seen:
            raise ValueError("invalid or duplicate ID")
        if not isinstance(title, str) or not title.strip() or len(title) > 200 or any(ord(c) < 32 for c in title):
            raise ValueError("invalid title")
        if not isinstance(kind, str) or kind not in KINDS or not isinstance(state, str) or state not in STATES:
            raise ValueError("invalid kind or state")
        seen.add(ident)
        result.append(dict(provider_id=provider, item_id=ident, title=title.strip(), kind=kind, state=state, installable=False))
    return result
