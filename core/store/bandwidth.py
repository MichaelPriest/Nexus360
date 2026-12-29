"""Host-side pacing policy, independent of console title detection."""
import time

class Bandwidth:
    def __init__(self, idle_kib=4096, gaming_kib=512, clock=time.monotonic, sleep=time.sleep):
        for value in (idle_kib, gaming_kib):
            if type(value) is not int or not 1 <= value <= 1048576:
                raise ValueError("invalid bandwidth")
        self.idle = idle_kib * 1024
        self.gaming = gaming_kib * 1024
        self.clock = clock
        self.sleep = sleep
        self.deadline = None

    def wait(self, size, gaming=False, cancelled=lambda: False):
        if type(size) is not int or not 0 <= size <= 65536:
            raise ValueError("invalid chunk size")
        now = self.clock()
        self.deadline = max(now, self.deadline or now) + size / (self.gaming if gaming else self.idle)
        while True:
            if cancelled():
                self.deadline = None
                return False
            remaining = self.deadline - self.clock()
            if remaining <= 0:
                return True
            self.sleep(min(remaining, 0.05))
