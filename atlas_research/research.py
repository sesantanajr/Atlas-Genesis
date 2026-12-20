"""Research: from a request to parsed documents, and the host that runs it.

``Researcher.run`` plans the searches (official documentation first when the
subject calls for it), ranks and de-duplicates the results, reads the best
pages in parallel and returns them as documents for the knowledge base, with
a trace of everything it did. It never decides what is true: the knowledge
base and the user's feedback do.

``ResearchHost`` runs research in the background (never on the thread that
owns the memory), asks the user before the first search unless allowed,
reports progress, and hands the documents to the cognitive worker.
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import threading
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple
from urllib.parse import urlsplit, urlunsplit

from atlas_genesis.knowledge.base import domain_of, is_official
from atlas_genesis.knowledge.textproc import GENERIC, expand, fold, stem, terms

from .engines import (TECH_TERMS, community_page, github_issues, stackexchange, SearchResult, Unavailable, duckduckgo, is_microsoft_topic, mslearn, searxng, wikipedia_page,
                      wikipedia_search)
from .extract import extract_html
from .net import Blocked, FetchError, Fetcher
from . import discovery

UNREADABLE = ("youtube.com", "youtu.be", "facebook.com", "instagram.com", "tiktok.com", "x.com", "twitter.com",
              "pinterest.com", "linkedin.com", "reddit.com", "quora.com", "threads.net", "vimeo.com",
              "slideshare.net", "scribd.com")
SKIP_EXT = re.compile(r"\.(pdf|docx?|xlsx?|pptx?|zip|7z|rar|exe|msi|iso|png|jpe?g|gif|webp|svg|mp4|mp3|avi)$", re.I)
TRACKING = re.compile(r"^(utm_\w+|fbclid|gclid|msclkid|ref|ocid)$", re.I)
ACTION = re.compile(r"\b(criar|crie|configur\w*|adicion\w*|defin\w*|implant\w*|gerenc\w*|instal\w*|ativ\w*|"
                    r"habilit\w*|create|configur\w*|add|set up|setup|deploy\w*|manag\w*|install\w*|enabl\w*)\b")
MODES = ("ask", "allow", "deny")
COMMUNITY_ENGINES = ("stackoverflow", "serverfault", "superuser", "github")
DEFAULT_SETTINGS = {"internet": "ask", "recycle": False, "max_pages": 4, "follow_links": 2, "searxng_url": "",
                    "engines": {"duckduckgo": True, "mslearn": True, "wikipedia": True, "searxng": False,
                                "reference":True, **dict.fromkeys(discovery.PUBLIC_ENGINES,True),
                                **dict.fromkeys(COMMUNITY_ENGINES, True)}}
COOLDOWN_SECONDS = 600.0
_COOLDOWN: Dict[str, float] = {}       # engine -> monotonic time until which it is skipped


def _normal_url(url: str) -> str:
    p = urlsplit(url)
    query = "&".join(kv for kv in p.query.split("&") if kv and not TRACKING.match(kv.split("=", 1)[0]))
    path = p.path.rstrip("/") or "/"
    return urlunsplit((p.scheme.lower(), (p.hostname or "").lower(), path, query, ""))


def _unreadable(domain: str) -> bool:
    return any(domain == d or domain.endswith("." + d) for d in UNREADABLE)


class Researcher:
    def __init__(self, fetcher: Optional[Fetcher] = None, *, max_pages: int = 4, time_budget: float = 40.0,
                 engines: Optional[Dict[str, Callable]] = None, reader: Optional[Callable] = None,
                 follow_links: int = 2, searxng_url: str = ""):
        self.fetcher = fetcher or Fetcher()
        self.max_pages = max_pages
        self.time_budget = time_budget
        self.follow_links = follow_links
        self.searxng_url = searxng_url
        self.builtins = engines is None
        self.engines = engines or {"duckduckgo": duckduckgo, "mslearn": mslearn, "wikipedia": wikipedia_search,
                                   "searxng": lambda f, q, lang: searxng(f, q, lang, base_url=self.searxng_url),
                                   "github": github_issues,
                                   "mwmbl":discovery.mwmbl,"crossref":discovery.crossref,"ibge":discovery.ibge,
                                   **{site: (lambda f, q, lang, site=site: stackexchange(f, q, lang, site=site))
                                      for site in COMMUNITY_ENGINES if site != "github"}}
        self.reader = reader or self.read

    # ---------------------------------------------------------------- plan
    def plan(self, request: dict, enabled: Optional[Dict[str, bool]] = None) -> List[Tuple[str, str]]:
        enabled = enabled or {}
        on = lambda name: enabled.get(name, True) and name in self.engines
        query = (request.get("query") or request.get("question") or "").strip()
        keywords = (request.get("keywords") or query).strip()
        words = [w for w in fold(keywords).split() if w]
        plan: List[Tuple[str, str]] = []
        ms = is_microsoft_topic(words)
        technical = ms or bool(set(words) & TECH_TERMS)
        if ms and on("mslearn"):
            plan.append(("mslearn", keywords))
        if on("ibge") and discovery.STATISTICS.search(fold(query)):
            plan.append(("ibge", keywords))
        if on("crossref") and discovery.SCIENCE.search(fold(query)):
            plan.append(("crossref", keywords))
        if on("searxng") and self.searxng_url:
            plan.append(("searxng", query))
        if technical:
            if ms or set(words) & {"server", "servidor", "linux", "dns", "cloud", "aws", "vpn", "firewall", "docker", "kubernetes"}:
                priority = ("serverfault", "stackoverflow", "superuser")
            elif set(words) & {"windows", "macos", "ubuntu"}:
                priority = ("superuser", "stackoverflow", "serverfault")
            else:
                priority = ("stackoverflow", "serverfault", "superuser")
            for site in priority:
                if on(site):
                    plan.append((site, keywords))
                    break
            if on("github"):
                plan.append(("github", keywords))
        if on("duckduckgo"):
            plan.append(("duckduckgo", query))
        if on("wikipedia") and (not ms or request.get("intent") in ("what", "overview", "why", "compare")):
            plan.append(("wikipedia", keywords))
        # Prefer independent providers before repeating the same engine.
        # Keep official documentation first for Microsoft queries.
        weights = {}
        for r in request.get("routes", []):
            weights.setdefault(r["engine"], r["score"])
        plan = sorted(plan, key=lambda pair: (0 if ms and pair[0] == "mslearn" else 1,
                                             -weights.get(pair[0], 0)))
        if ms and on("duckduckgo"):
            plan.append(("duckduckgo", f"site:learn.microsoft.com {query}"))
        return plan

    def _rank(self, r: SearchResult, position: int, engine: str, site_only: bool, words: Sequence[str],
              ms: bool, intent: str) -> float:
        domain = domain_of(r.url)
        score = 1.0 / (1.0 + position)
        score *= {"duckduckgo": 1.2 if site_only else 1.0, "mslearn": 0.9,
                  "wikipedia": 1.1 if intent in ("what", "overview") else 0.7}.get(engine, 1.0)
        if is_official(domain):
            score += 0.6
        if ms and domain.endswith("learn.microsoft.com"):
            score += 0.4
        title_terms = set(terms(r.title + " " + r.snippet))
        want = {stem(w) for w in words}
        if want:
            score += 1.1 * len(title_terms & want) / len(want)
            score += .7 * len(set(terms(r.title)) & want) / len(want)
            if engine=="ibge" and title_terms & want:
                score += 1.4
        return score

    def _probe(self, name, query, lang, trace, progress, i, total, retry=False):
        row = {"name":name,"query":query,"results":0,"error":None,"retry":retry}
        trace["queries"].append({"engine":name,"query":query})
        trace["engines"].append(row)
        if _COOLDOWN.get(name,0)>time.monotonic():
            row["error"]="paused"
            return []
        progress("refine" if retry else "search",name,i,total)
        try:
            results = self.engines[name](self.fetcher,query,lang)
            row["results"] = len(results)
            return results
        except Unavailable as exc:
            _COOLDOWN[name]=time.monotonic()+max(COOLDOWN_SECONDS,exc.retry_after)
            row["error"] = str(exc)[:200]
        except (FetchError,Blocked,ValueError,KeyError,OSError,TypeError,AttributeError) as exc:
            row["error"]=str(exc)[:160] or "unavailable"
        return []

    def _references(self, query, lang, excluded, trace, progress, deadline):
        subjects = discovery.subjects(query)
        fixed = discovery.guides(query,lang)
        if not subjects and not fixed:
            return [], False
        trace["subjects"] = [s[0] for s in subjects]
        buckets = []
        for subject in subjects:
            if subject[1] in excluded or time.monotonic()>=deadline:
                continue
            name = subject[0]
            progress("search",name,len(buckets),len(subjects))
            row = {"name":name,"query":subject[3 if lang=="pt-BR" else 4],"results":0,"error":None}
            try:
                result = discovery.centre(self.fetcher,subject,query,lang)
                row["results"]=len(result)
                buckets.append(result)
            except (FetchError,Blocked,OSError,ValueError,KeyError,TypeError) as exc:
                row["error"]=str(exc)[:120]
            trace["engines"].append(row)
        priority = [b[0] for b in buckets if b] + [r for r in fixed if domain_of(r.url) not in excluded]
        chosen = priority[:self.max_pages]
        docs = self._read_all(chosen,trace,progress,deadline)
        have = {domain_of(d["url"]) for d in docs}
        # A moved article can be recovered from the current help index.
        alternate = [b[1] for b in buckets if len(b)>1 and domain_of(b[0].url) not in have]
        if alternate and len(docs)<self.max_pages and time.monotonic()<deadline-3:
            docs += self._read_all(alternate[:self.max_pages-len(docs)],trace,progress,deadline,"follow")
        docs.sort(key=lambda d: next((i for i,r in enumerate(chosen)
                                      if domain_of(d["url"])==domain_of(r.url)),99))
        complete = all(any(domain_of(d["url"])==host and re.search(
            r"descont|promoc|economiz|discount|promotion|saving",fold(" ".join(
                str(b.get("text",""))+" "+" ".join(b.get("items") or []) for b in d.get("blocks",[])[:100])))
            for d in docs) for _,host,*_ in subjects)
        return docs, bool(subjects and complete and all(s[3]=="desconto" for s in subjects))

    # ----------------------------------------------------------------- run
    def run(self, request: dict, progress: Optional[Callable] = None,
            enabled: Optional[Dict[str, bool]] = None) -> Tuple[List[dict], dict]:
        progress = progress or (lambda *a: None)
        if request.get("shopping"):
            from .catalog import search
            return search(self.fetcher, request, progress)
        started = time.monotonic()
        deadline = started + self.time_budget
        lang = request.get("lang") or "pt-BR"
        keywords = (request.get("keywords") or request.get("query") or "").strip()
        words = [w for w in fold(keywords).split() if w]
        ms = is_microsoft_topic(words)
        excluded = {fold(d) for d in request.get("exclude_domains") or []}
        trace = {"queries": [], "engines": [], "pages": [], "excluded": sorted(excluded)}
        candidates: List[Tuple[float, SearchResult]] = []
        urls = [u for u in (request.get("urls") or []) if isinstance(u, str)][:3]
        query = (request.get("query") or request.get("question") or "").strip()
        on = lambda name: name in self.engines and (enabled or {}).get(name, True)
        initial = []
        if self.builtins and not urls and (enabled or {}).get("reference",True):
            trace["investigated"] = True
            initial, complete = self._references(query,lang,excluded,trace,progress,deadline)
            if initial and (len(initial)>=self.max_pages or (complete and request.get("reason")!="expand")):
                trace.update(elapsed=round(time.monotonic()-started,2))
                return initial,trace
        routes = {r["url"]: r for r in request.get("routes", []) if r["domain"] not in excluded}
        # A previously successful *exact* route can avoid a search engine call.
        # Always re-read it. A failed shortcut must fall back to normal search.
        if not urls and not initial and not request.get("fresh"):
            fast = [r for r in routes.values() if r["score"] > 1.5 and r["exact"]
                    and is_official(r["domain"]) and (enabled or {}).get(r["engine"], True)]
            if fast:
                r = fast[0]
                first = self._read_all([SearchResult("", r["url"], "", r["engine"])],
                                       trace, progress, deadline)
                if first and first[0].get("digest") and first[0]["digest"] == r.get("digest"):
                    trace.update(shortcut=True, elapsed=round(time.monotonic() - started, 2))
                    return first, trace
                if first:
                    candidates.append((1., SearchResult("", r["url"], "", r["engine"])))
        if urls:
            # The operator selected the URL. Its contents still come from the web.
            candidates = [(10.0 - i, SearchResult("", u, "", "direct")) for i, u in enumerate(urls)]
        else:
            plan = self.plan(request, enabled)
            for i, (name, q) in enumerate(plan):
                if time.monotonic() > deadline:
                    break
                results = self._probe(name,q,lang,trace,progress,i,len(plan))
                site_only = q.startswith("site:")
                for pos, r in enumerate(results):
                    base = self._rank(r, pos, name, site_only, words, ms, request.get("intent") or "")
                    if r.url in routes:
                        adjustment = routes[r.url]["score"]
                    else:
                        adjustment = next((.25 * item["score"] for item in routes.values()
                                           if item["domain"] == domain_of(r.url)), 0.)
                    candidates.append((base + adjustment, r))
            if self.builtins:
                trace["investigated"] = True
            expanded = request.get("reason")=="expand"
            alternatives = discovery.alternatives(query,keywords,lang)
            extra_plan = []
            if on("mwmbl") and (expanded or not any(r.engine in ("duckduckgo","searxng") for _,r in candidates)):
                extra_plan.append(("mwmbl",keywords or query))
            global_topic = discovery.international(query) if lang=="pt-BR" and on("wikipedia") and self.builtins else ""
            if global_topic and not any(fold(r.title)==global_topic for _,r in candidates):
                extra_plan.append(("wikipedia-en",global_topic))
            if not candidates or expanded or len(alternatives)>=2:
                for phrase in alternatives:
                    if on("wikipedia") and not ms:
                        extra_plan.append(("wikipedia",phrase))
                    if on("duckduckgo") and not _COOLDOWN.get("duckduckgo",0)>time.monotonic():
                        extra_plan.append(("duckduckgo",phrase))
            attempted = set(plan)
            for name,q in extra_plan:
                if time.monotonic()>deadline-4 or len(attempted)-len(set(plan))>= (5 if expanded else 3):
                    break
                if (name,q) in attempted or not q or _COOLDOWN.get(name,0)>time.monotonic():
                    continue
                attempted.add((name,q))
                alt_lang = "en" if name=="wikipedia-en" else lang
                engine = "wikipedia" if name=="wikipedia-en" else name
                for pos,r in enumerate(self._probe(engine,q,alt_lang,trace,progress,0,1,True)):
                    score=self._rank(r,pos,name,False,words,ms,request.get("intent",""))
                    if name=="wikipedia-en" and fold(r.title)==q:
                        score+=1.5
                    candidates.append((score,r))
        chosen: List[SearchResult] = []
        seen = {_normal_url(d["url"]) for d in initial}
        remaining = self.max_pages-len(initial)
        deferred = []
        domains = {}
        for score, r in sorted(candidates, key=lambda x: -x[0]):
            key = _normal_url(r.url)
            domain = domain_of(r.url)
            if key in seen or fold(domain) in excluded or _unreadable(domain) or SKIP_EXT.search(urlsplit(r.url).path):
                continue
            # Skip recent dead ends unless this is the only route or a URL the user supplied.
            if not urls and routes.get(r.url, {}).get("score", 0) < -1.0 and any(
                    other.url != r.url and routes.get(other.url, {}).get("score", 0) >= -1.0
                    and domain_of(other.url) not in excluded and not _unreadable(domain_of(other.url))
                    for _, other in candidates):
                continue
            seen.add(key)
            # First pass allows at most two pages per domain; fill spare
            # slots from deferred candidates if no alternatives exist.
            if not urls and domains.get(domain, 0) >= 2:
                deferred.append(r)
                continue
            chosen.append(r)
            domains[domain] = domains.get(domain, 0) + 1
            if len(chosen) >= (len(urls) or remaining):
                break
        if not urls:
            chosen.extend(deferred[:max(0, remaining - len(chosen))])
        docs = initial + self._read_all(chosen, trace, progress, deadline)
        # If search results were unreadable, try a different index before
        # declaring failure. An explicit URL never becomes a search query.
        if not urls and not docs and on("mwmbl") and time.monotonic()<deadline-4 and not any(
                e["name"]=="mwmbl" for e in trace["engines"]):
            batch = self._probe("mwmbl",keywords or query,lang,trace,progress,0,1,True)
            other = [r for r in batch if _normal_url(r.url) not in seen and
                     domain_of(r.url) not in excluded and not _unreadable(domain_of(r.url))
                     and not SKIP_EXT.search(urlsplit(r.url).path)]
            docs += self._read_all(other[:remaining],trace,progress,deadline)
        # Follow the most promising links of what was read (an overview page
        # usually links to the procedure), within the same site or official docs.
        if self.follow_links and not urls and time.monotonic() < deadline - 5:
            seen |= {_normal_url(d["url"]) for d in docs}
            extra = [r for r in self.promising_links(docs,request,seen)
                     if domain_of(r.url) not in excluded][:self.follow_links]
            if extra:
                trace["followed"] = [r.url for r in extra]
                more = self._read_all(extra, trace, progress, deadline, stage="follow")
                docs += more
                chosen += extra
        order = {_normal_url(r.url): i for i, r in enumerate(chosen)}
        order.update({_normal_url(d["url"]):i-len(initial) for i,d in enumerate(initial)})
        docs.sort(key=lambda d: order.get(_normal_url(d["url"]), 99))
        trace["elapsed"] = round(time.monotonic() - started, 2)
        return docs, trace

    def _read_all(self, chosen: Sequence[SearchResult], trace: dict, progress: Callable, deadline: float,
                  stage: str = "read") -> List[dict]:
        docs: List[dict] = []
        if not chosen:
            return docs
        progress(stage, "", 0, len(chosen))
        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = {pool.submit(self.reader, r): r for r in chosen}
            done = 0
            try:
                for fut in as_completed(futures, timeout=max(5.0, deadline - time.monotonic() + 15)):
                    r = futures[fut]
                    done += 1
                    try:
                        doc = fut.result()
                        docs.append(doc)
                        trace["pages"].append({"url": doc["url"], "title": doc.get("title"), "status": "ok",
                                               "engine": r.engine})
                    except Blocked as exc:
                        trace["pages"].append({"url": r.url, "status": "blocked", "reason": str(exc)[:160]})
                    except Exception as exc:          # one bad page never stops the research
                        if (r.engine=="ibge" and domain_of(r.url).endswith(".ibge.gov.br") and
                                re.match(r"^\d{2}/\d{2}/\d{4} · .{25}",r.snippet)):
                            # IBGE's own dated news abstract is independent of
                            # article availability. Never treat it as full text.
                            docs.append({"url":r.url,"domain":domain_of(r.url),"engine":"ibge",
                                         "title":r.title,"lang":"pt-BR","abstract":True,
                                         "blocks":[{"kind":"para","text":r.snippet}],"links":[]})
                        trace["pages"].append({"url": r.url, "engine": r.engine, "status": "failed",
                                               "reason": f"{type(exc).__name__}: {exc}"[:160]})
                    progress(stage, domain_of(r.url), done, len(chosen))
            except TimeoutError:
                trace["pages"].append({"url": "", "status": "failed", "reason": "time budget exceeded"})
        return docs

    def promising_links(self, docs: Sequence[dict], request: dict, seen: set) -> List[SearchResult]:
        """Links of the pages read whose text (and address) cover the question."""
        words = [w for w in fold(request.get("keywords") or request.get("query") or "").split() if w]
        core = [w for w in words if w not in GENERIC] or words
        groups = [{s for s, _ in expand([w])} for w in core]
        if not groups:
            return []
        howto = request.get("intent") == "howto"
        best: Dict[str, Tuple[float, SearchResult]] = {}
        for doc in docs:
            src = domain_of(doc["url"])
            for link in doc.get("links") or []:
                url = link.get("url") or ""
                key = _normal_url(url)
                d = domain_of(url)
                if key in seen or not (d == src or is_official(d)) or _unreadable(d):
                    continue
                if SKIP_EXT.search(urlsplit(url).path):
                    continue
                path_words = " ".join(re.split(r"[/\-_.]+", urlsplit(url).path))
                lt = set(terms(link.get("text", "") + " " + path_words))
                covered = sum(1 for g in groups if g & lt) / len(groups)
                if covered < 0.5:
                    continue
                score = covered + 0.25 * bool(howto and ACTION.search(fold(link.get("text", "")))) + 0.1 * (d == src)
                if key not in best or score > best[key][0]:
                    best[key] = (score, SearchResult(link.get("text", ""), url, "", "link"))
        return [r for _, r in sorted(best.values(), key=lambda x: -x[0])]

    def read(self, r: SearchResult) -> dict:
        domain = domain_of(r.url)
        if domain.endswith("wikipedia.org") and "/wiki/" in r.url:
            doc = wikipedia_page(self.fetcher, r.url)
            doc["engine"] = "wikipedia"
        else:
            doc = community_page(self.fetcher, r.url) if r.engine in COMMUNITY_ENGINES else None
            if doc is not None:
                doc["domain"] = domain_of(doc["url"])
                size = sum(len(b.get("text", "")) + sum(len(i) for i in b.get("items", []) or [])
                           for b in doc["blocks"])
                if size < 200:
                    raise FetchError("no readable community text")
                return doc
            resp = self.fetcher.get(r.url, check_robots=True)
            if not resp.content_type.startswith(("text/html", "application/xhtml")):
                raise FetchError(f"not a page ({resp.content_type})")
            doc = extract_html(resp.text(), resp.url)
            doc["engine"] = r.engine
            doc["digest"] = hashlib.sha256(resp.body[:65536]).hexdigest()
        doc["domain"] = domain_of(doc["url"])
        size = sum(len(b.get("text", "")) + sum(len(i) for i in b.get("items", []) or []) for b in doc["blocks"])
        if size < 200:
            raise FetchError("no readable text")
        return doc


class ResearchHost:
    """Runs research in background threads and hands the results to the
    cognitive worker through ``study(docs, request, trace)`` (a job)."""

    KEEP = 40

    def __init__(self, settings_path: Optional[Path] = None, researcher: Optional[Researcher] = None,
                 study: Optional[Callable] = None, failed: Optional[Callable] = None):
        self.path = Path(settings_path) if settings_path else None
        self._settings = self._load()
        self._researcher = researcher
        self.study = study
        self.failed = failed
        self._records: "OrderedDict[str, dict]" = OrderedDict()
        self._lock = threading.Lock()
        self._one_at_a_time = threading.Lock()

    # ------------------------------------------------------------ settings
    def _load(self) -> dict:
        out = json.loads(json.dumps(DEFAULT_SETTINGS))
        if self.path is not None and self.path.is_file():
            try:
                saved = json.loads(self.path.read_text(encoding="utf-8"))
                if saved.get("internet") in MODES:
                    out["internet"] = saved["internet"]
                out["recycle"] = saved.get("recycle") is True
                if isinstance(saved.get("max_pages"), int):
                    out["max_pages"] = max(1, min(8, saved["max_pages"]))
                if isinstance(saved.get("follow_links"), int):
                    out["follow_links"] = max(0, min(4, saved["follow_links"]))
                if isinstance(saved.get("searxng_url"), str) and saved["searxng_url"].startswith("https://"):
                    out["searxng_url"] = saved["searxng_url"][:300]
                # Existing always-allow consent did not cover new third parties.
                if out["internet"] == "allow":
                    for k in COMMUNITY_ENGINES + discovery.PUBLIC_ENGINES:
                        out["engines"][k] = False
                for k, v in (saved.get("engines") or {}).items():
                    if k in out["engines"]:
                        out["engines"][k] = bool(v)
            except (OSError, ValueError):
                pass
        return out

    def settings(self) -> dict:
        return json.loads(json.dumps(self._settings))

    def update(self, changes: dict) -> dict:
        s = self.settings()
        if "internet" in changes:
            if changes["internet"] not in MODES:
                raise ValueError("internet must be ask, allow or deny")
            s["internet"] = changes["internet"]
        if "recycle" in changes:
            s["recycle"] = changes["recycle"] is True
        if "max_pages" in changes:
            s["max_pages"] = max(1, min(8, int(changes["max_pages"])))
        if "follow_links" in changes:
            s["follow_links"] = max(0, min(4, int(changes["follow_links"])))
        if "searxng_url" in changes:
            url = str(changes["searxng_url"] or "").strip()
            if url and not url.startswith("https://"):
                raise ValueError("the SearXNG address must start with https://")
            s["searxng_url"] = url[:300]
        for k, v in (changes.get("engines") or {}).items():
            if k in s["engines"]:
                s["engines"][k] = bool(v)
        if s["internet"] != "allow":
            s["recycle"] = False
        self._settings = s
        if self.path is not None:
            self.path.write_text(json.dumps(s), encoding="utf-8")
        return self.settings()

    def mode(self) -> str:
        return self._settings["internet"]

    @property
    def researcher(self) -> Researcher:
        if self._researcher is None:
            self._researcher = Researcher()
        self._researcher.max_pages = self._settings["max_pages"]
        self._researcher.follow_links = self._settings.get("follow_links", 2)
        self._researcher.searxng_url = self._settings.get("searxng_url", "")
        return self._researcher

    # ------------------------------------------------------------- records
    def start(self, request: dict) -> str:
        return self.start_many([request])[0]

    def start_many(self, requests: Sequence[dict]) -> List[str]:
        ids = []
        with self._lock:
            for req in requests:
                rid = secrets.token_hex(6)
                self._records[rid] = {"id": rid, "thread": req.get("thread", "main"), "state": "queued", "stage": "queued", "detail": "", "done": 0,
                                      "total": 0, "query": req.get("query") or req.get("question"),
                                      "started": time.time(), "result": None, "error": None, "log": []}
                ids.append(rid)
            while len(self._records) > self.KEEP:
                self._records.popitem(last=False)
        pairs = list(zip(ids, requests))
        threading.Thread(target=self._run_all, args=(pairs,), name="atlas-research", daemon=True).start()
        return ids

    def active(self):
        with self._lock:
            return any(r["state"] in ("queued", "running") for r in self._records.values())

    def snapshot(self, rid: str, thread: Optional[str] = None) -> Optional[dict]:
        with self._lock:
            rec = self._records.get(rid)
            if not rec or (thread is not None and rec["thread"] != thread):
                return None
            return json.loads(json.dumps(rec, default=str))

    def answers(self, thread):
        """Reopen cited answers from this session only, without storing pages."""
        with self._lock:
            out = {}
            for rec in self._records.values():
                answer = rec.get("result")
                if rec["thread"]==thread and isinstance(answer,dict) and answer.get("in_reply_to") is not None:
                    if answer.get("web_brief"):
                        out[(answer["in_reply_to"],answer.get("time"))] = answer
            return out

    def _set(self, rid: str, **fields) -> None:
        with self._lock:
            rec = self._records.get(rid)
            if rec is None:
                return
            if "log" in fields:
                rec["log"] = (rec["log"] + [fields.pop("log")])[-30:]
            rec.update(fields)

    def _run_all(self, pairs) -> None:
        for rid, req in pairs:
            with self._one_at_a_time:
                self._run(rid, req)

    def _run(self, rid: str, request: dict) -> None:
        if self.mode() == "deny":
            self._set(rid, state="error", stage="error", error="offline")
            return
        self._set(rid, state="running", stage="search")

        def progress(stage, detail, done, total):
            self._set(rid, stage=stage, detail=detail, done=done, total=total,
                      log={"t": round(time.time(), 2), "stage": stage, "detail": detail, "done": done, "total": total})

        job = None
        try:
            docs, trace = self.researcher.run(request, progress, self._settings.get("engines"))
            if not docs and not trace.get("investigated") and trace.get("engines") and all(e.get("error") for e in trace["engines"]):
                raise ConnectionError("; ".join(sorted({str(e["error"]) for e in trace["engines"]}))[:200])
            self._set(rid, stage="learn", detail=str(len(docs)), done=0, total=0,
                      log={"t": round(time.time(), 2), "stage": "learn", "detail": str(len(docs))})
            if self.study is not None:
                job = self.study(docs, request, trace)
        except Exception as exc:       # network down, budget exceeded, parser bug: answer from memory
            error = f"{type(exc).__name__}: {exc}"[:300]
            try:
                job = self.failed(request, error) if self.failed is not None else None
            except Exception as exc2:  # the worker is stopping: nothing else to do
                error = f"{error}; {type(exc2).__name__}: {exc2}"[:300]
                job = None
            if job is None:
                self._set(rid, state="error", stage="error", error=error)
                return
        if job is None:
            self._set(rid, state="done", stage="done")
            return
        # The job owns the documents only until the working index has been closed.
        docs = None
        job.wait(300)
        if getattr(job, "state", "done") == "done":
            self._set(rid, state="done", stage="done", result=job.result)
        else:
            self._set(rid, state="error", error=getattr(job, "error", None) or "study did not finish")


__all__ = ["Researcher", "ResearchHost", "MODES", "DEFAULT_SETTINGS"]
