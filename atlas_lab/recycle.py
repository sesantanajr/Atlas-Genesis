"""Small, interruptible idle loop. All writes run on the existing single writer."""
from __future__ import annotations

import hashlib
import threading

from atlas_genesis.knowledge.adaptive import Adaptive
from atlas_research.net import Blocked, FetchError, Fetcher


def prepare(atlas, job, allowed):
    brain = Adaptive(atlas.memory, atlas.route_policy)
    brain.collect()
    return brain.next_check() if allowed else None


def record(atlas, job, task, digest):
    return Adaptive(atlas.memory, atlas.route_policy).checked(task, digest)


class Recycler:
    def __init__(self, worker, research, fetcher=None):
        self.worker = worker
        self.research = research
        self.fetcher = fetcher or Fetcher(timeout=5., max_bytes=65536)
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self.loop, daemon=True, name="atlas-recycle")
        self.status = "idle"

    def permitted(self):
        s = self.research.settings()
        return s["recycle"] and s["internet"] == "allow" and not self.stop_event.is_set()

    def tick(self):
        if not self.worker.idle() or self.research.active():
            return
        job = self.worker.submit("recycle", prepare, self.permitted(), origin="sleep", label="cleanup")
        if not job.wait(15) or job.state != "done":
            return
        task = job.result
        if not task or not self.permitted() or not self.worker.idle() or self.research.active():
            return
        self.status = "checking"
        try:
            response = self.fetcher.get(task["url"], check_robots=True)
            digest = (hashlib.sha256(response.body[:65536]).hexdigest()
                      if response.status == 200 and response.body and
                      response.content_type.startswith(("text/html", "application/xhtml")) else "")
        except (Blocked, FetchError, ValueError, OSError):
            digest = ""
        if not self.permitted():
            self.status = "idle"
            return
        job = self.worker.submit("recycle", record, task, digest, origin="sleep", label="check")
        self.status = job.result if job.wait(15) and job.state == "done" else "error"

    def loop(self):
        while not self.stop_event.wait(90):
            try:
                self.tick()
            except Exception:  # Keep a failed maintenance pass independent of interactive work.
                self.status = "error"

    def stop(self):
        self.stop_event.set()
        if self.thread.is_alive():
            self.thread.join(1)
