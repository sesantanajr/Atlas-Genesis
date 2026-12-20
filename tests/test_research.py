"""Research on the host: reading pages, search engines, the network guard,
following links, consent, and the whole loop through the app's API.

No test here goes to the internet: engines, pages and the resolver are fakes.
"""
import http.client
import json
import pathlib
import socket
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from atlas_genesis import AtlasGenesis
from atlas_genesis.dialogue import Conversation
from atlas_research import engines as E
from atlas_research.extract import extract_html, extract_wiki_text
from atlas_research.net import Blocked, Fetcher, FetchError, check_url
from atlas_research.research import Researcher, ResearchHost, SearchResult

FIXTURE = pathlib.Path(__file__).with_name("fixtures") / "docs_page.html"
PAGE_URL = "https://docs.example.com/pt-br/painel/acesso/criar-politica"
HUB_URL = "https://docs.example.com/pt-br/painel/"


def page_doc():
    return extract_html(FIXTURE.read_text(encoding="utf-8"), PAGE_URL + "?utm=1")


def hub_doc():
    html = ("<html lang='pt-br'><head><title>Documentação do Painel Exemplo</title></head><body><main>"
            "<h1>Documentação do Painel Exemplo</h1><p>O Painel Exemplo gerencia dispositivos e políticas de "
            "acesso para empresas de todos os tamanhos, com relatórios e alertas.</p>"
            "<h2>Comece aqui</h2><ul>"
            f"<li><a href='{PAGE_URL}'>Criar uma política de acesso</a></li>"
            "<li><a href='/pt-br/painel/acesso/visao-geral'>Visão geral das políticas de acesso</a></li>"
            "<li><a href='/pt-br/painel/precos'>Preços</a></li>"
            "<li><a href='https://outro.example.org/politica-de-acesso'>Política de acesso em outro site</a></li>"
            "</ul></main></body></html>")
    return extract_html(html, HUB_URL)


class FakeResponse:
    def __init__(self, text, status=200):
        self.status = status
        self._text = text

    def text(self):
        return self._text

    def json(self):
        return json.loads(self._text)


class FakeFetcher:
    def __init__(self, text, status=200):
        self.resp = FakeResponse(text, status)
        self.calls = []

    def get(self, url, **kw):
        self.calls.append((url, kw))
        return self.resp


def public_resolver(host, port, *a):
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port))]


def private_resolver(host, port, *a):
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.168.0.10", port))]


class ExtractTests(unittest.TestCase):
    def test_reads_the_article_not_the_chrome(self):
        d = page_doc()
        self.assertEqual(d["url"], PAGE_URL)                         # canonical, tracking removed
        self.assertEqual(d["title"], "Criar uma política de acesso no Painel Exemplo")
        self.assertEqual(d["lang"], "pt-BR")
        self.assertIsNotNone(d["modified"])
        kinds = [b["kind"] for b in d["blocks"]]
        self.assertIn("steps", kinds)
        text = json.dumps(d["blocks"], ensure_ascii=False)
        self.assertNotIn("Outro artigo", text)                      # sidebar
        self.assertNotIn("direitos reservados", text)               # footer
        self.assertNotIn("window.track", text)                      # script
        steps = next(b for b in d["blocks"] if b["kind"] == "steps")["items"]
        self.assertEqual(len(steps), 6)
        self.assertEqual(steps[1], "Selecione Dispositivos > Acesso.")
        self.assertIn("Windows", steps[2])                          # the nested list stays with its step
        note = next(b for b in d["blocks"] if b["kind"] == "note")
        self.assertEqual(note["label"], "Importante")
        table = next(b for b in d["blocks"] if b["kind"] == "table")
        self.assertEqual(len(table["rows"]), 3)
        self.assertIn({"text": "Monitorar as políticas de acesso",
                       "url": "https://docs.example.com/pt-br/painel/acesso/monitorar-politicas"}, d["links"])

    def test_wiki_text(self):
        d = extract_wiki_text("Introdução sobre o tema.\n\n== História ==\nTexto da história.", "Tema",
                              "https://pt.wikipedia.org/wiki/Tema", "pt-BR")
        self.assertEqual([b["kind"] for b in d["blocks"]][:3], ["heading", "para", "heading"])


