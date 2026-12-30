"""Local immutable discovery snapshots, separate from the queueable catalog."""
from pathlib import Path
import json
from scripts.import_godsend_library import convert as convert_godsend

from .catalog import ID, KINDS
from .discovery import load_discovery
from .omni360 import load_omni_featured, MAX_BYTES, MAX_ITEMS


def _read(path):
    with Path(path).open("rb") as stream:
        return stream.read(MAX_BYTES + 1)


class DiscoveryRegistry:
    def __init__(self, manifests=(), omni_featured=(), godsend_database=None):
        self._items = []
        seen = set()
        count = 0
        for paths, loader in ((manifests, load_discovery), (omni_featured, load_omni_featured)):
            for path in paths:
                count += 1
                if count > 16:
                    raise ValueError("too many discovery sources")
                entries = loader(_read(path))
                if not entries:
                    continue
                provider = entries[0]["provider_id"]
                if provider in seen:
                    raise ValueError("duplicate discovery provider")
                seen.add(provider)
                if len(self._items) + len(entries) > MAX_ITEMS:
                    raise ValueError("discovery limit exceeded")
                self._items.extend(entries)
        if godsend_database is not None:
            if count >= 16:
                raise ValueError("too many discovery sources")
            entries = load_discovery(json.dumps(convert_godsend(godsend_database)).encode("utf-8"))
            if "godsend-local" in seen:
                raise ValueError("duplicate discovery provider")
            if len(self._items) + len(entries) > MAX_ITEMS:
                raise ValueError("discovery limit exceeded")
            self._items.extend(entries)
        self._items.sort(key=lambda x: (x["provider_id"], x["title"].casefold(), x["item_id"]))

    def contains(self, provider, item):
        return any(row["provider_id"] == provider and row["item_id"] == item for row in self._items)

    def page(self, offset=0, limit=50, provider=None, kind=None, query=None):
        if type(offset) is not int or not 0 <= offset <= MAX_ITEMS:
            raise ValueError("invalid offset")
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("invalid limit")
        if provider is not None and (not isinstance(provider, str) or not ID.fullmatch(provider)):
            raise ValueError("invalid provider filter")
        if kind is not None and (not isinstance(kind, str) or kind not in KINDS):
            raise ValueError("invalid kind filter")
        if query is not None and (
            not isinstance(query, str) or len(query) > 200 or any(ord(c) < 32 for c in query)
        ):
            raise ValueError("invalid search")
        term = query.strip().casefold() if query else ""
        entries = [x for x in self._items
                   if (provider is None or x["provider_id"] == provider)
                   and (kind is None or x["kind"] == kind)
                   and (not term or term in x["title"].casefold())]
        end = offset + limit
        return dict(items=[dict(x) for x in entries[offset:end]], total=len(entries),
                    next_offset=end if end < len(entries) else None)
