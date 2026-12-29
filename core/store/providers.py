"""Local catalog providers; no remote fetching or executable installation."""
from pathlib import Path
from .catalog import load_catalog

class ProviderRegistry:
    def __init__(self, manifests=()):
        self._providers = {}
        for path in manifests:
            if len(self._providers) >= 16:
                raise ValueError("too many providers")
            with Path(path).open("rb") as stream:
                raw = stream.read(2 * 1024 * 1024 + 1)
            entries = load_catalog(raw)
            if not entries:
                continue
            provider = entries[0]["provider_id"]
            if provider in self._providers:
                raise ValueError("duplicate provider")
            if sum(map(len, self._providers.values())) + len(entries) > 4096:
                raise ValueError("catalog limit exceeded")
            self._providers[provider] = entries

    def page(self, offset=0, limit=50):
        if type(offset) is not int or type(limit) is not int or not 0 <= offset <= 4096 or not 1 <= limit <= 100:
            raise ValueError("invalid page")
        entries = [entry for provider in sorted(self._providers) for entry in self._providers[provider]]
        return {"items": [dict(entry) for entry in entries[offset:offset+limit]], "total": len(entries), "next_offset": offset+limit if offset+limit < len(entries) else None}
