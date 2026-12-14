import unittest

from atlas_genesis.compiler.library import Library
from atlas_genesis.core.atlas import AtlasConfig, AtlasGenesis
from atlas_genesis.core.task import Task
from atlas_genesis.language.controlled import describe, parse_examples
from atlas_genesis.metacognition.calibration import (Calibrator, StrategyMonitor, brier,
                                                     calibration_error)
from atlas_genesis.representation import types as T
from atlas_genesis.representation.expr import parse_sexpr
from atlas_genesis.validation.cei import anytime_curve, bootstrap_diff, cei_profile
from atlas_genesis.world_model.model import WorldModel


def inventory_env(state, action):
    """Ground-truth dynamics hidden from the learner."""
    if action == "restock":
        return tuple(sorted(state + (3,)))
    if action == "sell_smallest":
        if not state:
            raise ValueError("nothing to sell")
        return tuple(sorted(state))[1:]
    if action == "double":
        return tuple(2 * x for x in state)
    raise KeyError(action)


class WorldModelTests(unittest.TestCase):
    def setUp(self):
        self.atlas = AtlasGenesis(config=AtlasConfig(profile="test"))
        self.wm = WorldModel(self.atlas, "inventory")
        seeds = [(3, 1), (4, 2, 9), (7,), (1, 1, 6)]
        self.log = self.wm.explore(inventory_env, ["restock", "sell_smallest", "double"], seeds)

    def tearDown(self):
        self.atlas.close()

    def test_learns_dynamics_from_interventions(self):
        self.assertTrue(all(entry["solved"] for entry in self.log), self.log)
        held_out = [(2, 8), (5, 3, 1), (6,), (9, 0, 4)]
        self.assertEqual(self.wm.accuracy(inventory_env, held_out), 1.0)

    def test_plans_with_the_learned_model(self):
        start, target = (1, 3), (3, 6)  # reachable: double, restock, sell_smallest
        plan = self.wm.plan(start, lambda s: s == target, max_depth=4)
        self.assertIsNotNone(plan)
        state = start
        for a in plan:  # execute the plan in the real environment
            state = inventory_env(state, a)
        self.assertEqual(state, target)

    def test_counterfactual(self):
        cf = self.wm.counterfactual((3, 1), ["restock", "double"], 1, "sell_smallest")
        self.assertEqual(cf["diverges_at"], 2)
        self.assertFalse(cf["same_outcome"])

    def test_runs_experiments_when_hypotheses_disagree(self):
        def queue_env(state, action):
            return tuple(state[1:])  # hidden rule: serve the first in line

        # One observation, (1, 2) -> (2,), fits many programs ("drop the first",
        # "keep the evens", "keep the last", ...): the model must experiment.
        wm = WorldModel(self.atlas, "queue")
        log = wm.explore(queue_env, ["serve"], seed_states=[(1, 2)])
        self.assertTrue(log[0]["solved"], log)
        self.assertGreaterEqual(log[0]["experiments"], 1)
        self.assertEqual(len(wm.experiments), log[0]["experiments"])
        self.assertEqual(wm.accuracy(queue_env, [(5, 3, 1), (9, 0, 4, 4), (2, 2)]), 1.0)


class LanguageTests(unittest.TestCase):
    def test_parse_variants(self):
        t = parse_examples('"abc" -> "cba"; "hello" -> "olleh"')
        self.assertEqual(t.type_signature(), "([char]) -> [char]")
        g = parse_examples("[[1, 2], [3, 4]] -> [[3, 1], [4, 2]]")
        self.assertEqual(g.type_signature(), "([[int]]) -> [[int]]")
        m = parse_examples("3, [1, 2] -> [4, 5]\n1, [0] -> [1]")
        self.assertEqual(m.type_signature(), "(int, [int]) -> [int]")

    def test_describe(self):
        text = describe(parse_sexpr("(sum (map &square (filter &is_pos x0)))"), Library())
        self.assertEqual(text, "the sum of square applied to each element of "
                               "the elements of the input for which is pos")
        two = describe(parse_sexpr("(map (plus_k x0) x1)"), Library())
        self.assertEqual(two, "add input 1 applied to each element of input 2")

    def test_parser_does_not_execute_code(self):
        with self.assertRaises(ValueError):
            parse_examples("__import__('os').system('echo hi') -> 1")


class MetacognitionTests(unittest.TestCase):
    def test_calibrator_learns(self):
        X = [[1.0, s / 10, 1.0, 0, 0, 0, 0, 0] for s in range(1, 11)] * 20
        Y = [s <= 5 for s in range(1, 11)] * 20  # small programs are right
        c = Calibrator([0.0] * 8)
        before = brier([c.predict(x) for x in X], Y)
        c.fit(X, Y, epochs=50)
        after = brier([c.predict(x) for x in X], Y)
        self.assertLess(after, before)

    def test_calibration_error(self):
        self.assertEqual(calibration_error([1.0, 0.0], [True, False]), 0.0)
        self.assertAlmostEqual(calibration_error([0.9] * 10, [True] * 5 + [False] * 5), 0.4)

    def test_strategy_monitor(self):
        m = StrategyMonitor()
        for _ in range(8):
            m.record("grid", 2, False)
        self.assertLess(m.p_success("grid", 2), 0.2)


class CEITests(unittest.TestCase):
    def test_profile(self):
        recs = [{"solved": True, "correct": True, "candidates": 1_000, "cpu_s": 0.5,
                 "confidence": 0.9},
                {"solved": True, "correct": False, "candidates": 50_000, "cpu_s": 1.5,
                 "confidence": 0.4},
                {"solved": False, "correct": False, "candidates": 100_000, "cpu_s": 2.0,
                 "confidence": 0.0}]
        p = cei_profile(recs)
        self.assertAlmostEqual(p["generalization_rate"], 1 / 3, places=3)
        self.assertEqual(p["CEI_cpu"], 0.25)
        self.assertEqual(p["external_tokens"], 0)
        rates = [x["correct_rate"] for x in anytime_curve(recs)]
        self.assertEqual(rates, sorted(rates))

    def test_bootstrap(self):
        d = bootstrap_diff([0, 0, 0, 0], [1, 1, 1, 1])
        self.assertEqual(d["mean"], 1.0)
        self.assertEqual(d["ci95"], [1.0, 1.0])


class ValueNormalisationTests(unittest.TestCase):
    """One-character strings are ambiguous (char or string); they must be
    resolved consistently across the examples of a task."""

    def test_one_letter_string_in_a_string_task(self):
        task = Task.from_pairs("upper-letters", [("a1b2", "AB"), ("x y", "XY"), ("Q", "Q")])
        self.assertEqual(T.show(task.input_types[0]), T.show(T.tlist(T.CHAR)))
        self.assertEqual(T.show(task.output_type), T.show(T.tlist(T.CHAR)))
        self.assertEqual(task.examples[2], ((("Q",),), ("Q",)))

    def test_all_single_characters_are_chars(self):
        task = Task.from_pairs("next-char", [("a", "A"), ("b", "B")])
        self.assertEqual(task.input_types[0], T.CHAR)

    def test_controlled_language_resolves_per_position(self):
        task = parse_examples("'abc' -> 'cba'; 'Q' -> 'Q'")
        self.assertEqual(T.show(task.output_type), T.show(T.tlist(T.CHAR)))

    def test_list_of_words(self):
        task = Task.from_pairs("words", [(["a", "bc"], 2), (["xyz"], 1)])
        self.assertEqual(T.show(task.input_types[0]), T.show(T.tlist(T.tlist(T.CHAR))))


if __name__ == "__main__":
    unittest.main()