class EngineTests(unittest.TestCase):
    DDG = ("<div class='result results_links'><h2><a class='result__a' href='//duckduckgo.com/l/?uddg="
           "https%3A%2F%2Fdocs.example.com%2Fpt-br%2Fpainel%2Facesso%2Fcriar-politica&amp;rut=x'>Criar uma "
           "política</a></h2><a class='result__snippet'>Saiba como criar</a></div>"
           "<div class='result result--ad'><a class='result__a' href='https://duckduckgo.com/y.js?ad=1'>Anúncio</a></div>")

    def test_duckduckgo_results_and_ads(self):
        out = E.duckduckgo(FakeFetcher(self.DDG), "criar politica")
        self.assertEqual([(r.title, r.url) for r in out], [("Criar uma política", PAGE_URL)])
        self.assertEqual(out[0].snippet, "Saiba como criar")

    def test_duckduckgo_human_check_is_respected(self):
        with self.assertRaises(E.Unavailable):
            E.duckduckgo(FakeFetcher("<div class='anomaly-modal'></div>", status=202), "x")

    def test_microsoft_topic(self):
        self.assertTrue(E.is_microsoft_topic(["intune", "conformidade"]))
        self.assertFalse(E.is_microsoft_topic(["ceu", "azul"]))

    def test_searxng_needs_an_address(self):
        with self.assertRaises(E.Unavailable):
            E.searxng(FakeFetcher("{}"), "x")
        f = FakeFetcher(json.dumps({"results": [{"title": "T", "url": PAGE_URL, "content": "c"}]}))
        self.assertEqual(E.searxng(f, "x", base_url="https://busca.example.net")[0].url, PAGE_URL)


class NetworkGuardTests(unittest.TestCase):
    def test_only_public_web_addresses(self):
        for url in ("ftp://example.com/x", "file:///etc/passwd", "http://localhost/", "http://printer.local/",
                    "http://127.0.0.1/", "http://10.0.0.5/", "http://169.254.169.254/latest/", "http://[::1]/",
                    "http://[::ffff:127.0.0.1]/", "https://93.184.216.34:8443/", "http://0.0.0.0/"):
            with self.subTest(url=url), self.assertRaises(Blocked):
                check_url(url, public_resolver)
        check_url("https://93.184.216.34/page", public_resolver)
        check_url("https://docs.example.com/", public_resolver)

    def test_names_that_resolve_to_private_addresses(self):
        with self.assertRaises(Blocked):
            check_url("https://intranet.example.com/", private_resolver)

    def test_redirects_are_checked_again(self):
        f = Fetcher(resolver=private_resolver)
        handler = next(h for h in f._opener.handlers if type(h).__name__ == "_Redirects")
        with self.assertRaises(Blocked):
            handler.redirect_request(None, None, 302, "Found", {}, "https://intranet.example.com/admin")

    def test_unresolvable_name_is_a_fetch_error(self):
        def broken(*a):
            raise socket.gaierror("nope")
        with self.assertRaises(FetchError):
            check_url("https://nowhere.example.com/", broken)

    def test_robots_cache_decides(self):
        import urllib.robotparser
        f = Fetcher(resolver=public_resolver)
        parser = urllib.robotparser.RobotFileParser()
        parser.parse(["User-agent: *", "Disallow: /private/"])
        f._robots["https://docs.example.com"] = (time.monotonic(), parser)
        self.assertTrue(f.allowed("https://docs.example.com/pt-br/x"))
        self.assertFalse(f.allowed("https://docs.example.com/private/x"))


