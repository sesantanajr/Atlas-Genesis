"""CIR (v5.0 Phase 0): controlled reading, deduction with provenance, local
contradictions, bitemporal facts and the session loop."""
import json
import os
import unittest

from atlas_genesis.cir.model import Atom, Rule
from atlas_genesis.cir.reasoner import BOTH, FALSE, TRUE, UNKNOWN, KnowledgeBase
from atlas_genesis.cir.semantic import SemanticCompiler, singular_en, singular_pt, tokens
from atlas_genesis.cir.session import CIRSession, conjunction

DATA = os.path.join(os.path.dirname(__file__), "..", "benchmarks", "data",
                    "phase0_v5_sentences.json")


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        self.t += 1.0
        return self.t


def A(pred, *args, positive=True):
    return Atom(pred, tuple(args), positive)


class TestReasoner(unittest.TestCase):
    def kb(self):
        kb = KnowledgeBase(clock=Clock())
        kb.tell_fact(A("servidor_de_producao", "srv-db1"), text="srv-db1 é um servidor de produção.")
        kb.tell_rule(Rule(A("critico", "?x"), (A("servidor_de_producao", "?x"),)))
        return kb

    def test_rule_derives_with_explanation(self):
        kb = self.kb()
        self.assertEqual(kb.ask(A("critico", "srv-db1"))["value"], TRUE)
        lines = kb.explain(A("critico", "srv-db1"))
        self.assertIn("by rule critico(?x) :- servidor_de_producao(?x)", lines[0])
        self.assertIn('stated by user "srv-db1 é um servidor de produção."', lines[1])

    def test_open_world_and_strong_negation(self):
        kb = self.kb()
        self.assertEqual(kb.ask(A("critico", "srv-x"))["value"], UNKNOWN)
        kb.tell_fact(A("critico", "srv-x", positive=False))
        self.assertEqual(kb.ask(A("critico", "srv-x"))["value"], FALSE)
        self.assertEqual(kb.ask(A("critico", "srv-x", positive=False))["value"], TRUE)

    def test_contradiction_is_local(self):
        kb = self.kb()
        kb.tell_fact(A("servidor_de_producao", "srv-web2"))
        kb.tell_fact(A("critico", "srv-web2", positive=False))
        kb.tell_rule(Rule(A("alerta", "?x"), (A("critico", "?x"),)))
        self.assertEqual(kb.ask(A("critico", "srv-web2"))["value"], BOTH)
        self.assertEqual(kb.ask(A("critico", "srv-db1"))["value"], TRUE)
        self.assertEqual(kb.ask(A("critico", "srv-zz"))["value"], UNKNOWN)   # no explosion
        self.assertEqual(kb.ask(A("alerta", "srv-zz"))["value"], UNKNOWN)
        [c] = kb.contradictions()
        self.assertEqual(c["atom"], "critico(srv-web2)")
        self.assertTrue(any("servidor_de_producao(srv-web2)" in s for s in c["for"]))
        self.assertTrue(any("not critico(srv-web2)" in s for s in c["against"]))

    def test_transitive_closure_and_query(self):
        kb = KnowledgeBase()
        for a, b in [("a", "b"), ("b", "c"), ("c", "d")]:
            kb.tell_fact(A("depends_on", a, b))
        kb.tell_rule(Rule(A("depends_on", "?x", "?z"),
                          (A("depends_on", "?x", "?y"), A("depends_on", "?y", "?z"))))
        self.assertEqual(kb.ask(A("depends_on", "a", "d"))["value"], TRUE)
        rows = kb.query([A("depends_on", "?x", "d")])
        self.assertEqual([r["bindings"]["?x"] for r in rows], ["a", "b", "c"])

    def test_budget_marks_the_closure_incomplete(self):
        kb = KnowledgeBase(max_derived=5)
        for i in range(10):
            kb.tell_fact(A("next", f"n{i}", f"n{i + 1}"))
        kb.tell_rule(Rule(A("next", "?x", "?z"), (A("next", "?x", "?y"), A("next", "?y", "?z"))))
        r = kb.ask(A("next", "n0", "n10"))
        self.assertFalse(r["complete"])
        self.assertEqual(r["value"], "unknown (incomplete)")

    def test_bitemporal_facts(self):
        clock = Clock()
        kb = KnowledgeBase(clock=clock)
        fid = kb.tell_fact(A("owner", "srv-db1", "ana"))
        believed = clock.t
        kb.retract(fid)
        self.assertEqual(kb.ask(A("owner", "srv-db1", "ana"))["value"], UNKNOWN)
        self.assertEqual(kb.ask(A("owner", "srv-db1", "ana"), as_of=believed)["value"], TRUE)
        kb.tell_fact(A("on_call", "bia"), valid_from=100.0, valid_to=200.0)
        self.assertEqual(kb.ask(A("on_call", "bia"), at=150.0)["value"], TRUE)
        self.assertEqual(kb.ask(A("on_call", "bia"), at=250.0)["value"], UNKNOWN)

    def test_computed_predicate_can_be_contradicted(self):
        kb = KnowledgeBase()
        kb.attach("palindromo", lambda c: c == c[::-1], "a test predicate")
        self.assertEqual(kb.ask(A("palindromo", "ovo"))["value"], TRUE)
        kb.tell_fact(A("palindromo", "ana", positive=False))
        self.assertEqual(kb.ask(A("palindromo", "ana"))["value"], BOTH)

    def test_similar_and_related_predicates(self):
        kb = self.kb()
        self.assertEqual(kb.similar_predicates("critica"), ["critico"])
        self.assertEqual(kb.related_predicates("servidor"), ["servidor_de_producao"])

    def test_rule_must_be_range_restricted(self):
        with self.assertRaises(ValueError):
            Rule(A("p", "?x"), (A("q", "?y"),))


