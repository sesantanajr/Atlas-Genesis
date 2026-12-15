"""Concept formation (v5.0 Phase 0): predicates learned from positive and
negative examples, active queries, held-out validation, refinement by
counterexample, empirical relations, promotion through the evolution gate,
and use from the CIR session."""
import random
import unittest

from atlas_genesis import AtlasConfig, AtlasGenesis
from atlas_genesis.cir.reasoner import FALSE, TRUE
from atlas_genesis.cir.session import CIRSession
from atlas_genesis.concepts.formation import (CONTRADICTED, HYPOTHESIS, UNDEFINED, VALIDATED,
                                              Concept, ConceptLearner, slug)

PAL = "(eq x0 (reverse x0))"


def pal(w):
    return tuple(w) == tuple(w)[::-1]


def words(seed, n, alphabet="abc"):
    rng = random.Random(seed)
    out = set()
    while len(out) < n:
        out.add("".join(rng.choice(alphabet) for _ in range(rng.randint(1, 6))))
    return sorted(out)


class TestConcepts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.atlas = AtlasGenesis(":memory:", AtlasConfig(profile="small-4gb"))
        cls.learner = ConceptLearner(cls.atlas)

    @classmethod
    def tearDownClass(cls):
        cls.atlas.close()

    def test_forms_a_predicate_from_examples(self):
        c = self.learner.form("palíndromo", ["aba", "cc"], ["ab", "cab"])
        self.assertEqual(c.definition, PAL)
        self.assertEqual(c.status, HYPOTHESIS)
        self.assertTrue(0.0 < c.confidence <= 1.0)
        self.assertEqual(slug(c.name), "palindromo")
        self.assertEqual(Concept.from_dict(c.to_dict()).definition, PAL)

    def test_queries_then_validation(self):
        c = self.learner.form("pal", ["aba", "cc"], ["ab", "cab"], pool=words(1, 120),
                              oracle=pal, queries=4)
        self.assertLessEqual(c.evidence["queries"], 4)
        report = self.learner.validate(c, [(w, pal(w)) for w in words(2, 60)])
        self.assertEqual(report["accuracy"], 1.0)
        self.assertEqual(c.status, VALIDATED)

    def test_contradicted_then_refined_by_a_counterexample(self):
        c = self.learner.form("pal", ["aba"], ["ab"])      # too few examples: odd length fits
        held = [(w, pal(w)) for w in words(2, 60)]
        self.assertEqual(self.learner.validate(c, held)["status"], CONTRADICTED)
        self.assertTrue(self.learner.refine(c, "aa", True))
        self.assertEqual(c.definition, PAL)
        self.assertEqual(self.learner.validate(c, held)["status"], VALIDATED)
        self.assertEqual([h["reason"] for h in c.history], ["formed", "counterexample"])

    def test_relation_is_empirical(self):
        p = self.learner.form("pal", ["aba", "cc"], ["ab", "cab"])
        same = self.learner.form("same", ["aaa", "bb", "c"], ["ab", "aba", "abc"])
        rel = self.learner.relation(p, same, words(3, 80))
        self.assertEqual(rel["relation"], "b_subsumed_by_a")
        self.assertTrue(rel["basis"].startswith("empirical"))

    def test_concept_outside_the_budget_is_reported(self):
        small = ConceptLearner(self.atlas, budget=300)
        c = small.form("rnd", ["qzx", "bca", "aab"], ["abc", "zzz", "bac"])
        self.assertEqual(c.status, UNDEFINED)
        self.assertIsNone(c.program)
        self.assertIn("no predicate consistent", c.evidence["limitation"])

    def test_only_validated_concepts_are_offered(self):
        c = self.learner.form("pal", ["aba", "cc"], ["ab", "cab"])
        report = self.learner.promote(c, [])
        self.assertFalse(report.accepted)
        self.assertIn("only validated", report.reason)

    def test_session_learns_from_stated_examples(self):
        s = CIRSession(learner=self.learner)
        s.say("arara, osso e radar são palíndromos.")
        s.say("casa e bola não são palíndromos.")
        c = s.learn_concept("palindromo")
        self.assertEqual(c.definition, PAL)
        self.assertEqual(s.say("ovo é palíndromo?")["answers"][0]["value"], TRUE)
        self.assertEqual(s.say("mesa é palíndromo?")["answers"][0]["value"], FALSE)
        self.assertIn("learned concept palindromo", s.say("Por quê?")["replies"][0])


class TestPromotion(unittest.TestCase):
    def test_promoted_concept_is_a_new_skill(self):
        with AtlasGenesis(":memory:", AtlasConfig(profile="small-4gb")) as atlas:
            learner = ConceptLearner(atlas)
            c = learner.form("pal", ["aba", "cc"], ["ab", "cab"])
            learner.validate(c, [(w, pal(w)) for w in words(2, 60)])
            tasks = learner.usage_tasks(c, [(w, pal(w)) for w in words(4, 80)], n_tasks=2, seed=5)
            report = learner.promote(c, tasks)
            self.assertTrue(report.accepted, report.reason)
            self.assertTrue(atlas.library.has("abs_pal"))
            new = learner.usage_tasks(c, [(w, pal(w)) for w in words(6, 80)], n_tasks=1, seed=99)
            result = atlas.solve(new[0], learn=False)
            self.assertTrue(result.solved)
            self.assertIn("abs_pal", result.program_text)


if __name__ == "__main__":
    unittest.main()
