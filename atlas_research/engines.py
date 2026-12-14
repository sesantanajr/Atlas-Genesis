"""Where research looks: public search without keys or tokens.

* **DuckDuckGo** (HTML endpoint) for the general web, and restricted to
  official documentation sites (``site:``) when the subject calls for it;
* **Microsoft Learn** search API for Microsoft products;
* **Wikipedia** search and plain-text extracts for concepts.

Each engine returns ``SearchResult`` items; failures are reported, never fatal.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import List, NamedTuple, Optional
from urllib.parse import parse_qs, quote, unquote, urlsplit

from .extract import extract_wiki_text
from .net import Fetcher

MICROSOFT_TERMS = {
    "intune", "azure", "entra", "microsoft", "windows", "office", "m365", "o365", "teams", "sharepoint",
    "onedrive", "exchange", "outlook", "defender", "powershell", "autopilot", "sccm", "configmgr", "bitlocker",
    "hyper-v", "hyperv", "gpo", "admx", "purview", "copilot", "excel", "powerpoint", "dynamics", "dotnet",
    ".net", "c#", "csharp", "vscode", "iis", "wsus", "winget", "msix", "registry", "kql", "sentinel", "aad",
}
MICROSOFT_PHRASES = ("active directory", "power bi", "power automate", "power apps", "visual studio",
                     "sql server", "group policy", "politica de grupo", "microsoft 365", "office 365")


class Unavailable(Exception):
    """The engine refused automated queries for now (rate limit, human check)."""


class SearchResult(NamedTuple):
    title: str
    url: str
    snippet: str
    engine: str


class _DDG(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.results: List[dict] = []
        self._cur: Optional[dict] = None
        self._field: Optional[str] = None
        self._ad = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class") or ""
        if tag == "div" and "result" in cls.split() or (tag == "div" and "results_links" in cls):
            self._ad = "result--ad" in cls
        if tag == "a" and "result__a" in cls and not self._ad:
            self._cur = {"href": a.get("href") or "", "title": "", "snippet": ""}
            self.results.append(self._cur)
            self._field = "title"
        elif tag in ("a", "div", "td") and "result__snippet" in cls and self._cur is not None:
            self._field = "snippet"

    def handle_endtag(self, tag):
        if tag in ("a", "div", "td"):
            self._field = None

    def handle_data(self, data):
        if self._cur is not None and self._field:
            self._cur[self._field] += data


def _ddg_target(href: str) -> Optional[str]:
    if href.startswith("//"):
        href = "https:" + href
    parts = urlsplit(href)
    if parts.netloc.endswith("duckduckgo.com"):
        if parts.path.startswith("/y.js"):        # advertisement
            return None
        target = parse_qs(parts.query).get("uddg", [None])[0]
        return target
    return href if parts.scheme in ("http", "https") else None


def duckduckgo(fetcher: Fetcher, query: str, lang: str = "pt-BR", limit: int = 8) -> List[SearchResult]:
    region = "br-pt" if lang == "pt-BR" else "us-en"
    resp = fetcher.get("https://html.duckduckgo.com/html/", data={"q": query, "kl": region})
    page = resp.text()
    if resp.status == 202 or "anomaly-modal" in page or "anomaly.js" in page:
        # DuckDuckGo asks for a human check: respect it and use the other sources.
        raise Unavailable("DuckDuckGo asked for a human check; skipping it for a while")
    parser = _DDG()
    parser.feed(page)
    out = []
    for r in parser.results:
        url = _ddg_target(r["href"])
        if not url:
            continue
        out.append(SearchResult(re.sub(r"\s+", " ", r["title"]).strip(), url,
                                re.sub(r"\s+", " ", r["snippet"]).strip()[:300], "duckduckgo"))
        if len(out) >= limit:
            break
    return out


def mslearn(fetcher: Fetcher, query: str, lang: str = "pt-BR", limit: int = 6) -> List[SearchResult]:
    locale = "pt-br" if lang == "pt-BR" else "en-us"
    resp = fetcher.get("https://learn.microsoft.com/api/search",
                       params={"search": query, "locale": locale, "$top": limit},
                       accept="application/json")
    data = resp.json()
    out = []
    for r in (data.get("results") or [])[:limit]:
        url = r.get("url") or ""
        if url.startswith("http"):
            out.append(SearchResult(str(r.get("title") or url), url, str(r.get("description") or "")[:300],
                                    "mslearn"))
    return out


def wikipedia_search(fetcher: Fetcher, query: str, lang: str = "pt-BR", limit: int = 3) -> List[SearchResult]:
    wl = "pt" if lang == "pt-BR" else "en"
    resp = fetcher.get(f"https://{wl}.wikipedia.org/w/api.php",
                       params={"action": "query", "list": "search", "srsearch": query, "srlimit": limit,
                               "format": "json", "utf8": 1}, accept="application/json")
    hits = ((resp.json().get("query") or {}).get("search") or [])[:limit]
    out = []
    for h in hits:
        title = h.get("title") or ""
        snippet = re.sub(r"<[^>]+>", "", h.get("snippet") or "")
        out.append(SearchResult(title, f"https://{wl}.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}",
                                snippet[:300], "wikipedia"))
    return out


def wikipedia_page(fetcher: Fetcher, url: str) -> dict:
    """A Wikipedia article as text blocks, through the API (no page scraping)."""
    parts = urlsplit(url)
    wl = parts.hostname.split(".", 1)[0] if parts.hostname else "pt"
    title = unquote(parts.path.rsplit("/", 1)[-1].replace("_", " "))
    resp = fetcher.get(f"https://{wl}.wikipedia.org/w/api.php",
                       params={"action": "query", "prop": "extracts|info", "explaintext": 1,
                               "exsectionformat": "wiki", "redirects": 1, "titles": title, "format": "json",
                               "inprop": "url", "utf8": 1}, accept="application/json")
    pages = ((resp.json().get("query") or {}).get("pages") or {})
    page = next(iter(pages.values()), {}) if pages else {}
    text = page.get("extract") or ""
    if not text:
        raise ValueError("empty article")
    doc = extract_wiki_text(text[:200_000], page.get("title") or title, page.get("fullurl") or url,
                            "pt-BR" if wl == "pt" else wl)
    return doc


def searxng(fetcher: Fetcher, query: str, lang: str = "pt-BR", limit: int = 8, *, base_url: str = "") -> List[SearchResult]:
    """A SearXNG instance the user runs or trusts (JSON output must be enabled)."""
    if not base_url:
        raise Unavailable("no SearXNG address configured")
    resp = fetcher.get(base_url.rstrip("/") + "/search",
                       params={"q": query, "format": "json", "language": "pt-BR" if lang == "pt-BR" else "en"},
                       accept="application/json")
    out = []
    for r in (resp.json().get("results") or [])[:limit]:
        url = r.get("url") or ""
        if url.startswith("http"):
            out.append(SearchResult(str(r.get("title") or url), url, str(r.get("content") or "")[:300], "searxng"))
    return out


def is_microsoft_topic(words) -> bool:
    words = list(words)
    joined = " ".join(words)
    return any(w in MICROSOFT_TERMS for w in words) or any(p in joined for p in MICROSOFT_PHRASES)


__all__ = ["SearchResult", "Unavailable", "duckduckgo", "mslearn", "wikipedia_search", "wikipedia_page",
           "searxng", "is_microsoft_topic", "MICROSOFT_TERMS"]
