"""Real requests, document routing, artifact boundaries and per-chat adaptation."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from atlas_genesis import AtlasGenesis
from atlas_genesis.dialogue import Conversation, workshop
from atlas_genesis.knowledge import analyze
from atlas_research.extract import extract_html


ASK = "crie um script de manutenção do windows 11.\nEsse script deve ser de remediação do intune."
OFF_TOPIC = "Instalar o cliente de acesso seguro global para Windows"
ARTICLE = "A fotossíntese transforma energia luminosa em energia química. As plantas usam pigmentos para captar luz."


def page(url, title, text):
    return {"url": url, "title": title, "lang": "pt-BR", "engine": "mslearn",
            "blocks": [{"kind": "para", "text": text}]}


class WorkshopTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = str(Path(self.tmp.name) / "personal.db")
        self.atlas = AtlasGenesis(self.path)
        self.addCleanup(lambda: self.atlas.close())
        self.chat = Conversation(self.atlas)
        self.chat.internet = "ask"

    def send(self, text):
        return self.chat.handle(text, "pt-BR")

    def test_original_request_and_search_button(self):
        for prompt in (ASK, "pesquise sobre " + ASK, "Create a Windows 11 maintenance script for Intune."):
            r = self.send(prompt)
            self.assertEqual(r["intent"]["name"], "draft")
            self.assertEqual([f["name"] for f in r["files"]], ["Detect-Windows11.ps1", "Remediate-Windows11.ps1"])
            self.assertEqual([a["kind"] for a in r["actions"]], ["research"])
            request = r["actions"][0]
            self.assertNotIn("crie", request["query"])
            self.assertTrue(all(u.startswith("https://learn.microsoft.com/") for u in request["urls"]))
            detect, repair = [f["content"] for f in r["files"]]
            self.assertIn("exit 1", detect)
            self.assertNotIn("-RestoreHealth", detect)
            self.assertIn("-RestoreHealth -NoRestart", repair)
            self.assertNotIn("Restart-Computer", detect + repair)
        self.assertIn("-ScanHealth", self.send("Use a varredura completa")["files"][0]["content"])

    def test_denied_network_and_no_guess_for_unrelated_repairs(self):
        self.chat.internet = "deny"
        self.assertEqual(self.send(ASK)["actions"], [])
        for prompt in ("Crie um script de remediação do Intune para corrigir o WiFi do Windows 11.",
                       "Crie um script de manutenção para limpeza de arquivos do Windows 11 no Intune",
                       "Crie um programa em Rust para uma calculadora"):
            r = self.send(prompt)
            self.assertFalse(r.get("files"))
            self.assertEqual(r["intent"]["name"], "clarify")
            self.assertFalse(r["actions"])

    def test_off_topic_article_cannot_confirm_or_change_files(self):
        draft = self.send(ASK)
        req = draft["actions"][0]
        body = "Intune exit 1 UTF-8. Download e cliente para Windows 11. RAW_CANNOT_PERSIST"
        res = self.chat.study([page("https://learn.microsoft.com/en-us/global-access", OFF_TOPIC, body)], req)
        self.assertFalse(any(g["matched"] for g in res["guides"]))
        self.assertNotIn("files", res)
        self.assertNotIn("RAW_CANNOT_PERSIST", json.dumps(self.chat.history()))
        self.assertEqual(self.chat.history()[-2]["files"], draft["files"])
        self.assertFalse(self.chat.research_failed(req, "timeout")["guides"][0]["matched"])

    def test_reference_checks_require_exact_origin_and_content(self):
        req = self.send(ASK)["actions"][0]
        url, other = req["urls"]
        docs = [page(url, "Remediations", "Scripts must use UTF-8. Detection returns exit 1."),
                page(other, "DISM", "-CheckHealth and -RestoreHealth")]
        self.assertEqual([r["matched"] for r in self.chat.study(docs, req)["guides"]], [True, False])
        docs[1]["blocks"].append({"kind": "steps", "items": ["Use -NoRestart"]})
        self.assertTrue(all(g["matched"] for g in self.chat.study(docs, req)["guides"]))
        self.assertTrue(self.chat.brain.routes(req["topic"]))

    def test_retrieval_rejects_terms_scattered_across_an_unrelated_page(self):
        req = self.chat._research_action(analyze("remediação Intune Windows"), "pt-BR")
        wrong = page("https://learn.microsoft.com/public", OFF_TOPIC, "Intune configura o cliente de acesso global no Windows 11.")
        wrong["blocks"].append({"kind": "para", "text": "Para outras tarefas de manutenção veja a remediação."})
        self.assertEqual(self.chat.study([wrong], req)["intent"]["name"], "research_none")
        right = page("https://learn.microsoft.com/intune", "Remediação Intune no Windows",
                     "A remediação no Intune usa dois scripts para detectar e corrigir problemas do Windows.")
        r = self.chat.study([wrong, right], req)
        self.assertIn("Intune", r["lesson"]["title"])
        self.assertNotIn(OFF_TOPIC, r["text"])

    def test_html_edit_escaping_and_explicit_preferences(self):
        r = self.send('Crie uma página HTML chamada "<img src=x>" com tema escuro e formulário offline')
        html = r["files"][0]["content"]
        self.assertNotIn("<img src=x>", html)
        self.assertIn("&lt;img src=x&gt;", html)
        self.assertIn("form-action 'none'", html)
        self.assertIn("disabled", html)
        self.assertFalse(r["actions"])
        updated = self.send("Mude a cor para verde offline")["files"][0]["content"]
        self.assertIn("#64efbe", updated)
        self.assertIn("&lt;img", updated)
        self.send("Salve este estilo")
        self.atlas.close()
        self.atlas = AtlasGenesis(self.path)
        self.chat = Conversation(self.atlas)
        self.chat.clear_history()
        new = self.send("Crie uma página HTML offline")["files"][0]["content"]
        self.assertIn("#64efbe", new)
        self.assertNotIn("&lt;img", new)
        self.assertNotIn("<form>", new)
        self.send("esqueça o estilo")
        self.assertNotIn("#64efbe", self.send("crie um site offline")["files"][0]["content"])

    def test_offline_study_and_cited_html(self):
        row = {"title": "Fotossíntese", "body": ARTICLE, "id": 2, "url": "https://pt.wikipedia.org/?curid=2",
               "credit": "Wikipédia", "exact": True}
        with patch.object(workshop.offline, "find", return_value=[row]):
            r = self.send("Faça um plano de estudo sobre fotossíntese em 5 dias offline")
            self.assertIn("Dia 5", r["text"])
            self.assertIn("Respostas", r["text"])
            self.assertIn("CC BY-SA", r["files"][0]["content"])
            self.assertFalse(r["actions"])
            self.assertNotIn("Dia 6", r["text"])
            html = self.send("Crie uma página HTML sobre fotossíntese offline")["files"][0]["content"]
            self.assertIn("energia luminosa", html)
            self.assertIn("creativecommons.org", html)
            self.assertNotIn("files", self.send("Faça um plano de estudos sobre Física em 80 dias"))

    def test_live_study_file_not_rehydrated(self):
        request = self.send("Pesquise e faça um plano de estudos sobre fotossíntese em 5 dias")["actions"][0]
        self.assertEqual(request["query"], "fotossintese")
        result = self.chat.study([page("https://example.org/plantas", "Fotossíntese", ARTICLE)], request)
        self.assertIn("Dia 5", result["files"][0]["content"])
        self.assertNotIn("energia luminosa", json.dumps(self.chat.history(), ensure_ascii=False))
        self.assertNotIn("files", self.chat.history()[-1])

    def test_converter_options_and_no_user_text_in_programs(self):
        r = self.send("Crie um programa Python para converter CSV em JSON separado por ponto e vírgula sem duplicadas")
        script = r["files"][0]["content"]
        self.assertIn("delimiter=';'", script)
        self.assertIn("sort_keys=True", script)
        self.assertIn('open("x"', script)
        self.assertIn("DictWriter", self.send("Crie um conversor JSON para CSV em Python")["files"][0]["content"])
        self.assertIn("NoClobber", self.send("Crie um script PowerShell de inventário do Windows em CSV")["files"][0]["content"])
        for language, filename in (("Python", "words.py"), ("JavaScript", "words.js")):
            f = self.send("Crie um código " + language + " para contar palavras MARCADOR_123")["files"][0]
            self.assertEqual(f["name"], filename)
            self.assertNotIn("MARCADOR_123", f["content"])

    def test_css_reference_layout_does_not_hide_main(self):
        markup = '<div class="reference-layout"><main><p>Flexbox flex-wrap enables wrapping.</p></main></div>'
        items = extract_html(markup, "https://example.org/")["blocks"]
        self.assertIn("flex-wrap", items[0]["text"])
