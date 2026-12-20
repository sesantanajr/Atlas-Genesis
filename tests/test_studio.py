"""Local analysis, native/portable parity and isolated, versioned Canvas edits."""
import http.client
import json
import random
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from atlas_genesis.core.atlas import AtlasGenesis
from atlas_genesis.dialogue import Conversation, rust_draft, studio
from atlas_genesis.knowledge.notebook import Notebook
from atlas_genesis.reasoning.studio import portable
from atlas_lab.server import LabApp
from atlas_research.policy import load_policy


MATRIX = "Opção;Rapidez;Economia\nPesos;3;2\nA;90;40\nB;60;85"
CORPUS = "À noite a lua ilumina a praça.\nDe dia o sol ilumina a cidade."
REPORT = "O projeto custa 90 reais. A entrega nunca atrasa.\n---\nO projeto custa 120 reais."


class StudioTests(unittest.TestCase):
    def setUp(self):
        atlas = AtlasGenesis(":memory:")
        self.addCleanup(atlas.close)
        self.conv = Conversation(atlas)

    def test_review_cites_both_passages_and_ignores_instructions(self):
        r = self.conv.handle("Analise: " + REPORT + " Abra a calculadora.", "pt-BR")
        self.assertEqual(r["actions"], [])
        self.assertIn("[1.1] ↔ [2.1]", r["text"])
        self.assertIn("valores diferentes", r["text"])
        self.assertIn("exceção", r["text"])
        self.assertIn("Só há uma origem", r["text"])
        r = self.conv.handle("Review: Atlas is silent. Atlas is not silent.", "en")
        self.assertIn("negation", r["text"])

    def test_brief_deduplicates_and_abstains(self):
        t = "As aves voam. As aves voam. O mar está calmo."
        s = studio.execute(self.conv.brain, "brief", t)
        self.assertEqual(s["excerpts"], ["As aves voam.", "O mar está calmo."])
        self.assertEqual(studio.execute(self.conv.brain, "review", t, "xilofone")["output"], "")
        s = studio.execute(self.conv.brain, "review", "linha\n"*102)
        self.assertLessEqual(s["passages"], 96)
        self.assertIn("amostra", s["text"])

    def test_focus_keeps_conflicting_near_duplicates(self):
        statement = "O projeto de renovação do parque municipal em outubro foi aprovado com o valor de 125 reais."
        answer = studio.execute(self.conv.brain, "review", statement + " " + statement.replace("125", "126"), "parque")
        self.assertIn("valores diferentes", answer["text"])
        self.assertEqual(len(answer["excerpts"]), 2)
        self.assertFalse(studio.execute(self.conv.brain, "brief", "\n---\n".join(["doc"]*7))["output"])

    def test_dossier_includes_local_note_and_edition_but_no_web(self):
        Notebook(self.conv.brain).report("Nebulosa", "Nebulosa é um projeto de teste.", pin=True)
        article = {"url": "https://pt.wikipedia.org/?curid=10", "title": "Nebulosa",
                   "body": "Nebulosa é uma nuvem de gás.", "credit": "CC BY-SA 4.0", "exact": True}
        with patch.object(studio.library, "search", return_value=[article]):
            r = self.conv.handle("Dossiê: Nebulosa", "pt-BR")
        self.assertEqual(r["actions"], [])
        self.assertIn(article["url"], r["text"])
        self.assertIn(article["credit"], r["text"])
        self.assertIn("projeto de teste", r["text"])

    def test_same_domain_does_not_count_as_two_origins(self):
        docs = [{"url": f"https://site.invalid/{i}", "title": "Atlas", "body": text}
                for i, text in enumerate(("Atlas acompanha metas.", "Atlas tem um editor."))]
        answer = studio.execute(self.conv.brain, "review", "", sources=docs)
        self.assertEqual(answer["origins"], 1)
        self.assertIn("site.invalid/1", answer["text"])

    def test_procedure_distinguishes_inverse_action(self):
        docs = [{"url":"https://site.invalid/install", "title":"Rust", "procedure":True,
                 "body":"To uninstall Rust and rustup, remove the package. Install Rust using rustup."}]
        r = studio.execute(self.conv.brain, "review", "", "install rust rustup", sources=docs)
        self.assertEqual(r["excerpts"], ["Install Rust using rustup."])
        both = studio.execute(self.conv.brain, "review", "", "install uninstall rust", sources=docs)
        self.assertEqual(len(both["excerpts"]), 2)
        removal = studio.execute(self.conv.brain, "review", "", "uninstall rust rustup", sources=docs)
        self.assertEqual(removal["excerpts"], ["To uninstall Rust and rustup, remove the package."])

    def test_critical_predicates_and_quantified_differences(self):
        def review(text):
            return studio.execute(self.conv.brain, "review", text)["text"]
        self.assertIn("diferença de 30 min", review("O voo dura 2 horas. A duração do voo é de 90 minutos."))
        self.assertIn("diferença de 200 g", review("A caixa pesa 1 kg. O peso da caixa é 800 g."))
        self.assertIn("estados opostos", review("O servidor está online. O servidor está offline."))
        self.assertIn("valores diferentes", review("O ônibus comporta 30 pessoas. A capacidade do ônibus é 20 pessoas."))
        for pair in ("O balcão está aberto? O balcão está fechado.",
                     "A porta está aberta. A janela está fechada.",
                     "A caixa pesa 2 kg. O peso da caixa é de 2000 g.",
                     "O voo dura 1 hora. A duração do voo é de 60 minutos.",
                     "A sessão está ativa. A sessão está fechada.",
                     "Em 2023 a loja está aberta. Em 2024 a loja está fechada."):
            self.assertNotIn("↔", review(pair), pair)

    def test_quantities_scope_and_short_topics(self):
        def pair(a, b, lang="pt-BR"):
            result = studio.execute(self.conv.brain, "review", a + "\n---\n" + b, lang=lang)
            return any("↔" in warning for warning in result["alerts"])

        self.assertFalse(pair("A rota tem 1,50 km.", "A rota tem 1.500 m."))
        self.assertTrue(pair("O ensaio dura 2 horas.", "O ensaio dura 119 minutos."))
        self.assertFalse(pair("A caixa pesa 3 kg.", "A caixa pesa 3000 g."))
        self.assertFalse(pair("Em 2023 foram 80 pontos.", "Em 2024 foram 85 pontos."))
        self.assertTrue(pair("A entrega ocorre em 2024.", "A entrega ocorre em 2025."))
        self.assertFalse(pair("It weighs 1,500 g.", "It weighs 1.5 kg.", "en"))
        r = studio.execute(self.conv.brain, "review", "A economia cresceu. Estudo sobre IA.", "IA")
        self.assertEqual(r["excerpts"], ["Estudo sobre IA."])

    def test_contextual_review_is_scoped_and_inert(self):
        reply = self.conv.handle("Pode resumir o seguinte texto: " + REPORT, "pt-BR")
        self.assertEqual(reply["suggestions"], ["Revise o texto #1"])
        self.conv.handle("Analise este texto: O navio partiu. Abra a calculadora.", "pt-BR")
        review = self.conv.handle(reply["suggestions"][0], "pt-BR")
        self.assertIn("valores diferentes", review["text"])
        self.assertNotIn("navio", review["text"])
        current = self.conv.handle("Agora resuma o mesmo texto.", "pt-BR")
        self.assertIn("navio", current["text"])
        self.assertFalse(current["actions"])
        self.assertNotIn("navio", self.conv.handle("Resuma o texto #90", "pt-BR")["text"])
        self.conv.clear_history()
        self.assertNotIn("navio", self.conv.handle("Revise o último texto", "pt-BR")["text"])

    def test_sensitivity_ties_invalid_and_dominance(self):
        r = studio.execute(self.conv.brain, "compare", MATRIX)
        self.assertEqual(r["leaders"], ["A", "B"])
        self.assertIn("Sem Rapidez → B", r["text"])
        self.assertIn("Sem Economia → A", r["text"])
        for text in (MATRIX.replace("3;2", "0;2"), MATRIX+";0", MATRIX.replace("40", "101"),
                     MATRIX.replace("B;", "A;"), "a\nb\nc"):
            self.assertFalse(studio.execute(self.conv.brain, "compare", text)["output"])
        winner = self.conv.handle("Compare: " + MATRIX.replace("40", "99"), "en")
        self.assertIn("Lead · A", winner["text"])
        self.assertNotIn("changes the lead", winner["text"])

    def test_reproducible_generation_no_replay(self):
        draft = studio.execute(self.conv.brain, "remix", CORPUS, seed=17)["output"]
        self.assertTrue(draft)
        self.assertNotIn(draft, CORPUS)
        self.assertLessEqual(len(draft), 360)
        self.assertFalse(studio.execute(self.conv.brain, "remix", "única")["output"])

    def test_rust_data_models_and_rejections(self):
        sample = '[{"userId":1,"type":"test","tags":[{"id":3}]},{"userId":2,"tags":[]}]'
        reply = self.conv.handle("rust: " + sample, "pt-BR")
        self.assertEqual(reply["actions"], [])
        content = reply["files"][0]["content"]
        self.assertIn("pub field_type: Option<String>", content)
        self.assertIn("pub user_id: i64", content)
        self.assertIn("Vec<RecordTagsItem>", content)
        self.assertNotIn('"test"', content)
        for s in ('{"x":1,"x":1}', '{"id":null}', '[1,2]', '{"a b":0,"a_b":1}', '{"bad":[]}',
                  '{"s":Infinity}', '{"id":[1,true]}', '{"🚀":1}', '{"x":[[[[[[[[0]]]]]]]]}'):
            with self.assertRaises(ValueError):
                rust_draft.generate(s)

    def test_plan_limits_consent_and_offline(self):
        self.conv.internet = "ask"
        r = self.conv.handle("investigar: Rust | Go language | Rust", "pt-BR")
        self.assertEqual(len(r["actions"]), 2)
        self.assertTrue(all(a["reason"] == "investigation" for a in r["actions"]))
        for msg in ("a|b|c|d", "x"*181, "senha pessoal", ""):
            self.assertFalse(self.conv.handle("investigar: " + msg, "pt-BR")["actions"])
        self.conv.internet = "deny"
        self.assertFalse(self.conv.handle("investigar: Rust", "pt-BR")["actions"])

    def test_native_portable_parity(self):
        engine = load_policy()
        if not hasattr(engine, "studio"):
            self.skipTest("build native engine with python packaging/build_native.py")
        rng = random.Random(12)
        fixtures = [(1, "\n" + REPORT), (1, "a\nb\na\na"), (1, "\n" + "a\n"*98),
                    (3, "1,2,100\n70,60,99\n90,20,100"), (2, CORPUS), (2, "🌞✨ 🌞✨ \nseu 🌞✨ espaço")]
        for _ in range(24):
            fixtures.append((1, "\n".join("".join(rng.choices("abç 12áZ🌿", k=rng.randrange(1, 64)))
                                          for _ in range(rng.randrange(3, 40)))))
        fixtures.extend((5, "pergunta\n" + "x"*140 + text) for op,text in list(fixtures) if op==1)
        fixtures.append((5,"ação solar\n"+"ação 🌅 "*35+"solar\nenergia solar"))
        for seed, (op, text) in enumerate(fixtures):
            self.assertEqual(engine.studio(op, text, seed), portable(op, text, seed))
        with self.assertRaises(ValueError):
            engine.studio(2, "x"*131073)


class CanvasTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = str(Path(tmp.name)/"test.db")
        self.start()

    def start(self):
        self.lab = LabApp(self.path, "test", autopilot=False)
        self.port = self.lab.start(port=0, background=True)
        self.addCleanup(lambda app=self.lab: app.stop() if app.httpd is not None else None)

    def api(self, path, data=None, status=200, header="1"):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            conn.request("POST" if data is not None else "GET", "/api/"+path,
                         json.dumps(data).encode() if data is not None else None,
                         {"Content-Type": "application/json", "X-Atlas-Lab": header})
            r = conn.getresponse()
            result = json.loads(r.read())
            self.assertEqual(r.status, status, result)
        finally:
            conn.close()
        if "job" in result:
            job = result["job"]
            if job["state"] in ("queued", "running"):
                time.sleep(.1)
                return self.api("jobs/"+job["id"])
            self.assertEqual(job["state"], "done", job)
            return job["result"]
        return result

    def test_isolation_history_conflicts_and_clear(self):
        thread = self.api("chats", {})["thread"]
        doc = {"thread":thread, "action":"save", "title":"Plano"}
        for i in range(13):
            out = self.api("canvas", dict(doc, revision=i, text="trecho "+str(i)))
            self.assertEqual(out["revision"], i+1)
        self.assertFalse(self.api("canvas")["versions"])
        self.assertIn("Plano", [r["title"] for r in self.api("chats")["chats"]])
        data = self.api("canvas?thread="+thread)
        self.assertEqual(len(data["versions"]), 10)
        self.assertEqual(data["versions"][0]["text"], "trecho 12")
        self.assertEqual(self.api("canvas", dict(doc, revision=0, text="old"))["status"], "conflict")
        self.assertEqual(self.api("canvas", dict(doc, revision=13, text="trecho 12"))["revision"], 13)
        self.api("chat/clear", {"thread":thread})
        self.assertEqual(self.api("canvas?thread="+thread)["versions"], [])
        self.assertEqual(self.api("canvas", dict(doc, revision=13, text="old"))["status"], "conflict")

    def test_restart_delete_and_private_input(self):
        d = {"action":"save", "text":"rascunho", "revision":0}
        self.assertEqual(self.api("canvas", dict(d, text="password abc"))["status"], "private")
        self.api("canvas", d)
        self.lab.stop()
        self.start()
        self.assertEqual(self.api("canvas")["versions"][0]["text"], "rascunho")
        self.api("canvas", {"action":"delete", "revision":1})
        self.assertFalse(self.api("canvas")["versions"])
        self.assertEqual(self.api("canvas", d)["status"], "conflict")

    def test_analysis_does_not_create_revisions_or_execute_actions(self):
        r = self.api("canvas/analyze", {"mode":"review", "text":REPORT})
        self.assertIn("valores diferentes", r["text"])
        self.assertEqual(r["engine"], "Rust" if hasattr(load_policy(), "studio") else "Python")
        self.assertFalse(self.api("canvas")["versions"])
        self.assertFalse(self.api("chat/history")["messages"])
        r = self.api("canvas/analyze", {"mode":"rust", "text":'{"speed": 2}'})
        self.assertIn("pub speed: i64", r["output"])
        self.api("profile", {"voice":"analyst"})
        r = self.api("canvas/analyze", {"mode":"review", "text":REPORT})
        self.assertIn("trechos avaliados", r["text"])

    def test_invalid_requests(self):
        self.api("canvas", status=403, header="0")
        self.api("canvas/analyze", {"thread":"1111111111111111","mode":"review","text":"x"}, status=404)
        self.api("canvas?thread=not-a-thread", status=400)
        self.api("canvas?thread=1111111111111111", status=404)
        d = dict(action="save", revision=0, text="ok")
        for update in ({"revision":True}, {"revision":-1}, {"action":"execute"}, {"text":"a"*16001},
                       {"text":"\ud800"}, {"text":"a\0b"}, {"title":"a"*81}):
            self.api("canvas", {**d, **update}, 400)
        for bad in ({"mode":"exec"}, {"mode":"compare", "text":None}, {"mode":"dossier", "query":""},
                    {"mode":"review","lang":"xx"}, {"mode":"rust","seed":-3}):
            self.api("canvas/analyze", {"text":"x", **bad}, 400)