def fake_researcher(docs_by_url, results, calls=None):
    """A Researcher whose engines and reader are fakes."""
    calls = calls if calls is not None else []

    def engine(name):
        def run(fetcher, query, lang):
            calls.append((name, query))
            out = results.get(name)
            if isinstance(out, Exception):
                raise out
            return out or []
        return run

    def reader(r):
        if r.url not in docs_by_url:
            raise FetchError("HTTP 404")
        return docs_by_url[r.url]

    return Researcher(fetcher=object(), engines={n: engine(n) for n in ("duckduckgo", "mslearn", "wikipedia")},
                      reader=reader, time_budget=20)


REQUEST = {"question": "como criar uma política de acesso no painel exemplo?",
           "query": "como criar uma política de acesso no painel exemplo",
           "keywords": "criar politica acesso painel exemplo", "intent": "howto", "lang": "pt-BR", "topic": "t"}


class ResearcherTests(unittest.TestCase):
    def setUp(self):
        E_ = __import__("atlas_research.research", fromlist=["_COOLDOWN"])
        E_._COOLDOWN.clear()

    def test_plan_prefers_official_microsoft_docs(self):
        r = Researcher(fetcher=object(), engines={"duckduckgo": None, "mslearn": None, "wikipedia": None})
        plan = r.plan({"query": "intune politica de conformidade", "keywords": "intune politica conformidade",
                       "intent": "howto"})
        self.assertEqual(plan[0][0], "mslearn")
        self.assertIn(("duckduckgo", "site:learn.microsoft.com intune politica de conformidade"), plan)
        self.assertIn("mslearn", [e for e, _ in plan])
        self.assertNotIn("wikipedia", [e for e, _ in plan])
        plan = r.plan({"query": "o que é criptografia", "keywords": "criptografia", "intent": "what"})
        self.assertIn("wikipedia", [e for e, _ in plan])
        self.assertEqual(r.plan({"query": "x y", "intent": "what"}, {"duckduckgo": False, "wikipedia": False}), [])

    def test_follows_the_link_that_answers(self):
        hub, page = hub_doc(), page_doc()
        calls = []
        r = fake_researcher({HUB_URL: hub, PAGE_URL: page},
                            {"duckduckgo": [SearchResult("Documentação do Painel Exemplo", HUB_URL, "", "duckduckgo")]},
                            calls)
        docs, trace = r.run(REQUEST)
        self.assertEqual([d["url"] for d in docs], [HUB_URL, PAGE_URL])
        self.assertEqual(trace["followed"][0], PAGE_URL)                  # the procedure, not the price page
        self.assertNotIn("https://outro.example.org/politica-de-acesso", trace["followed"])   # other, unofficial site
        self.assertEqual(trace["pages"][0]["status"], "ok")

    def test_human_check_pauses_the_engine(self):
        calls = []
        r = fake_researcher({}, {"duckduckgo": E.Unavailable("human check")}, calls)
        _, trace = r.run(REQUEST)
        _, trace2 = r.run(REQUEST)
        self.assertEqual(sum(1 for n, _ in calls if n == "duckduckgo"), 1)    # asked once, then paused
        self.assertEqual(trace2["engines"][0]["error"], "paused")

    def test_pages_given_by_the_user_are_read_directly(self):
        r = fake_researcher({PAGE_URL: page_doc()}, {})
        docs, trace = r.run(dict(REQUEST, urls=[PAGE_URL]))
        self.assertEqual([d["url"] for d in docs], [PAGE_URL])
        self.assertFalse(trace["queries"])
        self.assertEqual(trace["pages"][0]["engine"], "direct")
        with AtlasGenesis(":memory:") as atlas:
            conv = Conversation(atlas)
            lesson = conv.study([dict(docs[0], engine="user")], REQUEST)["lesson"]
            self.assertFalse(lesson["taught"])
            self.assertEqual(lesson["sources"][0]["url"], PAGE_URL)


