"""``atlas``: talk to Atlas Genesis from a terminal.

    atlas "ordene [3, 1, 2]"     one message, one answer
    atlas                        a conversation; empty line or Ctrl+C to leave

When the Atlas Genesis app is open, messages go to it, so the window and the
terminal share one conversation. Otherwise the command opens the same memory
file directly.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path
from typing import Callable, Optional

from atlas_genesis import __version__


def _api(base: str) -> Callable[..., dict]:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def call(path: str, body: Optional[dict] = None) -> dict:
        data = None if body is None else json.dumps(body).encode("utf-8")
        headers = {"X-Atlas-Lab": "1"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(base + path, data=data, headers=headers,
                                     method="POST" if data is not None else "GET")
        with opener.open(req, timeout=300) as resp:
            return json.loads(resp.read().decode("utf-8"))
    return call


class RemoteSession:
    """The running app, over its loopback API."""

    def __init__(self, base: str):
        self.call = _api(base)

    def _follow(self, job: dict) -> dict:
        while job["state"] in ("queued", "running"):
            time.sleep(0.2)
            job = self.call(f"api/jobs/{job['id']}")["job"]
        if job["state"] != "done":
            raise RuntimeError(job.get("error") or job["state"])
        return job["result"]

    def send(self, message: str, lang: Optional[str]) -> dict:
        return self._follow(self.call("api/chat", {"message": message, "lang": lang})["job"])

    def confirm(self, action: dict, lang: str) -> str:
        r = self._follow(self.call("api/chat/confirm", {"token": action["token"], "lang": lang})["job"])
        return r.get("text", "")

    def close(self) -> None:
        pass


class LocalSession:
    """No app running: open the memory file here."""

    def __init__(self, db: Path, profile: str):
        from atlas_genesis import AtlasConfig, AtlasGenesis
        from atlas_genesis.dialogue import Conversation

        from .actions import HostActions
        db.parent.mkdir(parents=True, exist_ok=True)
        self.atlas = AtlasGenesis(str(db), AtlasConfig(profile=profile))
        self.conv = Conversation(self.atlas)
        self.conv.internet = "deny"
        self.host = HostActions()

    def send(self, message: str, lang: Optional[str]) -> dict:
        def act(reply: dict) -> None:
            for a in reply["actions"]:
                if a["kind"] == "consolidate":
                    from atlas_lab.service import validation_tasks
                    rep = self.atlas.consolidate(validation_tasks(self.atlas))
                    reply["text"] += f"\n+{len(rep.get('promoted', []))} / -{len(rep.get('rejected', []))}"
                    a["status"] = "done"
                elif a["kind"] == "navigate":
                    a["status"] = "unavailable"
                elif a.get("confirm"):
                    a["status"] = "pending"
                else:
                    out = self.host.execute(a, reply["lang"])
                    a["status"] = out["status"]
                    if out.get("message"):
                        reply["text"] += "\n" + out["message"]
        return self.conv.handle(message, lang, act=act)

    def confirm(self, action: dict, lang: str) -> str:
        return self.host.execute(action, lang, confirmed=True).get("message", "")

    def close(self) -> None:
        self.atlas.close()


def _print_reply(r: dict, verbose: bool) -> None:
    print(r.get("text", ""))
    for file in r.get("files", []):
        if file["content"].strip() != r.get("text", "").strip():
            print("\n--- " + file["name"] + " ---\n" + file["content"])
    for ref in r.get("guides", []):
        print(ref["title"] + " · " + ref["url"])
    if r.get("program") and r.get("intent", {}).get("name") in ("teach", "explain"):
        print(f"  program: {r['program']}")
    if r.get("options"):
        print("  " + " | ".join(f"{i + 1}) {o}" for i, o in enumerate(r["options"])))
    if verbose:
        it = r.get("intent", {})
        print(f"  [{it.get('name')} · {it.get('rule')} · {it.get('confidence')}]")


def _session(args):
    from atlas_lab.__main__ import default_data_dir
    from .__main__ import _running_instance
    base = Path(args.data).expanduser() if args.data else default_data_dir()
    url = None if args.offline else _running_instance(base / "desktop.json")
    if url:
        return RemoteSession(url)
    return LocalSession(base / "atlas-lab.db", args.profile)


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(prog="atlas", description="Talk to Atlas Genesis.")
    ap.add_argument("message", nargs="*", help="a message; none starts a conversation")
    ap.add_argument("--lang", choices=["pt-BR", "en"], help="answer language (default: detected)")
    ap.add_argument("--profile", default="medium-8gb")
    ap.add_argument("--data", help="data folder (default: the per-user Atlas Genesis folder)")
    ap.add_argument("--offline", action="store_true", help="do not use the running app")
    ap.add_argument("-v", "--verbose", action="store_true", help="show how each message was understood")
    ap.add_argument("--version", action="version", version=__version__)
    args = ap.parse_args(argv)
    session = _session(args)
    try:
        messages = [" ".join(args.message)] if args.message else None
        interactive = messages is None
        if interactive:
            print(f"Atlas Genesis {__version__} — escreva uma mensagem (linha vazia para sair). "
                  "Ajuda: 'ajuda'.")
        while True:
            if interactive:
                try:
                    message = input("> ").strip()
                except (EOFError, KeyboardInterrupt):
                    print()
                    break
                if not message:
                    break
            else:
                if not messages:
                    break
                message = messages.pop()
            reply = session.send(message, args.lang)
            _print_reply(reply, args.verbose)
            for a in reply.get("actions", []):
                if a.get("status") == "pending" and a.get("token") or (
                        a.get("confirm") and isinstance(session, LocalSession)):
                    answer = input(f"  Abrir {a.get('label')}? [s/N] ").strip().lower() if sys.stdin.isatty() else "n"
                    if answer in ("s", "sim", "y", "yes"):
                        print(session.confirm(a, reply.get("lang", "pt-BR")))
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"atlas: {exc}", file=sys.stderr)
        return 1
    finally:
        session.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
