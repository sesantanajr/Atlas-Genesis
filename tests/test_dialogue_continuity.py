import unittest

from atlas_genesis.core.atlas import AtlasGenesis, AtlasConfig
from atlas_genesis.dialogue.agent import Conversation
from atlas_genesis.cir.semantic import SemanticCompiler
from atlas_genesis.cir.requests import Scope, interpret
from atlas_genesis.dialogue.text import fold


class DialogueContinuity(unittest.TestCase):
    def setUp(self):
        self.a = AtlasGenesis(config=AtlasConfig(profile="test"))
        self.addCleanup(self.a.close)

    def say(self, text):
        return Conversation(self.a).handle(text, "pt-BR")

    def test_attribute(self):
        self.say("Lembre que a reunião é às 15h")
        reply = self.say("Quem cancelou a reunião?")
        self.assertIn("cancelamento", reply["text"])
        self.assertNotIn("15h", reply["text"])
        self.assertIn("15h", self.say("Quando é a reunião?")["text"])

    def test_focus_and_proof(self):
        self.say("lógica: srv-db1 é um servidor de produção.")
        self.say("lógica: Todos os servidores de produção exigem backup diário.")
        answer = self.say("lógica: srv-db1 exige backup diário?")
        self.say("Quanto é 2+2?")
        explanation = self.say("Por quê?")["text"]
        self.assertIn("4", explanation)
        self.assertNotIn("backup", explanation)
        proof = Conversation(self.a).explain_answer(answer["answer_id"], "pt-BR")
        self.assertIn("backup", proof["text"])
        self.assertEqual(self.say("Vamos retomar de onde paramos?")["actions"], [])

    def test_delayed_result_has_no_focus(self):
        a = self.say("Pesquise sobre armazenamento em nuvem")
        action = a["actions"][0]
        self.say("Quanto é 11+3?")
        reply = Conversation(self.a).research_failed(action, "offline")
        self.assertTrue(reply["delayed"])
        self.assertEqual(reply["in_reply_to"], a["answer_id"])
        self.assertIn("14", self.say("Por quê?")["text"])

    def test_reading_is_pure(self):
        sql = self.a.memory.ucs.db.total_changes
        cmd = "Monitore a turma verde até 19h. Avise se ficar duas horas sem sincronizar. Não altere."
        r = interpret(cmd, fold(cmd), "pt-BR", Scope(), "main")
        self.assertEqual((r.entity, r.seconds, r.deadline), ("turma verde", 7200, "19h"))
        self.assertTrue(r.negated)
        self.assertEqual(self.a.memory.ucs.db.total_changes, sql)

    def test_universal(self):
        compiler = SemanticCompiler()
        for subject in ("servidor de produção", "notebook portátil"):
            results = [compiler.read(f"{q} {subject} é crítico.") for q in ("Todo", "Qualquer", "Cada")]
            self.assertTrue(all(r.ok for r in results))
            self.assertEqual(len({str(r.readings()) for r in results}), 1)
        self.assertFalse(compiler.read("Qualquer servidor não é crítico.").ok)

    def test_passive_reverses_arguments_and_preserves_polarity(self):
        compiler = SemanticCompiler()
        for direct, passive in (("Ana protege x-4.", "x-4 é protegido por Ana."),
                                ("Bob does not manage k-2.", "k-2 is not managed by Bob."),
                                ("Ana não usa x-4.", "x-4 não é usado por Ana.")):
            self.assertTrue(compiler.read(direct).ok)
            self.assertEqual(compiler.read(direct).readings(), compiler.read(passive).readings())

    def test_second_domain_and_style(self):
        self.say("Inglês: ontem = yesterday")
        self.say("Praticar inglês")
        self.assertFalse(self.say("Resposta: tomorrow")["correct"])
        self.say("Inglês: cedo = early")
        self.say("Quanto é 13+4?")
        self.assertEqual(self.say("Retome inglês")["question"], "ontem")
        self.assertTrue(self.say("Resposta: yesterday")["correct"])
        self.say("Me chame de Lia")
        self.assertIn("Lia", self.say("Olá")["text"])
        for voice in ("direct", "grumpy", "playful", "teacher"):
            for level in ("auto", "expert", "beginner"):
                for style in ("auto", "steps", "short"):
                    self.a.memory.put("atlas.profile", dict(voice=voice, level=level, format=style))
                    out = self.say("Quanto é 15+20?")
                    self.assertIn("15+20 = 35", out["text"])
                    self.assertEqual(out["actions"], [])

    def test_scope_separates_skills_and_personal_facts(self):
        from atlas_lab.service import op_new_chat
        self.say("Lembre que a oficina é às 18h")
        self.say("[1, 2, 3] -> [3, 2, 1]; [5, 6] -> [6, 5]")
        self.say("Chame isso de giro")
        thread = op_new_chat(self.a, None)["thread"]
        other = Conversation(self.a, thread=thread)
        self.assertEqual(other.skill_list(), [])
        self.assertEqual(other._facts(), [])
        self.assertFalse(other.explain_answer(2, "pt-BR").get("proof"))

    def test_local_approval_is_bound_and_consumed(self):
        from atlas_lab.service import ChatHost
        host = ChatHost(scope=Scope())
        original = {"kind": "open_url", "target": "https://example.invalid", "thread": "main"}
        first = host.hold(original)
        original["target"] = "https://other.invalid"
        self.assertEqual(host.take(first, "main")["target"], "https://example.invalid")
        self.assertIsNone(host.take(first, "main"))
        self.assertIsNone(host.take(host.hold(original), "another"))
        pending = host.hold(original)
        host.device = "other"
        self.assertIsNone(host.take(pending))

    def test_feedback_does_not_cross_an_unrelated_turn(self):
        taught = self.say("[2,1] -> [1,2]; [4,3] -> [3,4]")
        self.say("Quanto é 6+8?")
        self.assertIn("Não há", self.say("errado")["text"])
        self.assertIsNone(self.a.memory.episode(taught["details"]["episode_id"])["correct"])
        self.say("Lembre que a reunião é às 15h")
        for message in ("Quem organizou a reunião?", "Onde é a reunião?"):
            self.assertNotIn("15h", self.say(message)["text"])
