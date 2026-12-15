"""Opt-in, bounded evidence memory and topic interest signals on the existing SQLite DB.

Only user turns contribute interest. Cached excerpts are evidence, not instructions.
No network, model, raw page retention, or automatic execution.
"""
from __future__ import annotations

import hashlib
import math
import re
from datetime import datetime, timezone
from .textproc import fold, topic_key
from .notebook import private
from .base import domain_of, is_official

DAY = 86400
MAX_TOPICS = 512
MAX_EVENTS = 4096
MAX_EVIDENCE = 512
TTL = 30 * DAY
SCHEMA = """
CREATE TABLE IF NOT EXISTS atlas_topic_events (
 topic TEXT NOT NULL, label TEXT NOT NULL, day INTEGER NOT NULL, thread TEXT NOT NULL,
 PRIMARY KEY(topic,day,thread));
CREATE INDEX IF NOT EXISTS atlas_topic_days ON atlas_topic_events(day,topic);
CREATE TABLE IF NOT EXISTS atlas_evidence (
 id INTEGER PRIMARY KEY, topic TEXT NOT NULL, url TEXT NOT NULL, title TEXT NOT NULL,
 excerpt TEXT NOT NULL, digest TEXT NOT NULL, captured REAL NOT NULL, expires REAL NOT NULL,
 UNIQUE(topic,url,digest));
CREATE INDEX IF NOT EXISTS atlas_evidence_expiry ON atlas_evidence(expires,topic);
CREATE VIRTUAL TABLE IF NOT EXISTS atlas_evidence_fts USING fts5(
 topic,title,excerpt,content='atlas_evidence',content_rowid='id',tokenize='unicode61 remove_diacritics 2');
CREATE TRIGGER IF NOT EXISTS atlas_evidence_ai AFTER INSERT ON atlas_evidence BEGIN
 INSERT INTO atlas_evidence_fts(rowid,topic,title,excerpt) VALUES(new.id,new.topic,new.title,new.excerpt);
END;
CREATE TRIGGER IF NOT EXISTS atlas_evidence_ad AFTER DELETE ON atlas_evidence BEGIN
 INSERT INTO atlas_evidence_fts(atlas_evidence_fts,rowid,topic,title,excerpt)
 VALUES('delete',old.id,old.topic,old.title,old.excerpt);
END;
"""
# Optional starter aliases, not a database of facts. Unknown research topics are learned on demand.
TAXONOMY = {
    "entra": ("Microsoft Entra ID", None, ("entra id", "azure ad", "microsoft entra", "entra")),
    "conditional_access": ("Conditional Access", "entra", ("conditional access", "acesso condicional")),
    "intune": ("Microsoft Intune", None, ("intune", "endpoint manager")),
    "ios": ("iOS / iPadOS", None, ("ios", "ipados", "iphone", "ipad")),
    "defender": ("Microsoft Defender", None, ("microsoft defender", "defender xdr", "defender")),
    "purview": ("Microsoft Purview", None, ("purview",)),
    "powershell": ("PowerShell", None, ("powershell", "pwsh")),
    "azure": ("Microsoft Azure", None, ("microsoft azure", "azure cloud")),
}
IDENTIFIER = re.compile(r"@|https?://|\b[0-9a-f]{8}-[0-9a-f]{4}-|\b\d{4,}\b|\b(?:eyJ[a-zA-Z0-9_-]{16,}|Bearer\s+\S+)", re.I)


def _safe(text):
    return bool(text and len(text) <= 600 and not private(text) and not IDENTIFIER.search(text))


def known_topics(message):
    words = " " + " ".join(re.findall(r"\w+", fold(message))) + " "
    keys = {k for k, (_, _, aliases) in TAXONOMY.items()
            if any(" " + a + " " in words for a in aliases)}
    for key in list(keys):
        parent = TAXONOMY[key][1]
        while parent:
            keys.add(parent)
            parent = TAXONOMY[parent][1]
    return {key: TAXONOMY[key][0] for key in keys}


