"""Continuity, uncertainty and fail-closed transitions on synthetic data only."""
from pathlib import Path
import tempfile
import unittest

from atlas_genesis.core.atlas import AtlasGenesis, AtlasConfig
from atlas_genesis.core.task import Task
from atlas_genesis.metacognition.calibration import SEQUENCE, Calibrator
from atlas_genesis.cir.requests import Request, Scope
from atlas_genesis.cir.semantic import SemanticCompiler
from atlas_genesis.commitments import Device, Group, Inventory, Snapshot, DEFAULT_ZONE
from atlas_genesis.dialogue.agent import Conversation
from examples.monitor_lab import SimulatedFleet


class MonitorReview(unittest.TestCase):
    def setUp(self):
        self.a = AtlasGenesis(config=AtlasConfig(profile="test"))
        self.addCleanup(self.a.close)
        self.now = SimulatedFleet.start
        self.r = Request("watch", Scope(), "main", "Cedro", seconds=1800, deadline="20h")
        self.book = self.a.commitments
        self.group = Group("g", "Cedro", 1, "Linux")
        self.a.inventory = Inventory(Scope(), "sim", (self.group,))
        self.new()

    def new(self):
        self.g = self.book.create(self.r, self.now, DEFAULT_ZONE, "sim", self.group)

    def say(self, text):
        return Conversation(self.a, clock=lambda: self.now).handle(text, "pt-BR")

    def change(self, action, **kw):
        self.g = self.book.change(self.g["id"], self.g["revision"], action, self.now, "sim", **kw)

    def read(self, event, *, issue="", lag=1, delay=0, key="one"):
        d = Device(key, "AZ-1", self.now - delay - lag)
        s = Snapshot(event, "g", self.now - delay, (d,), issue)
        self.g = self.book.observe(self.g["id"], self.g["revision"], s, self.now)
        self.now += 300

    def test_edit_does_not_restart_denied_or_failed_goals(self):
        for issue, count, state in (("denied", 1, "blocked"), ("unavailable", 4, "failed")):
            self.new()
            for i in range(count):
                self.read(str(i), issue=issue)
            self.change("edit", seconds=3000)
            self.assertEqual((self.g["state"], self.g["reason"]), (state, issue))
            self.assertEqual(self.g["due"], self.g["deadline"])
            self.change("resume")
            self.assertEqual(self.g["state"], "active")

    def test_old_snapshot_cannot_recover_after_pause(self):
        self.read("initial", lag=5000)
        self.change("pause")
        self.now += 300
        self.change("resume")
        self.read("earlier", delay=120)
        self.assertEqual((self.g["issue"], self.g["recovered"]), ("stale", 0))
        self.read("new")
        self.assertEqual(self.g["recovered"], 1)

    def test_replaced_device_and_regressing_sync_are_not_recovery(self):
        self.read("initial", lag=2000)
        self.read("replacement", key="different")
        self.assertEqual(self.g["issue"], "conflict")
        self.read("normal")
        self.read("regression", lag=3600)
        self.assertEqual(self.g["issue"], "conflict")
        self.assertEqual((self.g["opened"], self.g["recovered"]), (1, 1))

    def test_malformed_samples_are_gaps_and_boot_cursor_excludes_old_notifications(self):
        self.read("delay", lag=5400)
        cursor = self.book.notification_cursor()
        bad = Snapshot("bad", "g", self.now, (Device(["bad"], "bad", self.now),))
        for sample in (bad, None):
            self.g = self.book.observe(1, self.g["revision"], sample, self.now)
            self.now += 300
            self.assertEqual(self.g["issue"], "invalid")
            self.assertEqual(self.g["recovered"], 0)
        batch = self.book.notifications(cursor, self.now)
        self.assertEqual([item["kind"] for item in batch["items"]], ["invalid"])
        self.assertEqual(batch["cursor"], self.book.notification_cursor())

    def test_gap_notifications_are_edge_triggered(self):
        self.read("one", issue="unavailable")
        self.read("two", issue="unavailable")
        self.read("three")
        self.read("four", issue="unavailable")
        notices = self.book.notifications(0, self.now)["items"]
        self.assertEqual([n["kind"] for n in notices], ["unavailable", "unavailable"])
        self.assertEqual(self.g["gaps"], 3)
        final = self.book.expire(self.g["id"], self.g["deadline"])
        self.assertEqual(final["final"]["coverage"], "incomplete")
        self.assertEqual(final["final"]["last_issue"], "unavailable")

    def test_explicit_goal_id_survives_long_history(self):
        for _ in range(105):
            self.new()
            self.change("cancel")
        self.assertEqual(self.say("Mostre a meta 1")["goal"]["id"], 1)
        self.assertIn(1, [g["id"] for g in self.book.list()])

    def test_no_implicit_action_from_uncertain_or_negative_command(self):
        self.say("Mostre a meta 1")
        for text in ("Cancele a meta 1?", "Pause a meta 1, ou melhor não.", "Cancele a meta 1 e a meta 2"):
            self.say(text)
            self.assertEqual(self.book.get(1)["state"], "active", text)

    def test_pause_resume_with_a_separate_report_and_no_bypass_of_denial(self):
        self.say("Pause a meta 1")
        for text in ("Retome a meta 1?", "Retome a meta 1? O que mudou?", "Retome a meta 1. Pause."):
            self.say(text)
            self.assertEqual(self.book.get(1)["state"], "paused")
        self.g = self.say("Retome a meta 1. O que aconteceu?")["goal"]
        self.assertEqual(self.g["state"], "active")
        self.read("refused", issue="denied")
        self.assertEqual(self.say("Resume goal 1. What has changed?")["goal"]["state"], "blocked")
        self.assertEqual(self.book.get(1)["state"], "blocked")

    def test_goal_condition_and_time_in_either_order(self):
        examples = ("Monitore Cedro até as 19h e avise após 45 minutos sem sincronizar",
                    "Acompanhe Cedro, avise após 45 minutos sem sincronizar até 19h.",
                    "Monitore Cedro até 19:00. Avise após 45 minutos sem sincronizar.")
        for text in examples:
            g = self.say(text)["goal"]
            self.assertEqual((g["state"], g["seconds"], g["deadline"]),
                             ("active", 2700, self.now+5*3600), text)

    def test_clarification_survives_unrelated_turn_without_capturing_it(self):
        self.a.inventory = SimulatedFleet().catalogue(self.now)
        g = self.say("Acompanhe o piloto até 18h. Avise após 3 horas sem sincronizar.")["goal"]
        self.say("Quanto é 9+3?")
        self.assertNotIn("goal", self.say("24"))
        reply = self.say("Retome a meta " + str(g["id"]))
        self.assertEqual(reply["goal"]["state"], "clarifying")
        self.assertEqual(self.say("Piloto móvel")["goal"]["state"], "active")


    def test_ambiguous_request_cannot_start_a_watch(self):
        for text in ("Monitore Cedro até 19h ou 20h. Avise após uma hora sem sincronizar.",
                     "Acompanhe Cedro até 18h. Avise após 1 hora ou 2 horas sem sincronizar.",
                     "Watch Cedro until 18h. Alert if offline for 20 minutes or 2 hours."):
            self.assertNotIn("goal", self.say(text))
        self.assertEqual(len(self.book.list()), 1)

    def test_apparent_command_in_an_option_only_selects_the_original_group(self):
        groups = (Group("g1", "Cancele a meta 1", 2, "Windows"), Group("g2", "Cancele a meta 2", 3, "Linux"))
        self.a.inventory = Inventory(Scope(), "sim", groups)
        prompt = self.say("Monitore Cancele até 18h. Avise após duas horas sem sincronizar.")
        self.assertIn("2 · Windows", prompt["catalogue"][0])
        pick = "Grupo #1 da resposta #" + str(prompt["answer_id"])
        result = self.say(pick)
        self.assertEqual(result["goal"]["group"]["key"], "g1")
        self.assertEqual(result["actions"], [])
        self.assertEqual(self.book.get(1)["state"], "active")
        self.assertNotIn("goal", self.say(pick))
        self.assertEqual(self.book.get(1)["state"], "active")

    def test_change_cursor_survives_routine_reads_and_pages(self):
        self.read("trigger", lag=3600)
        self.read("recovered")
        for i in range(52):
            self.read(str(i))
        self.assertNotIn("alert", [e["kind"] for e in self.book.events(1)])
        self.assertEqual([e["kind"] for e in self.book.changes(1)], ["created", "alert", "recovery"])
        for _ in range(55):
            self.change("edit", seconds=600)
        self.assertTrue(self.say("Mostre a meta 1")["more_changes"])
        self.assertEqual(len(self.say("Mostre a meta 1")["card"]["changes"]), 8)
        self.assertFalse(self.say("Mostre a meta 1")["card"]["changes"])
        history = Conversation(self.a).history()
        self.assertEqual(set(history[-1]["goal"]), {"id", "state", "revision"})
        self.assertEqual(history[-2]["role"], "user")

    def test_live_overview_omits_identity_and_closed_goals(self):
        from atlas_genesis.commitments import Commitments
        from atlas_genesis.dialogue.goals import card
        self.read("lag", lag=3600)
        overview = self.book.overview()
        self.assertEqual((overview["active"], overview["alerts"], overview["next"]), (1, 1, self.now))
        self.assertNotIn("AZ-1", str(overview))
        self.assertNotIn("Cedro", str(overview))
        other = Commitments(self.a.memory, Scope(project="other"))
        self.assertEqual(other.overview()["alerts"], 0)
        self.read("gap", issue="unavailable")
        self.assertEqual(self.book.overview()["pending"], 1)
        view = card(self.g, self.book.events(1))
        self.assertEqual([r["kind"] for r in view["changes"]], ["created", "alert", "unavailable"])
        for hidden in ("thread", "request", "group", "choices", "alerts", "key"):
            self.assertNotIn(hidden, view)
        self.change("cancel")
        self.assertEqual(self.book.overview(), other.overview())
        self.assertIsNone(self.book.db.execute("SELECT goal FROM commitment_baseline").fetchone())

    def test_investigation_uses_original_threshold_and_user_time_is_only_a_report(self):
        self.read("delay", lag=2400)  # 14:00, last sync 13:20, threshold 13:50
        self.change("edit", seconds=3600)
        self.say("Mostre a meta 1")
        result = self.say("Foi uma mudança?")
        self.assertEqual(result["evidence"]["limit_at"], self.now-900)
        for clock, order in (("13:48", "before"), ("13:50", "indeterminate"), ("13:51", "after")):
            evidence = self.say("Mudança em 2026-11-09 " + clock)["evidence"]
            self.assertEqual(evidence["order"], order)
            self.assertEqual(evidence["time_source"], "user")
            self.assertEqual("recent_change" in evidence["hypotheses"], order != "after")
            self.assertFalse(evidence["cause_proven"])
        self.assertNotIn("evidence", self.say("Mudança em 2026-11-09 22:00"))
        self.change("pause")
        self.assertNotIn("evidence", self.say("Mudança em 2026-11-09 13:49"))
        self.assertEqual(self.book.get(1)["state"], "paused")
        self.assertEqual(self.say("Change at 2026-11-09 13:53")["actions"], [])

    def test_unrelated_topic_does_not_reuse_an_old_causal_context(self):
        self.say("Mostre a meta 1")
        self.say("Quanto é 4+2?")
        self.assertNotEqual(self.say("Foi a política nova?")["intent"]["name"], "investigate")

    def test_suggest_derived_questions_across_domains(self):
        for prefix, fact, rule, name in (
                ("lógica: ", "arquivo-9 é um documento.", "Todo documento exige revisão.", "arquivo-9"),
                ("logic: ", "node-18 is a server.", "Every server is critical.", "node-18")):
            lang = "pt-BR" if prefix.startswith("ló") else "en"
            ask = lambda x: Conversation(self.a, thread="main").handle(x, lang)
            ask(prefix + fact)
            hints = ask(prefix + rule)["suggestions"]
            self.assertTrue(any(name in h for h in hints), hints)
            response = ask(hints[0])
            self.assertTrue(response["has_answer"])
            self.assertTrue(response["proof"])

    def test_audit_of_consent_does_not_duplicate_search_terms(self):
        from atlas_lab.service import op_research_consent
        op_research_consent(self.a, None, ["synthetic-search-phrase"], False, False)
        rows = self.book.db.execute("SELECT * FROM audit")
        self.assertNotIn("synthetic-search-phrase", str([tuple(row) for row in rows]))
        self.assertTrue(self.a.memory.ucs.verify_audit())


