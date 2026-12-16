"""Selective long-term memory. The core never fetches a URL or launches a job."""
from __future__ import annotations

import hashlib
import math
import re
import time

from .base import domain_of, is_official
from .themes import Themes, SCHEMA as THEMES_SCHEMA
from .notebook import Notebook, NOTEBOOK_SCHEMA
from .textproc import fold, topic_key

DAY = 86400
DEFAULTS = {"name": "", "formality": "neutral", "channel": "lab", "quiet": "",
            "interruptions": "changes", "zone": "America/Sao_Paulo", "voice": "direct", "level": "auto", "format": "auto",
            "interests": "", "topic_learning": True, "evidence_cache": False}
SCHEMA = """
CREATE TABLE IF NOT EXISTS atlas_routes (
 topic TEXT, url TEXT, domain TEXT, engine TEXT, uses INTEGER, evidence REAL, learned REAL,
 digest TEXT, due REAL, failures INTEGER DEFAULT 0, checked REAL, outcome TEXT,
 PRIMARY KEY(topic,url));
CREATE INDEX IF NOT EXISTS by_due ON atlas_routes(due);
CREATE TABLE IF NOT EXISTS atlas_edges (
 subject TEXT, predicate TEXT, object TEXT, polarity INTEGER, source TEXT, topic TEXT,
 observed REAL, expires REAL, PRIMARY KEY(subject,predicate,object,source));
CREATE TABLE IF NOT EXISTS atlas_signals (key TEXT PRIMARY KEY, hits INTEGER, seen REAL);
CREATE TABLE IF NOT EXISTS atlas_seed (term TEXT PRIMARY KEY, pt TEXT, en TEXT);
CREATE TABLE IF NOT EXISTS atlas_dialogues (id TEXT PRIMARY KEY, title TEXT, updated REAL);
"""

# The definitions are deliberately small. Operators, calendar and grammar live in code.
SEED = [
    ("tempo", "O tempo permite ordenar eventos. Um minuto tem 60 segundos e uma hora tem 60 minutos.",
     "Time orders events. One minute has 60 seconds and one hour has 60 minutes."),
    ("causa", "Uma causa contribui para um efeito. A ordem de dois eventos, sozinha, não prova causalidade.",
     "A cause contributes to an effect. Sequence alone does not prove causation."),
    ("efeito", "Um efeito é uma consequência. Um mesmo efeito pode ter mais de uma causa.",
     "An effect is a consequence. It can have more than one cause."),
    ("regra", "Uma regra liga condições a uma conclusão. Se todo A é B e X é A, então X é B.",
     "A rule connects conditions to a conclusion. If every A is B and X is A, then X is B."),
    ("contradicao", "Há contradição quando uma afirmação e a sua negação têm apoio. Compare as fontes antes de decidir.",
     "A contradiction has evidence for a claim and its negation. Check both sources before deciding."),
    ("sujeito", "Em uma oração, o sujeito é o termo sobre o qual se faz uma declaração.",
     "A subject is the part of a clause about which a statement is made."),
    ("verbo", "Um verbo pode expressar uma ação, um estado ou um fenômeno.",
     "A verb can express an action, a state or an occurrence."),
    ("porcentagem", "Porcentagem é uma fração de 100. Para calcular 15% de 240, multiplique 240 por 15 e divida por 100.",
     "Percentage means parts per hundred. To find 15% of 240, multiply 240 by 15 and divide by 100."),
    ("url", "Uma URL identifica um recurso na rede. Confira o domínio antes de confiar na fonte.",
     "A URL identifies a resource on a network. Check the domain before trusting the source."),
    ("fonte", "Uma fonte indica a origem de uma informação. Confira autoria, data e evidências independentes.",
     "A source identifies where information came from. Check authorship, date and independent evidence."),
]
ALIASES = dict(zip("time cause effect rule contradiction subject verb percentage url source".split(),
                   [s[0] for s in SEED]))


class Policy:
    """Portable reference for native/policy.rs."""
    engine = "Python"

    @staticmethod
    def affinity(common, left, right):
        return min(common, left, right) / math.sqrt(left * right) if left and right else 0.

    @staticmethod
    def decay(evidence, days):
        return max(-6., min(6., evidence)) * 2 ** (-max(0., days) / 30.)

    def rank(self, evidence, days, similarity):
        w = self.decay(evidence, days)
        return 0. if similarity < .45 else 2.5 * min(1., similarity) * w / (1. + abs(w))

    @staticmethod
    def retention(reports, spaced, affinity):
        return (.28 + .09 * min(max(0, reports - 1), 2) + .34 * min(spaced, 1)
                + .19 * min(1., max(0., affinity)))

    @staticmethod
    def interval(uses, weight, failures):
        if failures:
            return min(30, 2 ** min(5, failures))
        return 3. if weight < 0 else max(3., min(21., 28. / math.sqrt(max(1, uses))))


