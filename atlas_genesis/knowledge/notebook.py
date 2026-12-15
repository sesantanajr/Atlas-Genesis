"""Personal memory. Reference articles never enter this table, even on a search hit."""
from __future__ import annotations

import hashlib
import re

from .library import normalize, terms
from .textproc import fold, topic_key

DAY = 86400
NOTEBOOK_SCHEMA = """
CREATE TABLE IF NOT EXISTS atlas_notes(
 id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT UNIQUE NOT NULL, title TEXT NOT NULL,
 value TEXT NOT NULL, alternative TEXT, state TEXT NOT NULL, origin TEXT NOT NULL,
 reports INTEGER NOT NULL, reads INTEGER NOT NULL, score REAL NOT NULL,
 observed REAL NOT NULL, last_seen REAL NOT NULL, valid_until REAL, reason TEXT NOT NULL,
 revision INTEGER NOT NULL DEFAULT 1, hay TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS atlas_notes_expiry ON atlas_notes(valid_until);
CREATE TABLE IF NOT EXISTS atlas_picks(
 topic TEXT NOT NULL, article INTEGER NOT NULL, signal INTEGER NOT NULL, changed REAL NOT NULL,
 PRIMARY KEY(topic, article));
"""
# Prevent likely credentials from becoming searchable knowledge. This is a heuristic.
PRIVATE = re.compile(r"\b(?:senha|password|passwd|token|api[ _-]?key|private key|chave (?:privada|secreta)"
                     r"|cpf|cartao de credito|cvv|pin|credit card|codigo de verificacao)\b"
                     r"|\b(?:\d[ -]?){13,19}\b|\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"
                     r"|(?:^|\s)(?:sk-|ghp_|github_pat_)[a-z0-9_-]{12,}", re.I)


def private(text):
    return bool(PRIVATE.search(fold(text)))


def digest(query):
    return hashlib.sha256(normalize(query).encode()).hexdigest()


def weights(db, query, now, policy):
    return {r["article"]: policy.decay(4 * r["signal"], (now - r["changed"]) / DAY)
            for r in db.execute("SELECT * FROM atlas_picks WHERE topic=? AND changed>?",
                                (digest(query), now - 180 * DAY))}


def listing(db, now, query="", limit=80):
    clauses = ["(valid_until IS NULL OR valid_until>?)"]
    args = [now]
    for term in terms(query)[:8] or ([normalize(query)] if query else []):
        clauses.append("instr(hay,?)>0")
        args.append(term)
    rows = db.execute("SELECT * FROM atlas_notes WHERE " + " AND ".join(clauses) +
                      " ORDER BY alternative IS NOT NULL DESC,last_seen DESC,id DESC LIMIT ?", (*args, limit))
    return [{k: r[k] for k in r.keys() if k not in ("hay", "key")} for r in rows]


