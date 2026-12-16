"""The cognitive worker: one thread that owns the live Atlas Genesis instance.

SQLite connections belong to the thread that opened them, and the cognitive
core is written for a single writer. Atlas Lab therefore runs every operation
that touches the live :class:`~atlas_genesis.AtlasGenesis` on one dedicated
thread, as a *job*:

* **interactive** jobs (solve, run, feedback, rollback ...) run first, in the
  order they were submitted;
* **background** jobs (curriculum training, consolidation, experiments) are
  generators that the worker advances one step at a time, so an interactive
  job submitted meanwhile is served between two steps. A background job can
  be cancelled between steps.

The HTTP threads only submit jobs and read snapshots. Reads of the memory
itself go through separate read-only connections (``views.py``).

Autopilot: when enough new experience has accumulated (the core's
``should_consolidate``) and nobody has used the app for ``idle_seconds``, the
worker consolidates by itself - the "sleep" phase of continual learning.
Consolidation can only change the library of abstractions, through the same
evolution gate as always; it cannot touch the policy, the resource limits, the
permissions, the objectives or the audit log.
"""
from __future__ import annotations

import itertools
import threading
import time
import traceback
from collections import deque
from typing import Any, Callable, Deque, Dict, List, Optional

from atlas_genesis.commitments import Inventory, Scope, tick
from atlas_genesis.core.atlas import AtlasConfig, AtlasGenesis

ACTIVE = ("queued", "running")
MAX_JOBS = 200       # finished jobs kept for the UI
MAX_LOG = 4000       # log entries kept per job (older ones are dropped)
USER_ERRORS = (ValueError, KeyError, SyntaxError, IndexError)


class Job:
    """One unit of work for the cognitive worker."""

    def __init__(self, jid: str, kind: str, fn: Callable, args: tuple, background: bool,
                 origin: str, label: str):
        self.id = jid
        self.kind = kind
        self.fn = fn
        self.args = args
        self.background = background
        self.origin = origin
        self.label = label
        self.state = "queued"            # queued | running | done | error | cancelled
        self.progress: Dict[str, Any] = {}
        self.log: List[dict] = []
        self.log_offset = 0              # entries dropped from the front of ``log``
        self.result: Any = None
        self.error: Optional[str] = None
        self.created = time.time()
        self.started: Optional[float] = None
        self.finished: Optional[float] = None
        self.cancel_requested = False
        self.done = threading.Event()

    def wait(self, timeout: Optional[float] = None) -> bool:
        return self.done.wait(timeout)


