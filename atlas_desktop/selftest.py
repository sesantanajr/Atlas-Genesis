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

# A page the self-test "reads" instead of going to the internet: it proves the
# reader, the knowledge base and the lessons work in the installed app, offline.
SAMPLE_PAGE = ("<html lang='pt-br'><head><title>Criar uma regra de teste</title></head><body><main>"
               "<h1>Criar uma regra de teste</h1><p>Uma regra de teste mostra que o Atlas Genesis lê páginas, "
               "aprende e cita as fontes, mesmo sem internet.</p><h2>Criar a regra</h2><ol>"
               "<li>Abra o painel de teste.</li><li>Escolha Criar regra.</li><li>Salve a regra.</li></ol>"
               "</main></body></html>")
SAMPLE_URL = "https://selftest.invalid/regra-de-teste"


class _OfflineResearcher:
    """Stands in for the internet: returns the sample page for any question."""
    max_pages, follow_links, searxng_url = 4, 2, ""

    def run(self, request, progress=None, engines=None):
        from atlas_research.extract import extract_html
        if progress is not None:
            progress("read", "selftest.invalid", 1, 1)
        return [extract_html(SAMPLE_PAGE, SAMPLE_URL)], {"queries": [], "engines": [], "pages": []}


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
                     host_actions=HostActions(opener=opened.append), researcher=_OfflineResearcher())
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
            import ssl
            stats = ssl.create_default_context().cert_store_stats()
            check("secure connections (https)", platform.system() != "Windows" or stats.get("x509_ca", 0) > 0,
                  f"OpenSSL {ssl.OPENSSL_VERSION.split()[1]}, {stats.get('x509_ca', 0)} root certificates loaded")
            r = _chat(base, "pesquise como criar uma regra de teste")
            action = (r.get("actions") or [{}])[0]
            check("research asks before using the internet", action.get("status") == "consent", r["text"])
            rid = _call(base, "api/research/start", {"token": action.get("token", "")})["research"][0]["id"]
            deadline = time.monotonic() + 60
            snap = _call(base, f"api/research/{rid}")
            while snap["state"] not in ("done", "error") and time.monotonic() < deadline:
                time.sleep(0.2)
                snap = _call(base, f"api/research/{rid}")
            lesson = ((snap.get("result") or {}).get("lesson") or {})
            check("reading and learning a page", len(lesson.get("steps") or []) == 3
                  and (lesson.get("sources") or [{}])[0].get("url") == SAMPLE_URL,
                  f"{snap['state']}, {len(lesson.get('steps') or [])} steps")
            r = _chat(base, "ajudou")
            check("learning from feedback", r["intent"]["name"] == "lesson_feedback", r["text"].split("\n")[0])
            r = _chat(base, "como criar uma regra de teste?")
            brain = _call(base, "api/brain")
            check("remember route, discard raw text", r["intent"]["name"] == "research"
                  and brain["counts"]["routes"] == 1 and _call(base, "api/knowledge")["stats"]["passages"] == 0,
                  brain["engine"])
            for sentence in ("srv-db1 é um servidor de produção.",
                             "Todos os servidores de produção exigem backup diário.",
                             "srv-db1 exige backup diário?"):
                r = _chat(base, "lógica: " + sentence)
            check("local inference", r["text"].startswith("Sim."), r["text"])
            _chat(base, "aprenda: cor de teste = jade")
            r = _chat(base, "cor de teste?")
            check("personal notebook", "jade" in r["text"], r["text"][:90])
            draft = _chat(base, "Crie um script de manutenção do Windows 11 para remediação do Intune offline.")
            files = draft.get("files", [])
            check("Intune pair without execution", len(files) == 2 and not draft["actions"]
                  and "exit 1" in files[0]["content"] and "-RestoreHealth" in files[1]["content"])
            review = _chat(base, "Analise: O voo dura 2 horas. A duração do voo é de 90 minutos.")
            check("Studio critical review", "diferença de 30 min" in review["text"] and not review["actions"])
            check("Canvas resources", _call(base, "static/pages/canvas.js")["_bytes"] > 1000 and
                  _call(base, "static/canvas.css")["_bytes"] > 500 and not _call(base, "api/canvas")["versions"])
            model = _chat(base, 'rust: [{"id":1,"nome":"Teste"},{"id":2}]')
            check("Rust draft without execution", not model["actions"] and
                  "pub nome: Option<String>" in model["files"][0]["content"])
            search = _chat(base, "Procure uma TV 4K de 50 polegadas por até R$ 2.500")
            task = (search.get("actions") or [{}])[0]
            check("product filters and one-time consent", task.get("status") == "consent"
                  and task.get("query") == "tv 50 4k" and task["shopping"]["limit"] == 250000)
            quotes = _chat(base, "Opção A R$ 1.999,90\nOpção B R$ 2.050")
            check("local comparison in cents", not quotes["actions"] and "R$ 50,10" in quotes["text"])
            mail = _chat(base, "Escreva um e-mail pedindo orçamento para 12 mesas")
            short = _chat(base, "Mais curto")
            check("draft and revision without sending", "12 mesas" in short["text"] and
                  len(short["text"]) < len(mail["text"]) and not (short["actions"] or mail["actions"]))
            matches = _call(base, "api/chats/search", {"query":"orcamento"})["chats"]
            check("local transcript search", bool(matches) and "orçamento" in matches[0]["snippet"])
            if _call(base, "api/library")["edition"]["entries"]:
                r = _chat(base, "offline: fotossíntese")
                check("Portuguese offline index", bool(r.get("references")) and not r["actions"]
                      and "fotossíntese" in r["text"].lower(), r["text"][:75])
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