class HostTests(unittest.TestCase):
    def wait(self, host, rid):
        for _ in range(200):
            snap = host.snapshot(rid)
            if snap["state"] in ("done", "error"):
                return snap
            time.sleep(0.02)
        self.fail("research did not finish")

    def test_settings_are_validated_and_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "research.json"
            host = ResearchHost(path)
            self.assertEqual(host.mode(), "ask")
            host.update({"internet": "allow", "max_pages": 50, "engines": {"wikipedia": False, "nope": True}})
            self.assertEqual(ResearchHost(path).settings()["max_pages"], 8)
            self.assertEqual(ResearchHost(path).mode(), "allow")
            self.assertFalse(ResearchHost(path).settings()["engines"]["wikipedia"])
            with self.assertRaises(ValueError):
                host.update({"internet": "always"})
            with self.assertRaises(ValueError):
                host.update({"searxng_url": "http://192.168.0.2"})

    def test_study_and_failure_paths(self):
        class Job:
            def __init__(self, result):
                self.result, self.state, self.error = result, "done", None

            def wait(self, timeout=None):
                return True
        studied, failed = [], []
        r = fake_researcher({PAGE_URL: page_doc()},
                            {"duckduckgo": [SearchResult("Criar", PAGE_URL, "", "duckduckgo")]})
        host = ResearchHost(None, r, study=lambda d, req, tr: (studied.append(d), Job({"ok": 1}))[1],
                            failed=lambda req, err: (failed.append(err), Job({"ok": 0}))[1])
        snap = self.wait(host, host.start(dict(REQUEST)))
        self.assertEqual((snap["state"], snap["result"]), ("done", {"ok": 1}))
        self.assertEqual(len(studied[0]), 1)
        offline = fake_researcher({}, {"duckduckgo": FetchError("offline"), "mslearn": FetchError("offline"),
                                       "wikipedia": FetchError("offline")})
        host2 = ResearchHost(None, offline, study=lambda *a: self.fail("nothing to study"),
                             failed=lambda req, err: (failed.append(err), Job({"ok": 0}))[1])
        snap = self.wait(host2, host2.start(dict(REQUEST, intent="what")))
        self.assertEqual(snap["result"], {"ok": 0})
        self.assertIn("offline", failed[-1])


