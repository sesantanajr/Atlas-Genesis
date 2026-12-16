"""An in-process reverse proxy harness with no external connections."""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from atlas_genesis.commitments import Scope
from atlas_genesis.core.atlas import AtlasGenesis
from atlas_genesis.dialogue.agent import Conversation
from atlas_lab.private import Companion, encrypted_backup, restore_backup, TTL
from examples.monitor_lab import SimulatedFleet

try:
    from cryptography.fernet import Fernet, InvalidToken
except ImportError:
    Fernet = None


@unittest.skipUnless(Fernet, "optional cryptography adapter")
class CompanionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "local.db"
        self.time = SimulatedFleet.start
        self.host = "atlas.test.ts.net"
        self.app = Companion(self.path, self.host, "phone", [1], clock=lambda: self.time)
        self.fleet = SimulatedFleet()
        self.cookie, self.csrf = "", ""
        with AtlasGenesis(str(self.path)) as a:
            a.inventory = self.fleet.catalogue(self.time)
            c = Conversation(a, self.fleet.clock)
            c.handle("Acompanhe o piloto até 16h. Avise após duas horas sem sincronizar.", "pt-BR")
            c.handle("Os 24 notebooks com Windows 11", "pt-BR")
            c.handle("Acompanhe o piloto escritório até 17h. Avise após 3 horas sem sincronizar.", "pt-BR")

    def request(self, op, status=200, origin=None, **params):
        data = json.dumps({"operation": op, "device": "phone", **params}).encode()
        env = dict(REMOTE_ADDR="127.0.0.1", HTTP_HOST=self.host, PATH_INFO="/access",
                   REQUEST_METHOD="POST", HTTP_ORIGIN=origin or "https://" + self.host,
                   HTTP_X_ATLAS_CSRF=self.csrf, HTTP_COOKIE=self.cookie, CONTENT_TYPE="application/json",
                   CONTENT_LENGTH=str(len(data)), HTTP_TAILSCALE_USER_LOGIN="pretend")
        env["wsgi.input"] = io.BytesIO(data)
        response = []
        body = self.app(env, lambda s, headers: response.extend([int(s[:3]), dict(headers)]))
        self.assertEqual(response[0], status)
        self.assertEqual(response[1]["Cache-Control"], "no-store")
        if op == "pair" and status == 200:
            cookie = response[1]["Set-Cookie"]
            self.assertIn("SameSite=Strict", cookie)
            self.assertIn("HttpOnly", cookie)
            self.assertIn("Secure", cookie)
            self.cookie = cookie.split(";")[0]
        return json.loads(body[0])

    def login(self):
        code = self.app.pair()
        self.csrf = self.request("pair", code=code)["csrf"]
        self.request("pair", 403, code=code)

    def test_device_expiry_revoke_and_capabilities(self):
        self.request("goals", 403)
        self.login()
        self.request("status", 403, device="other")
        self.request("status", 403, origin="https://example.invalid")
        self.request("goals", 403, area="work")
        self.request("query", 403, text="Cancele a meta 1")
        self.request("admin", 403)
        value, self.csrf = self.csrf, ""
        self.request("goals", 403)
        self.csrf = value
        self.assertEqual(len(self.request("goals")["goals"]), 1)
        self.time += TTL
        self.request("status", 403)
        self.login()
        self.app.revoke()
        self.request("goals", 403)
        self.app = Companion(self.path, self.host, "phone", [1], Scope(area="work"))
        self.login()
        self.request("goals", 403)

    def test_remote_timeline(self):
        from atlas_genesis.commitments import tick
        self.login()
        with AtlasGenesis(str(self.path)) as a:
            for step in range(1, 6):
                self.fleet.step = step
                now = self.fleet.clock()
                tick(a.commitments, self.fleet.catalogue(now), now)
                r = self.request("query", text="Retome o piloto. O que mudou?")["goals"][0]
                if step == 2:
                    self.assertIn("indisponível", r["text"])
                    self.assertIn("PC-01", r["text"])
                    self.assertIn("hipótese", self.request("query", text="Foi a política nova, certo?",
                                                          previous=1)["investigation"])
                    self.request("query", 403, text="Foi a política nova, certo?", previous=2)
                if step == 3:
                    self.assertEqual(r["text"].count("recuperada"), 1)
            self.assertEqual(r["state"], "completed")
            events = self.request("notifications")
            self.assertEqual({item["goal"] for item in events["items"]}, {1})
            self.assertEqual(self.request("notifications", after=events["cursor"])["items"], [])
            self.assertEqual(a.commitments.get(1)["constraints"], ["read_only"])
            self.assertTrue(a.memory.ucs.verify_audit())

    def test_backup_tamper_and_new_target(self):
        key = Fernet.generate_key()
        data = encrypted_backup(self.path, key)
        dest = self.path.with_name("restored.db")
        with self.assertRaises(InvalidToken):
            restore_backup(dest, data, Fernet.generate_key())
        self.assertFalse(dest.exists())
        restore_backup(dest, data, key)
        with self.assertRaises(FileExistsError):
            restore_backup(dest, data, key)
        with AtlasGenesis(str(dest)) as a:
            self.assertEqual(len(a.commitments.list()), 2)
            self.assertTrue(a.memory.ucs.verify_audit())
