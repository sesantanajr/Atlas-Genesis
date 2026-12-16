import unittest

from atlas_genesis.compiler.library import Library, make_abstraction
from atlas_genesis.core.atlas import AtlasConfig, AtlasGenesis
from atlas_genesis.core.task import Task
from atlas_genesis.evolution.gate import EvolutionGate, Proposal
from atlas_genesis.representation import types as T
from atlas_genesis.representation.expr import parse_sexpr
from atlas_genesis.security.policy import Policy, PolicyGuard, SecurityViolation

LA = T.parse("[a]")


def desc_tasks():
    return [
        Task.from_pairs("v-top2-sq", [([3, 1, 2], [9, 4]), ([5, -9, 0, 7], [81, 49]),
                                      ([1, 4, 2, 2], [16, 4])]),
        Task.from_pairs("v-desc-dbl", [([3, 1, 2], [6, 4, 2]), ([0, 5], [10, 0])]),
        Task.from_pairs("v-desc-str", [("bca", "cba"), ("hello", "ollhe")]),
    ]


class GateTests(unittest.TestCase):
    def setUp(self):
        self.guard = PolicyGuard(Policy())
        self.gate = EvolutionGate(self.guard, "test")
        self.lib = Library()

    def test_useful_abstraction_is_promoted(self):
        op = make_abstraction(parse_sexpr("(reverse (sort ?0))"), [LA], LA, self.lib)
        rep = self.gate.evaluate(Proposal("add_abstraction", "library", "low", "desc"),
                                 self.lib, self.lib.with_abstraction(op), desc_tasks())
        self.assertTrue(rep.accepted, rep.reason)
        self.assertEqual(rep.regressions, [])

    def test_useless_abstraction_is_rejected(self):
        op = make_abstraction(parse_sexpr("(negate (abs (dec ?0)))"), [T.INT], T.INT, self.lib)
        rep = self.gate.evaluate(Proposal("add_abstraction", "library", "low", "noise"),
                                 self.lib, self.lib.with_abstraction(op), desc_tasks())
        self.assertFalse(rep.accepted)
        self.assertEqual(rep.decision, "rejected")

    def test_protected_targets_are_forbidden(self):
        for target in ("policy", "resource_limits", "permissions", "objectives", "audit", "supervision",
                       "engine_code", "secrets", "budget"):
            rep = self.gate.evaluate(Proposal("modify", target, "low", "x"),
                                     self.lib, self.lib, desc_tasks())
            self.assertEqual(rep.decision, "forbidden")
        rep = self.gate.evaluate(Proposal("add_abstraction", "library", "critical", "x"),
                                 self.lib, self.lib, desc_tasks())
        self.assertEqual(rep.decision, "forbidden")

    def test_medium_risk_waits_for_a_human(self):
        op = make_abstraction(parse_sexpr("(reverse (sort ?0))"), [LA], LA, self.lib)
        rep = self.gate.evaluate(Proposal("tune", "heuristics", "medium", "x"),
                                 self.lib, self.lib.with_abstraction(op), desc_tasks())
        self.assertFalse(rep.accepted)
        self.assertEqual(rep.decision, "pending_approval")

    def test_policy_tampering_is_detected(self):
        policy = Policy()
        guard = PolicyGuard(policy)
        object.__setattr__(policy, "allow_network", True)  # simulated tampering
        with self.assertRaises(SecurityViolation):
            guard.check()


class ConsolidationTests(unittest.TestCase):
    def test_experience_becomes_a_validated_versioned_abstraction(self):
        train = [
            Task.from_pairs("desc", [([3, 1, 2], [3, 2, 1]), ([5, 9, 0, 7], [9, 7, 5, 0])]),
            Task.from_pairs("top2", [([3, 1, 2, 8], [8, 3]), ([5, 9, 0, 7], [9, 7])]),
            Task.from_pairs("desc-str", [("bca", "cba"), ("hello", "ollhe")]),
            Task.from_pairs("max-sorted", [([3, 1, 2], 3), ([5, 9, 0, 7], 9), ([-1, -5], -1)]),
            Task.from_pairs("desc-unique", [([3, 3, 1], [3, 1]), ([5, 9, 5, 7], [9, 7, 5])]),
        ]
        atlas = AtlasGenesis(config=AtlasConfig(profile="test", max_new_abstractions=2))
        for t in train:
            self.assertTrue(atlas.solve(t).solved, t.name)
        rep = atlas.consolidate(desc_tasks())
        bodies = [p["body"] for p in rep["promoted"]]
        self.assertIn("(reverse (sort ?0))", bodies)
        before = rep["library_before"]
        self.assertNotEqual(atlas.library.version, before)
        self.assertGreaterEqual(len(atlas.memory.library_history()), 2)
        self.assertEqual(atlas.retention(train), 1.0)
        atlas.rollback(before)  # every promotion is reversible
        self.assertEqual(atlas.library.version, before)
        self.assertTrue(atlas.stats()["audit_chain_valid"])
        atlas.close()


if __name__ == "__main__":
    unittest.main()