def fingerprint(data):
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def public_route(url):
    # Background checks must never replay a query string or credentials.
    return bool(re.fullmatch(r"https://[a-zA-Z0-9.-]+(?:/[\w./~%+-]*)?", url or "")
                and len(url) <= 400)


class Adaptive:
    def __init__(self, memory, policy=None, clock=time.time):
        self.memory = memory
        self.db = memory.ucs.db
        self.policy = policy or Policy()
        self.clock = clock
        if not memory.ucs.readonly and not getattr(memory, "_adaptive_ready", False):
            self.db.executescript(SCHEMA + NOTEBOOK_SCHEMA + THEMES_SCHEMA)
            self.db.executemany("INSERT OR REPLACE INTO atlas_seed VALUES(?,?,?)", SEED)
            if not self.db.execute("SELECT 1 FROM atlas_dialogues WHERE id='main'").fetchone():
                history = self.memory.get("dialogue.history") or []
                first = next((m for m in history if m.get("role") == "user"), {})
                self.db.execute("INSERT OR IGNORE INTO atlas_dialogues VALUES('main',?,?)",
                                (first.get("text", "")[:60], history[-1].get("time", 0) if history else 0))
            self.memory.commit()
            memory._adaptive_ready = True
        self.themes = Themes(self)

    def profile(self):
        return {**DEFAULTS, **(self.memory.get("atlas.profile") or {})}

    def similarity(self, left, right):
        a, b = set(left.split()), set(right.split())
        return self.policy.affinity(len(a & b), len(a), len(b))

    def affinity(self, topic):
        interests = self.profile()["interests"].split(",")
        explicit = max((self.similarity(topic, topic_key(x)) for x in interests if x.strip()), default=0.)
        row = self.db.execute("SELECT hits FROM atlas_signals WHERE key=? AND seen>?",
                              (fingerprint(topic), self.clock() - 90 * DAY)).fetchone()
        return max(explicit, min(1., (row[0] - 1) / 3.) if row else 0.)

    def visit(self, topic):
        now = self.clock()
        self.db.execute("INSERT INTO atlas_signals VALUES(?,1,?) ON CONFLICT(key) DO UPDATE SET "
                        "hits=CASE WHEN seen<? THEN 1 ELSE min(hits+1,1000) END,seen=excluded.seen",
                        (fingerprint(topic), now, now - 90 * DAY))
        return bool(topic and self.affinity(topic) > 0.)

    def routes(self, topic):
        now = self.clock()
        best = {}
        for r in self.db.execute("SELECT * FROM atlas_routes"):
            similarity = self.similarity(topic, r["topic"])
            w = self.policy.rank(r["evidence"], (now - r["learned"]) / DAY, similarity)
            if abs(w) < .05:
                continue
            key = r["url"]
            if key not in best or abs(w) > abs(best[key]["score"]):
                best[key] = {"url": key, "domain": r["domain"], "engine": r["engine"],
                             "score": round(w, 4), "exact": similarity > .999, "digest": r["digest"]}
        return sorted(best.values(), key=lambda r: -abs(r["score"]))[:32]

    def reinforce(self, topic, url, engine, delta, digest="", visit=True):
        if not topic or not public_route(url):
            return
        now = self.clock()
        old = self.db.execute("SELECT * FROM atlas_routes WHERE topic=? AND url=?", (topic, url)).fetchone()
        weight = self.policy.decay(old["evidence"], (now - old["learned"]) / DAY) if old else 0.
        uses = (old["uses"] if old else 0) + int(visit or not old)
        weight = max(-6., min(6., weight + delta))
        due = now + DAY * self.policy.interval(uses, weight, 0)
        self.db.execute("INSERT OR REPLACE INTO atlas_routes VALUES(?,?,?,?,?,?,?,?,?,0,?,?)",
                        (topic, url, domain_of(url), engine, uses, weight, now,
                         digest or (old["digest"] if old else ""), due,
                         old["checked"] if old else None, "positive" if delta > 0 else "negative"))

    def feedback(self, row, helpful):
        topic = row["topic"]
        for r in row["lesson"].get("routes", []):
            self.reinforce(topic, r["url"], r["engine"], 2. if helpful else -3., r["digest"], False)
            if not helpful:
                self.db.execute("DELETE FROM atlas_edges WHERE source=? AND topic=?", (r["url"], topic))
        if not helpful and topic:
            self.themes.invalidate(topic=topic)
        if helpful and topic:
            self.db.execute("UPDATE atlas_signals SET hits=max(2,hits) WHERE key=?", (fingerprint(topic),))
        stats = self.memory.get("atlas.style_stats") or {}
        style = row["lesson"].get("style")
        if style:
            item = stats.setdefault(style, [0, 0])
            item[int(not helpful)] += 1
            self.memory.ucs.set_meta("atlas.style_stats", stats)

    def collect(self):
        Notebook(self).collect()
        self.themes.collect()
        now = self.clock()
        self.db.execute("DELETE FROM atlas_signals WHERE seen<?", (now - 90 * DAY,))
        self.db.execute("DELETE FROM atlas_routes WHERE learned<?", (now - 180 * DAY,))
        self.db.execute("DELETE FROM atlas_edges WHERE expires<=?", (now,))
        for table, order, cap in (("atlas_signals", "seen", 512), ("atlas_routes", "learned", 512),
                                  ("atlas_edges", "observed", 1024)):
            self.db.execute(f"DELETE FROM {table} WHERE rowid IN (SELECT rowid FROM {table} "
                            f"ORDER BY {order} DESC,rowid DESC LIMIT -1 OFFSET ?)", (cap,))
        # Old web episodes carry only cite/feature metadata. Keep recent feedback targets.
        if not self.db.execute("SELECT 1 FROM sqlite_master WHERE name='kb_lessons'").fetchone():
            self.memory.commit()
            return
        self.db.execute("DELETE FROM kb_lessons WHERE origin='web-ram' AND id NOT IN "
                        "(SELECT id FROM kb_lessons ORDER BY id DESC LIMIT 500)")
        self.db.execute("DELETE FROM kb_suppress WHERE passage_id<0 AND time<?", (now - 30 * DAY,))
        self.memory.commit()

    def next_check(self):
        now = self.clock()
        if now < (self.memory.get("atlas.next_check") or 0):
            return None
        candidates = []
        for row in self.db.execute("SELECT * FROM atlas_routes WHERE due<=? AND uses>=2", (now,)):
            if not is_official(row["domain"]) or not public_route(row["url"]):
                continue
            affinity = self.affinity(row["topic"])
            if affinity:
                candidates.append((affinity * math.log1p(row["uses"]) + (now - row["due"]) / DAY, dict(row)))
        if not candidates:
            return None
        # Reserve before sending, including across crashes/restarts.
        self.memory.put("atlas.next_check", now + 900)
        return max(candidates, key=lambda x: x[0])[1]

    def checked(self, task, digest):
        now = self.clock()
        old = self.db.execute("SELECT * FROM atlas_routes WHERE topic=? AND url=?",
                              (task["topic"], task["url"])).fetchone()
        if not old or old["learned"] != task["learned"] or old["digest"] != task["digest"]:
            return "superseded"
        failures = 0 if digest else old["failures"] + 1
        weight = self.policy.decay(old["evidence"], (now - old["learned"]) / DAY)
        outcome = "unavailable" if not digest else "unchanged"
        if digest and digest != old["digest"]:
            # A change invalidates conclusions. It never proves the opposite.
            outcome = "changed"
            weight = 0.
            self.db.execute("DELETE FROM atlas_edges WHERE source=?", (task["url"],))
            self.themes.invalidate(url=task["url"])
        due = now + DAY * self.policy.interval(old["uses"], weight, failures)
        self.db.execute("UPDATE atlas_routes SET digest=?, due=?, failures=?, checked=?, outcome=?, "
                        "evidence=CASE WHEN ?='changed' THEN 0 ELSE evidence END WHERE topic=? AND url=?",
                        (digest or old["digest"], due, failures, now, outcome, outcome, task["topic"], task["url"]))
        self.memory.ucs.audit("sleep", outcome, {"domain": old["domain"]})
        self.memory.commit()
        return outcome

    def summary(self):
        data = {"profile": self.profile(), "engine": self.policy.engine,
                "style_stats": self.memory.get("atlas.style_stats") or {}}
        data["counts"] = {k: self.db.execute(f"SELECT count(*) FROM atlas_{k}").fetchone()[0]
                          for k in ("routes", "edges", "seed")}
        data["routes"] = [dict(r, strength=round(self.policy.decay(r["evidence"],
                                 (self.clock()-r["learned"]) / DAY), 2)) for r in self.db.execute(
            "SELECT * FROM atlas_routes ORDER BY learned DESC LIMIT 20")]
        data["edges"] = [dict(r) for r in self.db.execute(
            "SELECT * FROM atlas_edges WHERE expires>? ORDER BY observed DESC LIMIT 30", (self.clock(),))]
        data["themes"] = self.themes.summary()
        data["evidence_count"] = self.db.execute("SELECT count(*) FROM atlas_evidence WHERE expires>?", (self.clock(),)).fetchone()[0]
        return data
