"""The knowledge base: what Atlas Genesis has read, how much it trusts each
source, the lessons it gave, the errors people pointed out and what it
learned from each one.

It lives in the same SQLite memory as the rest of the system and contains
no network code: documents arrive already fetched and parsed by a host
(``atlas_research``), as plain dictionaries of text blocks.

Learning here is explicit and inspectable:

* **sources** carry a Beta(alpha, beta) trust that moves with feedback;
* **passages** count how often they helped or misled;
* a small **ranker** (logistic weights over eight named features) is updated
  online from feedback, with its history kept;
* **errors** are journalled with what was learned and what was done;
* **corrections** written by the user become notes with the highest trust;
  **step fixes** patch one step of a procedure wherever it is shown again;
* **suppressions** stop a passage from answering a topic it misled on;
* **rephrasings** remember what a question really meant.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import time
from collections import Counter, defaultdict
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .textproc import (GENERIC, clip, content_words, expand, fold, jaccard, sentences, stem,
                       terms, topic_key)

SCHEMA = """
CREATE TABLE IF NOT EXISTS kb_docs (
    id INTEGER PRIMARY KEY, url TEXT UNIQUE, domain TEXT, title TEXT, lang TEXT, engine TEXT,
    fetched REAL, modified REAL, hash TEXT, status TEXT DEFAULT 'active', topic TEXT,
    passages INTEGER DEFAULT 0, links TEXT, added REAL);