class TestCompiler(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = SemanticCompiler()
        with open(DATA, encoding="utf-8") as fh:
            cls.data = json.load(fh)["sentences"]

    def test_core_sentences(self):
        for item in self.data:
            if item["category"] != "core":
                continue
            with self.subTest(text=item["text"]):
                r = self.c.read(item["text"])
                self.assertTrue(r.ok, r.reason)
                self.assertEqual(r.readings(), item["expected"])
                self.assertEqual(r.lang, item["lang"])

    def test_abstains_with_a_reason(self):
        for text in ["srv-db1 pode ser crítico.", "Every server is critical or obsolete.",
                     "Feche a janela.", "srv-db1 é crítico; srv-db2 também.",
                     "Todo servidor que não usa SQL Server é crítico."]:
            r = self.c.read(text)
            self.assertFalse(r.ok, text)
            self.assertTrue(r.reason, text)

    def test_names_keep_their_surface_form(self):
        r = self.c.read("srv-db1 depende de SAN-01.")
        self.assertEqual(r.statements[0].names["san-01"], "SAN-01")

    def test_why_with_a_question(self):
        self.assertEqual(self.c.read("Por que srv-db1 é crítico?").readings(),
                         ["why critico(srv-db1)"])
        self.assertEqual(self.c.read("Why is srv-db1 critical?").readings(),
                         ["why critical(srv-db1)"])

    def test_singularisation(self):
        self.assertEqual(singular_pt("servidores"), "servidor")
        self.assertEqual(singular_pt("críticos"), "crítico")
        self.assertEqual(singular_pt("ações"), "ação")
        self.assertEqual(singular_pt("lápis"), "lápis")
        self.assertEqual(singular_en("policies"), "policy")
        self.assertEqual(singular_en("switches"), "switch")
        self.assertEqual(singular_en("dangerous"), "dangerous")

    def test_tokens(self):
        self.assertIsNone(tokens("srv-db1 é 100% crítico"))
        self.assertEqual([t.surface for t in tokens("srv-db1 doesn't depend on SAN-01.")],
                         ["srv-db1", "does", "not", "depend", "on", "SAN-01", "."])

    def test_language_override(self):
        self.assertEqual(self.c.read("Why?", lang="en").readings(), ["why"])
        with self.assertRaises(ValueError):
            self.c.read("x", lang="fr")


class TestSession(unittest.TestCase):
    def test_tell_ask_why(self):
        s = CIRSession()
        s.say("srv-db1 é um servidor de produção.")
        s.say("Todos os servidores de produção exigem backup diário.")
        out = s.say("srv-db1 exige backup diário?")
        self.assertEqual(out["answers"][0]["value"], TRUE)
        why = s.say("Por quê?")
        self.assertTrue(any("by rule" in line for line in why["replies"]))
        self.assertTrue(any("srv-db1 é um servidor de produção." in line for line in why["replies"]))

    def test_abstention_records_nothing(self):
        s = CIRSession()
        out = s.say("srv-db1 talvez seja crítico.")
        self.assertEqual(out["status"], "abstain")
        self.assertEqual(s.kb.facts, {})

    def test_contradiction_is_reported(self):
        s = CIRSession(lang="en")
        s.say("Every production server is critical.")
        s.say("web-02 is a production server.")
        out = s.say("web-02 is not critical.")
        self.assertEqual(out["contradictions"][0]["atom"], "critical(web-02)")
        self.assertEqual(s.say("Is web-02 critical?")["answers"][0]["value"], BOTH)

    def test_asks_instead_of_merging_predicates(self):
        s = CIRSession()
        s.say("srv-db1 é crítico.")
        out = s.say("srv-db1 é crítica?")
        self.assertEqual(out["answers"][0]["value"], UNKNOWN)
        self.assertEqual(out["clarify"][0]["known"], ["critico"])
        s.say("srv-db1 é um servidor de produção.")
        out = s.say("Quais servidores são críticos?")
        self.assertEqual(out["answers"][0]["rows"], [])
        self.assertTrue(any(c.get("related") == ["servidor_de_producao"] for c in out["clarify"]))
        s.say("Todo servidor de produção é um servidor.")
        self.assertEqual(s.say("Quais servidores são críticos?")["answers"][0]["rows"],
                         [{"?x": "srv-db1"}])

    def test_goal_reports_what_is_unknown(self):
        s = CIRSession()
        out = s.say("Quero desativar o acesso USB sem afetar teclados e mouses.")
        self.assertEqual(s.goals[0]["unknown"], ["acesso usb", "teclados e mouses"])
        self.assertEqual(len(out["replies"]), 2)

    def test_conjunction_of_four_values(self):
        self.assertEqual(conjunction([TRUE, TRUE]), TRUE)
        self.assertEqual(conjunction([TRUE, UNKNOWN]), UNKNOWN)
        self.assertEqual(conjunction([BOTH, UNKNOWN]), FALSE)
        self.assertEqual(conjunction([FALSE, BOTH]), FALSE)


if __name__ == "__main__":
    unittest.main()
