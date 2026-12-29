"""Bounded, in-memory activity journal; caller owns synchronization."""
from collections import deque

class ActivityJournal:
    def __init__(self, capacity=128):
        if type(capacity) is not int or not 1 <= capacity <= 1024:
            raise ValueError("invalid_capacity")
        self.events = deque(maxlen=capacity)
        self.sequence = 0

    def record(self, kind):
        if kind not in ("media_changed", "keyboard_submitted", "download_changed", "input_received"):
            raise ValueError("invalid_kind")
        self.sequence += 1
        self.events.append({"sequence": self.sequence, "kind": kind})

    def page(self, after=0, limit=50):
        if type(after) is not int or not 0 <= after <= self.sequence or type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("invalid_cursor")
        oldest = self.events[0]["sequence"] if self.events else self.sequence + 1
        items = [dict(e) for e in self.events if e["sequence"] > after][:limit]
        return {"items": items, "next_cursor": items[-1]["sequence"] if items else after,
                "gap": after < oldest - 1, "mode": "simulator"}
