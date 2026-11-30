"""A per-key cooldown, used to stop one person flooding the AI chat."""
import time


class Cooldown:
    def __init__(self, seconds, clock=time.monotonic):
        self._seconds = seconds
        self._clock = clock
        self._last = {}

    def hit(self, key):
        """Try to use the cooldown for `key`.

        Returns 0.0 and starts a new window when the key is free. Otherwise
        returns how many seconds are left, and the running window is kept.
        """
        now = self._clock()
        last = self._last.get(key)
        if last is not None and now - last < self._seconds:
            return self._seconds - (now - last)
        self._last[key] = now
        return 0.0
