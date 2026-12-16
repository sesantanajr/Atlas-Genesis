"""Universal Cognitive Substrate (UCS) - persistent typed knowledge graph.

Every piece of knowledge - an abstraction, a program, a task, an entity of the
world, a fact - is a *node* with a stable identifier, a kind, an optional ACR
payload and type, an epistemic status, a confidence and provenance. Nodes are
linked by typed, weighted *edges*. Propositional knowledge lives in the
``facts`` table with explicit status, source and validity interval, so the
system can tell verified facts from reports, hypotheses, inferences and
obsolete information, and can hold contradictions instead of overwriting.

Storage is a single SQLite file (WAL mode): local, portable, crash-safe and
cheap on CPU-only machines.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sqlite3
import time
from typing import Iterable, List, Optional

EPISTEMIC_STATUSES = ("verified", "reported", "hypothesis", "inferred", "obsolete")

SCHEMA = """
CREATE TABLE IF NOT EXISTS nodes (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    label TEXT,
    acr TEXT,
    type TEXT,
    status TEXT NOT NULL DEFAULT 'hypothesis',
    confidence REAL NOT NULL DEFAULT 0.5,
    provenance TEXT,
    uses INTEGER NOT NULL DEFAULT 0,
    data TEXT,
    created_at REAL,
    updated_at REAL
);
CREATE INDEX IF NOT EXISTS nodes_kind ON nodes(kind);
CREATE TABLE IF NOT EXISTS edges (
    src TEXT NOT NULL,
    rel TEXT NOT NULL,
    dst TEXT NOT NULL,
    weight REAL NOT NULL DEFAULT 1.0,
    provenance TEXT,
    created_at REAL,
    PRIMARY KEY (src, rel, dst)
);
CREATE INDEX IF NOT EXISTS edges_dst ON edges(dst, rel);
CREATE TABLE IF NOT EXISTS predicates (
    name TEXT PRIMARY KEY,
    functional INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS facts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject TEXT NOT NULL,
    predicate TEXT NOT NULL,
    object TEXT NOT NULL,
    status TEXT NOT NULL,
    source TEXT,
    confidence REAL NOT NULL,
    valid_from REAL,
    valid_to REAL,
    contested INTEGER NOT NULL DEFAULT 0,
    created_at REAL
);
CREATE INDEX IF NOT EXISTS facts_sp ON facts(subject, predicate);
CREATE TABLE IF NOT EXISTS episodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task TEXT, domain TEXT, signature TEXT, type_sig TEXT, examples TEXT,
    solved INTEGER, program TEXT, strategy TEXT, candidates INTEGER,
    cpu_s REAL, confidence REAL, correct INTEGER, library_version TEXT,
    features TEXT, created_at REAL
);
CREATE INDEX IF NOT EXISTS episodes_sig ON episodes(signature);
CREATE INDEX IF NOT EXISTS episodes_type ON episodes(type_sig, solved);
CREATE TABLE IF NOT EXISTS library_versions (
    version TEXT PRIMARY KEY, parent TEXT, records TEXT, status TEXT,
    change TEXT, evidence TEXT, created_at REAL
);
CREATE TABLE IF NOT EXISTS proposals (
    id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, target TEXT, risk TEXT,
    payload TEXT, status TEXT, evidence TEXT, created_at REAL,
    decided_at REAL, decided_by TEXT
);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS audit (
    seq INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, actor TEXT, action TEXT,
    detail TEXT, prev_hash TEXT, hash TEXT
);
"""


class Substrate:
    """Thin, explicit data-access layer over SQLite."""

    def __init__(self, path: str = ":memory:", readonly: bool = False):
        """Open (and if needed create) the substrate.

        ``readonly=True`` opens an existing database file through SQLite's
        read-only mode: every write fails inside SQLite itself, whatever the
        caller tries. Readers in other threads (for example a user interface)
        use this while one writer owns the read-write connection; WAL mode
        lets them read the last committed state without blocking it.
        """
        self.path = path
        self.readonly = readonly
        if readonly:
            if path == ":memory:":
                raise ValueError("read-only access needs a database file")
            uri = pathlib.Path(path).resolve().as_uri() + "?mode=ro"
            self.db = sqlite3.connect(uri, uri=True)
            self.db.row_factory = sqlite3.Row
            return
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        if path != ":memory:":
            self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=NORMAL")
        try:
            self.db.executescript(SCHEMA)
            self._upgrade_evidence()
        except BaseException:
            self.db.close()
            raise

    def _upgrade_evidence(self) -> None:
        """Transactional, additive upgrade. Never run on reader connections."""
        if self.get_meta("evidence_schema") == 1:
            return
        with self.db as db:
            db.execute("BEGIN IMMEDIATE")
            if self.get_meta("evidence_schema") == 1:
                return
            db.execute("ALTER TABLE episodes ADD COLUMN context TEXT NOT NULL DEFAULT 'local'")
            db.execute("ALTER TABLE episodes ADD COLUMN hypothesis TEXT NOT NULL DEFAULT 'acr1'")
            db.execute("ALTER TABLE episodes ADD COLUMN analysis TEXT")
            db.execute("ALTER TABLE episodes ADD COLUMN duplicate_of INTEGER REFERENCES episodes(id)")
            db.execute("""UPDATE episodes SET hypothesis=library_version
                          WHERE instr(program, '(abs_') > 0 AND library_version IS NOT NULL""")
            db.execute("""CREATE INDEX episodes_identity ON episodes
                          (context,domain,signature,program,hypothesis)""")
            db.execute("""CREATE TABLE feedback_events(
                          id INTEGER PRIMARY KEY, event_key TEXT UNIQUE,
                          episode INTEGER NOT NULL REFERENCES episodes(id),
                          correct INTEGER NOT NULL, origin TEXT NOT NULL, created_at REAL)""")
            db.execute("""INSERT INTO feedback_events(episode,correct,origin,created_at)
                          SELECT id,correct,'legacy',created_at FROM episodes
                          WHERE correct IS NOT NULL ORDER BY id""")
            # An old file has no order of judgements. A conflict needs explicit revision.
            db.execute("""UPDATE episodes AS e SET correct=(
                          SELECT MIN(c.correct) FROM episodes c
                          WHERE c.context=e.context AND c.domain=e.domain
                          AND c.signature=e.signature AND c.program=e.program
                          AND c.hypothesis=e.hypothesis) WHERE solved=1""")
            self.set_meta("evidence_schema", 1)
            if db.execute("SELECT 1 FROM episodes LIMIT 1").fetchone():
                self.audit("atlas", "migrate_evidence", {"schema": 1})

    def close(self) -> None:
        if not self.readonly:
            self.db.commit()
        self.db.close()

    def commit(self) -> None:
        if not self.readonly:
            self.db.commit()

    # ------------------------------------------------------------------ nodes
    def upsert_node(self, node_id: str, kind: str, label: str = "", acr: str = "",
                    type_: str = "", status: str = "hypothesis", confidence: float = 0.5,
                    provenance: Optional[dict] = None, data: Optional[dict] = None) -> None:
        now = time.time()
        self.db.execute(
            """INSERT INTO nodes(id, kind, label, acr, type, status, confidence,
                                 provenance, data, created_at, updated_at)
               VALUES(?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET label=excluded.label, acr=excluded.acr,
                 type=excluded.type, status=excluded.status,
                 confidence=excluded.confidence, data=excluded.data,
                 updated_at=excluded.updated_at""",
            (node_id, kind, label, acr, type_, status, confidence,
             json.dumps(provenance or {}), json.dumps(data or {}), now, now))

    def node(self, node_id: str) -> Optional[sqlite3.Row]:
        return self.db.execute("SELECT * FROM nodes WHERE id=?", (node_id,)).fetchone()

    def nodes(self, kind: Optional[str] = None, status: Optional[str] = None) -> List[sqlite3.Row]:
        q = "SELECT * FROM nodes WHERE 1=1"
        args: list = []
        if kind:
            q += " AND kind=?"
            args.append(kind)
        if status:
            q += " AND status=?"
            args.append(status)
        return self.db.execute(q + " ORDER BY created_at", args).fetchall()

    def bump_uses(self, node_id: str, n: int = 1) -> None:
        self.db.execute("UPDATE nodes SET uses = uses + ? WHERE id=?", (n, node_id))

    def set_status(self, node_id: str, status: str) -> None:
        self.db.execute("UPDATE nodes SET status=?, updated_at=? WHERE id=?",
                        (status, time.time(), node_id))

    # ------------------------------------------------------------------ edges
    def link(self, src: str, rel: str, dst: str, weight: float = 1.0,
             provenance: Optional[dict] = None) -> None:
        self.db.execute(
            """INSERT INTO edges(src, rel, dst, weight, provenance, created_at)
               VALUES(?,?,?,?,?,?)
               ON CONFLICT(src, rel, dst) DO UPDATE SET weight = edges.weight + excluded.weight""",
            (src, rel, dst, weight, json.dumps(provenance or {}), time.time()))

    def neighbors(self, node_id: str, rel: Optional[str] = None,
                  direction: str = "out") -> List[sqlite3.Row]:
        col, other = ("src", "dst") if direction == "out" else ("dst", "src")
        q = f"SELECT {other} AS id, rel, weight FROM edges WHERE {col}=?"
        args: list = [node_id]
        if rel:
            q += " AND rel=?"
            args.append(rel)
        return self.db.execute(q, args).fetchall()

    # ------------------------------------------------------------------ facts
    def declare_predicate(self, name: str, functional: bool) -> None:
        self.db.execute("INSERT OR REPLACE INTO predicates(name, functional) VALUES(?,?)",
                        (name, int(functional)))

    def is_functional(self, predicate: str) -> bool:
        r = self.db.execute("SELECT functional FROM predicates WHERE name=?",
                            (predicate,)).fetchone()
        return bool(r and r[0])

    def insert_fact(self, subject, predicate, obj, status, source, confidence,
                    valid_from, valid_to) -> int:
        cur = self.db.execute(
            """INSERT INTO facts(subject, predicate, object, status, source, confidence,
                                 valid_from, valid_to, created_at)
               VALUES(?,?,?,?,?,?,?,?,?)""",
            (subject, predicate, obj, status, source, confidence, valid_from, valid_to,
             time.time()))
        return int(cur.lastrowid)

    def facts(self, subject: Optional[str] = None, predicate: Optional[str] = None,
              statuses: Optional[Iterable[str]] = None) -> List[sqlite3.Row]:
        q = "SELECT * FROM facts WHERE 1=1"
        args: list = []
        if subject is not None:
            q += " AND subject=?"
            args.append(subject)
        if predicate is not None:
            q += " AND predicate=?"
            args.append(predicate)
        if statuses:
            st = list(statuses)
            q += " AND status IN (" + ",".join("?" * len(st)) + ")"
            args.extend(st)
        return self.db.execute(q + " ORDER BY id", args).fetchall()

    def update_fact(self, fact_id: int, **fields) -> None:
        cols = ", ".join(f"{k}=?" for k in fields)
        self.db.execute(f"UPDATE facts SET {cols} WHERE id=?", (*fields.values(), fact_id))

    # ------------------------------------------------------------------- meta
    def get_meta(self, key: str, default=None):
        r = self.db.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return json.loads(r[0]) if r else default

    def set_meta(self, key: str, value) -> None:
        self.db.execute("INSERT OR REPLACE INTO meta(key, value) VALUES(?,?)",
                        (key, json.dumps(value)))

    # ------------------------------------------------------------------ audit
    def audit(self, actor: str, action: str, detail: dict) -> str:
        """Append to the hash-chained, append-only audit log."""
        last = self.db.execute("SELECT hash FROM audit ORDER BY seq DESC LIMIT 1").fetchone()
        prev = last[0] if last else "genesis"
        ts = time.time()
        body = json.dumps({"ts": ts, "actor": actor, "action": action, "detail": detail,
                           "prev": prev}, sort_keys=True, default=str)
        h = hashlib.sha256(body.encode()).hexdigest()
        self.db.execute(
            "INSERT INTO audit(ts, actor, action, detail, prev_hash, hash) VALUES(?,?,?,?,?,?)",
            (ts, actor, action, json.dumps(detail, sort_keys=True, default=str), prev, h))
        return h

    def verify_audit(self) -> bool:
        prev = "genesis"
        for r in self.db.execute("SELECT * FROM audit ORDER BY seq"):
            body = json.dumps({"ts": r["ts"], "actor": r["actor"], "action": r["action"],
                               "detail": json.loads(r["detail"]), "prev": prev},
                              sort_keys=True, default=str)
            if r["prev_hash"] != prev or hashlib.sha256(body.encode()).hexdigest() != r["hash"]:
                return False
            prev = r["hash"]
        return True

    def storage_bytes(self) -> int:
        page_size = self.db.execute("PRAGMA page_size").fetchone()[0]
        page_count = self.db.execute("PRAGMA page_count").fetchone()[0]
        return int(page_size * page_count)
