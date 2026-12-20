"""Atlas Lab: the local test app (``atlas_lab``).

Starts the real server on an ephemeral loopback port with a temporary memory
and the small ``test`` resource profile, then exercises the JSON API, the
continual-learning loop (solve -> feedback -> consolidate -> rollback), the
background jobs, and the request guards that keep other web sites and other
machines out.
"""
import http.client
import json
import pathlib
import re
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

from atlas_genesis.memory.store import Memory
from atlas_lab.server import LabApp, LabHTTPServer

LAB = pathlib.Path(__file__).resolve().parents[1] / "atlas_lab"


class LabServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = str(pathlib.Path(cls.tmp.name) / "lab.db")
        cls.app = LabApp(cls.db, "test", autopilot=False)
        cls.port = cls.app.start("127.0.0.1", 0, background=True)

    @classmethod
    def tearDownClass(cls):
        cls.app.stop()
        cls.tmp.cleanup()

    # ------------------------------------------------------------ helpers
    def request(self, method, path, body=None, headers=None, raw=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=120)
        try:
            h = {"X-Atlas-Lab": "1"}
            if body is not None:
                raw = json.dumps(body).encode()
                h["Content-Type"] = "application/json"
            h.update(headers or {})
            conn.request(method, path, body=raw, headers=h)
            resp = conn.getresponse()
            data = resp.read()
            ctype = resp.getheader("Content-Type", "")
            payload = json.loads(data) if ctype.startswith("application/json") else data
            return resp.status, payload, resp
        finally:
            conn.close()

    def api(self, method, path, body=None):
        status, payload, _ = self.request(method, path, body)
        self.assertEqual(status, 200, payload)
        return payload

    def finish(self, job, timeout=300):
        deadline = time.time() + timeout
        while job["state"] in ("queued", "running"):
            self.assertLess(time.time(), deadline, f"job {job['id']} did not finish")
            time.sleep(0.1)
            job = self.api("GET", f"/api/jobs/{job['id']}")["job"]
        self.assertEqual(job["state"], "done", job.get("error"))
        return job

    def solve(self, examples, learn=True):
        job = self.api("POST", "/api/solve", {"examples": examples, "learn": learn})["job"]
        return self.finish(job)["result"]

    # ---------------------------------------------------- learning loop
    def test_solve_run_and_feedback(self):
        r = self.solve("[1, 2, 3] -> [3, 2, 1]; [4, 5] -> [5, 4]; [7, 1, 9, 2] -> [2, 9, 1, 7]")
        self.assertTrue(r["solved"])
        self.assertEqual(r["program"], "(reverse x0)")
        self.assertIn("reversed", r["explanation"])
        self.assertIsInstance(r["episode_id"], int)
        self.assertEqual(r["task"]["type"], "([int]) -> [int]")

        run = self.finish(self.api("POST", "/api/run", {
            "program": r["program"], "inputs": "[9, 8, 7]\n[]", "type": r["task"]["type"]
        })["job"])["result"]
        self.assertEqual([row["output"] for row in run["rows"]], ["[7, 8, 9]", "[]"])

        fb = self.finish(self.api("POST", "/api/feedback",
                                  {"episode_id": r["episode_id"], "correct": True})["job"])
        self.assertTrue(fb["result"]["correct"])
        ep = self.api("GET", f"/api/episodes/{r['episode_id']}")["episode"]
        self.assertEqual(ep["correct"], 1)
        self.assertEqual(ep["examples"][0], ["[1, 2, 3]", "[3, 2, 1]"])

        again = self.solve("[1, 2, 3] -> [3, 2, 1]; [4, 5] -> [5, 4]; [7, 1, 9, 2] -> [2, 9, 1, 7]")
        self.assertEqual(again["strategy"], "recall")       # cumulative: remembered

    def test_strings_are_typed_on_run(self):
        r = self.solve('"abc" -> "ABC"; "hello" -> "HELLO"')
        self.assertTrue(r["solved"])
        run = self.finish(self.api("POST", "/api/run", {
            "program": r["program"], "inputs": '"a"\n"xyz"', "type": r["task"]["type"]
        })["job"])["result"]
        self.assertEqual([row.get("output") for row in run["rows"]], ["'A'", "'XYZ'"])

    def test_ambiguity_offers_answers(self):
        r = self.solve("[1, 2] -> [2, 1]", learn=False)
        self.assertTrue(r["solved"])
        self.assertIsNotNone(r["query"])
        self.assertGreaterEqual(len(r["query_options"]), 2)
        self.assertIsNone(r["episode_id"])                  # learn=False records nothing

    def test_bad_requests_are_explained(self):
        status, payload, _ = self.request("POST", "/api/solve", {"examples": "[1, 2] -> "})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "bad_examples")
        status, payload, _ = self.request("POST", "/api/train", {"rounds": 99})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "out_of_range")
        status, payload, _ = self.request("POST", "/api/train", {"domains": ["web"]})
        self.assertEqual(status, 400)
        job = self.api("POST", "/api/run", {"program": "(open x0)", "inputs": "[1]"})["job"]
        while job["state"] in ("queued", "running"):
            time.sleep(0.05)
            job = self.api("GET", f"/api/jobs/{job['id']}")["job"]
        self.assertEqual(job["state"], "error")
        self.assertIn("unknown operator", job["error"])

    def test_training_consolidation_experiment_and_rollback(self):
        train = self.api("POST", "/api/train",
                         {"rounds": 1, "per_domain": 2, "seed": 3})["job"]
        train = self.finish(train)
        self.assertEqual(train["result"]["tasks"], 8)
        kinds = {e["type"] for e in self.api("GET", f"/api/jobs/{train['id']}")["job"]["log"]}
        self.assertEqual(kinds, {"task", "round"})

        cons = self.finish(self.api("POST", "/api/consolidate", {})["job"])["result"]
        for key in ("proposed", "promoted", "rejected", "gate_candidates", "validation_tasks"):
            self.assertIn(key, cons)

        exp = self.finish(self.api("POST", "/api/experiment", {"per_domain": 1, "seed": 2})["job"])
        summary = exp["result"]["summary"]
        self.assertEqual(summary["tasks"], 4)
        self.assertIn("delta_rate_ci95", summary)

        versions = self.api("GET", "/api/versions")["versions"]
        genesis = versions[-1]
        self.assertEqual(genesis["change"].get("kind"), "genesis")
        rb = self.finish(self.api("POST", "/api/rollback", {"version": genesis["version"]})["job"])
        self.assertEqual(rb["result"]["version"], genesis["version"])

        audit = self.api("GET", "/api/audit")
        self.assertTrue(audit["valid"])
        actions = {(e["actor"], e["action"]) for e in audit["entries"]}
        self.assertIn(("operator", "rollback"), actions)
        self.assertIn(("operator", "train"), actions)

        overview = self.api("GET", "/api/overview")
        self.assertGreaterEqual(overview["episodes"]["total"], 8)
        self.assertTrue(overview["audit_valid"])
        timeline = self.api("GET", "/api/timeline")
        self.assertGreaterEqual(len(timeline["points"]), 8)

    def test_read_views(self):
        for path in ("/api/status", "/api/overview", "/api/timeline", "/api/episodes",
                     "/api/abstractions", "/api/versions", "/api/proposals", "/api/audit",
                     "/api/safety", "/api/jobs"):
            self.api("GET", path)
        safety = self.api("GET", "/api/safety")
        self.assertFalse(safety["policy"]["allow_network"])
        self.assertIn("audit", safety["policy"]["protected"])

    # ------------------------------------------------------- request guards
    def test_api_needs_the_client_header(self):
        status, payload, _ = self.request("GET", "/api/status", headers={"X-Atlas-Lab": "0"})
        self.assertEqual(status, 403)
        self.assertEqual(payload["error"]["code"], "missing_client_header")

    def test_foreign_host_is_refused(self):
        status, payload, _ = self.request("GET", "/api/status",
                                          headers={"Host": f"evil.example:{self.port}"})
        self.assertEqual(status, 403)
        self.assertEqual(payload["error"]["code"], "host_not_allowed")
        status, _, _ = self.request("GET", "/", headers={"Host": "evil.example"})
        self.assertEqual(status, 403)

    def test_cross_site_requests_are_refused(self):
        status, payload, _ = self.request("POST", "/api/consolidate", {},
                                          headers={"Origin": "http://evil.example"})
        self.assertEqual(status, 403)
        self.assertEqual(payload["error"]["code"], "cross_origin")
        status, payload, _ = self.request("GET", "/api/status",
                                          headers={"Sec-Fetch-Site": "cross-site"})
        self.assertEqual(status, 403)
        self.assertEqual(payload["error"]["code"], "cross_site")

    def test_only_json_bodies_of_bounded_size(self):
        status, payload, _ = self.request("POST", "/api/solve", raw=b"examples=1",
                                          headers={"Content-Type": "text/plain"})
        self.assertEqual(status, 415)
        status, payload, _ = self.request("POST", "/api/solve", raw=b"x" * (70 * 1024),
                                          headers={"Content-Type": "application/json"})
        self.assertEqual(status, 413)

    def test_no_cors_preflight(self):
        status, _, resp = self.request("OPTIONS", "/api/solve",
                                       headers={"Origin": "http://evil.example",
                                                "Access-Control-Request-Method": "POST"})
        self.assertEqual(status, 405)
        self.assertIsNone(resp.getheader("Access-Control-Allow-Origin"))

    def test_update_status_and_native_consent(self):
        updater = Mock()
        updater.snapshot.return_value = {"state": "available", "version": "1.2.3"}
        with patch.object(self.app, "updater", updater), patch.object(self.app, "pending_installer", None), \
                patch("atlas_desktop.window.confirm_update", return_value=False) as native:
            url = "/api/update/install"
            self.assertEqual(self.api("GET", "/api/status")["update"], self.api("GET", "/api/update"))
            self.assertEqual(self.request("POST", url, {"confirmed": True})[0], 409)
            native.assert_not_called()
            updater.snapshot.return_value = {"state": "ready"}
            self.assertEqual(self.request("POST", url, {"confirmed": 1})[0], 400)
            native.assert_not_called()
            self.assertEqual(self.api("POST", url, {"confirmed": True})["state"], "ready")
            native.assert_called_once()
            updater.installer.assert_not_called()
            native.return_value = True
            self.assertEqual(self.api("POST", url, {"confirmed": True})["state"], "closing")
            self.assertEqual(self.api("GET", "/api/status")["update"]["state"], "closing")
            self.assertEqual(self.request("POST", url, {"confirmed": True})[0], 403)
            updater.installer.assert_called_once()

    def test_update_requests_do_not_interrupt_native_confirmation(self):
        updater = Mock()
        updater.check.return_value = {"state": "checking"}
        previous = self.app.updater
        self.app.updater = updater
        try:
            self.app._install_lock.acquire()
            try:
                for action in ("check", "download", "install"):
                    status, _, _ = self.request("POST", "/api/update/" + action,
                                                {"lang": "pt-BR", "confirmed": True})
                    self.assertEqual(status, 409, action)
                updater.check.assert_not_called()
                updater.download.assert_not_called()
                updater.installer.assert_not_called()
            finally:
                self.app._install_lock.release()
            self.assertEqual(self.api("POST", "/api/update/check", {"lang": "pt-BR"}),
                             {"state": "checking"})
            updater.check.assert_called_once_with("pt-BR")
        finally:
            self.app.updater = previous

    def test_static_files_and_headers(self):
        status, body, resp = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"Atlas Lab", body)
        csp = resp.getheader("Content-Security-Policy")
        self.assertIn("default-src 'self'", csp)
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertEqual(resp.getheader("X-Content-Type-Options"), "nosniff")
        self.assertNotIn("Python", resp.getheader("Server"))
        status, _, resp = self.request("GET", "/static/app.js")
        self.assertEqual(status, 200)
        self.assertTrue(resp.getheader("Content-Type").startswith("text/javascript"))
        for path, ctype in (("/sw.js", "text/javascript"), ("/manifest.webmanifest", "application/manifest+json"),
                            ("/favicon.ico", "image/png"), ("/static/i18n.js", "text/javascript")):
            status, _, resp = self.request("GET", path)
            self.assertEqual(status, 200, path)
            self.assertTrue(resp.getheader("Content-Type").startswith(ctype), path)

    def test_paths_cannot_escape_the_static_folder(self):
        for path in ("/static/../server.py", "/static/..%2fserver.py", "/server.py",
                     "/static/%2e%2e/%2e%2e/atlas_genesis/__init__.py", "//etc/passwd"):
            status, _, _ = self.request("GET", path)
            self.assertEqual(status, 404, path)


