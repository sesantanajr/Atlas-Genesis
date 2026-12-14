"""Installation self-test: ``python -m atlas_desktop --selftest``.

Starts a private server on a free loopback port with a throw-away memory,
talks to it the way the window does, and checks the answers. Nothing is
opened on the screen: actions go to a recording stand-in. Prints one line per
check and a JSON summary; the exit code is 0 only when every check passed.
"""
from __future__ import annotations

import json
import platform
import sqlite3
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from atlas_genesis import __version__

from .actions import HostActions


def _call(base: str, path: str, body=None, timeout: float = 60.0) -> dict:
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"X-Atlas-Lab": "1"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, data=data, headers=headers,
                                 method="POST" if data is not None else "GET")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=timeout) as resp:
        raw = resp.read()
    return json.loads(raw.decode("utf-8")) if raw[:1] in (b"{", b"[") else {"_bytes": len(raw)}


def _chat(base: str, message: str) -> dict:
    job = _call(base, "api/chat", {"message": message, "lang": "pt-BR"})["job"]
    deadline = time.monotonic() + 120
    while job["state"] in ("queued", "running"):
        if time.monotonic() > deadline:
            raise TimeoutError(message)
        time.sleep(0.2)
        job = _call(base, f"api/jobs/{job['id']}")["job"]
    if job["state"] != "done":
        raise RuntimeError(job.get("error") or job["state"])
    return job["result"]


def run_selftest() -> int:
    from atlas_lab.server import LabApp

    for stream in (sys.stdout, sys.stderr):   # Windows consoles default to a legacy code page
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    opened = []
    checks = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        print(f"[{'ok' if ok else 'FAIL'}] {name}{' - ' + detail if detail else ''}", flush=True)

    with tempfile.TemporaryDirectory(prefix="atlas-selftest-") as tmp:
        app = LabApp(str(Path(tmp) / "selftest.db"), "test", autopilot=False,
                     host_actions=HostActions(opener=opened.append))
        app.start("127.0.0.1", 0, background=True)
        base = app.url
        try:
            st = _call(base, "api/status")
            check("server answers", st.get("version") == __version__, f"version {st.get('version')}")
            page = _call(base, "")
            check("web app is installed", page.get("_bytes", 0) > 200)
            r = _chat(base, "quanto é 2 + 2?")
            check("arithmetic", "= 4" in r["text"], r["text"])
            r = _chat(base, "ordene [3, 1, 2]")
            check("built-in verb", "[1, 2, 3]" in r["text"], r["text"].replace("\n", " "))
            r = _chat(base, "transforme [1, 2, 3] em [3, 2, 1] e [4, 5] em [5, 4]")
            check("learning by example", r.get("program") == "(reverse x0)", str(r.get("program")))
            r = _chat(base, "chame isso de espelhar")
            check("naming a skill", r["intent"]["name"] == "name_skill", r["text"].split("\n")[0])
            r = _chat(base, "espelhar [7, 8, 9]")
            check("using the skill", "[9, 8, 7]" in r["text"], r["text"].replace("\n", " "))
            r = _chat(base, "lembre que o projeto se chama Genesis")
            r = _chat(base, "como se chama o projeto?")
            check("memory of facts", "Genesis" in r["text"], r["text"])
            r = _chat(base, "abra a calculadora")
            check("computer command", opened == ["calc.exe"], str(opened))
            r = _chat(base, "desligue o computador")
            check("unsafe command refused", r["intent"]["rule"].endswith("(recusado)"))
            hist = _call(base, "api/chat/history")
            check("history is kept", len(hist.get("messages", [])) == 18,
                  f"{len(hist.get('messages', []))} messages")
        except Exception as exc:  # noqa: BLE001 - reported as a failed check
            check("unexpected error", False, f"{type(exc).__name__}: {exc}")
        finally:
            app.stop()

    summary = {"version": __version__, "python": platform.python_version(),
               "sqlite": sqlite3.sqlite_version, "platform": platform.platform(),
               "executable": sys.executable, "passed": sum(c["ok"] for c in checks),
               "failed": sum(not c["ok"] for c in checks)}
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    return 0 if summary["failed"] == 0 else 1