class CognitiveWorker:
    def __init__(self, db_path: str, profile: str, *, autopilot: bool = True,
                 idle_seconds: float = 20.0, consolidation_job: Optional[Callable] = None,
                 clock=time.time, catalogue=None, scope=Scope()):
        self.clock, self.catalogue, self.scope = clock, catalogue, scope
        self._next_tick = 0.
        self.db_path = db_path
        self.profile = profile
        self.config = AtlasConfig(profile=profile)
        self.idle_seconds = float(idle_seconds)
        self._autopilot = bool(autopilot)
        self._consolidation_job = consolidation_job
        self._lock = threading.Lock()
        self._wake = threading.Condition(self._lock)
        self._interactive: Deque[Job] = deque()
        self._background: Deque[Job] = deque()
        self._jobs: Dict[str, Job] = {}
        self._ids = itertools.count(1)
        self._running: Optional[Job] = None     # the job executing right now
        self._bg: Optional[Job] = None           # the background job in progress
        self._bg_gen = None
        self._stopping = False
        self._due = False                        # enough new experience to consolidate
        self._last_user_activity = time.monotonic()
        self._last_autopilot: Optional[float] = None
        self.ready = threading.Event()
        self.fatal: Optional[str] = None
        self.atlas: Optional[AtlasGenesis] = None   # only used on the worker thread
        self._thread = threading.Thread(target=self._main, name="atlas-cognition",
                                        daemon=True)

    # ------------------------------------------------------------- lifecycle
    def start(self, timeout: float = 60.0) -> None:
        self._thread.start()
        if not self.ready.wait(timeout):
            raise RuntimeError("the cognitive worker did not start in time")
        if self.fatal:
            raise RuntimeError(self.fatal)

    def stop(self, timeout: float = 120.0) -> None:
        with self._lock:
            self._stopping = True
            for job in list(self._interactive) + list(self._background):
                self._finish_locked(job, "cancelled", "Atlas Lab is shutting down")
            self._interactive.clear()
            self._background.clear()
            if self._bg is not None:
                self._bg.cancel_requested = True
            self._wake.notify_all()
        if self._thread.is_alive():
            self._thread.join(timeout)

    # ------------------------------------------------------------ submission
    def submit(self, kind: str, fn: Callable, *args, background: bool = False,
               origin: str = "user", label: str = "", unique: bool = False) -> Job:
        """Queue ``fn(atlas, job, *args)``. With ``unique=True`` an active job of
        the same kind is returned instead of queuing a second one."""
        with self._lock:
            if self._stopping:
                raise RuntimeError("Atlas Lab is shutting down")
            if self.fatal:
                raise RuntimeError(self.fatal)
            if unique:
                for job in self._jobs.values():
                    if job.kind == kind and job.state in ACTIVE:
                        return job
            if origin == "user":
                self._last_user_activity = time.monotonic()
            return self._enqueue_locked(kind, fn, args, background, origin, label)

    def cancel(self, job_id: str) -> Optional[Job]:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return None
            if job.state == "queued":
                queue = self._background if job.background else self._interactive
                if job in queue:
                    queue.remove(job)
                self._finish_locked(job, "cancelled")
            elif job.state == "running" and job.background:
                job.cancel_requested = True
            return job

    def set_autopilot(self, enabled: bool) -> None:
        with self._lock:
            self._autopilot = bool(enabled)
            self._wake.notify()

    # ------------------------------------------------------------- snapshots
    def job(self, job_id: str) -> Optional[Job]:
        with self._lock:
            return self._jobs.get(job_id)

    def snapshot(self, job: Job, since: int = 0) -> dict:
        with self._lock:
            out = self._summary_locked(job)
            start = max(0, since - job.log_offset)
            out.update({
                "progress": dict(job.progress),
                "result": job.result if job.state == "done" else None,
                "log": list(job.log[start:]),
                "log_size": job.log_offset + len(job.log),
            })
            return out

    def jobs(self, limit: int = 30) -> List[dict]:
        with self._lock:
            recent = sorted(self._jobs.values(), key=lambda j: j.created, reverse=True)
            return [self._summary_locked(j) for j in recent[:limit]]

    def status(self) -> dict:
        with self._lock:
            return {
                "ready": self.ready.is_set(),
                "fatal": self.fatal,
                "profile": self.profile,
                "busy": self._running is not None,
                "running": self._summary_locked(self._running) if self._running else None,
                "background": self._summary_locked(self._bg) if self._bg else None,
                "queued": len(self._interactive) + len(self._background),
                "autopilot": {"enabled": self._autopilot, "due": self._due,
                              "idle_seconds": self.idle_seconds,
                              "last_run": self._last_autopilot},
            }

    # ----------------------------------------------------------- internals
    def _enqueue_locked(self, kind, fn, args, background, origin, label) -> Job:
        job = Job(f"j{next(self._ids)}", kind, fn, tuple(args), background, origin, label)
        self._jobs[job.id] = job
        if len(self._jobs) > MAX_JOBS:
            for jid in [j for j, x in self._jobs.items() if x.state not in ACTIVE]:
                if len(self._jobs) <= MAX_JOBS:
                    break
                del self._jobs[jid]
        (self._background if background else self._interactive).append(job)
        self._wake.notify()
        return job

    @staticmethod
    def _summary_locked(job: Job) -> dict:
        return {"id": job.id, "kind": job.kind, "label": job.label, "state": job.state,
                "origin": job.origin, "background": job.background, "error": job.error,
                "cancel_requested": job.cancel_requested, "created": job.created,
                "started": job.started, "finished": job.finished,
                "progress": dict(job.progress)}

    def _finish_locked(self, job: Job, state: str, error: Optional[str] = None) -> None:
        job.args = ()  # release the inputs, especially parsed documents
        job.state = state
        job.error = error
        job.finished = time.time()
        job.done.set()

    def idle(self, seconds=60):
        with self._lock:
            return (not self._stopping and not self._running and not self._interactive
                    and not self._background and not self._bg and
                    time.monotonic() - self._last_user_activity >= seconds)

    def _main(self) -> None:
        try:
            self.atlas = AtlasGenesis(self.db_path, self.config, scope=self.scope)
            self.atlas.clock = self.clock
            from atlas_genesis.knowledge.adaptive import Adaptive
            from atlas_research.policy import load_policy
            self.atlas.route_policy = load_policy()
            Adaptive(self.atlas.memory, self.atlas.route_policy)
            self.atlas.memory.ucs.audit("lab", "session_start",
                                        {"profile": self.profile, "autopilot": self._autopilot})
            self.atlas.memory.commit()
            self._due = self.atlas.should_consolidate()
        except Exception as exc:  # noqa: BLE001 - reported to the user, not swallowed
            self.fatal = f"could not open the memory: {type(exc).__name__}: {exc}"
            self.ready.set()
            return
        self.ready.set()
        try:
            self._loop()
        finally:
            self._drop_background("Atlas Lab is shutting down")
            try:
                self.atlas.memory.ucs.audit("lab", "session_end", {})
                self.atlas.close()
            except Exception:  # noqa: BLE001
                traceback.print_exc()

    def check_goals(self):
        """Read only an in-process snapshot. Never perform network I/O here."""
        now = self.clock()
        try:
            inventory = self.catalogue(now) if self.catalogue else Inventory(self.scope)
            if not isinstance(inventory, Inventory) or inventory.scope != self.scope:
                raise ValueError("catalogue scope")
        except (OSError, ValueError) as exc:
            inventory = Inventory(self.scope, unavailable=isinstance(exc, OSError)
                                  and not isinstance(exc, PermissionError))
        self.atlas.inventory = inventory
        return tick(self.atlas.commitments, inventory, now)

    def _loop(self) -> None:
        while True:
            if time.monotonic() >= self._next_tick:
                self._next_tick = time.monotonic() + 15
                try:
                    self.check_goals()
                except Exception:
                    self.atlas.memory.ucs.db.rollback()
                    traceback.print_exc()
            start_bg = False
            with self._lock:
                while (not self._stopping and not self._interactive and self._bg is None
                       and not self._background):
                    if self._autopilot_ready_locked():
                        self._schedule_autopilot_locked()
                        break
                    self._wake.wait(timeout=0.5)
                    if time.monotonic() >= self._next_tick:
                        break
                if self._stopping:
                    return
                job = self._interactive.popleft() if self._interactive else None
                if job is None and self._bg is None and self._background:
                    self._bg = self._background.popleft()
                    start_bg = True
            if job is not None:
                self._run_interactive(job)
            elif start_bg:
                self._start_background()
            elif self._bg is not None:
                self._step_background()

    def _autopilot_ready_locked(self) -> bool:
        return (self._autopilot and self._due and self._consolidation_job is not None
                and time.monotonic() - self._last_user_activity >= self.idle_seconds)

    def _schedule_autopilot_locked(self) -> None:
        self._due = False                 # re-evaluated when the job ends
        self._last_autopilot = time.time()
        self._enqueue_locked("consolidate", self._consolidation_job, ("autopilot",), True,
                             "autopilot", "automatic consolidation")

    def _begin(self, job: Job) -> bool:
        with self._lock:
            if job.state != "queued":
                return False
            job.state = "running"
            job.started = time.time()
            self._running = job
            return True

    def _run_interactive(self, job: Job) -> None:
        if not self._begin(job):
            return
        try:
            result = job.fn(self.atlas, job, *job.args)
        except Exception as exc:  # noqa: BLE001
            self._fail(job, exc)
        else:
            with self._lock:
                job.result = result
                self._finish_locked(job, "done")
        finally:
            with self._lock:
                self._running = None
        self._refresh_due()

    def _start_background(self) -> None:
        job = self._bg
        if job is None or not self._begin(job):
            self._clear_background()
            return
        try:
            gen = job.fn(self.atlas, job, *job.args)
        except Exception as exc:  # noqa: BLE001
            self._fail(job, exc)
            self._clear_background()
            return
        finally:
            with self._lock:
                self._running = None
        if not hasattr(gen, "__next__"):          # a plain function: already finished
            with self._lock:
                job.result = gen
                self._finish_locked(job, "done")
            self._clear_background()
            return
        with self._lock:
            self._bg_gen = gen

    def _step_background(self) -> None:
        job, gen = self._bg, self._bg_gen
        if job is None or gen is None:
            self._clear_background()
            return
        if job.cancel_requested:
            self._close_generator(gen)
            with self._lock:
                self._finish_locked(job, "cancelled")
            self._clear_background()
            return
        with self._lock:
            self._running = job
        try:
            update = next(gen)
        except StopIteration as stop:
            with self._lock:
                job.result = stop.value
                self._finish_locked(job, "done")
            self._clear_background()
        except Exception as exc:  # noqa: BLE001
            self._fail(job, exc)
            self._clear_background()
        else:
            if isinstance(update, dict):
                with self._lock:
                    if "progress" in update:
                        job.progress = dict(update["progress"])
                    job.log.extend(update.get("log", ()))
                    overflow = len(job.log) - MAX_LOG
                    if overflow > 0:
                        del job.log[:overflow]
                        job.log_offset += overflow
        finally:
            with self._lock:
                self._running = None

    def _clear_background(self) -> None:
        with self._lock:
            self._bg = None
            self._bg_gen = None
        self._refresh_due()

    def _drop_background(self, reason: str) -> None:
        job, gen = self._bg, self._bg_gen
        if gen is not None:
            self._close_generator(gen)
        if job is not None:
            with self._lock:
                if job.state in ACTIVE:
                    self._finish_locked(job, "cancelled", reason)
                self._bg = None
                self._bg_gen = None

    @staticmethod
    def _close_generator(gen) -> None:
        try:
            gen.close()                   # runs the generator's ``finally`` blocks
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    def _fail(self, job: Job, exc: Exception) -> None:
        if isinstance(exc, USER_ERRORS):
            message = str(exc.args[0]) if isinstance(exc, KeyError) and exc.args else str(exc)
        else:
            traceback.print_exc()
            message = f"{type(exc).__name__}: {exc}"
        with self._lock:
            self._finish_locked(job, "error", message or type(exc).__name__)

    def _refresh_due(self) -> None:
        try:
            due = bool(self.atlas.should_consolidate()) if self.atlas else False
        except Exception:  # noqa: BLE001
            due = False
        with self._lock:
            self._due = due