class ConversationResearchTests(unittest.TestCase):
    def setUp(self):
        self.atlas = AtlasGenesis(":memory:")
        self.addCleanup(self.atlas.close)

    def conv(self, internet=None):
        c = Conversation(self.atlas)
        c.internet = internet
        return c

    def test_question_becomes_research_then_a_lesson(self):
        c = self.conv("ask")
        r = c.handle("pesquise sobre o painel exemplo e me ensine como criar uma política de acesso.")
        self.assertEqual(r["intent"]["name"], "research")
        action = r["actions"][0]
        self.assertEqual((action["kind"], action["intent"]), ("research", "howto"))
        out = self.conv("ask").study([page_doc()], action, {"queries": [], "engines": [], "pages": []})
        self.assertEqual(out["intent"]["name"], "lesson")
        self.assertEqual(len(out["lesson"]["steps"]), 6)
        self.assertEqual(self.conv().history()[-1]["intent"]["name"], "lesson")   # kept in the history
        again = self.conv("ask").handle("como criar uma política de acesso no painel exemplo?")
        self.assertEqual(again["intent"]["name"], "research")
        self.assertEqual(c.kb.stats()["passages"], 0)
        self.assertNotIn("lesson", c.history()[-3])

    def test_learning_from_a_wrong_step(self):
        c = self.conv("ask")
        action = c.handle("como criar uma política de acesso no painel exemplo?")["actions"][0]
        self.conv("ask").study([page_doc()], action, {})
        c = self.conv("ask")
        r = c.handle("está errado")
        self.assertEqual(r["intent"]["name"], "lesson_error")
        self.assertIn("Um passo está errado", r["options"])
        self.assertIn("Qual passo", c.handle("Um passo está errado")["text"])
        r = c.handle("passo 2: Selecione Dispositivos > Políticas")
        self.assertIn("Passo 2 corrigido", r["text"])
        again = c.study([page_doc()], action, {})
        self.assertTrue(again["lesson"]["steps"][1]["fixed"])
        self.assertIn("Passo 2 corrigido", self.conv().handle("o que você aprendeu com os erros?")["text"])

    def test_outdated_triggers_fresh_research_and_helpful_is_remembered(self):
        action = self.conv("ask").handle("como criar uma política de acesso no painel exemplo?")["actions"][0]
        self.conv("ask").study([page_doc()], action, {})
        r = self.conv("ask").handle("isso está desatualizado")
        self.assertEqual(r["intent"]["name"], "research")
        self.assertTrue(r["actions"][0]["fresh"])
        action = self.conv("ask").handle("como criar uma política de acesso no painel exemplo?")["actions"][0]
        self.assertTrue(action["fresh"])                    # stale knowledge is researched again
        self.conv("ask").study([page_doc()], action, {})
        self.assertIn("ajudou", self.conv("ask").handle("ajudou")["text"])

    def test_internet_off_answers_from_memory_or_queues(self):
        r = self.conv("deny").handle("o que é criptografia homomórfica?")
        self.assertEqual(r["intent"]["name"], "research_failed")
        self.assertEqual(r["actions"], [])
        self.assertEqual(len(self.conv().kb.queue()), 1)

    def test_failed_research_answers_with_what_it_knows(self):
        r = self.conv().research_failed({"question": "o que é x?", "query": "o que é x", "lang": "pt-BR"},
                                        "FetchError: offline")
        self.assertEqual(r["intent"]["name"], "research_failed")
        self.assertIn("offline", r["text"])

    def test_teaching_a_correction_and_rephrasing(self):
        action = self.conv("ask").handle("como criar uma política de acesso no painel exemplo?")["actions"][0]
        self.conv("ask").study([page_doc()], action, {})
        c = self.conv("ask")
        r = c.handle("correção: no Painel Exemplo a política fica em Segurança > Acesso")
        self.assertEqual(r["intent"]["name"], "lesson")
        self.assertTrue(r["lesson"]["taught"])
        c.handle("está errado")
        r = c.handle("era outro assunto")
        self.assertIn("Como você perguntaria", r["text"])
        r = c.handle("criar regra de bloqueio no painel exemplo")
        self.assertEqual(r["intent"]["name"], "research")
        self.assertEqual(r["actions"][0]["query"], "criar regra de bloqueio no painel exemplo")


