import http.client
import json
import tempfile
import unittest
from pathlib import Path

from atlas_genesis.core.atlas import AtlasGenesis, AtlasConfig
from atlas_genesis.cir.requests import Request
from atlas_genesis.commitments import (Commitments, Device, Group, Scope, Snapshot, Inventory,
                                       DEFAULT_ZONE, deadline_at)
from atlas_genesis.dialogue.agent import Conversation
from atlas_lab.service import op_new_chat
from examples.monitor_lab import SimulatedFleet, start


class Client:
    def __init__(self, port):
        self.port = port

    def post(self, path, **args):
        h = http.client.HTTPConnection("127.0.0.1", self.port, timeout=8)
        try:
            h.request("POST", "/api/" + path, json.dumps(args),
                      {"Content-Type": "application/json", "X-Atlas-Lab": "1"})
            reply = h.getresponse()
            data = json.loads(reply.read())
            if reply.status != 200 or data["job"]["state"] != "done":
                raise AssertionError(data)
            return data["job"]["result"]
        finally:
            h.close()

    def chat(self, message):
        return self.post("chat", message=message, lang="pt-BR")


class TwoClients(unittest.TestCase):
    def test_monitor_restart_gap_recovery_deadline(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "demo.db"
            fleet = SimulatedFleet()
            app, port = start(db, fleet, 0)
            try:
                pc = Client(port)
                r = pc.chat("Atlas, acompanhe o piloto até as 16h. Avise se algum computador "
                            "passar duas horas sem sincronizar. Não altere nada")
                self.assertEqual(r["goal"]["state"], "clarifying", r)
                r = pc.chat("Os 24 notebooks com Windows 11")
                self.assertEqual(r["goal"]["state"], "active", r)
                self.assertEqual(r["goal"]["deadline"], fleet.start + 7200)
                self.assertEqual(r["goal"]["seconds"], 7200)
                self.assertEqual(r["goal"]["constraints"], ["read_only"])
                pc.chat("Quanto é 12 + 7?")
            finally:
                app.stop()
            app, port = start(db, fleet, 0)
            try:
                mobile = Client(port)
                fleet.advance(app)
                fleet.advance(app)
                r = mobile.chat("Retome o piloto. O que mudou?")
                self.assertIn("indisponível", r["text"])
                self.assertIn("PC-01", r["text"])
                self.assertIn("hipótese", mobile.chat("Foi a política nova, certo?")["text"])
                fleet.advance(app)
                saved = mobile.chat("Retome o piloto")
                self.assertIn("recuperada", saved["text"])
                self.assertEqual(saved["goal"]["state"], "active")
                fleet.advance(app)
                self.assertNotIn("recuperada", mobile.chat("Retome o piloto")["text"])
                fleet.advance(app)
                g = mobile.post("goals")["goals"][0]
                self.assertEqual(g["state"], "completed")
                self.assertEqual(g["constraints"], ["read_only"])
                self.assertEqual(sum(e["kind"] == "recovery" for e in g["events"]), 1)
                self.assertEqual(g["final"]["gaps"], 1)
                self.assertEqual(g["final"]["valid"], fleet.start + 6900)
                self.assertFalse(saved["actions"])
            finally:
                app.stop()


class GoalTests(unittest.TestCase):
    def setUp(self):
        self.fleet = SimulatedFleet()
        self.now = self.fleet.clock()
        self.a = AtlasGenesis(config=AtlasConfig(profile="test"))
        self.addCleanup(self.a.close)
        self.book = self.a.commitments
        self.group = Group("x", "Aroeira", 1, "Linux")
        self.r = Request("watch", Scope(), "main", "Aroeira", seconds=1800, deadline="17h")

    def new(self):
        return self.book.create(self.r, self.now, DEFAULT_ZONE, "demo", self.group)

    def test_cancellation_conflict_and_ownership(self):
        g = self.new()
        paused = self.book.change(g["id"], 1, "pause", self.now)
        with self.assertRaises(ValueError):
            self.book.change(g["id"], 1, "resume", self.now)
        self.book.change(g["id"], paused["revision"], "cancel", self.now)
        s = Snapshot("late", "x", self.now, (Device("a", "A", self.now - 2000),))
        r = self.book.observe(g["id"], 1, s, self.now)
        self.assertEqual((r["state"], r["opened"]), ("cancelled", 0))
        for scope in (Scope(tenant="other"), Scope(project="b"), Scope(owner="n"), Scope(area="work")):
            other = Commitments(self.a.memory, scope)
            self.assertEqual(other.list(), [])
            self.assertEqual(other.events(g["id"]), [])
            with self.assertRaises(KeyError):
                other.change(g["id"], 3, "resume", self.now)

    def test_contradiction_stale_and_retry(self):
        g = self.new()
        d = Device("same", "PC", self.now)
        samples = [Snapshot("conflict", "x", self.now, (d, Device("same", "PC", self.now-3000))),
                   Snapshot("old", "x", self.now - 900, (d,)),
                   Snapshot("empty", "x", self.now), Snapshot("missing", "x", self.now)]
        for s in samples:
            g = self.book.observe(g["id"], g["revision"], s, self.now)
            self.assertEqual(self.book.observe(g["id"], g["revision"], s, self.now), g)
        self.assertEqual((g["state"], g["opened"], g["gaps"]), ("failed", 0, 4))

    def test_absent_source_and_time(self):
        g = self.book.create(self.r, self.now, DEFAULT_ZONE)
        self.assertEqual(g["state"], "blocked")
        self.assertIsNone(deadline_at("sexta", self.now, DEFAULT_ZONE))
        self.assertIsNone(deadline_at("13h", self.now, DEFAULT_ZONE))
        self.assertEqual(deadline_at("18:00", self.now, "UTC"), self.now + 3600)
        self.assertIsNone(deadline_at("2027-03-14 02:30", self.now, "America/New_York")
                          if has_zone() else None)

    def test_inventory_filter_and_conversation_commands(self):
        self.a.inventory = Inventory(Scope(), "demo", (self.group,),
                                     (Snapshot("v1", "x", self.now, (Device("id", "Azul", self.now-190000),)),))
        def chat(text):
            return Conversation(self.a, clock=self.fleet.clock).handle(text, "pt-BR")
        self.assertEqual(chat("Mostre os equipamentos do Aroeira")["devices"], ["Azul"])
        r = chat("Agora só os que estão há mais de dois dias sem sincronizar")
        self.assertEqual((r["devices"], r["observed"]), (["Azul"], self.now))
        self.assertEqual(chat("Monitore Aroeira até 17h. Avise após 3 horas sem sincronizar")["goal"]["state"], "active")
        self.assertEqual(chat("Pause a meta 1")["goal"]["state"], "paused")
        self.assertEqual(chat("Edite a meta 1 até 18h")["goal"]["deadline"], self.now + 4*3600)
        self.assertEqual(chat("Retome a meta 1")["goal"]["state"], "active")
        self.assertEqual(chat("Cancele a meta 1")["goal"]["state"], "cancelled")

    def test_cir_project_goal_independent_of_transcript(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "goals.db")
            with AtlasGenesis(path) as a:
                c = Conversation(a, clock=self.fleet.clock)
                c.handle("lógica: PC-01 é um notebook.", "pt-BR")
                r = c.handle("lógica: Preciso garantir que o notebook esteja conforme até sexta.", "pt-BR")
                self.assertEqual(r["goal"]["state"], "blocked")
                thread = op_new_chat(a, None)["thread"]
                c.clear_history()
            with AtlasGenesis(path) as a:
                for t in ("main", thread):
                    out = Conversation(a, thread=t).handle("Quais são os meus objetivos?", "pt-BR")
                    self.assertIn("notebook", out["text"])
            with self.assertRaises(PermissionError):
                AtlasGenesis(path, scope=Scope(tenant="other"))


    def test_inventory_ambiguity_and_partial_deadline(self):
        self.a.inventory = self.fleet.catalogue(self.now)

        def say(text):
            return Conversation(self.a, clock=self.fleet.clock).handle(text, "pt-BR")

        self.assertEqual(len(say("Mostre os equipamentos do piloto")["options"]), 2)
        self.assertEqual(len(say("Piloto móvel")["devices"]), 24)
        self.assertEqual(say("Agora só os que estão há mais de dois dias sem sincronizar")["devices"], [])
        self.assertEqual(say("Monitore o piloto móvel")["goal"]["reason"], "time")
        self.assertEqual(say("Amanhã às 17h")["goal"]["reason"], "condition")
        goal = say("duas horas")["goal"]
        self.assertEqual((goal["state"], goal["deadline"], goal["seconds"]),
                         ("active", self.now + 27 * 3600, 7200))
        self.assertEqual(say("Acompanhe o piloto até 17h")["goal"]["reason"], "target")
        self.book.change(2, 1, "cancel", self.now)
        self.assertNotIn("goal", say("Piloto móvel"))
        self.assertEqual(self.book.get(2)["state"], "cancelled")

    def test_inaccessible_and_temporary_source(self):
        from atlas_genesis.commitments import tick
        g = self.new()
        tick(self.book, Inventory(Scope(), unavailable=True), self.now)
        once = self.book.get(g["id"])
        self.assertEqual((once["state"], once["issue"]), ("active", "unavailable"))
        tick(self.book, Inventory(Scope()), once["due"])
        self.assertEqual(self.book.get(g["id"])["state"], "blocked")


    def test_silence_filters_channels_and_cancellation(self):
        b = self.book
        g = self.new()
        snap = Snapshot("late", "x", self.now, (Device("a", "A", self.now-5400),))
        g = b.observe(g["id"], g["revision"], snap, self.now)
        event = b.notifications(0, self.now)
        self.assertEqual([item["kind"] for item in event["items"]], ["alert"])
        self.assertEqual(b.notifications(event["cursor"], self.now)["items"], [])
        for profile in ({"quiet": "13:00-15:00"}, {"quiet": "20:00-15:00"},
                        {"channel": "silent"}, {"interruptions": "none"}):
            self.a.memory.put("atlas.profile", profile)
            self.assertEqual(b.notifications(0, self.now), {"items": [], "cursor": event["cursor"]})
        self.a.memory.put("atlas.profile", {"interruptions": "alerts"})
        self.assertEqual(b.notifications(0, self.now), event)
        b.change(g["id"], g["revision"], "cancel", self.now)
        self.assertEqual(b.notifications(0, self.now)["items"], [])

    def test_general_resume_cannot_restart_a_paused_goal(self):
        self.a.inventory = self.fleet.catalogue(self.now)
        c = Conversation(self.a, clock=self.fleet.clock)
        c.handle("Monitore o piloto móvel até 18h. Avise após três horas sem sincronizar.")
        c.handle("Pause a meta 1")
        c.handle("Quanto é 2+2?")
        self.assertEqual(c.handle("Vamos retomar de onde paramos?")["actions"], [])
        self.assertEqual(self.book.get(1)["state"], "paused")


def has_zone():
    from atlas_genesis.commitments import zone
    try:
        return bool(zone("America/New_York"))
    except ValueError:
        return False
