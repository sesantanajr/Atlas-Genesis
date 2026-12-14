"""The desktop app (``atlas_desktop``) and the conversation API of the server.

No window is opened and nothing is launched: actions go to a recording
stand-in, and the language bridge is only checked for what it refuses.
"""
import contextlib
import http.client
import io
import json
import pathlib
import tempfile
import time
import unittest

from atlas_desktop import window
from atlas_desktop.actions import HostActions, system_summary
from atlas_lab import bridge
from atlas_lab.server import LabApp


class HostActionTests(unittest.TestCase):
    def setUp(self):
        self.opened = []
        self.host = HostActions(opener=self.opened.append)

    def test_fixed_apps_and_folders(self):
        out = self.host.execute({"kind": "open_app", "target": "calc", "label": "Calculadora"})
        self.assertEqual(out["status"], "done")
        out = self.host.execute({"kind": "open_folder", "target": "downloads"})
        self.assertEqual(out["status"], "done")
        self.assertEqual(self.opened[0], "calc.exe")
        self.assertTrue(self.opened[1].endswith("Downloads"))

    def test_anything_else_is_denied(self):
        for action in ({"kind": "open_app", "target": "cmd"},
                       {"kind": "open_folder", "target": "C:\\Windows"},
                       {"kind": "run", "target": "format c:"},
                       {"kind": "open_url", "target": "file:///etc/passwd"},
                       {"kind": "open_url", "target": "javascript:alert(1)"}):
            self.assertEqual(self.host.execute(action, confirmed=True)["status"], "denied", action)
        self.assertEqual(self.opened, [])

    def test_web_sites_wait_for_confirmation(self):
        a = {"kind": "open_url", "target": "https://example.org"}
        self.assertEqual(self.host.execute(a)["status"], "needs_confirmation")
        self.assertEqual(self.host.execute(a, confirmed=True)["status"], "done")
        self.assertEqual(self.opened, ["https://example.org"])

    def test_without_windows_nothing_opens(self):
        host = HostActions(platform_name="linux")
        out = host.execute({"kind": "open_app", "target": "calc"})
        self.assertEqual(out["status"], "unavailable")

    def test_system_summary(self):
        out = system_summary("en")
        self.assertIn("Logical processors", out["text"])
        self.assertGreaterEqual(out["figures"]["cpus"], 1)


class BridgeTests(unittest.TestCase):
    def test_only_loopback(self):
        self.assertEqual(bridge.loopback_url("http://127.0.0.1:11434"), "http://127.0.0.1:11434")
        self.assertEqual(bridge.loopback_url("http://localhost"), "http://localhost:11434")
        self.assertEqual(bridge.loopback_url("http://[::1]:9"), "http://[::1]:9")
        for bad in ("http://192.168.0.5:11434", "https://127.0.0.1", "http://example.com",
                    "http://user@127.0.0.1", "http://127.0.0.1/api/x", "ftp://127.0.0.1"):
            with self.assertRaises(bridge.BridgeError, msg=bad):
                bridge.loopback_url(bad)

    def test_off_by_default(self):
        self.assertFalse(bridge.settings_from(None)["enabled"])
        with self.assertRaises(bridge.BridgeError):
            bridge.chat(bridge.settings_from(None), "hi", "en", [])


class WindowTests(unittest.TestCase):
    def test_app_window_command(self):
        cmd = window.app_window_command("msedge.exe", "http://127.0.0.1:8765/", pathlib.Path("p"))
        self.assertEqual(cmd[0], "msedge.exe")
        self.assertIn("--app=http://127.0.0.1:8765/", cmd)
        self.assertTrue(any(c.startswith("--user-data-dir=") for c in cmd))


class ChatApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.opened = []
        cls.app = LabApp(str(pathlib.Path(cls.tmp.name) / "lab.db"), "test", autopilot=False,
                         host_actions=HostActions(opener=cls.opened.append))
        cls.port = cls.app.start("127.0.0.1", 0, background=True)

    @classmethod
    def tearDownClass(cls):
        cls.app.stop()
        cls.tmp.cleanup()

    def api(self, method, path, body=None, status=200):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=120)
        try:
            headers = {"X-Atlas-Lab": "1"}
            raw = None
            if body is not None:
                raw = json.dumps(body).encode()
                headers["Content-Type"] = "application/json"
            conn.request(method, path, body=raw, headers=headers)
            resp = conn.getresponse()
            payload = json.loads(resp.read())
            self.assertEqual(resp.status, status, payload)
            return payload
        finally:
            conn.close()

    def run_job(self, path, body):
        job = self.api("POST", path, body)["job"]
        while job["state"] in ("queued", "running"):
            time.sleep(0.05)
            job = self.api("GET", f"/api/jobs/{job['id']}")["job"]
        self.assertEqual(job["state"], "done", job.get("error"))
        return job["result"]

    def chat(self, message):
        return self.run_job("/api/chat", {"message": message, "lang": "pt-BR"})

    def test_conversation_over_the_api(self):
        r = self.chat("transforme [1, 2, 3] em [3, 2, 1] e [4, 5] em [5, 4]")
        self.assertEqual(r["program"], "(reverse x0)")
        self.chat("chame isso de virar")
        skills = self.api("GET", "/api/chat/skills")
        self.assertIn("virar", [s["name"] for s in skills["skills"]])
        hist = self.api("GET", "/api/chat/history")
        self.assertGreaterEqual(len(hist["messages"]), 4)
        self.assertFalse(hist["bridge"]["enabled"])

    def test_actions_run_on_the_host_and_are_audited(self):
        self.opened.clear()
        r = self.chat("abra o bloco de notas")
        self.assertEqual(r["actions"][0]["status"], "done")
        self.assertEqual(self.opened, ["notepad.exe"])
        r = self.chat("abra example.org")
        a = r["actions"][0]
        self.assertEqual(a["status"], "pending")
        self.assertEqual(self.opened, ["notepad.exe"])          # not before confirmation
        done = self.run_job("/api/chat/confirm", {"token": a["token"], "lang": "pt-BR"})
        self.assertEqual(done["actions"][0]["status"], "done")
        self.assertEqual(self.opened[-1], "https://example.org")
        self.api("POST", "/api/chat/confirm", {"token": a["token"]}, status=404)  # single use

    def test_bridge_settings_are_validated(self):
        self.api("POST", "/api/bridge", {"enabled": True, "url": "http://10.0.0.2:11434"}, status=400)
        out = self.api("POST", "/api/bridge", {"enabled": False, "url": "http://localhost:11434",
                                               "model": "llama3.2:3b"})
        self.assertEqual(out["url"], "http://localhost:11434")
        self.api("POST", "/api/chat/bridge", {"message": "oi"}, status=409)   # off

    def test_goodbye_is_recorded(self):
        self.api("POST", "/api/bye", {})
        self.assertGreater(self.app.goodbye, 0)
        self.api("GET", "/api/status")
        self.assertEqual(self.app.goodbye, 0)


class CliTests(unittest.TestCase):
    def test_one_message_offline(self):
        from atlas_desktop import cli
        with tempfile.TemporaryDirectory() as tmp:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = cli.main(["--data", tmp, "--offline", "--profile", "test", "ordene", "[3, 1, 2]"])
            self.assertEqual(code, 0)
            self.assertIn("[1, 2, 3]", buf.getvalue())


class SelfTest(unittest.TestCase):
    def test_selftest_passes(self):
        from atlas_desktop.selftest import run_selftest
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = run_selftest()
        self.assertEqual(code, 0, buf.getvalue())


if __name__ == "__main__":
    unittest.main()
