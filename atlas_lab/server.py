"""Loopback HTTP server of Atlas Lab: static files plus a small JSON API.

Security model (also in ``docs/lab.md`` and ``docs/security.md``):

* The server binds to a loopback address only (127.0.0.1 or ::1); any other
  address is refused when the server is created. Nothing on the network can
  reach it.
* Other web sites open in the same browser must not be able to drive it.
  Every request must carry a ``Host`` header naming the loopback address and
  port (defeats DNS rebinding). API requests must also carry the custom header
  ``X-Atlas-Lab: 1`` - a cross-site page cannot add it without a CORS
  preflight, and the server answers no preflight - and are refused when the
  browser marks them as cross-site (``Origin`` / ``Sec-Fetch-Site``). Request
  bodies must be JSON and small.
* Static files are served from a fixed table built at start-up; request paths
  are looked up in it, never joined to a directory, so no path can escape.
* Responses carry a strict Content-Security-Policy: the page loads only its
  own scripts and styles and connects only to its own origin.
* The API exposes no operation on protected targets: the policy, resource
  limits, permissions, objectives and audit log are read-only here.
"""
from __future__ import annotations

import json
import re
import secrets
import socket
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple
from urllib.parse import parse_qs

from atlas_genesis import __version__
from atlas_genesis.commitments import Scope, zone
from atlas_genesis.dialogue.studio import COMMANDS, LIMIT

from atlas_research import ResearchHost

from . import canvas, service
from .recycle import Recycler
from .views import Views
from .worker import CognitiveWorker

LOOPBACK = ("127.0.0.1", "::1")
MAX_BODY = 64 * 1024
WAIT_SECONDS = 1.5           # how long a request waits for a quick job to finish
STATIC_DIR = Path(__file__).resolve().parent / "static"
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".webmanifest": "application/manifest+json",
    ".json": "application/json; charset=utf-8",
}
SECURITY_HEADERS = {
    "Content-Security-Policy": ("default-src 'self'; script-src 'self'; style-src 'self'; "
                                "img-src 'self' data:; connect-src 'self'; "
                                "frame-ancestors 'none'; base-uri 'none'; form-action 'none'; "
                                "object-src 'none'"),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), usb=(), payment=()",
}
DOMAINS = set(service.DOMAINS)
VERSION_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str = ""):
        super().__init__(message or code)
        self.status, self.code, self.message = status, code, message or code


def static_table() -> Dict[str, Path]:
    """URL path -> file, for every servable file shipped with the app."""
    table: Dict[str, Path] = {}
    if STATIC_DIR.is_dir():
        for p in sorted(STATIC_DIR.rglob("*")):
            if p.is_file() and p.suffix in CONTENT_TYPES:
                table["/static/" + p.relative_to(STATIC_DIR).as_posix()] = p
    # Browsers ask for /favicon.ico on their own; answer with the PNG icon.
    for url, name in (("/", "index.html"), ("/index.html", "index.html"),
                      ("/sw.js", "sw.js"), ("/manifest.webmanifest", "manifest.webmanifest"),
                      ("/favicon.ico", "icons/atlas.png")):
        if (STATIC_DIR / name).is_file():
            table[url] = STATIC_DIR / name
    return table


