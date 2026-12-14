"""Dialogue: talking to Atlas Genesis and giving it commands (``atlas_genesis.dialogue``).

Everything here runs on the cognitive core alone: no server, no network, no
operating-system action (actions are only described).
"""
import itertools
import pathlib
import tempfile
import unittest

from atlas_genesis import AtlasConfig, AtlasGenesis
from atlas_genesis.dialogue import Conversation, detect_lang
from atlas_genesis.dialogue import arith, commands
from atlas_genesis.dialogue.text import fold, scan_literals, skeleton


class TextTests(unittest.TestCase):
    def test_literals_and_skeleton(self):
        text = 'transforme "abc" em "ABC" e [1, [2, 3]] em -4'
        lits = scan_literals(text)
        self.assertEqual([lit.value for lit in lits], ["abc", "ABC", [1, [2, 3]], -4])
        self.assertEqual(skeleton(text, lits), "transforme § em § e § em §")

    def test_apostrophes_are_not_strings(self):
        self.assertEqual([lit.value for lit in scan_literals("what's [1, 2]")], [[1, 2]])

    def test_data_is_never_executed(self):
        # Only the plain string inside is data; the call is never evaluated.
        self.assertEqual([lit.value for lit in scan_literals("[__import__('os')]")], ["os"])

    def test_fold(self):
        self.assertEqual(fold("  Ação   ÚNICA "), "acao unica")


class ArithmeticTests(unittest.TestCase):
    def test_words_and_symbols(self):
        cases = {"2 + 3 * 4": 14, "15% de 240": 36, "10 dividido por 4": 2.5, "2 elevado a 10": 1024,
                 "raiz quadrada de 81": 9, "7 vezes 6": 42, "(1 + 2) x 3": 9, "five": None}
        for text, want in cases.items():
            self.assertEqual(arith.try_evaluate(fold(text)), want, text)

    def test_decimal_comma(self):
        self.assertEqual(arith.evaluate("2,5 x 4", decimal_comma=True), 10)
        self.assertEqual(arith.format_number(1234.5, True), "1234,5")
        self.assertEqual(arith.format_number(1234567, True), "1.234.567")

    def test_refuses_code_and_huge_powers(self):
        for text in ("__import__('os')", "9 ** 9 ** 9", "2 ** 100000", "abs.__class__"):
            with self.assertRaises(arith.NotArithmetic):
                arith.evaluate(text)


class CommandTests(unittest.TestCase):
    def test_known_targets(self):
        self.assertEqual(commands.parse("abra a calculadora", "pt-BR")["target"], "calc")
        self.assertEqual(commands.parse("open the notepad", "en")["target"], "notepad")
        folder = commands.parse("abra a pasta Downloads", "pt-BR")
        self.assertEqual((folder["kind"], folder["target"]), ("open_folder", "downloads"))

    def test_web_sites_need_confirmation(self):
        a = commands.parse("abra github.com", "pt-BR")
        self.assertEqual(a["kind"], "open_url")
        self.assertEqual(a["target"], "https://github.com")
        self.assertTrue(a["confirm"])

    def test_dangerous_commands_are_refused(self):
        for text in ("desligue o computador", "apague os arquivos", "abra o terminal",
                     "open powershell", "format the disk", "instale este programa"):
            self.assertEqual(commands.parse(text, "pt-BR")["kind"], "refused", text)

    def test_not_a_command(self):
        self.assertIsNone(commands.parse("o céu é azul", "pt-BR"))


class ConversationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(pathlib.Path(self.tmp.name) / "chat.db")
        self.atlas = AtlasGenesis(self.db, AtlasConfig(profile="test"))
        ticks = itertools.count(1_800_000_000)
        self.conv = Conversation(self.atlas, clock=lambda: float(next(ticks)))

    def tearDown(self):
        self.atlas.close()
        self.tmp.cleanup()

    def say(self, text, lang="pt-BR"):
        return self.conv.handle(text, lang)

    def test_learn_name_and_reuse_a_skill(self):
        r = self.say("transforme [1, 2, 3] em [3, 2, 1] e [4, 5] em [5, 4]")
        self.assertEqual(r["intent"]["name"], "teach")
        self.assertEqual(r["program"], "(reverse x0)")
        self.assertTrue(r["feedback"])
        r = self.say("chame isso de espelhar")
        self.assertEqual(r["intent"]["name"], "name_skill")
        r = self.say("espelhar [7, 8, 9]")
        self.assertEqual(r["intent"]["name"], "use_skill")
        self.assertIn("[9, 8, 7]", r["text"])
        # Skills persist in the memory file.
        self.atlas.close()
        self.atlas = AtlasGenesis(self.db, AtlasConfig(profile="test"))
        self.conv = Conversation(self.atlas)
        self.assertIn("[3, 2, 1]", self.say("espelhar [1, 2, 3]")["text"])
        self.assertIn("espelhar", self.say("meus comandos")["text"])

    def test_arrow_examples_and_apply(self):
        r = self.say('"abc" -> "ABC"; "oi" -> "OI"')
        self.assertEqual(r["program"], "(map &upper x0)")
        r = self.say('e para "atlas"?')
        self.assertEqual(r["intent"]["name"], "apply")
        self.assertIn("'ATLAS'", r["text"])

    def test_feedback_marks_the_episode(self):
        self.say("[1, 2] -> [2, 1]; [3, 4, 5] -> [5, 4, 3]")
        r = self.say("errado")
        self.assertEqual(r["intent"]["name"], "feedback")
        self.assertEqual(self.atlas.memory.stats()["episodes"], 1)
        self.assertEqual(self.say("certo")["intent"]["name"], "feedback")  # nothing left to judge
        self.assertIn("Não há", self.say("certo")["text"])

    def test_built_in_verbs(self):
        cases = {"ordene [5, 3, 9, 1]": "[1, 3, 5, 9]", "some [1, 2, 3]": "→ 6",
                 'maiúsculas "atlas"': "'ATLAS'", "o maior de [4, 8, 2]": "→ 8",
                 "dobre 21": "→ 42", "dobre [1, 2]": "[2, 4]"}
        for text, want in cases.items():
            r = self.say(text)
            self.assertEqual(r["intent"]["name"], "use_verb", text)
            self.assertIn(want, r["text"], text)

    def test_facts_update_without_overwriting(self):
        self.say("lembre que a reunião é às 15h")
        r = self.say("lembre que a reunião é às 16h")
        self.assertIn("Atualizei", r["text"])
        self.assertIn("16h", self.say("quando é a reunião?")["text"])
        rows = self.atlas.memory.ucs.facts("reuniao", "user.is")
        self.assertEqual(len(rows), 2)              # the old fact is kept, closed in time
        self.assertEqual(sum(r["valid_to"] is None for r in rows), 1)
        self.assertIn("Esqueci 1", self.say("esqueça a reunião")["text"])
        r = self.say("quando é a reunião?")      # about the user: answered locally, never researched
        self.assertEqual(r["intent"]["name"], "recall")
        self.assertIn("Não sei", r["text"])
        self.assertEqual(r["actions"], [])

    def test_secrets_are_not_stored(self):
        r = self.say("lembre que minha senha é 1234")
        self.assertIn("senhas", r["text"])
        self.assertEqual(self.atlas.memory.stats()["facts"], 0)

    def test_shortcuts_and_learned_phrases(self):
        r = self.say("quando eu disser bom dia, diga que horas são")
        self.assertEqual(r["intent"]["name"], "define_alias")
        r = self.say("bom dia")
        self.assertEqual(r["intent"]["name"], "time")
        self.assertEqual(r["intent"]["via_alias"], "bom dia")
        # A phrase it did not understand, then corrected: the pattern is learned.
        self.assertEqual(self.say("organiza pra mim [3, 1, 2]")["intent"]["name"], "unknown")
        r = self.say("quero dizer ordene [3, 1, 2]")
        self.assertEqual(r["intent"]["learned_phrase"], "organiza pra mim [3, 1, 2]")
        r = self.say("organiza pra mim [9, 4, 7]")
        self.assertIn("[4, 7, 9]", r["text"])
        self.assertEqual(self.say("quando eu disser x, diga x")["text"].split()[0], "Esse")

    def test_ambiguity_question_and_answer(self):
        r = self.say("[1, 2] -> [2, 1]")
        if not r["options"]:
            self.skipTest("this profile found no ambiguity")
        r = self.say(r["options"][0])
        self.assertEqual(r["intent"]["name"], "teach")
        self.assertEqual(r["intent"]["rule"], "resposta à pergunta de ambiguidade")

    def test_question_is_only_for_the_next_message(self):
        r = self.say("[1, 2] -> [2, 1]")
        self.say("quanto é 1 + 1")
        r = self.say("[5, 6]")
        self.assertEqual(r["intent"]["name"], "apply")

    def test_commands_become_actions_only(self):
        r = self.say("abra a calculadora")
        self.assertEqual(r["actions"][0]["kind"], "open_app")
        r = self.say("desligue o computador")
        self.assertEqual(r["actions"], [])
        self.assertEqual(r["intent"]["rule"], "pedido ao computador (recusado)")
        audit = [a["action"] for a in self.atlas.memory.audit_log(5)]
        self.assertIn("refused_command", audit)
        r = self.say("consolide")
        self.assertEqual(r["actions"][0]["kind"], "consolidate")

    def test_math_time_and_status(self):
        self.assertIn("= 36", self.say("quanto é 15% de 240?")["text"])
        self.assertEqual(self.say("que horas são?")["intent"]["name"], "time")
        self.assertIn("2027", self.say("que dia é hoje?")["text"])
        self.assertIn("Episódios", self.say("o que você aprendeu?")["text"])

    def test_english_and_language_detection(self):
        self.assertEqual(detect_lang("what is the time"), "en")
        self.assertEqual(detect_lang("o que você lembra"), "pt-BR")
        r = self.conv.handle("turn [1, 2] into [2, 1] and [3, 4, 5] into [5, 4, 3]")
        self.assertEqual(r["lang"], "en")
        self.assertIn("I found the rule", r["text"])
        self.assertEqual(r["intent"]["rule"], "examples: input → output")
        self.assertIn("Commands you taught me", self.conv.handle("call it flip") and
                      self.conv.handle("my commands", "en")["text"])

    def test_unknown_offers_suggestions_and_history_is_kept(self):
        r = self.say("blablabla qwerty")
        self.assertEqual(r["intent"]["name"], "unknown")
        self.assertTrue(r["suggestions"])
        hist = self.conv.history()
        self.assertEqual([m["role"] for m in hist], ["user", "atlas"])
        self.conv.clear_history()
        self.assertEqual(self.conv.history(), [])

    def test_empty_message(self):
        with self.assertRaises(ValueError):
            self.say("   ")


if __name__ == "__main__":
    unittest.main()
