"""Independent checks on the evidence behind learning and validation."""
import os
import sqlite3
from unittest.mock import patch
import tempfile
import unittest

from atlas_genesis.core.atlas import AtlasConfig, AtlasGenesis
from atlas_genesis.core.task import Task
from atlas_genesis.dialogue.agent import Conversation
from atlas_genesis.evolution.gate import EvolutionGate

from atlas_genesis.substrate.graph import SCHEMA, Substrate

PROFILES = ("test", "tiny-2gb", "medium-8gb", "reference-12gb")
EXAMPLES = "[2,1] -> [1,2]; [4,3] -> [3,4]"


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = os.path.join(temp.name, "lab.db")

    def test_repetition_skip_and_correction(self):
        for profile in PROFILES:
            cfg = AtlasConfig(profile=profile)
            with self.subTest(profile=profile):
                with AtlasGenesis(self.path + profile, cfg) as a:
                    first = Conversation(a).handle(EXAMPLES)
                    Conversation(a).handle("pular")
                    self.assertFalse(Conversation(a).state.get("pending"))
                with AtlasGenesis(self.path + profile, cfg) as a:
                    again = Conversation(a).handle(EXAMPLES)
                    Conversation(a).handle("errado")
                    after = Conversation(a).handle(EXAMPLES)
                    result = [(r.get("program"), r["details"]["confidence"], r.get("options"))
                              for r in (first, again, after)]
                    self.assertLessEqual(result[1][1], result[0][1], result)
                    self.assertTrue(result[0][2])
                    self.assertEqual(result[0][2], result[1][2])
                    self.assertNotEqual(result[0][0], result[2][0])
                    self.assertNotEqual(after["details"]["evidence"], "confirmed")
                    self.assertTrue(a.memory.ucs.verify_audit())

    def test_feedback_once_and_late_revision(self):
        for profile in PROFILES:
            with self.subTest(profile=profile):
                self._feedback(profile)

    def _feedback(self, profile):
        with AtlasGenesis(self.path + profile, AtlasConfig(profile=profile)) as a:
            task = Task.from_pairs("sample", [([2, 1], [1, 2]), ([4, 3], [3, 4])])
            first = a.solve(task)
            copy = a.solve(task)
            a.feedback(copy, False)
            n = a.calibrator.n_updates
            a.feedback_episode(copy.episode_id, False)
            self.assertEqual(a.calibrator.n_updates, n)
            self.assertIsNone(a.memory.recall(task.signature()))
            self.assertFalse(a.memory.corpus())
            self.assertNotEqual(a.solve(task, learn=False, use_recall=False).program, first.program)
            a.feedback_episode(first.episode_id, True)
            self.assertEqual(a.memory.recall(task.signature()), first.program)

    def test_confirmed_and_search_provenance_survive_consolidation(self):
        for profile in PROFILES:
            cfg = AtlasConfig(profile=profile)
            with self.subTest(profile=profile):
                with AtlasGenesis(self.path + profile, cfg) as a:
                    one = Task.from_pairs("same", [(2, 2), (3, 3)])
                    two = Task.from_pairs("same", [(2, 3), (3, 4)])
                    r = a.solve(one)
                    a.feedback(r, True)
                    copy = a.solve(one)
                    a.solve(two)
                    self.assertEqual(len(a.memory.confirmed_tasks()), 1)
                    a.consolidate([])
                    a.consolidate([])
                with AtlasGenesis(self.path + profile, cfg) as a:
                    self.assertEqual(len(a.memory.confirmed_tasks()), 1)
                    self.assertEqual(len(a.memory.corpus()), 2)
                    self.assertEqual(a.memory.episode(r.episode_id)["strategy"], "search")
                    a.feedback_episode(copy.episode_id, False)
                    a.consolidate([])
                    self.assertEqual(a.memory.confirmed_tasks(), [])
                    self.assertEqual(len(a.memory.corpus()), 1)
                    self.assertTrue(a.memory.ucs.verify_audit())

    def test_hidden_answers_and_duplicate_names(self):
        for profile in PROFILES:
            with self.subTest(profile=profile), AtlasGenesis(config=AtlasConfig(profile=profile)) as a:
                ok, bad = [Task.from_pairs("same", [(2, 2), (3, 3)], hidden=[((5,), value)])
                           for value in (5, 42)]
                self.assertEqual(ok.signature(), bad.signature())
                self.assertTrue(a.gate._evaluate(a.library, [ok])["same"][0])
                clean = EvolutionGate(a.guard, profile)._evaluate(a.library, [bad])
                self.assertFalse(clean["same"][0])
                self.assertEqual(a.gate._evaluate(a.library, [bad])["same"][0], clean["same"][0])
                self.assertEqual(len(a.gate._evaluate(a.library, [ok, bad])), 2)

    def test_migration_crash_rollback_retry_and_audit(self):
        db = sqlite3.connect(self.path)
        try:
            db.executescript(SCHEMA)
            db.executemany("""INSERT INTO episodes(domain,signature,program,solved,correct)
                              VALUES('general','test','x0',1,?)""", [(1,), (None,), (0,)])
            db.commit()
            with patch.object(Substrate, "audit", side_effect=RuntimeError("synthetic crash")):
                with self.assertRaises(RuntimeError):
                    Substrate(self.path)
            self.assertNotIn("analysis", [r[1] for r in db.execute("PRAGMA table_info(episodes)")])
            self.assertEqual([r[0] for r in db.execute("SELECT correct FROM episodes ORDER BY id")],
                             [1, None, 0])
        finally:
            db.close()
        for _ in range(2):
            m = Substrate(self.path)
            try:
                self.assertTrue(m.verify_audit())
                self.assertEqual(m.db.execute("SELECT COUNT(*) FROM audit").fetchone()[0], 1)
                self.assertEqual(m.db.execute("SELECT COUNT(*) FROM feedback_events").fetchone()[0], 2)
                self.assertEqual([r[0] for r in m.db.execute("SELECT correct FROM episodes")], [0]*3)
            finally:
                m.close()

    def test_scope_skill_and_delayed_event(self):
        with AtlasGenesis(self.path, AtlasConfig(profile="test")) as a:
            chat = Conversation(a)
            r = chat.handle(EXAMPLES)
            eid = r["details"]["episode_id"]
            chat.handle("chame isso de giro")
            a.feedback_episode(eid, False, "reject")
            self.assertFalse(chat.handle("chame isso de volta").get("program"))
            self.assertFalse(chat.handle("giro [7,1,4]").get("program"))
            other = Task.from_pairs("different", [([2, 1], [1, 2]), ([4, 3], [3, 4])], context="other")
            self.assertEqual(a.solve(other).program_text, r["program"])
            a.feedback_episode(eid, True, "revision")
            self.assertFalse(a.feedback_episode(eid, False, "reject"))
            self.assertEqual(a.memory.episode(eid)["correct"], 1)
            self.assertEqual(a.calibrator.n_updates, 2)
            self.assertEqual(chat.handle("giro [7,1,4]")["program"], r["program"])

    def test_hidden_cannot_change_types_or_search(self):
        empty = Task.from_pairs("empty", [([], [])])
        with_text = Task.from_pairs("empty", [([], [])], hidden=[((("x",),), ("z",))])
        self.assertEqual(empty.signature(), with_text.signature())
        with AtlasGenesis(config=AtlasConfig(profile="test")) as a:
            self.assertEqual(a.solve(empty, learn=False).program, a.solve(with_text, learn=False).program)

    def test_forcing_reuse_is_not_new_evidence(self):
        with AtlasGenesis(config=AtlasConfig(profile="test")) as a:
            task = Task.from_pairs("sample", [([5, 1], [1, 5]), ([6, 3], [3, 6])])
            res = a.solve(task)
            reuse = a.solve(task, use_recall=False)
            self.assertEqual(reuse.strategy, "reuse")
            self.assertEqual(reuse.confidence, res.confidence)
            self.assertEqual(reuse.hypotheses, res.hypotheses)
            self.assertEqual(reuse.query_options, res.query_options)
