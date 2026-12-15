"""Selective knowledge integration tests; no network or external models."""
import tempfile
import time
import unittest
from pathlib import Path
from atlas_genesis import AtlasGenesis
from atlas_genesis.dialogue import Conversation
from atlas_genesis.knowledge.lesson import analyze
from atlas_genesis.knowledge.themes import DAY, TTL

URL = "https://learn.microsoft.com/en-us/entra/identity/conditional-access/overview"
QUESTION = "O que é Conditional Access no Entra ID?"
EXCERPT = "Conditional Access é uma política de controle de acesso no Microsoft Entra ID."

class ThemeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / "atlas.db")
        self.now = time.time()
        self.open()
        self.addCleanup(lambda: self.atlas.close())

    def open(self):
        self.atlas = AtlasGenesis(self.db)
        self.conv = Conversation(self.atlas, lambda: self.now)
        self.themes = self.conv.brain.themes

    def opt_in(self):
        self.atlas.memory.put("atlas.profile", {"evidence_cache": True, "interests": "Conditional Access"})

    def events(self):
        return {s["topic"]:s for s in self.themes.summary()}

    def lesson(self, **kw):
        data = dict(weak=False, stale=False, confidence=.8, coverage=.9, summary=[{"text": EXCERPT, "source": 1}],
                    sources=[{"n":1, "url":URL,"title":"Conditional Access"}])
        data.update(kw)
        return data

    def store(self, **kw):
        return self.themes.store_lesson(analyze(QUESTION), self.lesson(**kw))

    def test_actual_user_turn_and_hierarchy(self):
        self.conv.handle(QUESTION, "pt-BR")
        self.assertIn("conditional_access", self.events())
        self.assertIn("entra", self.events())
        one = self.events()["entra"]["score"]
        for _ in range(10):
            self.conv.handle(QUESTION, "pt-BR")
        self.assertEqual(one, self.events()["entra"]["score"])
        self.now += DAY
        self.conv.handle(QUESTION, "pt-BR")
        self.assertGreater(self.events()["entra"]["score"], one)

    def test_research_only_no_interest(self):
        self.themes.store_lesson(analyze(QUESTION), self.lesson())
        self.assertEqual(self.events(), {})

    def test_persistence_and_decay(self):
        self.conv.handle(QUESTION, "pt-BR")
        before = self.events()["entra"]["score"]
        self.atlas.close()
        self.open()
        self.assertEqual(self.events()["entra"]["score"], before)
        self.now += 31*DAY
        self.assertLess(self.events()["entra"]["score"], before)
        self.now += 61*DAY
        self.assertEqual(self.events(), {})

    def test_no_cache_by_default(self):
        self.conv.handle(QUESTION, "pt-BR")
        self.assertEqual(self.store(),0)
        self.assertEqual(self.themes.search("Conditional Access"),[])

    def test_store_retrieve_restart_and_expiry(self):
        self.opt_in()
        self.assertEqual(self.store(),1)
        self.assertEqual(self.store(),1)
        self.atlas.memory.commit()
        self.atlas.close()
        self.open()
        self.assertEqual(len(self.themes.search("Conditional Access")),1)
        answer=self.conv.handle("evidências: Conditional Access","pt-BR")
        self.assertIn(URL,answer["text"])
        self.assertIn(EXCERPT,answer["text"])
        self.assertNotIn(EXCERPT, self.conv.history()[-1]["text"])
        self.now+=TTL+1
        self.assertEqual(self.themes.search("Conditional Access"),[])

    def test_privacy_and_opt_out(self):
        self.opt_in()
        self.themes.observe("Conditional Access senha: secreta","main","private topic")
        self.assertEqual(self.events(),{})
        self.assertEqual(self.store(summary=[{"text":"senha: segredo","source":1}]),0)
        self.store()
        self.themes.clear(topics=True)
        self.assertEqual(self.themes.search("Conditional Access"),[])

    def test_conflict_weak_nonofficial_and_wrong(self):
        self.opt_in()
        self.assertEqual(self.store(weak=True),0)
        self.assertEqual(self.store(conflicts=[URL]),0)
        self.assertEqual(self.store(sources=[{"n":1,"url":"https://example.org/test","title":"Test"}]),0)
        self.store()
        self.themes.invalidate(topic=analyze(QUESTION)["topic"])
        self.assertEqual(self.themes.search("Conditional Access"),[])

    def test_forget(self):
        self.opt_in()
        self.conv.handle(QUESTION,"pt-BR")
        self.store()
        self.themes.forget("Conditional Access")
        self.assertNotIn("conditional_access",self.events())
        self.assertEqual(self.themes.search("Conditional Access"),[])

    def test_no_tracking_when_disabled(self):
        self.atlas.memory.put("atlas.profile",{"topic_learning":False})
        self.conv.handle(QUESTION,"pt-BR")
        self.assertEqual(self.events(),{})

    def test_real_research_path(self):
        self.opt_in()
        req = self.conv.handle(QUESTION,"pt-BR")["actions"][0]
        doc = {"url":URL,"title":"Conditional Access no Entra ID","lang":"pt-BR",
               "engine":"mslearn","digest":"a","blocks":[{"kind":"para","text":
                "Conditional Access no Entra ID é uma política de controle de acesso baseada em sinais de identidade e dispositivo."}]}
        result=self.conv.study([doc],req,{})
        self.assertEqual(result["details"]["working"]["evidence"],1)
        self.assertEqual(len(self.themes.search("Conditional Access")),1)
        self.assertEqual(self.conv.kb.stats()["documents"],0)
    def test_offline_fallback(self):
        self.opt_in()
        self.store()
        self.conv.internet="deny"
        reply=self.conv.handle(QUESTION,"pt-BR")
        self.assertEqual(reply["intent"]["name"],"evidence_cache")
        self.assertIn(URL,reply["text"])

if __name__=="__main__":
    unittest.main()
