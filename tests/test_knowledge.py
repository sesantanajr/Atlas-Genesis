"""The knowledge base: reading, choosing, teaching and learning from errors.

Everything here is offline: documents are given already parsed, as the host
(``atlas_research``) would hand them over.
"""
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from atlas_genesis import AtlasGenesis
from atlas_genesis.knowledge import KnowledgeBase, analyze, build_passages, compose, lesson_text
from atlas_genesis.knowledge.textproc import expand, fold, stem, topic_key
from atlas_genesis.memory.store import Memory

DAY = 86400.0
NOW = 1_800_000_000.0


def howto_doc(url="https://docs.example.com/pt-br/painel/criar-politica", domain=None, modified=NOW - 30 * DAY,
              title="Criar uma política de acesso no Painel Exemplo"):
    return {
        "url": url, "title": title, "lang": "pt-BR", "engine": "test", "modified": modified,
        **({"domain": domain} if domain else {}),
        "blocks": [
            {"kind": "heading", "level": 1, "text": title},
            {"kind": "para", "text": "As políticas de acesso definem quais dispositivos podem usar os recursos da "
                                     "organização. Este artigo mostra como criar uma política de acesso e atribuí-la."},
            {"kind": "heading", "level": 2, "text": "Pré-requisitos"},
            {"kind": "list", "items": ["Uma assinatura ativa do Painel Exemplo com o plano Empresarial.",
                                       "Uma conta com a função de administrador de políticas."]},
            {"kind": "heading", "level": 2, "text": "Criar a política"},
            {"kind": "steps", "items": ["Entre no Centro de administração do Painel Exemplo.",
                                        "Selecione Dispositivos > Acesso.",
                                        "Escolha Criar política e selecione a plataforma.",
                                        "Na guia Básico, informe um nome para a política.",
                                        "Na guia Atribuições, selecione os grupos e escolha Criar."]},
            {"kind": "note", "label": "Importante", "text": "Uma política nova leva até oito horas para ser "
                                                            "avaliada em todos os dispositivos."},
            {"kind": "heading", "level": 2, "text": "Comentários"},
            {"kind": "para", "text": "Esta página foi útil? Envie seus comentários sobre o produto."},
        ],
    }


def other_doc():
    return {
        "url": "https://wiki.example.org/wiki/Criptografia", "title": "Criptografia de disco", "lang": "pt-BR",
        "engine": "test", "modified": NOW - 400 * DAY,
        "blocks": [
            {"kind": "heading", "level": 1, "text": "Criptografia de disco"},
            {"kind": "para", "text": "A criptografia de disco protege os dados de um computador transformando-os "
                                     "em um formato que só pode ser lido com a chave correta."},
            {"kind": "para", "text": "Ela é usada em notebooks para reduzir o risco quando o aparelho é perdido."},
        ],
    }


class TextTests(unittest.TestCase):
    def test_fold_stem_and_glossary(self):
        self.assertEqual(fold("Política de Conformidade"), "politica de conformidade")
        self.assertEqual(stem("politicas"), stem("politica"))
        expanded = dict(expand(["conformidade"]))
        self.assertIn(stem("compliance"), expanded)            # pt -> en glossary
        self.assertLess(expanded[stem("compliance")], expanded[stem("conformidade")])

    def test_topic_key_ignores_request_words_and_order(self):
        a = topic_key("pesquise como configurar uma política de conformidade no intune")
        b = topic_key("intune: política de conformidade, como configurar?")
        self.assertEqual(a, b)

    def test_analyze_intents(self):
        q = analyze("pesquise sobre intune e me ensine como configurar uma politica de conformidade.")
        self.assertEqual(q["intent"], "howto")
        self.assertIn("conformidade", q["keywords"])
        self.assertNotIn("pesquise", q["query"])
        self.assertEqual(analyze("o que é BitLocker?")["intent"], "what")
        self.assertEqual(analyze("por que o céu é azul?")["intent"], "why")
        self.assertEqual(analyze("how do I create a compliance policy in Intune?", "en")["intent"], "howto")
        self.assertEqual(analyze("BitLocker vs VeraCrypt")["intent"], "compare")