class ApiTests(unittest.TestCase):
    """The whole loop through the app: consent, background research, lesson, feedback."""

    @classmethod
    def setUpClass(cls):
        from atlas_desktop.actions import HostActions
        from atlas_lab.server import LabApp
        cls.tmp = tempfile.TemporaryDirectory()
        cls.researcher = fake_researcher({PAGE_URL: page_doc()},
                                         {"duckduckgo": [SearchResult("Criar", PAGE_URL, "", "duckduckgo")]})
        cls.app = LabApp(str(pathlib.Path(cls.tmp.name) / "lab.db"), "test", autopilot=False,
                         host_actions=HostActions(opener=lambda *a: None), researcher=cls.researcher)
        cls.port = cls.app.start("127.0.0.1", 0, background=True)

    @classmethod
    def tearDownClass(cls):
        cls.app.stop()
        cls.tmp.cleanup()

    def api(self, method, path, body=None, status=200):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
        try:
            raw = json.dumps(body).encode() if body is not None else None
            headers = {"X-Atlas-Lab": "1", **({"Content-Type": "application/json"} if raw else {})}
            conn.request(method, path, body=raw, headers=headers)
            resp = conn.getresponse()
            payload = json.loads(resp.read())
            self.assertEqual(resp.status, status, payload)
            return payload
        finally:
            conn.close()

    def chat(self, message):
        job = self.api("POST", "/api/chat", {"message": message, "lang": "pt-BR"})["job"]
        while job["state"] in ("queued", "running"):
            time.sleep(0.03)
            job = self.api("GET", f"/api/jobs/{job['id']}")["job"]
        self.assertEqual(job["state"], "done", job.get("error"))
        return job["result"]

    def follow(self, rid):
        for _ in range(300):
            snap = self.api("GET", f"/api/research/{rid}")
            if snap["state"] in ("done", "error"):
                return snap
            time.sleep(0.03)
        self.fail("research did not finish")

    def test_1_consent_research_lesson_feedback(self):
        r = self.chat("como criar uma política de acesso no painel exemplo?")
        action = r["actions"][0]
        self.assertEqual((action["kind"], action["status"]), ("research", "consent"))
        started = self.api("POST", "/api/research/start", {"token": action["token"]})
        rid = started["research"][0]["id"]
        self.api("GET", f"/api/research/{rid}?thread=1111111111111111", status=404)
        snap = self.follow(rid)
        self.assertEqual(snap["state"], "done", snap.get("error"))
        lesson = snap["result"]
        self.assertEqual(lesson["intent"]["name"], "lesson")
        self.assertEqual(lesson["lesson"]["sources"][0]["url"], PAGE_URL)
        self.api("POST", "/api/research/start", {"token": action["token"]}, status=404)   # one use only
        self.assertEqual(self.chat("ajudou")["intent"]["name"], "lesson_feedback")
        k = self.api("GET", "/api/knowledge")
        self.assertEqual((k["stats"]["documents"], k["stats"]["helpful"]), (0, 1))
        self.assertEqual(k["sources"][0]["domain"], "docs.example.com")
        audit = json.dumps(self.api("GET", "/api/audit?limit=200"))
        self.assertIn("consent", audit)

    def test_2_decline_and_settings(self):
        # A definition alone is answered locally when the reference edition is present.
        r = self.chat("pesquise o que é criptografia de disco?")
        token = r["actions"][0]["token"]
        job = self.api("POST", "/api/research/decline", {"token": token, "lang": "pt-BR"})["job"]
        self.assertIn(job["state"], ("queued", "running", "done"))
        self.api("POST", "/api/research/settings", {"internet": "nope"}, status=400)
        self.assertEqual(self.api("POST", "/api/research/settings", {"internet": "deny"})["internet"], "deny")
        r = self.chat("pesquise o que é criptografia de disco?")
        self.assertEqual(r["actions"], [])
        self.api("POST", "/api/research/settings", {"internet": "allow"})
        r = self.chat("pesquise o que é criptografia de disco?")
        self.assertEqual(r["actions"][0]["status"], "running")
        self.follow(r["actions"][0]["research_id"])
        self.api("POST", "/api/research/settings", {"internet": "ask"})
        self.api("GET", "/api/research/0123456789ab", status=404)


    def test_3_consent_is_bound_to_its_chat(self):
        for path in ("start", "decline"):
            token = self.chat("pesquise o que é um cache de disco?")["actions"][0]["token"]
            self.api("POST", f"/api/research/{path}", {"token": token, "thread": "aaaaaaaaaaaaaaaa"},
                     status=404)
            self.api("POST", f"/api/research/{path}", {"token": token}, status=404)

    def test_4_plan_with_multiple_questions_and_revocation(self):
        message = ("Investigar: como criar uma política de acesso no painel exemplo? | "
                   "O que é uma política de acesso no painel exemplo?")
        actions = self.chat(message)["actions"]
        self.assertEqual([a["status"] for a in actions], ["consent", "consent"])
        self.assertEqual(actions[0]["token"], actions[1]["token"])
        started = self.api("POST", "/api/research/start", {"token": actions[0]["token"]})
        results = [self.follow(r["id"]) for r in started["research"]]
        self.assertEqual([s["state"] for s in results], ["done", "done"])
        self.assertIn(PAGE_URL, results[0]["result"]["review"])
        self.assertNotIn("review", self.api("GET", "/api/chat/history")["messages"][-2])
        held = self.chat(message)["actions"][0]["token"]
        self.api("POST", "/api/research/settings", {"internet": "deny"})
        try:
            self.api("POST", "/api/research/start", {"token": held, "always": True}, status=403)
            self.assertEqual(self.api("GET", "/api/research/settings")["internet"], "deny")
        finally:
            self.api("POST", "/api/research/settings", {"internet": "ask"})


if __name__ == "__main__":
    unittest.main()
