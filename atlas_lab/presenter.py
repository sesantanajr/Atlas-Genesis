"""An optional slide counter. It never receives a title, document or chat id."""
import secrets
import threading
import time


class Presenter:
    def __init__(self, clock=time.monotonic):
        self.lock = threading.Lock()
        self.clock = clock
        self.key = None
        self.slide = self.count = self.revision = self.until = 0

    def _view(self):
        if self.clock() >= self.until:
            return {"slide": 0, "count": 0, "revision": self.revision}
        return {"slide": self.slide, "count": self.count, "revision": self.revision}

    def _move(self, action):
        if action not in ("next", "back", "poll"):
            raise PermissionError
        if action != "poll":
            self.slide = min(self.count, max(1, self.slide + (1 if action == "next" else -1)))
            self.revision += 1
        return self._view()

    def local(self, action, key, count):
        with self.lock:
            if action == "start" and type(count) is int and 1 <= count <= 100:
                self.key = secrets.token_hex(16)
                self.slide, self.count = 1, count
                self.revision += 1
                self.until = self.clock() + 15
                return dict(self._view(), key=self.key)
            if not self.key or self.key != key or self.clock() >= self.until:
                raise PermissionError
            if action == "stop":
                self.key, self.until = None, 0
                return self._view()
            self.until = self.clock() + 15
            return self._move(action)

    def remote(self, action, revision):
        with self.lock:
            if action == "poll":
                return self._view()
            if type(revision) is not int or revision != self.revision or self.clock() >= self.until:
                raise PermissionError
            return self._move(action)
