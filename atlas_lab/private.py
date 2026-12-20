"""Optional companion. Standalone mode is strictly read-only.

The operator grants specific goal ids. The ephemeral pairing code is delivered
out of band. Closing this process revokes every outstanding session and code.
"""
from __future__ import annotations

import argparse
import json
import re
import secrets
import sqlite3
import sys
import time
from collections import deque
from dataclasses import asdict
from http.cookies import CookieError, SimpleCookie
from pathlib import Path
from wsgiref.simple_server import make_server

from atlas_genesis.cir.requests import Scope, interpret
from atlas_genesis.commitments import Commitments
from atlas_genesis.dialogue.goals import card, describe
from atlas_genesis.dialogue.text import fold
from atlas_genesis.memory.store import Memory
from atlas_genesis.world_model.investigation import investigate

ASSETS = {"/": ("companion.html", "text/html"),
          "/goal-view.js": ("goal-view.js", "text/javascript"),
          "/companion.js": ("companion.js", "text/javascript"),
          "/static/app.css": ("app.css", "text/css"),
          "/static/genesis.css": ("genesis.css", "text/css"),
          "/static/icons/atlas.png": ("icons/atlas.png", "image/png"),
          "/manifest.webmanifest": ("manifest.webmanifest", "application/manifest+json")}
SESSION = "__Host-atlas"
TTL = 1800


def _fernet():
    from cryptography.fernet import Fernet
    return Fernet


def _same(value, expected):
    return isinstance(value, str) and value.isascii() and secrets.compare_digest(value, expected)