class LabAutopilotTests(unittest.TestCase):
    """With enough new solutions and nobody using the app, the worker
    consolidates by itself, and says so in the job list."""

    TASKS = (
        "[1, 2, 3] -> [3, 2, 1]; [4, 5] -> [5, 4]",
        "[3, 1, 2] -> [1, 2, 3]; [5, 4] -> [4, 5]",
        "[1, 2] -> [2, 4]; [3] -> [6]",
        "[1, 2, 3] -> 6; [4, 5] -> 9",
        "[1, 2, 3] -> 3; [7] -> 1",
        "[1, 5, 2] -> 5; [3] -> 3",
        "\"abc\" -> \"ABC\"; \"xy\" -> \"XY\"",
        "[4, 8, 9] -> 4; [7, 1] -> 7",
        "[[1, 2], [3, 4]] -> [[1, 3], [2, 4]]; [[5, 6]] -> [[5], [6]]",
    )

    def test_consolidates_when_idle(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = LabApp(str(pathlib.Path(tmp) / "lab.db"), "test", autopilot=True, idle_seconds=0.3)
            port = app.start("127.0.0.1", 0, background=True)
            try:
                def call(method, path, body=None):
                    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=120)
                    try:
                        headers = {"X-Atlas-Lab": "1"}
                        raw = None
                        if body is not None:
                            raw = json.dumps(body).encode()
                            headers["Content-Type"] = "application/json"
                        conn.request(method, path, body=raw, headers=headers)
                        resp = conn.getresponse()
                        payload = json.loads(resp.read())
                        self.assertEqual(resp.status, 200, payload)
                        return payload
                    finally:
                        conn.close()

                solved = 0
                for examples in self.TASKS:
                    job = call("POST", "/api/solve", {"examples": examples, "learn": True})["job"]
                    while job["state"] in ("queued", "running"):
                        time.sleep(0.05)
                        job = call("GET", f"/api/jobs/{job['id']}")["job"]
                    self.assertEqual(job["state"], "done", job.get("error"))
                    solved += bool(job["result"]["solved"])
                self.assertGreaterEqual(solved, 8)

                deadline = time.time() + 120
                auto = None
                while time.time() < deadline:
                    jobs = call("GET", "/api/jobs")["jobs"]
                    auto = next((j for j in jobs if j["kind"] == "consolidate" and j["origin"] == "autopilot"), None)
                    if auto and auto["state"] not in ("queued", "running"):
                        break
                    time.sleep(0.2)
                self.assertIsNotNone(auto, "no automatic consolidation was started")
                self.assertEqual(auto["state"], "done", auto.get("error"))
                status = call("GET", "/api/status")["worker"]["autopilot"]
                self.assertTrue(status["enabled"])
                self.assertIsNotNone(status["last_run"])
                self.assertFalse(status["due"])

                # Switched off, it stays off: no second run however long the app idles.
                call("POST", "/api/autopilot", {"enabled": False})
                self.assertFalse(call("GET", "/api/status")["worker"]["autopilot"]["enabled"])
            finally:
                app.stop()


