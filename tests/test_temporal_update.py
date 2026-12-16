import random
import unittest

from atlas_genesis.cir.model import Atom, Rule
from atlas_genesis.cir.reasoner import KnowledgeBase
from atlas_genesis.world_model.investigation import Check, rank_checks


class RetractionTests(unittest.TestCase):
    def test_incremental_has_the_same_conclusions_as_full_recomputation(self):
        rng = random.Random(741)
        kb = KnowledgeBase()
        rules = [Rule(Atom(q, ("?x",)), (Atom(p, ("?x",)),)) for p, q in (
            ("a", "b"), ("b", "c"), ("c", "b"), ("d", "c"), ("other", "x"))]
        rules.append(Rule(Atom("e", ("?x",), False), (Atom("b", ("?x",)), Atom("d", ("?x",)))))
        rule_ids = [kb.tell_rule(rule) for rule in rules]
        facts = []
        for i in range(160):
            if not facts or rng.random() < .6:
                atom = Atom(rng.choice(["a", "b", "d", "other"]), (str(rng.randrange(8)),))
                facts.append(kb.tell_fact(atom))
            else:
                kb.closure()
                kb.retract(facts.pop(rng.randrange(len(facts))))
                self.assertIsNotNone(kb._cached)
            self.assertEqual(set(kb.closure().literals), set(kb.closure(at=kb.clock()).literals))
        for rule_id in rule_ids:
            kb.retract(rule_id)
            self.assertEqual(set(kb.closure().literals), set(kb.closure(at=kb.clock()).literals))

    def test_budget_and_risk_filter(self):
        checks = [Check("unsafe", ("yes", "no"), 1, 1), Check("costly", ("yes", "no"), 7),
                  Check("uninformative", ("same", "same"), 1), Check("local", ("yes", "no"), 2)]
        self.assertEqual(rank_checks(("local", "shared"), checks, 3), [(.5, "local")])
        self.assertEqual(rank_checks(("local", "shared"), checks, 1), [])

    def test_simulation_requires_valid_prerequisites_replans_and_stops(self):
        from atlas_genesis.world_model.investigation import simulate_checks
        checks = [Check("elapsed", ("ok", "late", "late"), 1),
                  Check("peers", ("none", "many", "few"), 1),
                  Check("secondary", ("none", "many", "few"), 2),
                  Check("unsafe", ("a", "b", "c"), 1, risk=2)]
        deps = {"peers": ("elapsed",), "secondary": ("elapsed",)}
        def run(values, budget=4):
            return simulate_checks(("fresh", "shared", "isolated"), checks, dependencies=deps,
                                   budget=budget, observe=values.__getitem__)
        result = run(dict(elapsed="late", peers=None, secondary="few"))
        self.assertEqual(result["remaining"], ["isolated"])
        self.assertEqual(result["spent"], 4)
        self.assertTrue(result["simulation"])
        self.assertFalse(result["cause_proven"])
        self.assertEqual(run(dict(elapsed="late", peers=None), 2)["status"], "budget")
        self.assertEqual(run(dict(elapsed=None))["status"], "insufficient_evidence")
        self.assertEqual(run(dict(elapsed="other"))["status"], "conflict")
        self.assertEqual(run(dict(elapsed="ok"))["spent"], 1)