class Notebook:
    def __init__(self, brain):
        self.brain = brain
        self.db = brain.db
        self.clock = brain.clock

    def collect(self):
        now = self.clock()
        self.db.execute("DELETE FROM atlas_notes WHERE valid_until<=?", (now,))
        self.db.execute("DELETE FROM atlas_picks WHERE changed<?", (now - 180 * DAY,))
        # Explicit decisions and unresolved conflicts are never evicted for popularity.
        self.db.execute("DELETE FROM atlas_notes WHERE id IN (SELECT id FROM atlas_notes "
                        "WHERE state='trial' AND alternative IS NULL ORDER BY score DESC,"
                        "last_seen DESC,id DESC LIMIT -1 OFFSET 512)")
        self.db.execute("DELETE FROM atlas_picks WHERE rowid IN (SELECT rowid FROM atlas_picks "
                        "ORDER BY changed DESC,rowid DESC LIMIT -1 OFFSET 4096)")

    def lookup(self, title):
        return self.db.execute("SELECT * FROM atlas_notes WHERE key=? AND "
                               "(valid_until IS NULL OR valid_until>?)",
                               (normalize(title), self.clock())).fetchone()

    def report(self, title, value, *, pin=False, origin="chat"):
        title, value = title.strip(), value.strip()
        key, now = normalize(title), self.clock()
        if not key or not value or len(title) > 160 or len(value) > 3600 or private(title + " " + value):
            return {"status": "invalid"}
        self.collect()
        old = self.lookup(title)
        # Never allow a new claim to silently replace another, even when the new one is explicit.
        if old and old["alternative"] is not None:
            return {"status": "review", "id": old["id"]}
        if old and old["value"] != value:
            self.db.execute("UPDATE atlas_notes SET alternative=?,valid_until=NULL,reason='conflict',"
                            "revision=revision+1,last_seen=? WHERE key=?", (value, now, key))
            return {"status": "review", "id": old["id"]}
        first = old["observed"] if old else now
        count = min(10000, old["reports"] + 1) if old else 1
        spaced = int(now - first >= DAY)
        affinity = self.brain.affinity(topic_key(title))
        score = self.brain.policy.retention(count, spaced, affinity)
        if pin or (old and old["state"] == "pinned"):
            state, until, reason, score = "pinned", None, "explicit", 1.
        elif score >= .7:
            state, until, reason = "learned", now + 120 * DAY, "spaced"
        else:
            days = 14 if affinity >= .5 else 7
            state, until, reason = "trial", now + days * DAY, "interest" if days == 14 else "recent"
        hay = normalize(title + " " + value)
        self.db.execute(
            "INSERT INTO atlas_notes(key,title,value,state,origin,reports,reads,score,observed,last_seen,"
            "valid_until,reason,hay) VALUES(?,?,?,?,?,?,0,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET "
            "state=excluded.state,reports=excluded.reports,score=excluded.score,last_seen=excluded.last_seen,"
            "valid_until=excluded.valid_until,reason=excluded.reason,revision=revision+1",
            (key, title, value, state, origin, count, score, first, now, until, reason, hay))
        item = self.lookup(title)
        self.collect()
        return {"status": state if self.lookup(title) else "capacity", "id": item["id"],
                "score": round(score, 2), "until": until, "reason": reason}

    def decide(self, note_id, revision, action):
        row = self.db.execute("SELECT * FROM atlas_notes WHERE id=? AND revision=? "
                              "AND (valid_until IS NULL OR valid_until>?)", (note_id, revision, self.clock())).fetchone()
        if not row:
            return {"status": "stale"}
        if action == "delete":
            self.db.execute("DELETE FROM atlas_notes WHERE id=?", (note_id,))
            return {"status": "deleted"}
        if action not in ("keep", "replace") or (action == "replace" and row["alternative"] is None):
            return {"status": "invalid"}
        chosen = row["alternative"] if action == "replace" else row["value"]
        self.db.execute("UPDATE atlas_notes SET value=?,alternative=NULL,state='pinned',reason='verified',"
                        "score=1,valid_until=NULL,revision=revision+1,last_seen=?,hay=?,"
                        "origin='user',reports=1,observed=? WHERE id=?",
                        (chosen, self.clock(), normalize(row["title"] + " " + chosen), self.clock(), note_id))
        return {"status": "pinned"}

    def recall(self, title):
        r = self.lookup(title)
        if r and r["alternative"] is None:
            # A read is not a second observation and cannot postpone expiration.
            self.db.execute("UPDATE atlas_notes SET reads=reads+1 WHERE id=?", (r["id"],))
        return r

    def vote(self, query, article_id, helpful):
        # One revocable vote per association, not one independent vote per click.
        self.db.execute("INSERT OR REPLACE INTO atlas_picks VALUES(?,?,?,?)",
                        (digest(query), article_id, 1 if helpful else -1, self.clock()))
        self.collect()

    def chain(self, name):
        """Walk a declared chain of single prerequisites. Never infer through tentative evidence."""
        path, seen = [name], {normalize(name)}
        for _ in range(12):
            row = self.lookup(path[-1] + " depende de")
            if not row:
                return path, "end"
            if row["alternative"] is not None or row["state"] == "trial":
                return path, "pending"
            path.append(row["value"])
            key = normalize(path[-1])
            if key in seen:
                return path, "cycle"
            seen.add(key)
        return path, "limit"