class LabFrontendTests(unittest.TestCase):
    """Static checks of the web app, which has no build step to catch them:
    every text exists in both languages, the pages never turn strings into
    HTML or code, and every imported name is exported."""

    STATIC = LAB / "static"

    def sources(self):
        return {p: p.read_text(encoding="utf-8") for p in sorted(self.STATIC.rglob("*.js"))}

    def dictionaries(self):
        src = (self.STATIC / "i18n.js").read_text(encoding="utf-8")
        pt = src[src.index("'pt-BR': {"):src.index("\n  en: {")]
        en = src[src.index("\n  en: {"):src.index("const KEY")]
        key = re.compile(r"^\s+(?:'([^']+)'|(\w+)):", re.M)
        return ({a or b for a, b in key.findall(pt)} - {"pt-BR"},
                {a or b for a, b in key.findall(en)} - {"en"})

    def test_every_text_exists_in_both_languages(self):
        pt, en = self.dictionaries()
        self.assertEqual(sorted(pt ^ en), [], "keys present in only one language")
        used = set()
        for path, src in self.sources().items():
            if path.name != "i18n.js":
                used |= set(re.findall(r"\bt\('([^'$]+)'", src))
        self.assertEqual(sorted(used - en), [], "texts used but not translated")
        # Keys built at run time from the server's own vocabularies.
        from atlas_genesis.security.policy import RISK_LEVELS
        from atlas_lab.service import DOMAINS
        kinds = ("solve", "run", "feedback", "consolidate", "train", "experiment", "rollback", "autopilot")
        dynamic = ([f"job.{k}" for k in kinds] + [f"worker.kind.{k}" for k in kinds]
                   + [f"state.{s}" for s in ("queued", "running", "done", "error", "cancelled")]
                   + [f"domain.{d}" for d in DOMAINS + ("general",)]
                   + [f"gate.{g}" for g in ("promoted", "rejected", "pending_approval", "forbidden")]
                   + [f"risk.{r}" for r in RISK_LEVELS]
                   + [f"strategy.{s}" for s in ("recall", "reuse", "search", "none")]
                   + [f"strategy.{s}.help" for s in ("recall", "reuse", "search")]
                   + [f"lab.via.{s}" for s in ("recall", "reuse", "search", "none")]
                   + [f"origin.{o}" for o in ("user", "autopilot")])
        self.assertEqual([k for k in dynamic if k not in en], [])

    def test_pages_never_turn_strings_into_html_or_code(self):
        forbidden = (r"\.innerHTML\b", r"\.outerHTML\b", r"insertAdjacentHTML", r"document\.write",
                     r"(?<![\w.])eval\(", r"\bnew Function\b", r"setTimeout\(\s*['\"`]")
        for path, src in self.sources().items():
            for pattern in forbidden:
                self.assertIsNone(re.search(pattern, src), f"{path.name}: {pattern}")
        html = (self.STATIC / "index.html").read_text(encoding="utf-8")
        self.assertNotRegex(html, r"\sstyle=", "inline styles break the CSP")
        self.assertNotRegex(html, r"\son[a-z]+=", "inline handlers break the CSP")
        self.assertNotRegex(html, r"<script(?![^>]*\bsrc=)", "inline scripts break the CSP")
        self.assertNotRegex(html, r"https?://", "the page loads nothing from other hosts")

    def test_every_import_is_exported(self):
        sources = self.sources()
        exports = {p.resolve(): set(re.findall(r"^export (?:async )?(?:function|const|class|let) (\w+)", s, re.M))
                   for p, s in sources.items()}
        for path, src in sources.items():
            for names, target in re.findall(r"^import \{([^}]+)\} from '([^']+)';", src, re.M):
                module = (path.parent / target).resolve()
                self.assertIn(module, exports, f"{path.name} imports a missing module {target}")
                for name in (n.strip() for n in names.split(",") if n.strip()):
                    self.assertIn(name, exports[module], f"{path.name}: {name} is not exported by {target}")


