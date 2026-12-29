"""Opt-in synthetic SmartGlass-style controls. No hardware or text retention."""
import unicodedata

CAPABILITY = "companion_controls_simulated"

class CompanionDemo:
    def __init__(self):
        self.playback = "stopped"
        self.position = 0
        self.duration = 900
        self.keyboard_open = True

    def snapshot(self):
        return {"mode": "simulator", "keyboard_open": self.keyboard_open,
                "media": {"state": self.playback, "position_seconds": self.position,
                          "duration_seconds": self.duration}}

    def media(self, data):
        command = data.get("command")
        if set(data) != {"command"} or not isinstance(command, str):
            raise ValueError("invalid_command")
        if command == "play":
            self.playback = "playing"
        elif command == "pause":
            if self.playback == "playing":
                self.playback = "paused"
        elif command == "stop":
            self.playback, self.position = "stopped", 0
        elif command == "forward":
            self.position = min(self.duration, self.position + 15)
        elif command == "rewind":
            self.position = max(0, self.position - 15)
        else:
            raise ValueError("invalid_command")
        return self.snapshot()

    def text(self, data):
        value = data.get("text")
        if not self.keyboard_open:
            raise ValueError("keyboard_closed")
        if set(data) != {"text"} or not isinstance(value, str):
            raise ValueError("invalid_text")
        if any(unicodedata.category(c) in ("Cc", "Cs") for c in value):
            raise ValueError("invalid_text")
        length = len(value.encode("utf-8"))
        if not 1 <= length <= 256:
            raise ValueError("invalid_text")
        return {"mode": "simulator", "accepted_bytes": length}
