"""End-to-end behavior of a small personal memory. No request leaves the machine."""
from __future__ import annotations

import hashlib
from pathlib import Path
import tempfile
import time
import unittest

from atlas_genesis import AtlasGenesis
from atlas_genesis.dialogue import Conversation
from atlas_genesis.knowledge.adaptive import Adaptive, DAY, Policy, public_route
from atlas_genesis.knowledge.working import claims
from atlas_genesis.knowledge.textproc import topic_key
from atlas_lab.server import LabApp, ApiError
from atlas_research.engines import SearchResult
from atlas_research.net import Response
from atlas_research.research import Researcher

URL = "https://learn.microsoft.com/pt-br/test/nebula"
OTHER = "https://docs.python.org/nebula"
MARKER = "RAW_SENTINEL_94F3"
QUERY = "O que é Nebula?"
DIGEST = hashlib.sha256(b"version one").hexdigest()


def page(url=URL, claim="Nebula suporta Redis."):
    return {"url": url, "title": "Nebula", "lang": "pt-BR", "engine": "mslearn", "digest": DIGEST,
            "blocks": [{"kind": "para", "text": "Nebula é uma plataforma de teste. " + claim},
                       {"kind": "para", "text": "Anexo de teste sem informação relevante " + MARKER}],
            "links": [{"text": MARKER, "url": "https://example.org/" + MARKER}]}


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = str(Path(self.tmp.name) / "atlas.db")
        self.now = time.time()
        self.reopen()
        self.addCleanup(lambda: self.atlas.close())
        self.request = self.conv.handle(QUERY, "pt-BR")["actions"][0]

    def reopen(self):
        if hasattr(self, "atlas"):
            self.atlas.close()
        self.atlas = AtlasGenesis(self.path)
        self.conv = Conversation(self.atlas, lambda: self.now)
        self.brain = self.conv.brain
        self.db = self.brain.db

    def study(self, docs=None):
        return self.conv.study([page()] if docs is None else docs, self.request, {})

    def test_oversize_facts_do_not_teach_a_partial_statement(self):
        msg = "lógica: Marte é um planeta." + " a" * 180
        reply = self.conv.handle(msg, "pt-BR")
        self.assertIn("350", reply["text"])
        self.assertFalse(self.conv.state.get("logic"))

    def test_upgrade_preserves_original_chat_title(self):
        self.db.execute("DELETE FROM atlas_dialogues")
        self.brain.memory.put("dialogue.history", [{"role": "user", "text": "Meu projeto", "time": 10}])
        self.brain.memory.commit()
        self.reopen()
        row = self.db.execute("SELECT * FROM atlas_dialogues WHERE id='main'").fetchone()
        self.assertEqual((row["title"], row["updated"]), ("Meu projeto", 10))

    def test_raw_page_and_lesson_never_reach_disk(self):
        out = self.study()
        self.assertIn("plataforma de teste", out["text"])
        self.assertEqual(self.brain.summary()["counts"]["routes"], 0)
        self.assertEqual(self.brain.summary()["counts"]["edges"], 0)
        self.assertEqual(self.conv.kb.stats()["passages"], 0)
        self.assertEqual(self.conv.kb.stats()["documents"], 0)
        self.reopen()
        dump = "\n".join(self.db.iterdump())
        for text in [MARKER, "plataforma de teste", "Nebula suporta Redis"]:
            self.assertNotIn(text, dump)
            # SQLite locks the shared-memory index on Windows. DB and WAL carry the rows.
            for f in (Path(self.path), Path(self.path + "-wal")):
                if f.exists():
                    self.assertNotIn(text.encode(), f.read_bytes())

    def test_selective_novelty_and_expiry(self):
        self.study()
        self.study()
        self.assertEqual(self.brain.summary()["counts"]["routes"], 1)
        self.assertEqual(self.brain.summary()["counts"]["edges"], 1)
        self.assertEqual(self.study()["details"]["working"]["relations"], 0)
        self.reopen()
        answer = self.conv.handle("O que você sabe sobre Nebula?", "pt-BR")
        self.assertIn("redis", answer["text"])
        self.assertIn(URL, answer["text"])
        self.now += DAY * 31
        self.brain.collect()
        self.assertEqual(self.brain.summary()["counts"]["edges"], 0)

    def test_conflicts_are_not_conclusions(self):
        self.atlas.memory.put("atlas.profile", {"interests": "nebula"})
        self.study()
        out = self.study([page(), page(OTHER, "Nebula não suporta Redis.")])
        self.assertIn("divergem", out["text"])
        self.assertLess(out["lesson"]["confidence"], .5)
        self.assertEqual(out["lesson"]["summary"], [])
        self.assertEqual(self.brain.summary()["counts"]["edges"], 0)

    def test_duplicated_document_and_delayed_source(self):
        self.atlas.memory.put("atlas.profile", {"interests": "nebula"})
        self.conv.handle("Quanto é 8+3?", "pt-BR")
        out = self.study([page("https://www.example.com/article"),
                          page("https://notes.example.org/mirror")])
        self.assertEqual(out["details"]["working"]["read"], 1)
        self.assertEqual(self.brain.summary()["counts"]["edges"], 0)
        self.assertEqual(out["in_reply_to"], self.request["turn"])
        self.assertTrue(out["delayed"])
        source = out["lesson"]["sources"][0]
        self.assertEqual(len(source["version"]), 12)
        self.assertTrue(source["read"] and source["valid_until"])
        self.assertEqual(source["status"], "reported")
        self.reopen()
        self.assertIn("11", self.conv.handle("Por quê?", "pt-BR")["text"])

    def test_inconsistent_renames(self):
        items = [page(URL, "Nebula passou a se chamar Azul."), page(OTHER, "Nebula foi renomeada para Verde.")]
        self.assertEqual(len(claims(items, topic_key("Nebula"))[1]), 2)

    def test_prioritize_and_decay_feedback(self):
        self.study()
        self.conv.handle("ajudou", "pt-BR")
        topic = self.request["topic"]
        self.reopen()
        r = self.brain.routes(topic)
        self.assertGreater(r[0]["score"], 1.5)
        self.assertEqual(self.brain.routes("botanica"), [])
        self.conv.handle("ajudou", "pt-BR")
        self.assertEqual(r, self.brain.routes(topic))
        self.now += DAY * 300
        self.assertEqual(self.brain.routes(topic), [])
        self.brain.collect()
        self.assertFalse(self.brain.summary()["routes"])

    def test_skip_a_dead_end_and_honor_the_users_explicit_url(self):
        self.study()
        self.conv.handle("está errado", "pt-BR")
        self.request["routes"] = self.brain.routes(self.request["topic"])
        self.assertLess(self.request["routes"][0]["score"], -1)
        results = [SearchResult("Nebula", u, "", "duckduckgo") for u in [URL, OTHER]]
        research = Researcher(engines={"duckduckgo": lambda *_: results},
                              reader=lambda r: page(r.url), follow_links=0)
        docs, _ = research.run(self.request)
        self.assertEqual([d["url"] for d in docs], [OTHER])
        docs, _ = research.run(dict(self.request, urls=[URL]))
        self.assertEqual([d["url"] for d in docs], [URL])

    def test_fast_route_avoids_engine_and_falls_back_when_changed(self):
        self.study()
        self.conv.handle("ajudou", "pt-BR")
        self.request["routes"] = self.brain.routes(self.request["topic"])
        calls = []
        research = Researcher(engines={"duckduckgo": lambda *_: calls.append(1) or []},
                              reader=lambda r: page(r.url), follow_links=0)
        docs, trace = research.run(self.request)
        self.assertEqual(len(docs), 1)
        self.assertTrue(trace["shortcut"])
        self.assertEqual(calls, [])
        research.reader = lambda r: dict(page(r.url), digest="new")
        research.run(self.request)
        self.assertTrue(calls)

    def test_style_and_facts_are_independent(self):
        self.conv.handle("sou iniciante", "pt-BR")
        self.conv.handle("prefiro respostas curtas", "pt-BR")
        self.reopen()
        self.assertEqual(self.study()["layout"], "short")
        self.atlas.memory.put("atlas.profile", {"voice": "teacher"})
        teacher = self.conv.handle("quanto é 2 + 2?", "pt-BR")
        self.atlas.memory.put("atlas.profile", {"voice": "grumpy"})
        grumpy = self.conv.handle("quanto é 2 + 2?", "pt-BR")
        self.assertNotEqual(teacher["text"], grumpy["text"])
        self.assertIn("= 4", teacher["text"])
        self.assertEqual(teacher["intent"], grumpy["intent"])
        self.assertEqual(teacher["actions"], grumpy["actions"])

    def test_reasoning_after_restart_and_contradiction(self):
        def say(text):
            return self.conv.handle("lógica: " + text, "pt-BR")
        say("srv-db1 é um servidor de produção.")
        say("Todos os servidores de produção exigem backup diário.")
        self.reopen()
        self.assertTrue(say("srv-db1 exige backup diário?")["text"].startswith("Sim."))
        self.assertIn("srv-db1 é um servidor", say("Por quê?")["text"])
        say("srv-db1 não exige backup diário.")
        self.assertIn("Contraditório", say("srv-db1 exige backup diário?")["text"])
        self.assertEqual(self.conv.handle("O que é tempo?", "pt-BR")["intent"]["name"], "seed")

    def test_late_check_does_not_overwrite_new_feedback(self):
        topic = self.request["topic"]
        for i in range(3):
            self.brain.visit(topic)
            self.brain.reinforce(topic, URL, "mslearn", -1., DIGEST)
        self.now += 4 * DAY
        check = self.brain.next_check()
        self.brain.reinforce(topic, URL, "mslearn", 4., DIGEST)
        self.assertEqual(self.brain.checked(check, "updated"), "superseded")
        self.assertGreater(self.brain.routes(topic)[0]["score"], 0)

    def test_policy_boundaries(self):
        for url in ("http://example.org", "https://example.org/?q=abc", "https://user@example.org",
                    "https://example.org:443", "https://example.org/private#id"):
            self.assertFalse(public_route(url))
        self.assertAlmostEqual(Policy.decay(-4., 60), -1.)
        self.assertEqual(Policy.interval(5, 1, 99), 30)
        self.assertEqual(Policy().rank(-6., 0, .3), 0)


class AppTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app = LabApp(str(Path(tmp.name) / "memory.db"), "test", autopilot=False)
        self.app.start("127.0.0.1", 0, background=True)
        self.addCleanup(self.app.stop)

    def run_job(self, func, *args):
        job = self.app.worker.submit("chat", func, *args, origin="test")
        self.assertTrue(job.wait(10))
        self.assertEqual(job.state, "done", job.error)
        return job.result

    def test_threads_profile_and_validation(self):
        app = self.app
        chat = app.h_chat_new({}, {})["job"]["result"]["thread"]
        app.h_chat({}, {"message": "lógica: Marte é um planeta.", "thread": chat, "lang": "pt-BR"})
        self.assertEqual(app.h_chat_history({}, {})["messages"], [])
        self.assertEqual(len(app.h_chat_history({"thread": chat}, {})["messages"]), 2)
        with self.assertRaises(ApiError):
            app.h_chat({}, {"message": "hi", "thread": "../state"})
        with self.assertRaises(ApiError):
            app.h_profile({}, {"voice": "bad"})
        app.h_profile({}, {"voice": "teacher", "interests": "Linux"})
        self.assertEqual(app.h_brain({}, {})["profile"]["voice"], "teacher")
        app.h_chat_clear({}, {"thread": chat})
        self.assertFalse(app.h_chat_history({"thread": chat}, {})["messages"])

    def test_idle_revalidation_is_opt_in_limited_and_replaces_weight(self):
        def seed(atlas, job):
            brain = Adaptive(atlas.memory, clock=lambda: time.time() - 10 * DAY)
            for _ in range(2):
                brain.visit("nebula")
                brain.reinforce("nebula", URL, "mslearn", -1., DIGEST)
            atlas.memory.commit()
        self.run_job(seed)
        calls = []

        class Mock:
            def get(self, url, check_robots):
                calls.append((url, check_robots))
                return Response(url, 200, "text/html", b"version two", "utf8")

        app = self.app
        app.recycler.fetcher = Mock()
        app.worker.idle = lambda: True
        app.recycler.tick()
        app.research.update({"internet": "allow"})
        app.recycler.tick()
        self.assertEqual(calls, [])
        app.research.update({"recycle": True})
        app.worker.idle = lambda: False
        app.recycler.tick()
        self.assertEqual(calls, [])
        app.worker.idle = lambda: True
        app.recycler.tick()
        app.recycler.tick()
        self.assertEqual(calls, [(URL, True)])
        routes = app.h_brain({}, {})["routes"]
        self.assertEqual(len(routes), 1)
        self.assertEqual((routes[0]["outcome"], routes[0]["strength"]), ("changed", 0.))
        app.research.update({"internet": "deny"})
        self.assertFalse(app.research.settings()["recycle"])