# ======================================================================= app
class LabApp:
    """The worker, the read-only views and the HTTP server, wired together."""

    def __init__(self, db_path: str, profile: str = "medium-8gb", *, autopilot: bool = True,
                 idle_seconds: float = 20.0, verbose: bool = False, host_actions=None, researcher=None, updater=None,
                 clock=time.time, catalogue=None, scope=Scope()):
        self.updater = updater
        self.ui_session = secrets.token_hex(12)
        self.presenter = None
        self.pending_installer = None
        self._install_lock = threading.Lock()
        self.db_path = str(db_path)
        self.research = ResearchHost(None if self.db_path == ":memory:"
                                     else Path(self.db_path).with_name("research.json"),
                                     researcher, study=self._study, failed=self._study_failed)
        self.chat_host = service.ChatHost(host_actions, self.research, scope)
        self.last_request = 0.0          # monotonic time of the last API request (0: none yet)
        self.goodbye = 0.0               # when a page said it was closing (0: none)
        self.profile = profile
        self.verbose = verbose
        self.worker = CognitiveWorker(self.db_path, profile, autopilot=autopilot,
                                      idle_seconds=idle_seconds,
                                      consolidation_job=service.job_consolidate,
                                      clock=clock, catalogue=catalogue, scope=scope)
        self.recycler = Recycler(self.worker, self.research)
        self.views = Views(self.db_path, profile, self.worker.config.consolidate_min_new)
        self.static = static_table()
        self.httpd: Optional[LabHTTPServer] = None
        self._serve_thread: Optional[threading.Thread] = None
        self.routes: List[Tuple[str, re.Pattern, Callable]] = [
            ("GET", re.compile(r"^/api/status$"), self.h_status),
            ("GET", re.compile(r"^/api/update$"), self.h_update),
            ("POST", re.compile(r"^/api/update/check$"), self.h_update_check),
            ("POST", re.compile(r"^/api/update/download$"), self.h_update_download),
            ("POST", re.compile(r"^/api/update/install$"), self.h_update_install),
            ("GET", re.compile(r"^/api/overview$"), self.h_overview),
            ("GET", re.compile(r"^/api/timeline$"), self.h_timeline),
            ("GET", re.compile(r"^/api/episodes$"), self.h_episodes),
            ("GET", re.compile(r"^/api/episodes/(\d{1,12})$"), self.h_episode),
            ("GET", re.compile(r"^/api/abstractions$"), self.h_abstractions),
            ("GET", re.compile(r"^/api/versions$"), self.h_versions),
            ("GET", re.compile(r"^/api/proposals$"), self.h_proposals),
            ("GET", re.compile(r"^/api/audit$"), self.h_audit),
            ("GET", re.compile(r"^/api/safety$"), self.h_safety),
            ("GET", re.compile(r"^/api/jobs$"), self.h_jobs),
            ("GET", re.compile(r"^/api/jobs/(j\d{1,12})$"), self.h_job),
            ("POST", re.compile(r"^/api/solve$"), self.h_solve),
            ("POST", re.compile(r"^/api/run$"), self.h_run),
            ("POST", re.compile(r"^/api/feedback$"), self.h_feedback),
            ("POST", re.compile(r"^/api/consolidate$"), self.h_consolidate),
            ("POST", re.compile(r"^/api/train$"), self.h_train),
            ("POST", re.compile(r"^/api/experiment$"), self.h_experiment),
            ("POST", re.compile(r"^/api/rollback$"), self.h_rollback),
            ("POST", re.compile(r"^/api/autopilot$"), self.h_autopilot),
            ("POST", re.compile(r"^/api/jobs/(j\d{1,12})/cancel$"), self.h_cancel),
            ("GET", re.compile(r"^/api/chat/history$"), self.h_chat_history),
            ("GET", re.compile(r"^/api/chat/skills$"), self.h_chat_skills),
            ("POST", re.compile(r"^/api/chat$"), self.h_chat),
            ("POST", re.compile(r"^/api/goals$"), self.h_goals),
            ("GET", re.compile(r"^/api/notifications$"), self.h_notifications),
            ("POST", re.compile(r"^/api/chat/confirm$"), self.h_chat_confirm),
            ("POST", re.compile(r"^/api/chat/clear$"), self.h_chat_clear),
            ("GET", re.compile(r"^/api/canvas$"), self.h_canvas),
            ("POST", re.compile(r"^/api/canvas$"), self.h_canvas_edit),
            ("POST", re.compile(r"^/api/canvas/analyze$"), self.h_canvas_analyze),
            ("POST", re.compile(r"^/api/canvas/present$"), self.h_present),
            ("GET", re.compile(r"^/api/chats$"), self.h_chats),
            ("POST", re.compile(r"^/api/chats$"), self.h_chat_new),
            ("POST", re.compile(r"^/api/chats/search$"), self.h_search_chats),
            ("GET", re.compile(r"^/api/brain$"), self.h_brain),
            ("GET", re.compile(r"^/api/library$"), self.h_library),
            ("POST", re.compile(r"^/api/library/search$"), self.h_library_search),
            ("POST", re.compile(r"^/api/library$"), self.h_library_write),
            ("POST", re.compile(r"^/api/profile$"), self.h_profile),
            ("POST", re.compile(r"^/api/research/start$"), self.h_research_start),
            ("POST", re.compile(r"^/api/research/decline$"), self.h_research_decline),
            ("GET", re.compile(r"^/api/research/settings$"), self.h_research_settings),
            ("POST", re.compile(r"^/api/research/settings$"), self.h_research_settings_set),
            ("GET", re.compile(r"^/api/research/([0-9a-f]{12})$"), self.h_research_get),
            ("GET", re.compile(r"^/api/knowledge$"), self.h_knowledge),
            ("POST", re.compile(r"^/api/bye$"), self.h_bye),
        ]

    # ---------------------------------------------------------- lifecycle
    def start(self, host: str = "127.0.0.1", port: int = 8765,
              background: bool = False) -> int:
        """Start the worker, then the server. Returns the bound port."""
        self.worker.start()
        try:
            self.httpd = LabHTTPServer((host, port), self)
        except Exception:
            self.worker.stop()
            raise
        self.recycler.thread.start()
        if background:
            self._serve_thread = threading.Thread(target=self.httpd.serve_forever,
                                                  kwargs={"poll_interval": 0.2},
                                                  name="atlas-lab-http", daemon=True)
            self._serve_thread.start()
        return self.httpd.server_address[1]

    def serve_forever(self) -> None:
        assert self.httpd is not None
        self.httpd.serve_forever(poll_interval=0.5)

    def stop(self) -> None:
        self.recycler.stop()
        if self.httpd is not None:
            if self._serve_thread is not None:
                self.httpd.shutdown()
                self._serve_thread.join(10)
            self.httpd.server_close()
            self.httpd = None
        self.worker.stop()

    @property
    def url(self) -> str:
        assert self.httpd is not None
        host, port = self.httpd.server_address[:2]
        return f"http://{'[::1]' if host == '::1' else host}:{port}/"

    # ------------------------------------------------------------ helpers
    def _job_response(self, job, wait: float = WAIT_SECONDS) -> dict:
        job.wait(wait)
        return {"job": self.worker.snapshot(job)}

    def _submit(self, kind, fn, *args, background=False, label="", unique=False):
        try:
            return self.worker.submit(kind, fn, *args, background=background, label=label,
                                      unique=unique)
        except RuntimeError as exc:
            raise ApiError(503, "unavailable", str(exc)) from None

    # ----------------------------------------------------------- handlers
    def h_status(self, q, body):
        return {"version": __version__, "profile": self.profile,
                "studio": "Rust" if hasattr(self.worker.atlas.route_policy, "studio") else "Python",
                "worker": self.worker.status(), "pulse": self.views.pulse(),
                "updater": self.updater is not None,
                "update": self.h_update(q, body) if self.updater else None}

    def h_update(self, q, body):
        if self.pending_installer:
            return {"state": "closing"}
        return self.updater.snapshot() if self.updater else {"state": "unavailable"}

    def _update_action(self, action):
        # Serialize check/download/install requests with native confirmation.
        if not self._install_lock.acquire(blocking=False):
            raise ApiError(409, "busy", "Another update request is pending")
        try:
            if not self.updater or self.pending_installer:
                raise ApiError(403, "unavailable", "Windows desktop updater unavailable")
            from atlas_desktop.updater import UpdateError
            try:
                return action()
            except UpdateError as exc:
                raise ApiError(409, "update_error", str(exc)) from None
        finally:
            self._install_lock.release()

    def h_update_check(self, q, body):
        lang = _field(body, "lang", str, default="pt-BR", max_len=10)
        return self._update_action(lambda: self.updater.check(lang))

    def h_update_download(self, q, body):
        return self._update_action(lambda: self.updater.download())

    def h_update_install(self, q, body):
        def prepare():
            if body.get("confirmed") is not True:
                raise ApiError(400, "confirmation_required", "Explicit confirmation is required")
            if self.updater.snapshot()["state"] != "ready":
                raise ApiError(409, "update_error", "No verified update ready")
            status = self.worker.status()
            if status.get("running") or status.get("queued"):
                raise ApiError(409, "busy", "Wait for the current Atlas tasks to finish")
            from atlas_desktop.window import confirm_update
            if not confirm_update():
                return self.updater.snapshot()
            status = self.worker.status()
            if status.get("running") or status.get("queued"):
                raise ApiError(409, "busy", "Wait for the current Atlas tasks to finish")
            self.pending_installer = self.updater.installer()
            return {"state": "closing"}
        return self._update_action(prepare)

    def h_overview(self, q, body):
        out = self.views.overview()
        out["worker"] = self.worker.status()
        out["version"] = __version__
        out["profile"] = self.profile
        return out

    def h_timeline(self, q, body):
        return self.views.timeline(limit=_int(q, "limit", 5_000, 1, 100_000))

    def h_episodes(self, q, body):
        solved = {"1": True, "0": False}.get(_str(q, "solved", ""), None)
        domain = _str(q, "domain", "") or None
        return {"episodes": self.views.episodes(limit=_int(q, "limit", 100, 1, 1000),
                                                solved=solved, domain=domain,
                                                query=_str(q, "q", "")[:100])}

    def h_episode(self, q, body, episode_id):
        e = self.views.episode(int(episode_id))
        if e is None:
            raise ApiError(404, "not_found", f"no episode {episode_id}")
        return {"episode": e}

    def h_abstractions(self, q, body):
        return {"abstractions": self.views.abstractions()}

    def h_versions(self, q, body):
        return {"versions": self.views.versions()}

    def h_proposals(self, q, body):
        return {"proposals": self.views.proposals(_int(q, "limit", 200, 1, 2000))}

    def h_audit(self, q, body):
        return self.views.audit(_int(q, "limit", 100, 1, 1000))

    def h_safety(self, q, body):
        out = self.views.safety()
        out["server"] = {"host": self.httpd.server_address[0] if self.httpd else None,
                         "loopback_only": True}
        return out

    def h_jobs(self, q, body):
        return {"jobs": self.worker.jobs(_int(q, "limit", 30, 1, 200))}

    def h_job(self, q, body, job_id):
        job = self.worker.job(job_id)
        if job is None:
            raise ApiError(404, "not_found", f"no job {job_id}")
        return {"job": self.worker.snapshot(job, since=_int(q, "since", 0, 0, 10**9))}

    def h_solve(self, q, body):
        text = _field(body, "examples", str, max_len=10_000)
        learn = _field(body, "learn", bool, default=True)
        try:
            task = service.parse_task(text)
        except (ValueError, SyntaxError, TypeError, RecursionError) as exc:
            raise ApiError(400, "bad_examples", str(exc) or type(exc).__name__) from None
        job = self._submit("solve", service.op_solve, task, learn,
                           label=f"{len(task.examples)} example(s)")
        return self._job_response(job)

    def h_run(self, q, body):
        program = _field(body, "program", str, max_len=2_000)
        inputs = _field(body, "inputs", str, max_len=5_000)
        signature = _field(body, "type", str, default=None, max_len=300)
        job = self._submit("run", service.op_run, program, inputs, signature)
        return self._job_response(job)

    def h_feedback(self, q, body):
        eid = _field(body, "episode_id", int)
        correct = _field(body, "correct", bool)
        event_key = _field(body, "event_id", str, default=None, max_len=100)
        return self._job_response(self._submit("feedback", service.op_feedback, eid, correct, event_key,
                                                self._thread(body)))

    def h_consolidate(self, q, body):
        job = self._submit("consolidate", service.job_consolidate, "user", background=True,
                           label="consolidation", unique=True)
        return self._job_response(job, wait=0.2)

    def h_train(self, q, body):
        rounds = _field(body, "rounds", int, default=3, lo=1, hi=10)
        per_domain = _field(body, "per_domain", int, default=4, lo=1, hi=20)
        seed = _field(body, "seed", int, default=1, lo=0, hi=1_000_000)
        domains = _field(body, "domains", list, default=list(service.DOMAINS))
        if (not domains or not all(isinstance(d, str) and d in DOMAINS for d in domains)
                or len(set(domains)) != len(domains)):
            raise ApiError(400, "bad_domains", f"domains must be a subset of {sorted(DOMAINS)}")
        job = self._submit("train", service.job_train, rounds, per_domain, seed,
                           [d for d in service.DOMAINS if d in domains], background=True,
                           label=f"{rounds} round(s) x {per_domain} task(s) per domain",
                           unique=True)
        return self._job_response(job, wait=0.2)

    def h_experiment(self, q, body):
        per_domain = _field(body, "per_domain", int, default=5, lo=1, hi=25)
        seed = _field(body, "seed", int, default=1, lo=0, hi=1_000_000)
        job = self._submit("experiment", service.job_experiment, per_domain, seed,
                           background=True, label=f"{per_domain * 4} unseen tasks",
                           unique=True)
        return self._job_response(job, wait=0.2)

    def h_rollback(self, q, body):
        version = _field(body, "version", str, max_len=64)
        if not VERSION_RE.match(version):
            raise ApiError(400, "bad_version", "not a library version")
        return self._job_response(self._submit("rollback", service.op_rollback, version))

    def h_autopilot(self, q, body):
        enabled = _field(body, "enabled", bool)
        return self._job_response(self._submit("autopilot", service.op_autopilot,
                                               self.worker, enabled))

    def h_cancel(self, q, body, job_id):
        job = self.worker.cancel(job_id)
        if job is None:
            raise ApiError(404, "not_found", f"no job {job_id}")
        return {"job": self.worker.snapshot(job)}

    # -------------------------------------------------------------- chat
    def h_chat_history(self, q, body):
        thread = self._thread(q)
        messages = self.views.chat_history(_int(q, "limit", 200, 1, 300), thread)
        answers = self.research.answers(thread)
        for i, item in enumerate(messages):
            live = answers.get((item.get("in_reply_to"),item.get("time")))
            if live and item.get("role")=="atlas" and (item.get("intent") or {}).get("name")=="investigation":
                messages[i] = live
        return {"ui_session": self.ui_session, "messages": messages}

    @staticmethod
    def _thread(data):
        key = _field(data, "thread", str, default="main", max_len=16)
        if not re.fullmatch(r"main|[0-9a-f]{16}", key):
            raise ApiError(400, "bad_thread")
        return key

    def h_chats(self, q, body):
        return {"chats": self.views.chats()}

    def h_search_chats(self, q, body):
        query = _field(body, "query", str, max_len=100)
        if not canvas.valid(query):
            raise ApiError(400, "bad_text")
        return {"chats": self.views.search_chats(query)}

    def h_chat_new(self, q, body):
        return self._job_response(self._submit("chat", service.op_new_chat, label="new"))

    def h_library(self, q, body):
        return self.views.library(self.worker.atlas.route_policy)

    def h_library_search(self, q, body):
        query = _field(body, "query", str, max_len=180).strip()
        return self.views.library(self.worker.atlas.route_policy, query)

    def h_library_write(self, q, body):
        action = _field(body, "action", str, max_len=12)
        if action in ("keep", "replace", "delete"):
            args = (_field(body, "id", int, lo=1, hi=2**63-1),
                    _field(body, "revision", int, lo=1, hi=2**31-1))
        elif action in ("pin", "observe"):
            args = (_field(body, "title", str, max_len=160), _field(body, "value", str, max_len=3600))
        elif action == "vote":
            args = (_field(body, "query", str, max_len=180).strip(),
                    _field(body, "id", int, lo=1, hi=2**31-1), _field(body, "helpful", bool))
        elif action == "clear_votes":
            args = ()
        else:
            raise ApiError(400, "bad_request")
        return self._job_response(self._submit("chat", service.op_notebook, action, args, label="notebook"))

    def h_brain(self, q, body):
        return {**self.views.brain(self.worker.atlas.route_policy), "recycler": self.recycler.status}

    def h_profile(self, q, body):
        changes = {}
        options = {"formality": ("neutral", "formal", "informal"), "channel": ("lab", "silent"),
                   "interruptions": ("changes", "alerts", "none"),
                   "voice": ("direct", "teacher", "analyst", "playful", "grumpy"),
                   "level": ("auto", "beginner", "expert"), "format": ("auto", "short", "steps")}
        for key, allowed in options.items():
            if key in body:
                changes[key] = _field(body, key, str)
                if changes[key] not in allowed:
                    raise ApiError(400, "bad_profile")
        if "name" in body:
            name = _field(body, "name", str, max_len=40).strip()
            if name and not re.fullmatch(r"[^\W\d_][^\W\d_ .'-]*(?:[ .'-][^\W\d_]+)*", name):
                raise ApiError(400, "bad_profile")
            changes["name"] = name
        if "zone" in body:
            name = _field(body, "zone", str, max_len=64)
            try:
                zone(name)
            except (ValueError, KeyError):
                raise ApiError(400, "bad_profile") from None
            changes["zone"] = name
        if "quiet" in body:
            quiet = _field(body, "quiet", str, max_len=11)
            hm = r"(?:[01]\d|2[0-3]):[0-5]\d"
            if quiet and not re.fullmatch(hm + "-" + hm, quiet):
                raise ApiError(400, "bad_profile")
            changes["quiet"] = quiet
        if "interests" in body:
            changes["interests"] = _field(body, "interests", str, max_len=300).strip()
        for key in ("topic_learning", "evidence_cache"):
            if key in body:
                changes[key] = _field(body, key, bool)
        reset = _field(body, "reset", bool, default=False)
        return self._job_response(self._submit("chat", service.op_profile, changes, reset, label="profile"))

    def h_chat_skills(self, q, body):
        return self.views.skills(self._thread(q))

    def h_notifications(self, q, body):
        from atlas_genesis.commitments import Commitments
        from atlas_genesis.memory.store import Memory
        memory = Memory(self.db_path, readonly=True)
        try:
            book = Commitments(memory, self.worker.scope)
            memory.ucs.db.execute("BEGIN")
            start = _int(q, "boot", 0, 0, 1)
            batch = ({"items": [], "cursor": book.notification_cursor()} if start else
                     book.notifications(_int(q, "after", 0, 0, 2**53), self.worker.clock()))
            return dict(batch, ui_session=self.ui_session, overview=book.overview())
        finally:
            memory.close()

    def h_goals(self, q, body):
        action = _field(body, "action", str, default="list", max_len=12)
        if action not in ("list", "pause", "resume", "cancel", "edit"):
            raise ApiError(400, "bad_request")
        args = {}
        if action != "list":
            args = {"id": _field(body, "id", int), "revision": _field(body, "revision", int),
                    "deadline": "", "seconds": None}
            if action == "edit":
                args.update(deadline=_field(body, "deadline", str, default="", max_len=60),
                            seconds=_field(body, "seconds", int, default=None))
        lang = _field(body, "lang", str, default="pt-BR", max_len=8)
        return self._job_response(self._submit("chat", service.op_goals, action, args, lang, label="goals"))

    def h_chat(self, q, body):
        if "answer_id" in body:
            answer_id = _field(body, "answer_id", int)
            lang = _field(body, "lang", str, default="pt-BR", max_len=8)
            return self._job_response(self._submit("chat", service.op_proof, self._thread(body),
                                                   answer_id, lang, label="proof"))
        message = _field(body, "message", str, max_len=4_000).strip()
        if not canvas.valid(message):
            raise ApiError(400, "bad_text")
        if not message:
            raise ApiError(400, "empty_message", "the message is empty")
        lang = _field(body, "lang", str, default=None, max_len=8)
        job = self._submit("chat", service.op_chat, self.chat_host, message,
                           lang if lang in ("pt-BR", "en") else None, self._thread(body), label="message")
        return self._job_response(job, wait=3.0)

    def h_chat_confirm(self, q, body):
        token = _field(body, "token", str, max_len=64)
        lang = _field(body, "lang", str, default="pt-BR", max_len=8)
        action = self.chat_host.take(token, self._thread(body))
        if action is None or action["kind"] not in ("open_url", "open_app", "open_folder"):
            raise ApiError(404, "expired", "this confirmation is no longer valid")
        out = self.chat_host.actions.execute(action, lang, confirmed=True)
        entry = {"role": "atlas", "lang": lang, "text": out.get("message") or "",
                 "intent": {"name": "command", "rule": "confirmação", "confidence": 1.0},
                 "actions": [dict(action, status=out["status"], confirm=False)]}
        audit = {"kind": action["kind"], "target": action["target"], "status": out["status"]}
        job = self._submit("chat", service.op_chat_record, entry, audit, action.get("thread", "main"), label="confirmation")
        return self._job_response(job)

    def h_chat_clear(self, q, body):
        return self._job_response(self._submit("chat", service.op_chat_clear, self._thread(body), label="clear"))

    def h_canvas(self, q, body):
        thread = self._thread(q)
        with self.views.memory() as memory:
            if not canvas.exists(memory, thread):
                raise ApiError(404, "unknown_thread")
            return dict(canvas.read(memory, thread), session=self.ui_session, presenter=self.presenter is not None)

    def h_present(self, q, body):
        if self.presenter is None:
            raise ApiError(404, "not_found")
        action = _field(body, "action", str, max_len=8)
        key = _field(body, "key", str, default="", max_len=32)
        count = _field(body, "count", int, default=0, lo=0, hi=100)
        try:
            return self.presenter.local(action, key, count)
        except PermissionError:
            raise ApiError(403, "expired") from None

    def h_canvas_edit(self, q, body):
        thread = self._thread(body)
        revision = _field(body, "revision", int, lo=0, hi=2**53-1)
        action = _field(body, "action", str)
        if action not in ("save", "delete"):
            raise ApiError(400, "bad_request")
        title = _field(body, "title", str, default="", max_len=80).strip()
        text = _field(body, "text", str, max_len=LIMIT) if action == "save" else ""
        if not canvas.valid(title + text):
            raise ApiError(400, "bad_text")
        return self._job_response(self._submit("chat", canvas.edit, thread, revision,
                                               action, title, text, label="canvas"))

    def h_canvas_analyze(self, q, body):
        mode = _field(body, "mode", str)
        query = _field(body, "query", str, default="", max_len=180).strip()
        text = _field(body, "text", str, default="", max_len=LIMIT)
        lang = _field(body, "lang", str, default="pt-BR")
        seed = _field(body, "seed", int, default=0, lo=0, hi=2**32-1)
        if (mode not in COMMANDS.values() or lang not in ("pt-BR", "en") or not canvas.valid(query+text)
                or (not query if mode == "dossier" else not text.strip())):
            raise ApiError(400, "bad_request")
        thread = self._thread(body)
        with self.views.memory() as memory:
            if not canvas.exists(memory, thread):
                raise ApiError(404, "unknown_thread")
        return self._job_response(self._submit("chat", canvas.analyze, thread, mode,
                                               text, query, lang, seed, label="canvas"))

    # ---------------------------------------------------------- research
    def _study(self, docs, request, trace):
        return self.worker.submit("study", service.op_study, docs, request, trace, label="study")

    def _study_failed(self, request, error):
        return self.worker.submit("study", service.op_study_failed, request, error, label="study")

    def h_research_start(self, q, body):
        token = _field(body, "token", str, max_len=64)
        always = _field(body, "always", bool, default=False)
        held = self.chat_host.take(token, self._thread(body))
        if held is None or held.get("kind") != "research":
            raise ApiError(404, "expired", "this research request is no longer valid")
        if self.research.mode() == "deny":
            raise ApiError(403, "research_disabled")
        requests = held["requests"]
        if always and any(r.get("reason") == "proposal" for r in requests):
            raise ApiError(400, "one_time_consent_only")
        for request in requests:
            if request.get("shopping"):
                if always:
                    raise ApiError(400, "one_time_consent_only")
                thread = self._thread(body)
                with self.views.memory() as memory:
                    state = memory.get("dialogue.state" + ("" if thread == "main" else "." + thread)) or {}
                if request.get("turn") != state.get("shop_turn") or state.get("turn") != request.get("turn"):
                    raise ApiError(404, "expired")
        if always:
            self.research.update({"internet": "allow"})
        ids = self.research.start_many(requests)
        self._submit("chat", service.op_research_consent, [str(r.get("query")) for r in requests], always, True,
                     label="consent")
        return {"research": [{"id": rid, "query": r.get("query")} for rid, r in zip(ids, requests)],
                "settings": self.research.settings()}

    def h_research_decline(self, q, body):
        token = _field(body, "token", str, max_len=64)
        lang = _field(body, "lang", str, default="pt-BR", max_len=8)
        held = self.chat_host.take(token, self._thread(body))
        if held is None or held.get("kind") != "research":
            raise ApiError(404, "expired", "this research request is no longer valid")
        pt = lang != "en"
        entry = {"role": "atlas", "lang": "pt-BR" if pt else "en",
                 "text": ("Tudo bem, não pesquisei. Se mudar de ideia, diga \u201cpesquise de novo\u201d."
                          if pt else "OK, I didn't research it. If you change your mind, say \u201csearch again\u201d."),
                 "intent": {"name": "research", "rule": "pesquisa recusada" if pt else "research declined",
                            "confidence": 1.0}}
        if pt and any(r.get("shopping") for r in held["requests"]):
            entry["text"] = ("Não consultei a loja. Você pode colar propostas aqui, uma por linha, "
                             "e eu comparo os totais com as parcelas e o frete.")
        audit = {"kind": "research", "target": str(held.get("target"))[:200], "status": "declined"}
        return self._job_response(self._submit("chat", service.op_chat_record, entry, audit, held.get("thread", "main"), label="decline"))

    def h_research_get(self, q, body, rid):
        snap = self.research.snapshot(rid, thread=self._thread(q))
        if snap is None:
            raise ApiError(404, "not_found", "no such research")
        return snap

    def h_research_settings(self, q, body):
        return self.research.settings()

    def h_research_settings_set(self, q, body):
        changes = {}
        if "recycle" in body:
            changes["recycle"] = _field(body, "recycle", bool)
        if "internet" in body:
            changes["internet"] = _field(body, "internet", str, max_len=8)
        if "max_pages" in body:
            changes["max_pages"] = _field(body, "max_pages", int)
        if "follow_links" in body:
            changes["follow_links"] = _field(body, "follow_links", int)
        if "searxng_url" in body:
            changes["searxng_url"] = _field(body, "searxng_url", str, max_len=300)
        if "engines" in body:
            engines = body["engines"]
            if not isinstance(engines, dict):
                raise ApiError(400, "bad_field", "engines must be an object")
            changes["engines"] = {str(k)[:20]: bool(v) for k, v in list(engines.items())[:16]}
        try:
            out = self.research.update(changes)
        except (ValueError, TypeError) as exc:
            raise ApiError(400, "bad_settings", str(exc)) from None
        self._submit("chat", service.op_research_consent, [], out["internet"] == "allow",
                     out["internet"] != "deny", label="settings")
        return out

    def h_knowledge(self, q, body):
        out = self.views.knowledge()
        out["settings"] = self.research.settings()
        out["brain"] = self.h_brain(q, body)
        return out

    def h_bye(self, q, body):
        """A page is closing (or reloading). A host may stop if no page returns."""
        self.goodbye = time.monotonic()
        return {"ok": True}