class ConfidenceReview(unittest.TestCase):
    def test_update_is_idempotent_and_persisted_in_the_right_population(self):
        seq = Task.from_pairs("sort", [([2, 1], [1, 2])])
        scalar = Task.from_pairs("number", [(1, 2), (2, 3)])
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "test.db")
            with AtlasGenesis(path, AtlasConfig(profile="test")) as a:
                unchecked = a.solve(seq, learn=False, ambiguity_check=False)
                self.assertEqual(unchecked.calibration, "general")
                self.assertEqual(a.solve(scalar, learn=False).calibration, "general")
                r = a.solve(seq)
                self.assertEqual(r.calibration, SEQUENCE)
                original = a.calibrator.to_dict()
            with AtlasGenesis(path, AtlasConfig(profile="test")) as b:
                b.feedback_episode(r.episode_id, False, "feedback-one")
                updated = b.calibrator.to_dict()
                self.assertEqual(updated["w"], original["w"])
                self.assertNotEqual(updated[SEQUENCE], original[SEQUENCE])
                b.feedback_episode(r.episode_id, False, "feedback-one")
                self.assertEqual(b.calibrator.to_dict(), updated)
            with AtlasGenesis(path, AtlasConfig(profile="test")) as c:
                self.assertEqual(c.calibrator.to_dict(), updated)
                self.assertLess(c.calibrator.predict(r.features, SEQUENCE), r.confidence)

    def test_legacy_retrieval_flags_have_no_effect(self):
        model = Calibrator.from_dict({"w": [1., -1., 1., -1., -.4, .2, 10., 10.]})
        self.assertEqual(model.predict([1.] + [0.]*7), model.predict([1.] + [0.]*5 + [1., 1.]))