class Companion:
    """One operator-selected device per process. An unpaired instance serves no data."""
    def __init__(self, path, host, device, goals, scope=Scope(), clock=time.time, *,
                 control_goals=(), worker=None, presenter=None):
        if not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+\.ts\.net", host):
            raise ValueError("expected the private Serve hostname")
        if not device or len(goals) > 50 or any(type(g) is not int or g < 1 for g in goals):
            raise ValueError("explicit device and goal allowlist required")
        if bool(goals) == (presenter is not None):
            raise ValueError("choose either goals or a presentation")
        self.presenter = presenter
        self.path, self.host, self.clock = str(path), host, clock
        self.device, self.scope, self.goals = device, scope, frozenset(goals)
        self.controls = frozenset(control_goals)
        if (not self.controls <= self.goals or any(type(i) is not int for i in self.controls)
                or self.controls and (worker is None or worker.scope != scope or
                                      Path(worker.db_path).resolve() != Path(path).resolve())):
            raise ValueError("control requires an explicit subset and matching local worker")
        self.worker = worker
        self.box = _fernet()(_fernet().generate_key())
        self.pairing = None
        self.session = None
        self.requests = deque()

    def revoke(self):
        self.pairing = self.session = None

    def pair(self):
        self.revoke()
        self.pairing = (secrets.token_urlsafe(24), self.clock() + 120)
        return self.pairing[0]

    def _login(self, data):
        pending = self.pairing
        if (not pending or self.clock() >= pending[1] or not _same(data.get("code"), pending[0])
                or not _same(data.get("device"), self.device)):
            raise PermissionError
        self.pairing = None
        grant = json.dumps([self.device, asdict(self.scope), sorted(self.goals), sorted(self.controls),
                            self.clock() + TTL]).encode()
        token = self.box.encrypt(grant).decode("ascii")
        csrf = secrets.token_urlsafe(24)
        self.session = (token, csrf, self.clock() + TTL, self.scope, self.device, self.goals, self.controls)
        return {"csrf": csrf, "presenter": self.presenter is not None}, [("Set-Cookie", f"{SESSION}={token}; Secure; HttpOnly; SameSite=Strict; "
                                              f"Path=/; Max-Age={TTL}")]

    def _read(self, data):
        op = data.get("operation")
        if op not in ("status", "notifications", "goals", "query"):
            raise PermissionError
        m = Memory(self.path, readonly=True)
        try:
            m.ucs.db.execute("BEGIN")
            if m.get("workspace.scope") != asdict(self.scope):
                raise PermissionError
            book = Commitments(m, self.scope)
            if op == "notifications":
                after = data.get("after", 0)
                if type(after) is not int or not 0 <= after <= 2**53:
                    raise ValueError
                batch = book.notifications(after, self.clock(), self.goals)
                return batch
            goals = [book.get(i) for i in sorted(self.goals)]
            if op == "status":
                return {"active": sum(g["state"] == "active" for g in goals)}
            pt = data.get("lang", "pt-BR") != "en"
            if op == "query":
                text = data.get("text")
                if not isinstance(text, str) or len(text) > 350:
                    raise ValueError
                previous = data.get("previous")
                if previous is not None and (type(previous) is not int or previous not in self.goals):
                    raise PermissionError
                frame = interpret(text, fold(text), "pt-BR" if pt else "en", self.scope, "companion",
                                  str(previous) if previous else "")
                if not frame or frame.intent not in ("resume", "inspect", "list", "cause"):
                    raise PermissionError
                if frame.intent == "cause":
                    return {"investigation": investigate(book.get(previous), pt)[0]}
                if frame.entity:
                    goals = [g for g in goals if frame.entity in (str(g["id"]), g["target"],
                                                                 fold((g["group"] or {}).get("name", "")))]
                if len(goals) != 1 and frame.intent != "list":
                    return {"clarify": True, "goals": []}
            result = []
            for g in goals:
                events = book.changes(g["id"])
                result.append(dict(id=g["id"], revision=g["revision"], state=g["state"],
                                   control=g["id"] in self.controls,
                                   text=describe(g, events, pt), card=card(g, events)))
            return {"goals": result}
        finally:
            m.close()

    def _control(self, data, session):
        gid, revision = data.get("goal"), data.get("revision")
        if (type(gid) is not int or gid not in self.controls or type(revision) is not int
                or not 1 <= revision <= 2**53 or data.get("confirmed") is not True
                or set(data) - {"operation", "device", "lang", "goal", "revision", "confirmed"}):
            raise PermissionError
        action = data["operation"]
        deadline = time.monotonic() + 4

        def apply(atlas, job):
            # The same writer and revision check as the local UI. Reject work
            # that sat in the queue beyond its grant or the request deadline.
            if (self.session is not session or self.clock() >= session[2] or time.monotonic() >= deadline
                    or session[3:] != (self.scope, self.device, self.goals, self.controls)
                    or atlas.memory.get("workspace.scope") != asdict(self.scope)):
                return None
            book = atlas.commitments
            goal = book.get(gid)
            expected = "active" if action == "pause" else "paused"
            if (goal["state"] != expected or goal["revision"] != revision
                    or goal["deadline"] is None or atlas.clock() >= goal["deadline"]):
                return None
            source = atlas.inventory.source
            if action == "resume" and (not source or source != goal["source"]):
                return None
            updated = book.change(gid, revision, action, atlas.clock(), source=source)
            atlas.memory.ucs.audit("companion", action, {"id": gid, "revision": updated["revision"]})
            atlas.memory.commit()
            return {"id": gid, "state": updated["state"], "revision": updated["revision"]}

        try:
            job = self.worker.submit("chat", apply, label="companion")
        except RuntimeError:
            raise PermissionError from None
        if not job.wait(5):
            self.worker.cancel(job.id)
            raise PermissionError
        if job.state != "done" or not job.result:
            raise PermissionError
        return job.result

    def _post(self, env):
        now = self.clock()
        while self.requests and self.requests[0] <= now - 60:
            self.requests.popleft()
        if len(self.requests) >= 60:
            raise PermissionError
        self.requests.append(now)
        if (env.get("HTTP_ORIGIN") != "https://" + self.host or env.get("CONTENT_TYPE") != "application/json"
                or env.get("HTTP_TRANSFER_ENCODING")):
            raise PermissionError
        length = int(env.get("CONTENT_LENGTH") or 0)
        if not 1 <= length <= 4096:
            raise ValueError
        data = json.loads(env["wsgi.input"].read(length))
        keys = {"code", "device", "operation", "lang", "text", "after", "previous"}
        if isinstance(data, dict) and data.get("operation") in ("pause", "resume"):
            keys.update(("goal", "revision", "confirmed"))
        if self.presenter is not None:
            keys = {"code", "device", "operation", "lang", "revision"}
        if not isinstance(data, dict) or set(data) - keys:
            raise PermissionError
        if data.get("operation") == "pair":
            return self._login(data)
        session = self.session
        if (not session or now >= session[2] or session[3:] != (self.scope, self.device, self.goals, self.controls)
                or not _same(data.get("device"), self.device)
                or not _same(env.get("HTTP_X_ATLAS_CSRF"), session[1])):
            raise PermissionError
        cookie = SimpleCookie(env.get("HTTP_COOKIE", ""))
        if SESSION not in cookie or not _same(cookie[SESSION].value, session[0]):
            raise PermissionError
        grant = json.loads(self.box.decrypt(cookie[SESSION].value.encode()))
        if (grant[:4] != [self.device, asdict(self.scope), sorted(self.goals), sorted(self.controls)]
                or grant[4] <= now):
            raise PermissionError
        if data.get("operation") == "logout":
            self.revoke()
            return {}, [("Set-Cookie", f"{SESSION}=; Secure; HttpOnly; SameSite=Strict; Path=/; Max-Age=0")]
        if self.presenter is not None:
            return self.presenter.remote(data.get("operation"), data.get("revision")), []
        if data.get("operation") in ("pause", "resume"):
            return self._control(data, session), []
        return self._read(data), []

    def __call__(self, env, start_response):
        headers = [("Cache-Control", "no-store"), ("Referrer-Policy", "no-referrer"),
                   ("X-Content-Type-Options", "nosniff"), ("Content-Security-Policy",
                   "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")]
        path = env.get("PATH_INFO")
        mime = "application/json"
        try:
            if (env.get("HTTP_HOST") != self.host or env.get("QUERY_STRING")
                    or env.get("REMOTE_ADDR") != "127.0.0.1"):
                raise PermissionError
            if env.get("REQUEST_METHOD") == "GET" and path in ASSETS:
                file, mime = ASSETS[path]
                body = (Path(__file__).parent / "static" / file).read_bytes()
            elif env.get("REQUEST_METHOD") == "POST" and path == "/access":
                result, extra = self._post(env)
                headers.extend(extra)
                body = json.dumps(result).encode()
            else:
                raise PermissionError
            status = "200 OK"
        except (PermissionError, KeyError, CookieError, ValueError, OSError, sqlite3.Error, RecursionError):
            status, body = "403 Forbidden", b"{}"
        start_response(status, headers + [("Content-Type", mime), ("Content-Length", str(len(body)))])
        return [body]


