import os
import shutil
import tempfile
import unittest

from atlas_genesis.core.atlas import AtlasConfig, AtlasGenesis
from atlas_genesis.core.task import Task
from atlas_genesis.memory.store import Memory


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.db = os.path.join(self.dir, "atlas.db")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_competence_survives_restart(self):
        task = Task.from_pairs("desc", [([3, 1, 2], [3, 2, 1]), ([5, 9, 0, 7], [9, 7, 5, 0])])
        with AtlasGenesis(self.db, AtlasConfig(profile="test")) as a:
            first = a.solve(task)
            self.assertEqual(first.strategy, "search")
        with AtlasGenesis(self.db, AtlasConfig(profile="test")) as b:  # "reboot"
            again = b.solve(task)
            self.assertEqual(again.strategy, "recall")
            self.assertEqual(again.program, first.program)
            self.assertLessEqual(again.candidates, 1)
            self.assertTrue(b.stats()["audit_chain_valid"])

    def test_episode_roundtrip_rebuilds_task(self):
        m = Memory(self.db)
        task = Task.from_pairs("strings", [("abc", "cba"), ("", "")])
        from atlas_genesis.reasoning.engine import SolveResult
        m.record_episode(task, SolveResult(task.name, task.domain, solved=False))
        rows = m.unsolved_tasks()
        rebuilt = Memory.task_from_row(rows[0])
        self.assertEqual(rebuilt.examples, task.examples)
        self.assertEqual(rebuilt.input_types, task.input_types)
        m.close()


class SemanticMemoryTests(unittest.TestCase):
    def setUp(self):
        self.m = Memory(":memory:")
        self.m.ucs.declare_predicate("capital", functional=True)

    def tearDown(self):
        self.m.close()

    def test_contradictions_are_kept_and_resolved_by_evidence(self):
        self.m.assert_fact("brazil", "capital", "rio", status="reported", confidence=0.6)
        out = self.m.assert_fact("brazil", "capital", "brasilia", status="verified",
                                 confidence=0.95)
        self.assertTrue(out["contradiction"])
        self.assertEqual(len(self.m.contradictions()), 2)
        winner = self.m.resolve("brazil", "capital")
        self.assertEqual(winner["object"], "brasilia")
        self.assertEqual([f["object"] for f in self.m.query("brazil", "capital")], ["brasilia"])
        obsolete = self.m.query("brazil", "capital", include_obsolete=True)
        self.assertEqual(len(obsolete), 2)  # history is preserved, not deleted

    def test_temporal_succession_is_not_a_contradiction(self):
        self.m.assert_fact("brazil", "capital", "rio", status="verified", confidence=0.9,
                           valid_from=1763.0)
        out = self.m.assert_fact("brazil", "capital", "brasilia", status="verified",
                                 confidence=0.9, valid_from=1960.0)
        self.assertFalse(out["contradiction"])
        self.assertEqual(self.m.query("brazil", "capital", at=1900.0)[0]["object"], "rio")
        self.assertEqual(self.m.query("brazil", "capital", at=2000.0)[0]["object"], "brasilia")

    def test_non_functional_predicates_accumulate(self):
        self.m.assert_fact("python", "used_for", "research")
        out = self.m.assert_fact("python", "used_for", "prototyping")
        self.assertFalse(out["contradiction"])
        self.assertEqual(len(self.m.query("python", "used_for")), 2)

    def test_audit_log_is_tamper_evident(self):
        self.m.ucs.audit("test", "a", {"x": 1})
        self.m.ucs.audit("test", "b", {"x": 2})
        self.assertTrue(self.m.ucs.verify_audit())
        self.m.ucs.db.execute("UPDATE audit SET detail='{\"x\": 99}' WHERE seq=1")
        self.assertFalse(self.m.ucs.verify_audit())


if __name__ == "__main__":
    unittest.main()