class ReadingReview(unittest.TestCase):
    def test_domain_general_rules_and_arguments(self):
        c = SemanticCompiler()
        for left, right in (
                ("Um relatório mensal é sempre obrigatório.", "Todo relatório mensal é obrigatório."),
                ("Dispositivos são sempre monitorados.", "Todos os dispositivos são monitorados."),
                ("Database nodes are always available.", "All database nodes are available."),
                ("Cada projeto precisa de uma licença.", "Todo projeto exige uma licença."),
                ("Each archive needs a checksum.", "Every archive requires a checksum."),
                ("N-42 precisa de rede?", "N-42 exige rede?")):
            self.assertTrue(c.read(right).ok, right)
            self.assertEqual(c.read(left).readings(), c.read(right).readings(), left)

    def test_queries_for_objects_and_witnesses(self):
        c = SemanticCompiler()
        for sentence, result in (
                ("De que o motor-7 precisa?", "? requires(motor-7, ?x)"),
                ("What does account-3 use?", "? uses(account-3, ?x)"),
                ("What does node-8 connect to?", "? connects_to(node-8, ?x)"),
                ("Em que o svc-8 roda?", "? runs_on(svc-8, ?x)"),
                ("Existe alguma máquina ativa?", "? ativa(?x), maquina(?x)")):
            self.assertEqual(c.read(sentence).readings(), [result], sentence)

    def test_negated_time_and_uncertain_constructions_abstain(self):
        c = SemanticCompiler()
        for text in ("X-1 é sempre crítico.", "Servidores nem sempre são rápidos.",
                     "Some devices are always active.", "Maria is always happy.",
                     "Existe alguma solução completa ou parcial?", "Cofres são sempre seguros?",
                     "Todo servidor deve ter licença.", "Do que o app-5 não depende?"):
            self.assertFalse(c.read(text).ok, text)