def encrypted_backup(path, key):
    """Optional small laboratory backups. Caller holds the Fernet key separately."""
    memory = Memory(str(path), readonly=True)
    try:
        if memory.ucs.storage_bytes() > 32 * 1024 * 1024:
            raise ValueError("lab backup limit")
        memory.ucs.db.execute("BEGIN")
        data = "\n".join(memory.ucs.db.iterdump()).encode()
        return _fernet()(key).encrypt(data)
    finally:
        memory.close()


def restore_backup(target, blob, key):
    """Restore only authenticated data from this installation to a NEW database."""
    sql = _fernet()(key).decrypt(blob).decode()
    with Path(target).open("xb"):
        pass
    db = sqlite3.connect(str(target))
    try:
        db.executescript(sql)
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("integrity check")
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    parser.add_argument("--host", required=True)
    parser.add_argument("--device", required=True)
    parser.add_argument("--goal", required=True, action="append", type=int)
    args = parser.parse_args()
    if not sys.stdout.isatty():
        parser.error("pair only from an interactive private terminal")
    app = Companion(args.db, args.host, args.device, args.goal)
    with make_server("127.0.0.1", 18766, app) as server:
        print("Código de uso único, válido por dois minutos", app.pair())
        try:
            server.serve_forever()
        finally:
            app.revoke()


if __name__ == "__main__":
    main()