class Themes:
    def __init__(self, brain):
        self.brain = brain
        self.db = brain.db
        self.clock = brain.clock

    def _keys(self, message, research_topic=""):
        keys = known_topics(message)
        # A canonical topic key from a real research request, never the whole question.
        if research_topic and _safe(message) and _safe(research_topic) and len(research_topic) <= 100:
            keys["query:" + research_topic] = research_topic
        return keys

    def observe(self, message, thread, research_topic=""):
        if not self.brain.profile().get("topic_learning") or not _safe(message):
            return
        keys = self._keys(message, research_topic)
        day = int(self.clock() // DAY)
        key = hashlib.sha256(thread.encode()).hexdigest()
        self.db.executemany("INSERT OR IGNORE INTO atlas_topic_events VALUES(?,?,?,?)",
                            [(topic, label, day, key) for topic, label in keys.items()])
        self.collect()

    def _scores(self):
        day = int(self.clock() // DAY)
        rows = self.db.execute("SELECT topic,label,day,count(*) AS n FROM atlas_topic_events "
                               "WHERE day BETWEEN ? AND ? GROUP BY topic,label,day", (day-89, day))
        data = {}
        for r in rows:
            item = data.setdefault(r["topic"], {"topic": r["topic"], "label": r["label"], "mass": 0., "days": 0})
            item["mass"] += min(2, r["n"]) * 2 ** (-(day-r["day"])/30)
            item["days"] += 1
        for item in data.values():
            item["score"] = round(1+9*(1-math.exp(-item.pop("mass")/7)), 2)
        return data

    def summary(self):
        data = self._scores()
        return sorted(data.values(), key=lambda r: (-r["score"], r["topic"]))[:30]

    def eligible(self, question, topic):
        scores = self._scores()
        interests = self.brain.profile().get("interests", "")
        known = self._keys(question, topic)
        declared = set(known_topics(interests))
        if declared.intersection(known):
            return True
        if topic and any(topic == topic_key(x) for x in interests.split(",") if x.strip()):
            return True
        return any(scores.get(k, {}).get("days", 0) >= 2 for k in known)

    def store_lesson(self, analysis, lesson):
        # Retention requires explicit consent, relevance, safe topic and nonweak research.
        topic = analysis["topic"]
        if (not self.brain.profile().get("topic_learning") or not self.brain.profile().get("evidence_cache") or not _safe(topic)
                or not _safe(analysis["question"]) or lesson.get("weak") or lesson.get("stale")
                or lesson.get("conflicts") or lesson.get("coverage", 0) < .75
                or lesson.get("confidence", 0) < .6 or not self.eligible(analysis["question"], topic)):
            return 0
        from .adaptive import public_route
        sources = {s["n"]:s for s in lesson.get("sources", [])}
        now = self.clock()
        candidates = []
        for item in lesson.get("summary", [])[:3]:
            source = sources.get(item.get("source"), {})
            url, title, excerpt = source.get("url", ""), source.get("title", ""), item.get("text", "")
            # Domain is derived from URL, not accepted from an external payload.
            if (not public_route(url) or not is_official(domain_of(url))
                    or not _safe(title) or not _safe(excerpt) or len(excerpt)>420):
                continue
            digest = hashlib.sha256(excerpt.encode()).hexdigest()
            candidates.append((topic,url,title,excerpt,digest,now,now+TTL))
        # A newly observed source version invalidates previous cached snippets for that topic.
        # Multiple sentences from the same lesson are inserted together.
        for url in {r[1] for r in candidates}:
            self.db.execute("DELETE FROM atlas_evidence WHERE topic=? AND url=?", (topic,url))
        self.db.executemany("INSERT OR IGNORE INTO atlas_evidence(topic,url,title,excerpt,digest,captured,expires) VALUES(?,?,?,?,?,?,?)", candidates)
        self.collect()
        return len({(r[1],r[4]) for r in candidates})

    def search(self, query, *, exact=False):
        if not self.brain.profile().get("topic_learning") or not self.brain.profile().get("evidence_cache") or not _safe(query):
            return []
        topic = topic_key(query)
        words = list(dict.fromkeys(re.findall(r"\w+", fold(topic))))[:12]
        if not words:
            return []
        match = " OR ".join('"' + w + '"' for w in words)
        sql = ("SELECT e.* FROM atlas_evidence_fts JOIN atlas_evidence e ON e.id=atlas_evidence_fts.rowid "
               "WHERE atlas_evidence_fts MATCH ? AND e.expires>? ")
        args = [match, self.clock()]
        if exact:
            sql += "AND e.topic=? "
            args.append(topic)
        sql += "ORDER BY bm25(atlas_evidence_fts),e.captured DESC LIMIT 6"
        return [dict(r) for r in self.db.execute(sql, args)]

    def forget(self, query):
        keys = set(known_topics(query))
        topic = topic_key(query)
        terms = set(topic.split())
        count = 0
        for table, col in (("atlas_topic_events","topic"),("atlas_evidence","topic")):
            found = [r[0] for r in self.db.execute(f"SELECT DISTINCT {col} FROM {table}")]
            for item in found:
                if item in keys or terms.intersection(item.removeprefix("query:").split()):
                    count += self.db.execute(f"DELETE FROM {table} WHERE {col}=?", (item,)).rowcount
        return count

    def clear(self, *, topics=False):
        self.db.execute("DELETE FROM atlas_evidence")
        if topics:
            self.db.execute("DELETE FROM atlas_topic_events")

    def invalidate(self, *, topic=None, url=None):
        if topic:
            self.db.execute("DELETE FROM atlas_evidence WHERE topic=?", (topic,))
        if url:
            self.db.execute("DELETE FROM atlas_evidence WHERE url=?", (url,))

    def collect(self):
        day = int(self.clock()//DAY)
        self.db.execute("DELETE FROM atlas_topic_events WHERE day<?", (day-89,))
        self.db.execute("DELETE FROM atlas_topic_events WHERE rowid IN (SELECT rowid FROM atlas_topic_events "
                        "ORDER BY day DESC,rowid DESC LIMIT -1 OFFSET ?)", (MAX_EVENTS,))
        self.db.execute("DELETE FROM atlas_topic_events WHERE topic IN (SELECT topic FROM atlas_topic_events "
                        "GROUP BY topic ORDER BY max(day) DESC,topic LIMIT -1 OFFSET ?)", (MAX_TOPICS,))
        self.db.execute("DELETE FROM atlas_evidence WHERE expires<=?", (self.clock(),))
        self.db.execute("DELETE FROM atlas_evidence WHERE id IN (SELECT id FROM atlas_evidence "
                        "ORDER BY captured DESC,id DESC LIMIT -1 OFFSET ?)", (MAX_EVIDENCE,))

    def render(self, rows, lang):
        if not rows:
            return ("Nenhuma evidência válida na memória seletiva." if lang=="pt-BR"
                    else "No valid excerpts in selective memory.")
        header = ("Trechos recuperados da memória (não são uma pesquisa nova; confira as fontes):" if lang=="pt-BR"
                  else "Cached excerpts (not a fresh search; verify the sources):")
        return header + "\n\n" + "\n\n".join(
            f'{r["excerpt"]}\n{r["title"]} — {datetime.fromtimestamp(r["captured"],timezone.utc).date().isoformat()}\n{r["url"]}'
            for r in rows)