CREATE TABLE IF NOT EXISTS kb_passages (
    id INTEGER PRIMARY KEY, doc_id INTEGER, ord INTEGER, kind TEXT, heading TEXT, label TEXT,
    text TEXT, items TEXT, length INTEGER, helpful INTEGER DEFAULT 0, wrong INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS kb_passages_doc ON kb_passages(doc_id);
CREATE TABLE IF NOT EXISTS kb_postings (term TEXT, passage_id INTEGER, tf INTEGER);
CREATE INDEX IF NOT EXISTS kb_postings_term ON kb_postings(term);
CREATE INDEX IF NOT EXISTS kb_postings_passage ON kb_postings(passage_id);
CREATE TABLE IF NOT EXISTS kb_sources (
    domain TEXT PRIMARY KEY, alpha REAL, beta REAL, official INTEGER DEFAULT 0, updated REAL);
CREATE TABLE IF NOT EXISTS kb_lessons (
    id INTEGER PRIMARY KEY, time REAL, question TEXT, topic TEXT, lang TEXT, origin TEXT,
    confidence REAL, verdict TEXT, used TEXT, lesson TEXT);
CREATE TABLE IF NOT EXISTS kb_errors (
    id INTEGER PRIMARY KEY, time REAL, lesson_id INTEGER, question TEXT, topic TEXT, kind TEXT,
    detail TEXT, learned TEXT, action TEXT);
CREATE TABLE IF NOT EXISTS kb_fixes (
    id INTEGER PRIMARY KEY, time REAL, passage_id INTEGER, item INTEGER, text TEXT,
    question TEXT, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS kb_suppress (
    id INTEGER PRIMARY KEY, topic TEXT, passage_id INTEGER, doc_id INTEGER, time REAL, reason TEXT);
CREATE TABLE IF NOT EXISTS kb_rephrase (
    key TEXT PRIMARY KEY, original TEXT, query TEXT, time REAL, uses INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS kb_queue (
    id INTEGER PRIMARY KEY, question TEXT, lang TEXT, topic TEXT, created REAL,
    attempts INTEGER DEFAULT 0, status TEXT DEFAULT 'pending', last_error TEXT, done REAL);
"""

MAX_BLOCKS = 600
MAX_PASSAGES = 400
MAX_ITEMS = 40
USER_DOMAIN = "voce"           # corrections written by the user

# Sources with a stronger prior: official documentation and reference works.
OFFICIAL_SUFFIXES = (
    "learn.microsoft.com", "support.microsoft.com", "docs.microsoft.com", "techcommunity.microsoft.com",
    "wikipedia.org", "developer.mozilla.org", "docs.python.org", "python.org", "docs.github.com",
    "cloud.google.com", "support.google.com", "developers.google.com", "docs.aws.amazon.com",
    "support.apple.com", "developer.apple.com", "developer.android.com", "ubuntu.com", "debian.org",
    "access.redhat.com", "docs.redhat.com", "kernel.org", "gnu.org", "w3.org", "rfc-editor.org",
    "ietf.org", "gov.br", "postgresql.org", "sqlite.org", "nodejs.org", "docs.docker.com",
    "kubernetes.io", "git-scm.com", "php.net", "oracle.com", "ibm.com", "cisco.com",
)
PRIOR_OFFICIAL = (6.0, 1.0)
PRIOR_DEFAULT = (2.0, 1.5)
PRIOR_USER = (12.0, 1.0)

FEATURES = ("bm25", "heading", "trust", "kind", "lang", "fresh", "user", "feedback")
DEFAULT_WEIGHTS = {"bm25": 3.0, "heading": 2.0, "trust": 1.5, "kind": 1.0, "lang": 0.6,
                   "fresh": 0.4, "user": 2.5, "feedback": 2.0}
DEFAULT_BIAS = -4.0
RANKER_KEY = "knowledge.ranker"
LEARNING_RATE = 0.3

NOISE_HEADINGS = {
    "neste artigo", "nesta pagina", "in this article", "in this page", "on this page", "comentarios",
    "feedback", "recursos adicionais", "additional resources", "referencias", "references",
    "ligacoes externas", "links externos", "external links", "ver tambem", "see also", "bibliografia",
    "bibliography", "notas e referencias", "notes and references", "notas", "footnotes",
    "comentarios e opinioes", "esta pagina foi util?", "was this page helpful?", "share", "compartilhar",
    "tabela de conteudo", "table of contents", "indice", "contents", "conteudo",
}


def domain_of(url: str) -> str:
    """Host name of an http(s) URL, without ``www.`` or a port (no urllib)."""
    m = re.match(r"^[a-z][a-z0-9+.\-]*://([^/?#]+)", (url or "").strip(), re.I)
    host = m.group(1) if m else (url or "")
    host = host.rsplit("@", 1)[-1].split(":", 1)[0].lower().strip(".")
    return host[4:] if host.startswith("www.") else host


def is_official(domain: str) -> bool:
    return any(domain == s or domain.endswith("." + s) for s in OFFICIAL_SUFFIXES)


def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def build_passages(blocks: Sequence[dict], title: str = "") -> List[dict]:
    """Turn parsed blocks into passages: paragraphs merged within a section,
    one passage per list (ordered lists are procedures), notes, code, tables.
    Sections such as "In this article" or "See also" are dropped."""
    out: List[dict] = []
    path: List[Tuple[int, str]] = []
    skip_level: Optional[int] = None
    buf: List[str] = []

    def heading_text() -> str:
        names = [t for _, t in path if fold(t) != fold(title)]
        return " › ".join(names[-3:])

    def flush() -> None:
        if buf:
            text = " ".join(buf).strip()
            buf.clear()
            if len(text) >= 25:
                for chunk in _chunks(text, 900):
                    out.append({"kind": "para", "heading": heading_text(), "text": chunk})

    for b in list(blocks)[:MAX_BLOCKS]:
        kind = b.get("kind")
        if kind == "heading":
            flush()
            level = int(b.get("level") or 2)
            text = clip(str(b.get("text") or ""), 160)
            if skip_level is not None and level <= skip_level:
                skip_level = None
            path = [p for p in path if p[0] < level] + [(level, text)]
            if fold(text).strip(" :?") in NOISE_HEADINGS or fold(text) in NOISE_HEADINGS:
                skip_level = level
            continue
        if skip_level is not None:
            continue
        if kind == "para":
            text = re.sub(r"\s+", " ", str(b.get("text") or "")).strip()
            if text:
                buf.append(text)
                if sum(len(x) for x in buf) > 700:
                    flush()
        elif kind in ("steps", "list"):
            flush()
            items = [clip(str(i), 600) for i in (b.get("items") or []) if str(i).strip()][:MAX_ITEMS]
            if items:
                out.append({"kind": kind, "heading": heading_text(), "items": items,
                            "text": "\n".join(items)})
        elif kind == "note":
            flush()
            text = clip(str(b.get("text") or ""), 900)
            if text:
                out.append({"kind": "note", "heading": heading_text(),
                            "label": clip(str(b.get("label") or ""), 40), "text": text})
        elif kind == "code":
            flush()
            text = str(b.get("text") or "").strip()[:1500]
            if text:
                out.append({"kind": "code", "heading": heading_text(), "text": text})
        elif kind == "table":
            flush()
            rows = [" | ".join(clip(str(c), 120) for c in row) for row in (b.get("rows") or [])[:30]]
            rows = [r for r in rows if r.strip(" |")]
            if rows:
                out.append({"kind": "table", "heading": heading_text(), "items": rows,
                            "text": "\n".join(rows)})
        if len(out) >= MAX_PASSAGES:
            break
    flush()
    return out[:MAX_PASSAGES]


def _chunks(text: str, limit: int) -> List[str]:
    if len(text) <= limit:
        return [text]
    out, cur = [], ""
    for s in sentences(text):
        if cur and len(cur) + len(s) + 1 > limit:
            out.append(cur)
            cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur:
        out.append(cur)
    return out


class KnowledgeBase:
    """Read and write access to the knowledge tables of one memory."""

    def __init__(self, memory, clock: Callable[[], float] = time.time):
        self.memory = memory
        self.db = memory.ucs.db
        self.clock = clock
        if not getattr(memory.ucs, "readonly", False):
            self.db.executescript(SCHEMA)

    # ============================================================ documents
    def add_document(self, doc: dict, topic: str = "") -> dict:
        """Store a parsed document (``url``, ``title``, ``blocks``, optional
        ``domain``, ``lang``, ``engine``, ``modified``, ``links``). The same URL
        with the same text only refreshes its date; changed text re-indexes it."""
        url = str(doc.get("url") or "").strip()[:2000]
        if not url:
            raise ValueError("a document needs a url")
        title = clip(str(doc.get("title") or url), 300)
        passages = build_passages(doc.get("blocks") or [], title)
        if not passages:
            return {"id": None, "status": "empty", "passages": 0, "url": url}
        digest = hashlib.sha1("\n".join(p["text"] for p in passages).encode("utf-8")).hexdigest()
        domain = str(doc.get("domain") or domain_of(url))[:200]
        now = self.clock()
        modified = doc.get("modified")
        modified = float(modified) if isinstance(modified, (int, float)) else None
        links = json.dumps((doc.get("links") or [])[:40], ensure_ascii=False)
        row = self.db.execute("SELECT id, hash FROM kb_docs WHERE url=?", (url,)).fetchone()
        if row is not None and row["hash"] == digest:
            self.db.execute("UPDATE kb_docs SET fetched=?, status='active', modified=COALESCE(?, modified),"
                            " topic=CASE WHEN ?<>'' THEN ? ELSE topic END WHERE id=?",
                            (now, modified, topic, topic, row["id"]))
            status, doc_id = "same", row["id"]
        else:
            fields = (domain, title, doc.get("lang"), doc.get("engine") or "web", now, modified, digest,
                      topic, len(passages), links)
            if row is not None:
                self._drop_passages(row["id"])
                self.db.execute("UPDATE kb_docs SET domain=?, title=?, lang=?, engine=?, fetched=?, modified=?,"
                                " hash=?, topic=?, passages=?, links=?, status='active' WHERE id=?",
                                fields + (row["id"],))
                status, doc_id = "updated", row["id"]
            else:
                cur = self.db.execute("INSERT INTO kb_docs(domain, title, lang, engine, fetched, modified, hash,"
                                      " topic, passages, links, url, added) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                                      fields + (url, now))
                status, doc_id = "new", cur.lastrowid
            self._index(doc_id, passages, title)
        self._ensure_source(domain)
        self.memory.ucs.audit("knowledge", "document", {"url": url, "status": status,
                                                        "passages": len(passages)})
        self.memory.commit()
        return {"id": doc_id, "status": status, "passages": len(passages), "url": url, "title": title,
                "domain": domain}

    def add_note(self, text: str, question: str, lang: str = "pt-BR", kind: str = "correction") -> int:
        """A correction or note written by the user: stored as a document of
        the source "you", the most trusted one."""
        text = clip(text, 1500)
        n = self.db.execute("SELECT COUNT(*) FROM kb_docs WHERE engine='user'").fetchone()[0] + 1
        title = ("Sua correção: " if lang == "pt-BR" else "Your correction: ") + clip(question, 120)
        blocks = [{"kind": "heading", "level": 1, "text": clip(question, 160)}, {"kind": "para", "text": text}]
        res = self.add_document({"url": f"atlas:nota/{n}-{int(self.clock())}", "title": title, "blocks": blocks,
                                 "domain": USER_DOMAIN, "lang": lang, "engine": "user"},
                                topic=topic_key(question))
        self.memory.ucs.audit("knowledge", "note", {"kind": kind, "question": clip(question, 200)})
        return res["id"]

    def _drop_passages(self, doc_id: int) -> None:
        ids = [r[0] for r in self.db.execute("SELECT id FROM kb_passages WHERE doc_id=?", (doc_id,))]
        for i in range(0, len(ids), 400):
            chunk = ids[i:i + 400]
            marks = ",".join("?" * len(chunk))
            self.db.execute(f"DELETE FROM kb_postings WHERE passage_id IN ({marks})", chunk)
        self.db.execute("DELETE FROM kb_passages WHERE doc_id=?", (doc_id,))

    def _index(self, doc_id: int, passages: Sequence[dict], title: str) -> None:
        title_terms = terms(title)
        for order, p in enumerate(passages):
            toks = terms(p.get("heading", "")) * 2 + title_terms + terms(p["text"])
            if not toks:
                continue
            cur = self.db.execute(
                "INSERT INTO kb_passages(doc_id, ord, kind, heading, label, text, items, length)"
                " VALUES(?,?,?,?,?,?,?,?)",
                (doc_id, order, p["kind"], p.get("heading", ""), p.get("label", ""), p["text"],
                 json.dumps(p.get("items"), ensure_ascii=False) if p.get("items") else None, len(toks)))
            pid = cur.lastrowid
            self.db.executemany("INSERT INTO kb_postings(term, passage_id, tf) VALUES(?,?,?)",
                                [(t, pid, c) for t, c in Counter(toks).items()])

    def doc(self, doc_id: int) -> Optional[dict]:
        r = self.db.execute("SELECT * FROM kb_docs WHERE id=?", (doc_id,)).fetchone()
        return dict(r) if r else None

    def passages_of(self, doc_id: int) -> List[dict]:
        rows = self.db.execute("SELECT * FROM kb_passages WHERE doc_id=? ORDER BY ord", (doc_id,)).fetchall()
        return [self._passage_dict(r) for r in rows]

    @staticmethod
    def _passage_dict(r) -> dict:
        d = dict(r)
        d["items"] = json.loads(d["items"]) if d.get("items") else None
        return d

    def mark_stale(self, doc_ids: Iterable[int]) -> int:
        n = 0
        for d in set(doc_ids):
            n += self.db.execute("UPDATE kb_docs SET status='stale' WHERE id=? AND engine<>'user'", (d,)).rowcount
        self.memory.commit()
        return n

    def forget_topic(self, text: str) -> int:
        """Stop using what was read about a topic (documents marked removed)."""
        key = set(topic_key(text).split())
        if not key:
            return 0
        n = 0
        for r in self.db.execute("SELECT id, topic, title FROM kb_docs WHERE status<>'removed'").fetchall():
            doc_terms = set((r["topic"] or "").split()) | set(terms(r["title"] or ""))
            if key <= doc_terms:
                self.db.execute("UPDATE kb_docs SET status='removed' WHERE id=?", (r["id"],))
                n += 1
        if n:
            self.memory.ucs.audit("knowledge", "forget", {"topic": clip(text, 200), "documents": n})
            self.memory.commit()
        return n

    # =============================================================== search
    def _corpus(self) -> Tuple[int, float]:
        r = self.db.execute("SELECT COUNT(*), AVG(length) FROM kb_passages").fetchone()
        return int(r[0] or 0), float(r[1] or 1.0)

    def search(self, query_words: Sequence[str], *, lang: str = "pt-BR", intent: str = "overview",
               topic: str = "", limit: int = 60, exclude_domains: Sequence[str] = (),
               k1: float = 1.2, b: float = 0.75) -> List[dict]:
        """BM25 over passages (Portuguese and English through the glossary),
        then the learned ranker. Each result carries its features, so the
        choice can be explained and learned from."""
        weighted = expand(query_words)
        if not weighted:
            return []
        core: Dict[str, Set[str]] = {}
        for w in query_words:
            if w in GENERIC:
                continue
            group = {stem(w)}
            for s, _ in expand([w]):
                group.add(s)
            core[stem(w)] = group
        n_pass, avg = self._corpus()
        if n_pass == 0:
            return []
        scores: Dict[int, float] = defaultdict(float)
        doc_terms: Dict[int, Set[str]] = defaultdict(set)
        pdoc: Dict[int, int] = {}
        for term, weight in weighted:
            rows = self.db.execute(
                "SELECT p.passage_id, p.tf, s.length, s.doc_id FROM kb_postings p"
                " JOIN kb_passages s ON s.id = p.passage_id WHERE p.term=?", (term,)).fetchall()
            df = len(rows)
            if not df:
                continue
            idf = math.log(1.0 + (n_pass - df + 0.5) / (df + 0.5))
            for pid, tf, length, doc_id in rows:
                scores[pid] += weight * idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * (length or 1) / avg))
                doc_terms[doc_id].add(term)
                pdoc[pid] = doc_id
        if not scores:
            return []
        hidden_p, hidden_d = self.suppressed(topic) if topic else (set(), set())
        top = sorted(scores, key=scores.get, reverse=True)[: max(limit * 3, 90)]
        top = [p for p in top if p not in hidden_p and pdoc[p] not in hidden_d]
        if not top:
            return []
        marks = ",".join("?" * len(top))
        rows = self.db.execute(
            f"SELECT s.*, d.title AS doc_title, d.url, d.domain, d.lang AS doc_lang, d.engine, d.fetched,"
            f" d.modified, d.status AS doc_status FROM kb_passages s JOIN kb_docs d ON d.id = s.doc_id"
            f" WHERE s.id IN ({marks})", top).fetchall()
        excluded = {fold(d) for d in exclude_domains}
        best = max(scores[p] for p in top) or 1.0
        ranker = self.ranker()
        now = self.clock()
        out = []
        for r in rows:
            if r["doc_status"] == "removed" or fold(r["domain"] or "") in excluded:
                continue
            c = self._passage_dict(r)
            covered = sum(1 for group in core.values() if group & doc_terms[r["doc_id"]])
            c["coverage"] = covered / len(core) if core else 1.0
            c["bm25"] = scores[r["id"]]
            c["features"] = self._features(c, scores[r["id"]] / best, core, lang, intent, now)
            c["score"] = self._score(ranker, c["features"])
            out.append(c)
        out.sort(key=lambda c: (-c["score"], c["doc_id"], c["ord"]))
        return out[:limit]

    def _features(self, c: dict, bm25n: float, core: Dict[str, Set[str]], lang: str, intent: str,
                  now: float) -> Dict[str, float]:
        head_terms = set(terms((c.get("heading") or "") + " " + (c.get("doc_title") or "")))
        heading = (sum(1 for g in core.values() if g & head_terms) / len(core)) if core else 0.0
        kind = c.get("kind")
        if intent == "howto":
            kind_f = 1.0 if kind == "steps" else 0.5 if kind in ("para", "list", "note") else 0.2
        elif intent in ("what", "overview", "why"):
            kind_f = 1.0 if kind == "para" else 0.6 if kind in ("list", "note") else 0.3
        elif intent == "list":
            kind_f = 1.0 if kind in ("list", "steps", "table") else 0.6
        else:
            kind_f = 0.8 if kind in ("para", "table", "list") else 0.4
        doc_lang = (c.get("doc_lang") or "").lower()
        lang_f = 1.0 if doc_lang[:2] == (lang or "pt")[:2].lower() else 0.0
        when = c.get("modified") or c.get("fetched") or now
        age_days = max(0.0, (now - float(when)) / 86400.0)
        fresh = math.exp(-age_days / 540.0)
        if c.get("doc_status") == "stale":
            fresh *= 0.3
        helpful, wrong = c.get("helpful") or 0, c.get("wrong") or 0
        return {"bm25": round(bm25n, 4), "heading": round(heading, 4),
                "trust": round(self.trust(c.get("domain") or ""), 4), "kind": kind_f, "lang": lang_f,
                "fresh": round(fresh, 4), "user": 1.0 if c.get("engine") == "user" else 0.0,
                "feedback": round((helpful - wrong) / (helpful + wrong + 2.0), 4)}

    @staticmethod
    def _score(ranker: dict, f: Dict[str, float]) -> float:
        z = ranker["bias"] + sum(ranker["weights"].get(k, 0.0) * f.get(k, 0.0) for k in FEATURES)
        return round(_sigmoid(z), 4)

    # ============================================================== sources
    def _ensure_source(self, domain: str) -> None:
        if self.db.execute("SELECT 1 FROM kb_sources WHERE domain=?", (domain,)).fetchone():
            return
        if domain == USER_DOMAIN:
            prior, official = PRIOR_USER, 1
        elif is_official(domain):
            prior, official = PRIOR_OFFICIAL, 1
        else:
            prior, official = PRIOR_DEFAULT, 0
        self.db.execute("INSERT INTO kb_sources(domain, alpha, beta, official, updated) VALUES(?,?,?,?,?)",
                        (domain, prior[0], prior[1], official, self.clock()))

    def trust(self, domain: str) -> float:
        r = self.db.execute("SELECT alpha, beta, updated FROM kb_sources WHERE domain=?", (domain,)).fetchone()
        if r is None:
            a, b = (PRIOR_OFFICIAL if is_official(domain) else PRIOR_USER if domain == USER_DOMAIN
                    else PRIOR_DEFAULT)
        else:
            base_a, base_b = self._prior(domain)
            factor = 2 ** (-max(0., self.clock() - r["updated"]) / (90 * 86400))
            a, b = base_a + (r["alpha"] - base_a) * factor, base_b + (r["beta"] - base_b) * factor
        return a / (a + b)

    def _adjust_source(self, domain: str, good: bool, weight: float = 1.0) -> Tuple[float, float]:
        self._ensure_source(domain)
        before = self.trust(domain)
        prior_a, prior_b = self._prior(domain)
        now = self.clock()
        a, b, updated = self.db.execute("SELECT alpha,beta,updated FROM kb_sources WHERE domain=?",
                                       (domain,)).fetchone()
        factor = 2 ** (-max(0., now - updated) / (90 * 86400))
        self.db.execute("UPDATE kb_sources SET alpha=?,beta=?,updated=? WHERE domain=?",
                        (prior_a + (a-prior_a)*factor + (weight if good else 0),
                         prior_b + (b-prior_b)*factor + (0 if good else weight), now, domain))
        return before, self.trust(domain)

    def sources(self, limit: int = 100) -> List[dict]:
        rows = self.db.execute(
            "SELECT s.domain, s.alpha, s.beta, s.official, COUNT(d.id) AS docs FROM kb_sources s"
            " LEFT JOIN kb_docs d ON d.domain = s.domain AND d.status<>'removed'"
            " GROUP BY s.domain ORDER BY docs DESC, s.domain LIMIT ?", (limit,)).fetchall()
        return [{"domain": r["domain"], "trust": round(self.trust(r["domain"]), 3),
                 "official": bool(r["official"]), "docs": r["docs"],
                 "helpful": round(r["alpha"] - self._prior(r["domain"])[0], 1),
                 "wrong": round(r["beta"] - self._prior(r["domain"])[1], 1)} for r in rows]

    @staticmethod
    def _prior(domain: str) -> Tuple[float, float]:
        if domain == USER_DOMAIN:
            return PRIOR_USER
        return PRIOR_OFFICIAL if is_official(domain) else PRIOR_DEFAULT

    # =============================================================== ranker
    def ranker(self) -> dict:
        r = self.memory.get(RANKER_KEY)
        if not r:
            r = {"weights": dict(DEFAULT_WEIGHTS), "bias": DEFAULT_BIAS, "updates": 0, "history": []}
        for k, v in DEFAULT_WEIGHTS.items():
            r["weights"].setdefault(k, v)
        return r

    def _learn_ranker(self, samples: Sequence[Tuple[Dict[str, float], int]], reason: str) -> Dict[str, float]:
        """One step of online logistic regression per sample. Returns the change per weight."""
        r = self.ranker()
        before = dict(r["weights"])
        for f, y in samples:
            p = _sigmoid(r["bias"] + sum(r["weights"][k] * f.get(k, 0.0) for k in FEATURES))
            g = y - p
            for k in FEATURES:
                w = r["weights"][k] + LEARNING_RATE * g * f.get(k, 0.0) - LEARNING_RATE * 0.002 * r["weights"][k]
                r["weights"][k] = round(max(-6.0, min(8.0, w)), 4)
            r["bias"] = round(max(-8.0, min(4.0, r["bias"] + LEARNING_RATE * g)), 4)
        r["updates"] = int(r.get("updates", 0)) + len(samples)
        delta = {k: round(r["weights"][k] - before[k], 4) for k in FEATURES if abs(r["weights"][k] - before[k]) >= 1e-4}
        r["history"] = (r.get("history") or [])[-49:] + [{"time": self.clock(), "reason": reason, "delta": delta}]
        self.memory.put(RANKER_KEY, r)
        return delta

    # ============================================================== lessons
    def record_lesson(self, question: str, topic: str, lang: str, origin: str, confidence: float,
                      used: Sequence[dict], lesson: dict) -> int:
        cur = self.db.execute(
            "INSERT INTO kb_lessons(time, question, topic, lang, origin, confidence, used, lesson)"
            " VALUES(?,?,?,?,?,?,?,?)",
            (self.clock(), clip(question, 1000), topic, lang, origin, float(confidence),
             json.dumps(list(used)), json.dumps(lesson, ensure_ascii=False)))
        self.memory.commit()
        return cur.lastrowid

    def lesson(self, lesson_id: int) -> Optional[dict]:
        r = self.db.execute("SELECT * FROM kb_lessons WHERE id=?", (lesson_id,)).fetchone()
        if r is None:
            return None
        d = dict(r)
        d["used"] = json.loads(d["used"] or "[]")
        d["lesson"] = json.loads(d["lesson"] or "{}")
        return d

    def feedback(self, lesson_id: int, helpful: bool) -> dict:
        """The user says a lesson helped or was wrong. Updates the passages it
        used, the trust of their sources and the ranker; idempotent per lesson."""
        row = self.lesson(lesson_id)
        if row is None:
            raise KeyError(lesson_id)
        verdict = "helpful" if helpful else "wrong"
        if row["verdict"] in ("helpful", "wrong"):
            return {"repeated": True, "verdict": row["verdict"], "trust": {}, "ranker": {}}
        if row["origin"] == "web-ram":
            from .adaptive import Adaptive
            Adaptive(self.memory, clock=self.clock).feedback(row, helpful)
        used = row["used"]
        primary = [u for u in used if u.get("role") in ("steps", "summary", "definition")] or used
        col = "helpful" if helpful else "wrong"
        for u in primary:
            self.db.execute(f"UPDATE kb_passages SET {col} = {col} + 1 WHERE id=?", (u["pid"],))
        trust = {}
        for domain in sorted({u.get("domain") for u in primary if u.get("domain")}):
            before, after = self._adjust_source(domain, helpful)
            trust[domain] = (round(before, 3), round(after, 3))
        samples = [(u["features"], 1 if helpful else 0) for u in primary if u.get("features")]
        if not helpful:
            # What it did not use but ranked close is not known to be better: only the used ones teach.
            pass
        delta = self._learn_ranker(samples, f"lesson {lesson_id}: {verdict}") if samples else {}
        self.db.execute("UPDATE kb_lessons SET verdict=? WHERE id=?", (verdict, lesson_id))
        self.memory.ucs.audit("knowledge", "feedback", {"lesson": lesson_id, "verdict": verdict,
                                                        "trust": trust, "ranker": delta})
        self.memory.commit()
        return {"repeated": False, "verdict": verdict, "trust": trust, "ranker": delta,
                "passages": len(primary)}

    # =============================================================== errors
    def report_error(self, lesson_id: int, kind: str, detail: str = "") -> dict:
        """Learn from one error. ``kind``: wrong (generic), topic (it answered
        something else), outdated, source (unreliable source), step (one step
        is wrong; ``detail`` = "N: correct text"), correction (``detail`` is
        the correct information). Returns what was learned and done, and
        whether to research again (and how)."""
        row = self.lesson(lesson_id)
        if row is None:
            raise KeyError(lesson_id)
        lang = row["lang"] or "pt-BR"
        pt = lang == "pt-BR"
        topic = row["topic"] or ""
        used = row["used"]
        primary = [u for u in used if u.get("role") in ("steps", "summary", "definition")] or used
        docs = sorted({u["doc_id"] for u in primary if u.get("doc_id")})
        domains = sorted({u.get("domain") for u in primary if u.get("domain") and u.get("domain") != USER_DOMAIN})
        fb = None
        if kind != "step" and row["verdict"] is None:
            fb = self.feedback(lesson_id, False)
        # A reason given after a plain "wrong" refines that error instead of adding another one.
        generic = None
        if kind != "wrong":
            generic = self.db.execute("SELECT id FROM kb_errors WHERE lesson_id=? AND kind='wrong' ORDER BY id DESC"
                                      " LIMIT 1", (lesson_id,)).fetchone()
        research = None
        if kind == "topic":
            n = self.suppress(topic, doc_ids=docs, reason="topic")
            learned = (f"Os {len(docs)} documento(s) usados não respondem a essa pergunta; não vou usá-los de novo para ela."
                       if pt else f"The {len(docs)} document(s) I used do not answer this question; I won't use them for it again.")
            action = (f"{n} trecho(s) bloqueados para este assunto; vou pedir para você reformular."
                      if pt else f"{n} passage(s) blocked for this topic; I'll ask you to rephrase.")
        elif kind == "outdated":
            n = self.mark_stale(docs)
            learned = ("Essas páginas podem estar desatualizadas; passo a preferir conteúdo mais recente para esse assunto."
                       if pt else "Those pages may be out of date; I now prefer more recent content for this topic.")
            action = (f"{n} documento(s) marcados como desatualizados; pesquisando de novo."
                      if pt else f"{n} document(s) marked out of date; researching again.")
            research = {"fresh": True, "exclude_domains": []}
        elif kind == "source":
            changes = {}
            for d in domains:
                before, after = self._adjust_source(d, False, weight=3.0)
                changes[d] = (round(before, 3), round(after, 3))
            self.suppress(topic, doc_ids=docs, reason="source")
            shown = ", ".join(f"{d} {b:.0%}→{a:.0%}" for d, (b, a) in changes.items()) or "—"
            learned = (f"Confiança reduzida: {shown}." if pt else f"Trust lowered: {shown}.")
            action = ("Pesquisando de novo sem essa(s) fonte(s)." if pt else "Researching again without that source.")
            research = {"fresh": False, "exclude_domains": domains}
        elif kind == "step":
            m = re.match(r"^\s*(?:passo|etapa|step)?\s*(\d{1,2})\s*[:.)\-–—]?\s*(.*)$", detail or "", re.I | re.S)
            if not m or not m.group(2).strip():
                raise ValueError("step correction needs 'N: text'")
            index, text = int(m.group(1)), clip(m.group(2), 600)
            steps_use = next((u for u in used if u.get("role") == "steps"), None)
            if not 1 <= index <= row["lesson"].get("step_count", 99):
                raise ValueError("step out of range")
            if steps_use is None:
                raise ValueError("the lesson has no steps")
            self.db.execute("INSERT INTO kb_fixes(time, passage_id, item, text, question) VALUES(?,?,?,?,?)",
                            (self.clock(), steps_use["pid"], index - 1, text, row["question"]))
            if generic is None:
                self.db.execute("UPDATE kb_passages SET wrong = wrong + 1 WHERE id=?", (steps_use["pid"],))
            learned = (f"Passo {index} corrigido: \"{text}\". Vou mostrar a versão corrigida sempre que esse procedimento aparecer."
                       if pt else f"Step {index} corrected: \"{text}\". I'll show the corrected version whenever this procedure comes up.")
            action = ("Correção guardada e aplicada à lição." if pt else "Correction stored and applied to the lesson.")
        elif kind == "correction":
            text = (detail or "").strip()
            if not text:
                raise ValueError("empty correction")
            self.add_note(text, row["question"], lang)
            learned = ("Guardei sua correção como a fonte mais confiável sobre esse assunto."
                       if pt else "I stored your correction as the most trusted source on this topic.")
            action = ("Ela vai aparecer no topo das próximas respostas sobre isso." if pt
                      else "It will appear at the top of the next answers about this.")
        else:   # generic "wrong"
            n = self.suppress(topic, pids=[u["pid"] for u in primary], reason="wrong")
            shown = ", ".join(f"{d} {b:.0%}→{a:.0%}" for d, (b, a) in (fb or {}).get("trust", {}).items())
            learned = ((f"Não vou mais usar esses {n} trecho(s) para esse assunto." + (f" Confiança: {shown}." if shown else ""))
                       if pt else (f"I won't use those {n} passage(s) for this topic again." + (f" Trust: {shown}." if shown else "")))
            action = ("Escolha o que estava errado para eu aprender melhor." if pt
                      else "Tell me what was wrong so I learn better.")
        if generic is not None:
            if kind in ("step", "outdated"):
                # Only one step (or the date) was wrong: the passages themselves come back.
                for u in primary:
                    self.db.execute("DELETE FROM kb_suppress WHERE reason='wrong' AND passage_id=? AND topic=?",
                                    (u["pid"], topic))
            self.db.execute("UPDATE kb_errors SET time=?, kind=?, detail=?, learned=?, action=? WHERE id=?",
                            (self.clock(), kind, clip(detail or "", 600), learned, action, generic["id"]))
            error_id = generic["id"]
        else:
            error_id = self.db.execute(
                "INSERT INTO kb_errors(time, lesson_id, question, topic, kind, detail, learned, action)"
                " VALUES(?,?,?,?,?,?,?,?)",
                (self.clock(), lesson_id, row["question"], topic, kind, clip(detail or "", 600), learned,
                 action)).lastrowid
        self.memory.ucs.audit("knowledge", "error", {"lesson": lesson_id, "kind": kind, "learned": learned,
                                                     "refined": generic is not None})
        self.memory.commit()
        return {"error_id": error_id, "kind": kind, "learned": learned, "action": action,
                "research": research, "feedback": fb}

    def suppress(self, topic: str, pids: Sequence[int] = (), doc_ids: Sequence[int] = (), reason: str = "") -> int:
        now = self.clock()
        n = 0
        for pid in set(pids):
            self.db.execute("INSERT INTO kb_suppress(topic, passage_id, doc_id, time, reason) VALUES(?,?,?,?,?)",
                            (topic, pid, None, now, reason))
            n += 1
        for d in set(doc_ids):
            self.db.execute("INSERT INTO kb_suppress(topic, passage_id, doc_id, time, reason) VALUES(?,?,?,?,?)",
                            (topic, None, d, now, reason))
            n += self.db.execute("SELECT COUNT(*) FROM kb_passages WHERE doc_id=?", (d,)).fetchone()[0]
        self.memory.commit()
        return n

    def suppressed(self, topic: str) -> Tuple[Set[int], Set[int]]:
        key = topic.split()
        pids, docs = set(), set()
        if not key:
            return pids, docs
        for r in self.db.execute("SELECT topic, passage_id, doc_id FROM kb_suppress").fetchall():
            if jaccard(key, (r["topic"] or "").split()) >= 0.6:
                if r["passage_id"] is not None:
                    pids.add(r["passage_id"])
                if r["doc_id"] is not None:
                    docs.add(r["doc_id"])
        return pids, docs

    def fixes_for(self, passage_id: int) -> Dict[int, str]:
        rows = self.db.execute("SELECT item, text FROM kb_fixes WHERE passage_id=? AND active=1 ORDER BY id",
                               (passage_id,)).fetchall()
        return {r["item"]: r["text"] for r in rows}

    def errors(self, limit: int = 50) -> List[dict]:
        rows = self.db.execute("SELECT * FROM kb_errors ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    # ============================================================ rephrases
    def learn_rephrase(self, original: str, query: str) -> None:
        key = topic_key(original)
        if not key:
            return
        self.db.execute("INSERT OR REPLACE INTO kb_rephrase(key, original, query, time, uses) VALUES(?,?,?,?,0)",
                        (key, clip(original, 500), clip(query, 500), self.clock()))
        self.memory.ucs.audit("knowledge", "rephrase", {"original": clip(original, 200), "query": clip(query, 200)})
        self.memory.commit()

    def rephrase(self, text: str) -> Optional[str]:
        key = topic_key(text)
        if not key:
            return None
        r = self.db.execute("SELECT query FROM kb_rephrase WHERE key=?", (key,)).fetchone()
        if r is None:
            return None
        self.db.execute("UPDATE kb_rephrase SET uses = uses + 1 WHERE key=?", (key,))
        return r["query"]

    # ================================================================ queue
    def enqueue(self, question: str, lang: str, error: str = "") -> int:
        key = topic_key(question)
        r = self.db.execute("SELECT id FROM kb_queue WHERE topic=? AND status='pending'", (key,)).fetchone()
        if r is not None:
            self.db.execute("UPDATE kb_queue SET attempts = attempts + 1, last_error=? WHERE id=?",
                            (clip(error, 300), r["id"]))
            self.memory.commit()
            return r["id"]
        cur = self.db.execute("INSERT INTO kb_queue(question, lang, topic, created, last_error) VALUES(?,?,?,?,?)",
                              (clip(question, 1000), lang, key, self.clock(), clip(error, 300)))
        self.memory.commit()
        return cur.lastrowid

    def queue(self, status: str = "pending", limit: int = 50) -> List[dict]:
        rows = self.db.execute("SELECT * FROM kb_queue WHERE status=? ORDER BY id LIMIT ?", (status, limit)).fetchall()
        return [dict(r) for r in rows]

    def queue_done(self, topic: str) -> None:
        self.db.execute("UPDATE kb_queue SET status='done', done=? WHERE topic=? AND status='pending'",
                        (self.clock(), topic))
        self.memory.commit()

    # ================================================================ stats
    def stats(self) -> dict:
        one = lambda sql, *a: self.db.execute(sql, a).fetchone()[0]
        rated = [r[0] for r in self.db.execute(
            "SELECT verdict FROM kb_lessons WHERE verdict IN ('helpful','wrong') ORDER BY id DESC LIMIT 40")]
        recent, before = rated[:20], rated[20:40]
        rate = lambda xs: round(sum(1 for v in xs if v == "helpful") / len(xs), 3) if xs else None
        kinds = {r[0]: r[1] for r in self.db.execute("SELECT kind, COUNT(*) FROM kb_errors GROUP BY kind")}
        return {
            "documents": one("SELECT COUNT(*) FROM kb_docs WHERE status<>'removed' AND engine<>'user'"),
            "passages": one("SELECT COUNT(*) FROM kb_passages"),
            "domains": one("SELECT COUNT(DISTINCT domain) FROM kb_docs WHERE status<>'removed' AND engine<>'user'"),
            "lessons": one("SELECT COUNT(*) FROM kb_lessons"),
            "from_memory": one("SELECT COUNT(*) FROM kb_lessons WHERE origin='memory'"),
            "helpful": one("SELECT COUNT(*) FROM kb_lessons WHERE verdict='helpful'"),
            "wrong": one("SELECT COUNT(*) FROM kb_lessons WHERE verdict='wrong'"),
            "corrections": one("SELECT COUNT(*) FROM kb_docs WHERE engine='user'"),
            "fixes": one("SELECT COUNT(*) FROM kb_fixes WHERE active=1"),
            "errors": sum(kinds.values()), "error_kinds": kinds,
            "queue": one("SELECT COUNT(*) FROM kb_queue WHERE status='pending'"),
            "helpful_rate_recent": rate(recent), "helpful_rate_before": rate(before),
            "ranker_updates": int(self.ranker().get("updates", 0)),
        }

    def topics(self, limit: int = 30) -> List[dict]:
        rows = self.db.execute(
            "SELECT title, url, domain, fetched, modified, status, passages FROM kb_docs"
            " WHERE status<>'removed' AND engine<>'user' ORDER BY fetched DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def about(self, text: str, limit: int = 8) -> List[dict]:
        """Documents read about a subject (for "what did you learn about X?")."""
        words = [w for w in content_words(text) if w not in GENERIC]
        hits = self.search(words, limit=40) if words else []
        seen, out = set(), []
        for c in hits:
            if c["doc_id"] in seen or c["coverage"] < 0.5:
                continue
            seen.add(c["doc_id"])
            out.append({"doc_id": c["doc_id"], "title": c["doc_title"], "url": c["url"], "domain": c["domain"],
                        "fetched": c["fetched"], "modified": c["modified"], "engine": c["engine"]})
            if len(out) >= limit:
                break
        return out


__all__ = ["KnowledgeBase", "build_passages", "domain_of", "is_official", "FEATURES", "USER_DOMAIN"]
