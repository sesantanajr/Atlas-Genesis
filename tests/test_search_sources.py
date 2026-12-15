"""Deterministic tests for independent public search providers."""
import gzip
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from email.message import Message

from atlas_research import engines as E
from atlas_research.net import Fetcher, FetchError
from atlas_research.research import Researcher, ResearchHost, _COOLDOWN


class JsonFetcher:
    def __init__(self, *responses):
        self.responses = iter(responses)
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        data = next(self.responses)
        if isinstance(data, Exception):
            raise data
        return type("Response", (), {"json": lambda self: data})()


class SourcesTest(unittest.TestCase):
    def setUp(self):
        E._stack_cache.clear()
        E._stack_pause = 0
        _COOLDOWN.clear()

    def test_stack_search_canonical_and_cache(self):
        f = JsonFetcher({"items": [{"title": "A &amp; B", "question_id": 123,
                                   "tags": ["intune"], "link": "https://evil.example/"}]})
        result = E.stackexchange(f, "intune", site="serverfault")
        self.assertEqual(result[0].url, "https://serverfault.com/questions/123")
        self.assertEqual(result[0].title, "A & B")
        self.assertEqual(f.calls[0][1]["params"]["site"], "serverfault")
        self.assertEqual(E.stackexchange(f, "intune", site="serverfault"), result)
        self.assertEqual(len(f.calls), 1)

    def test_shared_backoff(self):
        f = JsonFetcher({"items": [], "backoff": 900})
        E.stackexchange(f, "test")
        with self.assertRaises(E.Unavailable):
            E.stackexchange(f, "other", site="superuser")
        self.assertEqual(len(f.calls), 1)

    def test_github_api_filters_external_addresses(self):
        f = JsonFetcher({"items": [
            {"title": "Issue", "html_url": "https://github.com/a/b/issues/42", "body": "details"},
            {"title": "Fake", "html_url": "https://github.com.evil.test/a/b/issues/42"},
            {"title": "PR", "html_url": "https://github.com/a/b/pull/42"}]})
        result = E.github_issues(f, "powershell")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].engine, "github")
        self.assertIn("is:issue", f.calls[0][1]["params"]["q"])
        self.assertIsNone(E.github_issue_path("https://github.com/../b/issues/42"))

    def test_github_rate_limit(self):
        with self.assertRaises(E.Unavailable):
            E.github_issues(JsonFetcher(FetchError("HTTP 429")), "powershell")

    def test_community_read_via_api(self):
        f = JsonFetcher({"items": [{"title": "A", "body": "<p>" + "question details " * 30 + "</p>"}]},
                        {"items": [{"body": "<p>" + "answer details " * 30 + "</p>"}]})
        doc = Researcher(fetcher=f).read(E.SearchResult("A", "https://serverfault.com/questions/1", "", "serverfault"))
        self.assertEqual(doc["engine"], "serverfault")
        self.assertEqual(len(f.calls), 2)
        self.assertIn("unverified", str(doc["blocks"]))
        self.assertTrue(doc["digest"])

    def test_technical_plan_respects_disabled_providers(self):
        r = Researcher(fetcher=object())
        plan = r.plan({"query": "Intune Conditional Access", "keywords": "intune conditional access"})
        names = [name for name, _ in plan]
        self.assertEqual(names[0], "mslearn")
        self.assertIn("serverfault", names)
        self.assertIn("github", names)
        self.assertLess(names.index("github"), names.index("duckduckgo"))
        disabled = dict.fromkeys(E.STACK_SITES, False)
        disabled["github"] = False
        self.assertFalse(set([n for n, _ in r.plan({"query": "Intune"}, disabled)]) &
                         (set(E.STACK_SITES) | {"github"}))
        self.assertNotIn("github", [n for n, _ in r.plan({"query": "receita de bolo"})])

    def test_old_always_allow_does_not_authorize_new_sites(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "research.json"
            p.write_text(json.dumps({"internet": "allow", "engines": {"duckduckgo": True}}))
            self.assertFalse(ResearchHost(p).settings()["engines"]["github"])
            self.assertTrue(ResearchHost().settings()["engines"]["github"])

    def test_diverse_domains(self):
        def ddg(*args):
            return [E.SearchResult("Intune", f"https://learn.microsoft.com/{i}", "", "duckduckgo") for i in range(6)]
        def ms(*args):
            return [E.SearchResult("Intune", "https://learn.microsoft.com/a", "", "mslearn")]
        def sf(*args):
            return [E.SearchResult("Intune", "https://serverfault.com/questions/1", "", "serverfault")]
        def gh(*args):
            return [E.SearchResult("Intune", "https://github.com/a/b/issues/1", "", "github")]
        def read(r):
            return {"title": r.title, "url": r.url, "domain": r.url.split("/")[2], "blocks": []}
        r = Researcher(fetcher=object(), engines={"duckduckgo": ddg, "mslearn": ms, "serverfault": sf, "github": gh},
                       reader=read, follow_links=0, max_pages=4)
        docs, trace = r.run({"query": "Intune"})
        self.assertEqual(len(docs), 4)
        self.assertEqual(len({d["domain"] for d in docs}), 3)

    def test_gzip_with_bounded_decompression(self):
        class Reply(io.BytesIO):
            status = 200
            def geturl(self):
                return "https://example.com/"
        f = Fetcher(max_bytes=100, min_interval=0,
                    resolver=lambda *a: [(None, None, None, None, ("93.184.216.34", 443))])
        def reply(value):
            out = Reply(gzip.compress(value))
            out.headers = Message()
            out.headers["Content-Type"] = "application/json"
            out.headers["Content-Encoding"] = "gzip"
            return out
        with patch.object(f._opener, "open", return_value=reply(b'{"ok":true}')):
            self.assertTrue(f.get("https://example.com/").json()["ok"])
        with patch.object(f._opener, "open", return_value=reply(b"x" * 500)):
            with self.assertRaises(FetchError):
                f.get("https://example.com/")


if __name__ == "__main__":
    unittest.main()