class KnowledgeBaseTests(unittest.TestCase):
    def setUp(self):
        self.now = NOW
        self.atlas = AtlasGenesis(":memory:")
        self.addCleanup(self.atlas.close)
        self.kb = KnowledgeBase(self.atlas.memory, clock=lambda: self.now)
        self.q = analyze("como criar uma política de acesso no painel exemplo?")
        self.assertEqual(self.kb.add_document(howto_doc(), topic=self.q["topic"])["status"], "new")
        self.kb.add_document(other_doc(), topic="criptografia")

    def lesson(self, analysis=None, origin="research", **kw):
        analysis = analysis or self.q
        res = compose(self.kb, analysis, origin=origin, **kw)
        self.assertIsNotNone(res)
        lid = self.kb.record_lesson(analysis["question"], analysis["topic"], "pt-BR", origin, res["confidence"],
                                    res["used"], res["lesson"])
        return lid, res

    def test_passages_drop_noise_and_keep_steps(self):
        passages = build_passages(howto_doc()["blocks"], "Criar uma política")
        kinds = [p["kind"] for p in passages]
        self.assertIn("steps", kinds)
        self.assertFalse(any("comentários" in (p["heading"] or "").lower() for p in passages))

    def test_same_document_is_not_duplicated(self):
        self.assertEqual(self.kb.add_document(howto_doc())["status"], "same")
        changed = howto_doc()
        changed["blocks"].insert(2, {"kind": "para", "text": "Um parágrafo novo explica como as políticas são "
                                                             "avaliadas a cada oito horas."})
        self.assertEqual(self.kb.add_document(changed)["status"], "updated")
        self.assertEqual(self.kb.stats()["documents"], 2)

    def test_lesson_has_steps_sources_and_honest_confidence(self):
        lid, res = self.lesson()
        lesson = res["lesson"]
        self.assertEqual(lesson["intent"], "howto")
        self.assertEqual(len(lesson["steps"]), 5)
        self.assertEqual(lesson["steps"][0]["source"], 1)
        self.assertEqual(lesson["sources"][0]["url"], howto_doc()["url"])
        self.assertTrue(lesson["prerequisites"])
        self.assertTrue(any(n["label"] == "Importante" for n in lesson["notes"]))
        self.assertLessEqual(res["confidence"], 0.9)          # never more without the user's confirmation
        text = lesson_text(lesson)
        self.assertIn("Passo a passo", text)
        self.assertIn("[1]", text)

    def test_unknown_subject_composes_nothing(self):
        self.assertIsNone(compose(self.kb, analyze("como trocar o óleo de um trator?"), origin="memory"))

    def test_helpful_feedback_raises_trust_and_updates_the_ranker_once(self):
        lid, _ = self.lesson()
        before = self.kb.trust("docs.example.com")
        fb = self.kb.feedback(lid, True)
        self.assertGreater(self.kb.trust("docs.example.com"), before)
        self.assertTrue(fb["ranker"])
        self.assertEqual(self.kb.ranker()["updates"], 1)
        self.assertTrue(self.kb.feedback(lid, True)["repeated"])
        self.assertEqual(self.kb.ranker()["updates"], 1)
        _, res = self.lesson(origin="memory")
        self.assertGreater(res["confidence"], 0.0)
        self.assertLessEqual(res["confidence"], 0.95)

    def test_wrong_then_step_correction_fixes_the_procedure(self):
        lid, _ = self.lesson()
        out = self.kb.report_error(lid, "wrong")
        self.assertIsNone(out["research"])
        res = compose(self.kb, self.q, origin="memory")
        self.assertTrue(res is None or not res["lesson"]["steps"])        # the rejected steps are not used
        step = self.kb.report_error(lid, "step", "2: Selecione Dispositivos > Políticas de acesso")
        self.assertEqual(step["error_id"], out["error_id"])               # the reason refines the same error
        self.assertEqual(len(self.kb.errors()), 1)
        _, res = self.lesson(origin="memory")
        fixed = res["lesson"]["steps"][1]
        self.assertTrue(fixed["fixed"])
        self.assertEqual(fixed["text"], "Selecione Dispositivos > Políticas de acesso")
        with self.assertRaises(ValueError):
            self.kb.report_error(lid, "step", "sem número")

    def test_outdated_marks_stale_and_asks_for_fresh_research(self):
        lid, _ = self.lesson()
        out = self.kb.report_error(lid, "outdated")
        self.assertEqual(out["research"], {"fresh": True, "exclude_domains": []})
        res = compose(self.kb, self.q, origin="memory")
        self.assertTrue(res is None or res["lesson"]["stale"])

    def test_unreliable_source_loses_trust_and_is_excluded(self):
        lid, _ = self.lesson()
        before = self.kb.trust("docs.example.com")
        out = self.kb.report_error(lid, "source")
        self.assertEqual(out["research"]["exclude_domains"], ["docs.example.com"])
        self.assertLess(self.kb.trust("docs.example.com"), before - 0.1)

    def test_user_correction_becomes_the_most_trusted_source(self):
        lid, _ = self.lesson()
        self.kb.report_error(lid, "correction", "No Painel Exemplo a política fica em Segurança > Acesso.")
        _, res = self.lesson(origin="memory")
        self.assertTrue(res["lesson"]["taught"])
        self.assertIn("Segurança > Acesso", res["lesson"]["taught"][0]["text"])
        self.assertGreaterEqual(res["confidence"], 0.75)
        self.assertEqual(self.kb.stats()["corrections"], 1)

    def test_other_subject_blocks_documents_only_for_that_question(self):
        lid, _ = self.lesson()
        self.kb.report_error(lid, "topic")
        self.assertIsNone(compose(self.kb, self.q, origin="memory"))
        other = analyze("quais são os pré-requisitos do painel exemplo para políticas?")
        self.assertIsNotNone(compose(self.kb, other, origin="memory"))

    def test_rephrase_queue_and_stats(self):
        self.kb.learn_rephrase("como faço aquilo do painel?", "criar política de acesso no Painel Exemplo")
        self.assertEqual(self.kb.rephrase("como faço aquilo do painel"), "criar política de acesso no Painel Exemplo")
        a = self.kb.enqueue("o que é criptografia homomórfica?", "pt-BR", "offline")
        self.assertEqual(self.kb.enqueue("criptografia homomórfica: o que é", "pt-BR", "offline"), a)
        self.assertEqual(len(self.kb.queue()), 1)
        self.kb.queue_done(topic_key("o que é criptografia homomórfica?"))
        self.assertEqual(self.kb.queue(), [])
        lid, _ = self.lesson()
        self.kb.feedback(lid, True)
        s = self.kb.stats()
        self.assertEqual((s["helpful"], s["helpful_rate_recent"]), (1, 1.0))

    def test_about_lists_documents_read(self):
        docs = self.kb.about("painel exemplo")
        self.assertEqual([d["url"] for d in docs], [howto_doc()["url"]])
        self.assertEqual(self.kb.forget_topic("painel exemplo"), 1)
        self.assertEqual(self.kb.about("painel exemplo"), [])


class ReadOnlyTests(unittest.TestCase):
    def test_read_only_memory_is_never_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(pathlib.Path(tmp) / "m.db")
            m = Memory(path)
            kb = KnowledgeBase(m)
            kb.add_document(howto_doc())
            m.close()
            ro = Memory(path, readonly=True)
            try:
                view = KnowledgeBase(ro)
                self.assertEqual(view.stats()["documents"], 1)
                self.assertEqual(len(view.sources()), 1)
            finally:
                ro.close()


if __name__ == "__main__":
    unittest.main()