# ==================================================================== server
class LabHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows SO_REUSEADDR would let another program bind the same port.
    allow_reuse_address = sys.platform != "win32"

    def __init__(self, address: Tuple[str, int], app: LabApp):
        host = address[0]
        if host not in LOOPBACK:
            raise ValueError(f"Atlas Lab only listens on a loopback address {LOOPBACK}, "
                             f"not {host!r}")
        self.address_family = socket.AF_INET6 if ":" in host else socket.AF_INET
        self.app = app
        super().__init__(address, LabHandler)

    @property
    def allowed_hosts(self) -> set:
        port = self.server_address[1]
        return {f"127.0.0.1:{port}", f"localhost:{port}", f"[::1]:{port}"}


class LabHandler(BaseHTTPRequestHandler):
    server_version = "AtlasLab"
    sys_version = ""
    protocol_version = "HTTP/1.1"
    server: LabHTTPServer

    # ------------------------------------------------------------ methods
    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_HEAD(self):
        self.close_connection = True
        self.send_response(405)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _refuse(self):
        self._send_error(405, "method_not_allowed")

    do_PUT = do_DELETE = do_PATCH = do_OPTIONS = _refuse   # no CORS preflight, ever

    def log_message(self, fmt, *args):
        if self.server.app.verbose:
            sys.stderr.write("atlas-lab: %s - %s\n" % (self.address_string(), fmt % args))

    # ----------------------------------------------------------- dispatch
    def _dispatch(self, method: str) -> None:
        try:
            path, _, query = self.path.partition("?")
            if self.headers.get("Host", "") not in self.server.allowed_hosts:
                raise ApiError(403, "host_not_allowed",
                               "requests must address the loopback host and port")
            if path.startswith("/api/"):
                self._api(method, path, query)
            elif method == "GET":
                self._static(path)
            else:
                raise ApiError(405, "method_not_allowed")
        except ApiError as exc:
            # Windows can reset a socket with an unread POST before the client sees the refusal.
            if method == "POST" and exc.code in ("host_not_allowed", "missing_client_header",
                                                 "cross_origin", "cross_site", "unsupported_media_type"):
                try:
                    count = int(self.headers.get("Content-Length", "0"))
                    if 0 < count <= MAX_BODY:
                        self.connection.settimeout(.25)
                        self.rfile.read(count)
                except (ValueError, OSError):
                    pass
            self._send_error(exc.status, exc.code, exc.message)
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            self._send_error(500, "internal_error", f"{type(exc).__name__}: {exc}")

    def _api(self, method: str, path: str, query: str) -> None:
        if self.headers.get("X-Atlas-Lab") != "1":
            raise ApiError(403, "missing_client_header", "API requests need X-Atlas-Lab: 1")
        origin = self.headers.get("Origin")
        if origin is not None and origin not in {"http://" + h for h in self.server.allowed_hosts}:
            raise ApiError(403, "cross_origin", "cross-origin requests are refused")
        if self.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none"):
            raise ApiError(403, "cross_site", "cross-site requests are refused")
        app = self.server.app
        app.last_request = time.monotonic()
        if path != "/api/bye":
            app.goodbye = 0.0
        body: dict = {}
        if method == "POST":
            body = self._read_json()
        q = {k: v[-1] for k, v in parse_qs(query, keep_blank_values=False).items()}
        path_known = False
        for m, pattern, handler in self.server.app.routes:
            match = pattern.match(path)
            if match is None:
                continue
            if m == method:
                self._send_json(200, handler(q, body, *match.groups()))
                return
            path_known = True
        if path_known:
            raise ApiError(405, "method_not_allowed")
        raise ApiError(404, "not_found", f"no endpoint {path}")

    def _read_json(self) -> dict:
        ctype = self.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if ctype != "application/json":
            raise ApiError(415, "unsupported_media_type", "request bodies must be JSON")
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ApiError(400, "bad_length") from None
        if MAX_BODY < length <= 2 * MAX_BODY:
            # Drain small overflows so a TCP reset does not hide the 413 on Windows.
            self.connection.settimeout(1.0)
            try:
                self.rfile.read(length)
            except OSError:
                pass
        if length < 0 or length > MAX_BODY:
            raise ApiError(413, "body_too_large", f"at most {MAX_BODY} bytes")
        raw = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ApiError(400, "bad_json", "the request body is not valid JSON") from None
        if not isinstance(body, dict):
            raise ApiError(400, "bad_json", "the request body must be a JSON object")
        return body

    def _static(self, path: str) -> None:
        file = self.server.app.static.get(path)
        if file is None:
            raise ApiError(404, "not_found", "no such file")
        data = file.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", CONTENT_TYPES[file.suffix])
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        for k, v in SECURITY_HEADERS.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    # ---------------------------------------------------------- responses
    def _send_json(self, status: int, payload) -> None:
        data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"),
                          default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for k, v in SECURITY_HEADERS.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _send_error(self, status: int, code: str, message: str = "") -> None:
        self.close_connection = True          # a request body may not have been read
        self._send_json(status, {"error": {"code": code, "message": message or code}})


# ================================================================ validation
def _field(body: dict, name: str, kind, default=..., lo=None, hi=None, max_len=None):
    if name not in body or body[name] is None:
        if default is ...:
            raise ApiError(400, "missing_field", f"missing field {name!r}")
        return default
    value = body[name]
    if kind is int and (isinstance(value, bool) or not isinstance(value, int)):
        raise ApiError(400, "bad_field", f"{name!r} must be an integer")
    if kind is not int and not isinstance(value, kind):
        raise ApiError(400, "bad_field", f"{name!r} must be of type {kind.__name__}")
    if lo is not None and value < lo or hi is not None and value > hi:
        raise ApiError(400, "out_of_range", f"{name!r} must be between {lo} and {hi}")
    if max_len is not None and len(value) > max_len:
        raise ApiError(400, "too_long", f"{name!r} is longer than {max_len}")
    return value


def _int(q: dict, name: str, default: int, lo: int, hi: int) -> int:
    try:
        v = int(q.get(name, default))
    except ValueError:
        raise ApiError(400, "bad_query", f"{name!r} must be an integer") from None
    return max(lo, min(hi, v))


def _str(q: dict, name: str, default: str) -> str:
    return str(q.get(name, default))
