import unittest

from atlas_genesis.compiler.library import Library
from atlas_genesis.core.task import Task
from atlas_genesis.reasoning.engine import ElasticEngine, EngineConfig, fits
from atlas_genesis.reasoning.enumerator import Enumerator
from atlas_genesis.representation.expr import to_sexpr
from atlas_genesis.representation.interpreter import run
from atlas_genesis.sandbox.limits import EvalError
from atlas_genesis.representation.expr import parse_sexpr

LIB = Library()


def T_(name, pairs, **kw):
    return Task.from_pairs(name, pairs, **kw)


class EnumeratorTests(unittest.TestCase):
    def solve(self, task, budget=300_000):
        en = Enumerator(LIB, task)
        self.assertTrue(en.run(budget), f"{task.name} not solved")
        prog = en.solutions[0][0]
        self.assertTrue(fits(prog, task, LIB))
        return prog, en

    def test_multi_domain(self):
        cases = [
            T_("double", [([1, 2, 3], [2, 4, 6]), ([5], [10]), ([0, -1], [0, -2])]),
            T_("desc", [([3, 1, 2], [3, 2, 1]), ([5, 9, 0, 7], [9, 7, 5, 0])]),
            T_("rev-str", [("abc", "cba"), ("hello", "olleh")]),
            T_("upper", [("abC", "ABC"), ("hi x", "HI X")]),
            T_("rot90", [([[1, 2], [3, 4]], [[3, 1], [4, 2]]),
                         ([[1, 2, 3], [4, 5, 6]], [[4, 1], [5, 2], [6, 3]])]),
            T_("sq+1", [(2, 5), (3, 10), (0, 1), (5, 26)]),
        ]
        for task in cases:
            self.solve(task)

    def test_deterministic_effort(self):
        task = T_("top2", [([3, 1, 2, 8], [8, 3]), ([5, 9, 0, 7], [9, 7]), ([4, 4, 1], [4, 4])])
        _, a = self.solve(task)
        _, b = self.solve(task)
        self.assertEqual(a.candidates, b.candidates)

    def test_resumable_search_reuses_state(self):
        task = T_("sumsq-pos", [([1, -2, 3], 10), ([4, 0, -1, 2], 20), ([-5], 0), ([2, 2], 8)])
        _, single = self.solve(task)
        en = Enumerator(LIB, task)
        steps = 0
        while not en.run(5_000):
            steps += 1
        self.assertGreater(steps, 3)
        self.assertEqual(en.candidates, single.candidates)
        self.assertEqual(to_sexpr(en.solutions[0][0]), to_sexpr(single.solutions[0][0]))

    def test_observational_equivalence_matters(self):
        task = T_("map-filter", [([1, 2, 3, 4], [4, 8]), ([6, 7, 8], [12, 16]), ([1, 3], [])])
        _, with_oe = self.solve(task)
        no_oe = Enumerator(LIB, task, observational_equivalence=False)
        no_oe.run(with_oe.candidates)
        self.assertFalse(no_oe.solutions, "without OE the same budget should not suffice")

    def test_sandbox_limits(self):
        with self.assertRaises(EvalError):
            run(parse_sexpr("(range 1000)"), [0], LIB)


class EngineTests(unittest.TestCase):
    def test_unsolved_is_reported_honestly(self):
        task = T_("noise", [([1, 2], 17), ([5], -3), ([0, 0, 0], 99), ([7, 1], 4)])
        eng = ElasticEngine(LIB, "test")
        r = eng.solve(task)
        self.assertFalse(r.solved)
        self.assertIsNone(r.program)
        self.assertIn("No program consistent", r.limitation)
        self.assertLessEqual(r.candidates, 60_000 + 200)

    def test_ambiguity_produces_query(self):
        task = T_("ambiguous", [([1, 2], [2, 1])])
        r = ElasticEngine(LIB, "test").solve(task)
        self.assertTrue(r.solved)
        self.assertGreater(r.behaviours, 1)
        self.assertIsNotNone(r.query)
        self.assertLess(r.confidence, 0.5)

    def test_more_examples_more_confidence(self):
        few = T_("rev1", [([1, 2], [2, 1])])
        many = T_("rev5", [([1, 2], [2, 1]), ([3, 1, 2], [2, 1, 3]), ([5, 5, 0], [0, 5, 5]),
                           ([9], [9]), ([4, 8, 1, 2], [2, 1, 8, 4])])
        eng = ElasticEngine(LIB, "test")
        self.assertGreater(eng.solve(many).confidence, eng.solve(few).confidence)

    def test_policy_caps_budget(self):
        from atlas_genesis.security.policy import Policy, PolicyGuard
        guard = PolicyGuard(Policy(max_candidates_per_task=3_000))
        task = T_("noise", [([1, 2], 17), ([5], -3), ([0, 0, 0], 99)])
        r = ElasticEngine(LIB, "test", guard=guard,
                          config=EngineConfig(ambiguity_check=False)).solve(task)
        self.assertLessEqual(r.candidates, 3_000 + 300)


class ReuseTests(unittest.TestCase):
    """Reuse: a stored procedure of the same type is tried before any search."""

    def setUp(self):
        from atlas_genesis.core.atlas import AtlasConfig, AtlasGenesis
        self.atlas = AtlasGenesis(config=AtlasConfig(profile="test"))
        learned = self.atlas.solve(T_("tail-of-sorted", [([3, 1, 2], [2, 3]), ([9, 5, 7], [7, 9]),
                                                         ([4, 0, 8, 6], [4, 6, 8])]))
        self.assertEqual(learned.strategy, "search")
        self.search_cost = learned.candidates

    def tearDown(self):
        self.atlas.close()

    def test_reuse_answers_a_new_task_cheaply(self):
        r = self.atlas.solve(T_("drop-min", [([8, 2, 5], [5, 8]), ([1, 7, 3, 9], [3, 7, 9])]),
                             learn=False)
        self.assertEqual(r.strategy, "reuse")
        self.assertEqual(to_sexpr(r.program), "(tail (sort x0))")
        self.assertLess(r.candidates, self.search_cost)

    def test_verify_reuse_detects_competing_hypotheses(self):
        # One example, (1, 2) -> (2,), fits the stored "tail of sorted" but also
        # "tail", "the even elements", "the last element as a list", ...
        thin = T_("thin", [([1, 2], [2])])
        plain = self.atlas.solve(thin, learn=False)
        self.assertEqual(plain.strategy, "reuse")
        self.assertIsNone(plain.query)            # default: the shortcut is not checked
        checked = self.atlas.solve(thin, learn=False, verify_reuse=True)
        self.assertEqual(checked.strategy, "reuse")
        self.assertGreater(checked.behaviours, 1)
        self.assertIsNotNone(checked.query)
        self.assertLess(checked.confidence, plain.confidence)
        self.assertGreater(checked.candidates, plain.candidates)   # the check has a cost


if __name__ == "__main__":
    unittest.main()