class LabStaticSafetyTests(unittest.TestCase):
    """The shell may open a loopback socket; it must not do anything else."""

    def sources(self):
        return {p: p.read_text(encoding="utf-8") for p in LAB.rglob("*.py")}

    def test_binds_only_to_loopback(self):
        for host in ("0.0.0.0", "", "192.168.0.10", "::"):
            with self.assertRaises(ValueError):
                LabHTTPServer((host, 0), app=None)

    def test_no_process_creation_or_dynamic_code(self):
        forbidden = (r"^\s*(?:import|from)\s+(?:subprocess|multiprocessing|webbrowser|pty|"
                     r"pickle|marshal|shelve|ctypes|importlib|asyncio|ftplib|smtplib)\b",
                     r"(?<![\w.])eval\(", r"(?<![\w.])exec\(", r"(?<![\w.])compile\(",
                     r"os\.system", r"os\.popen",
                     r"\bos\.(?:fork|forkpty|exec\w*|spawn\w*|posix_spawn\w*|startfile)\(",
                     r"__import__", r"\burlopen\(", r"http\.client", r"socket\.create_connection")
        for path, src in self.sources().items():
            for pat in forbidden:
                self.assertIsNone(re.search(pat, src, re.MULTILINE), f"{pat} in {path}")

    def test_core_stays_free_of_the_shell(self):
        core = LAB.parent / "atlas_genesis"
        for p in core.rglob("*.py"):
            self.assertNotIn("atlas_lab", p.read_text(encoding="utf-8"), p)

    def test_read_only_memory_cannot_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(pathlib.Path(tmp) / "m.db")
            Memory(path).close()
            ro = Memory(path, readonly=True)
            try:
                self.assertEqual(ro.stats()["episodes"], 0)
                with self.assertRaises(Exception):
                    ro.put("x", 1)
            finally:
                ro.close()


if __name__ == "__main__":
    unittest.main()
