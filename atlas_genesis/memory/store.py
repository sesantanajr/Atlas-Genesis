"""Universal cognitive memory.

One store, several *dimensions* - all backed by the same substrate:

* episodic       ``episodes``          what was attempted, how, at what cost, outcome
* procedural     ``library_versions``  compiled abstractions (versioned)
                 + solved programs     reusable procedures indexed by type signature
* semantic       ``facts`` / ``nodes`` propositions and concepts with provenance
* temporal       facts' validity intervals; versions; timestamps
* metacognitive  ``meta``              calibrator weights, strategy statistics
* abstract       abstraction nodes linked to the episodes they were derived from

The memory distinguishes verified facts, third-party reports, hypotheses,
inferences and obsolete information; contradictions are *kept and flagged*,
then resolved by evidence, never silently overwritten.
"""
from __future__ import annotations

import json
import time
from typing import Dict, List, Optional

from ..compiler.abstraction import CorpusItem
from ..compiler.library import Library, abstraction_record
from ..representation import types as T
from ..representation.expr import concept_id, operators_used, parse_sexpr, to_sexpr
from ..substrate.graph import EPISTEMIC_STATUSES, Substrate

STATUS_WEIGHT = {"verified": 1.0, "reported": 0.6, "inferred": 0.5, "hypothesis": 0.3,
                 "obsolete": 0.0}


class Memory:
    def __init__(self, path: str = ":memory:", readonly: bool = False):
        """``readonly=True`` opens an existing memory file for reading only
        (see :class:`~atlas_genesis.substrate.graph.Substrate`)."""
        self.ucs = Substrate(path, readonly=readonly)

    def close(self) -> None:
        self.ucs.close()

    def commit(self) -> None:
        self.ucs.commit()

    # ============================================================== episodic
    def record_episode(self, task, result, features: Optional[List[float]] = None) -> int:
        program = result.program_text if result.solved else None
        cur = self.ucs.db.execute(
            """INSERT INTO episodes(task, domain, signature, type_sig, examples, solved,
                 program, strategy, candidates, cpu_s, confidence, correct,
                 library_version, features, created_at)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (task.name, task.domain, task.signature(), task.type_signature(),
             json.dumps([list(map(_jsonable, ins)) + [_jsonable(out)]
                         for ins, out in task.examples]),
             int(result.solved), program, result.strategy, result.candidates,
             result.cpu_s, result.confidence, None, result.library_version,
             json.dumps(features or []), time.time()))
        eid = int(cur.lastrowid)
        tnode = "task:" + task.signature()
        self.ucs.upsert_node(tnode, "task", label=task.name, type_=task.type_signature(),
                             status="verified", confidence=1.0,
                             provenance={"domain": task.domain})
        if result.solved:
            pid = "prog:" + concept_id(result.program)
            self.ucs.upsert_node(pid, "program", acr=program, type_=task.type_signature(),
                                 status="verified", confidence=result.confidence,
                                 provenance={"episode": eid})
            self.ucs.link(tnode, "solved_by", pid)
            for name in set(operators_used(result.program)):
                if name.startswith("abs_"):
                    self.ucs.link(pid, "uses", "abs:" + name)
                    self.ucs.bump_uses("abs:" + name)
        self.ucs.commit()
        return eid

    def set_feedback(self, episode_id: int, correct: bool) -> None:
        self.ucs.db.execute("UPDATE episodes SET correct=? WHERE id=?",
                            (int(bool(correct)), episode_id))
        self.ucs.commit()

    def episodes(self, solved: Optional[bool] = None, limit: int = 10_000) -> List[dict]:
        q = "SELECT * FROM episodes"
        args: list = []
        if solved is not None:
            q += " WHERE solved=?"
            args.append(int(solved))
        q += " ORDER BY id DESC LIMIT ?"
        args.append(limit)
        return [dict(r) for r in self.ucs.db.execute(q, args).fetchall()]

    def episode(self, episode_id: int) -> Optional[dict]:
        r = self.ucs.db.execute("SELECT * FROM episodes WHERE id=?", (episode_id,)).fetchone()
        return dict(r) if r else None

    def timeline(self, limit: int = 5_000) -> List[dict]:
        """The latest ``limit`` episodes in chronological order, without the
        bulky columns (examples, features)."""
        rows = self.ucs.db.execute(
            """SELECT id, task, domain, solved, program, strategy, candidates, cpu_s,
                      confidence, correct, library_version, created_at
               FROM episodes ORDER BY id DESC LIMIT ?""", (limit,)).fetchall()
        return [dict(r) for r in reversed(rows)]

    def confirmed_tasks(self, limit: int = 12) -> list:
        """Tasks whose stored solution was confirmed correct by feedback,
        newest first, one per task signature."""
        rows = self.ucs.db.execute(
            """SELECT task, domain, signature, type_sig, examples, MAX(id) AS id
               FROM episodes WHERE solved=1 AND correct=1
               GROUP BY signature ORDER BY id DESC LIMIT ?""", (limit,)).fetchall()
        return [self.task_from_row(dict(r)) for r in rows]

    def recall(self, signature: str) -> Optional[tuple]:
        """Exact episodic recall of a solution for an identical task."""
        r = self.ucs.db.execute(
            """SELECT program FROM episodes WHERE signature=? AND solved=1
               AND (correct IS NULL OR correct=1) ORDER BY id DESC LIMIT 1""",
            (signature,)).fetchone()
        return parse_sexpr(r[0]) if r else None

    def procedures_for(self, type_sig: str, limit: int = 200) -> List[tuple]:
        """Known procedures for tasks of the same type, most reused first."""
        rows = self.ucs.db.execute(
            """SELECT program, COUNT(*) AS n FROM episodes
               WHERE type_sig=? AND solved=1 AND (correct IS NULL OR correct=1)
               GROUP BY program ORDER BY n DESC, MIN(id) LIMIT ?""",
            (type_sig, limit)).fetchall()
        return [parse_sexpr(r[0]) for r in rows]

    def corpus(self, limit: int = 400) -> List[CorpusItem]:
        """Latest validated solution per task, used for consolidation."""
        rows = self.ucs.db.execute(
            """SELECT task, domain, program, type_sig, MAX(id) AS id FROM episodes
               WHERE solved=1 AND strategy='search' AND (correct IS NULL OR correct=1)
               GROUP BY task ORDER BY id DESC LIMIT ?""", (limit,)).fetchall()
        items = []
        for r in rows:
            ins = r["type_sig"].split(" -> ", 1)[0].strip()[1:-1]
            input_types = tuple(T.parse(s) for s in _split_types(ins))
            items.append(CorpusItem(r["task"], parse_sexpr(r["program"]), input_types,
                                    r["domain"]))
        return items

    def unsolved_tasks(self, limit: int = 10) -> List[dict]:
        """Tasks attempted but never solved (candidates for revisiting)."""
        rows = self.ucs.db.execute(
            """SELECT task, domain, signature, type_sig, examples, MAX(id) AS id
               FROM episodes e WHERE solved=0 AND NOT EXISTS (
                   SELECT 1 FROM episodes e2 WHERE e2.signature=e.signature AND e2.solved=1)
               GROUP BY signature ORDER BY id DESC LIMIT ?""", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def solved_since(self, episode_id: int) -> int:
        return self.ucs.db.execute(
            "SELECT COUNT(*) FROM episodes WHERE solved=1 AND id>?", (episode_id,)).fetchone()[0]

    def last_episode_id(self) -> int:
        r = self.ucs.db.execute("SELECT MAX(id) FROM episodes").fetchone()
        return int(r[0] or 0)

    @staticmethod
    def task_from_row(row: dict):
        """Rebuild a Task from a stored episode (types restored explicitly)."""
        from ..core.task import Task, normalize_value
        ins_text, out_text = row["type_sig"].split(" -> ", 1)
        input_types = tuple(T.parse(s) for s in _split_types(ins_text.strip()[1:-1]))
        output_type = T.parse(out_text)
        examples = []
        for ex in json.loads(row["examples"]):
            *ins, out = ex
            examples.append((tuple(_restore(v, t) for v, t in zip(ins, input_types)),
                             _restore(out, output_type)))
        return Task(row["task"], examples, domain=row["domain"], input_types=input_types,
                    output_type=output_type)

    def deduplicate_episodes(self) -> int:
        """Merge exact duplicate episodes (same task signature and program)."""
        db = self.ucs.db
        before = db.execute("SELECT COUNT(*) FROM episodes").fetchone()[0]
        db.execute(
            """DELETE FROM episodes WHERE id NOT IN (
                 SELECT MAX(id) FROM episodes GROUP BY signature, program, solved)""")
        self.ucs.commit()
        return before - db.execute("SELECT COUNT(*) FROM episodes").fetchone()[0]

    # ============================================================ procedural
    def save_library(self, lib: Library, parent: Optional[str], change: dict,
                     evidence: dict, status: str = "active") -> str:
        version = lib.version
        db = self.ucs.db
        if status == "active":
            db.execute("UPDATE library_versions SET status='superseded' WHERE status='active'")
        db.execute(
            """INSERT OR REPLACE INTO library_versions(version, parent, records, status,
                 change, evidence, created_at) VALUES(?,?,?,?,?,?,?)""",
            (version, parent, json.dumps(lib.to_records()), status,
             json.dumps(change, default=str), json.dumps(evidence, default=str), time.time()))
        if status == "active":
            for op in lib.abstractions:
                self.ucs.upsert_node(
                    "abs:" + op.name, "abstraction", label=op.name, acr=to_sexpr(op.body),
                    type_=" , ".join(T.show(p) for p in op.params) + " => " + T.show(op.ret),
                    status="archived" if op.meta.get("archived") else "verified",
                    confidence=1.0, provenance={"version": version},
                    data={"meta": op.meta})
                for task in op.meta.get("tasks", []):
                    self.ucs.link("abs:" + op.name, "derived_from", "taskname:" + task)
        self.ucs.commit()
        return version

    def active_library(self) -> Optional[Library]:
        r = self.ucs.db.execute(
            "SELECT records FROM library_versions WHERE status='active'").fetchone()
        return Library.from_records(json.loads(r[0])) if r else None

    def library_history(self) -> List[dict]:
        return [dict(r) for r in self.ucs.db.execute(
            "SELECT version, parent, status, change, created_at FROM library_versions "
            "ORDER BY created_at")]

    def library_versions(self) -> List[dict]:
        """Every library version with its change, gate evidence and size."""
        out = []
        for r in self.ucs.db.execute(
                "SELECT version, parent, records, status, change, evidence, created_at "
                "FROM library_versions ORDER BY created_at"):
            abstractions = json.loads(r["records"])   # a library stores only its abstractions
            out.append({
                "version": r["version"], "parent": r["parent"], "status": r["status"],
                "change": json.loads(r["change"] or "{}"),
                "evidence": json.loads(r["evidence"] or "{}"),
                "created_at": r["created_at"],
                "abstractions": len(abstractions),
                "active_abstractions": sum(1 for x in abstractions
                                           if not (x.get("meta") or {}).get("archived")),
            })
        return out

    def library_at(self, version: str) -> Optional[Library]:
        r = self.ucs.db.execute("SELECT records FROM library_versions WHERE version=?",
                                (version,)).fetchone()
        return Library.from_records(json.loads(r[0])) if r else None

    def rollback(self, version: str) -> Library:
        db = self.ucs.db
        r = db.execute("SELECT records FROM library_versions WHERE version=?",
                       (version,)).fetchone()
        if r is None:
            raise KeyError(f"unknown library version {version}")
        db.execute("UPDATE library_versions SET status='rolled_back' WHERE status='active'")
        db.execute("UPDATE library_versions SET status='active' WHERE version=?", (version,))
        self.ucs.commit()
        return Library.from_records(json.loads(r[0]))

    def abstraction_uses(self) -> Dict[str, int]:
        return {r["label"]: r["uses"] for r in self.ucs.nodes(kind="abstraction")}

    # ============================================================== semantic
    def assert_fact(self, subject: str, predicate: str, obj: str, status: str = "reported",
                    source: str = "user", confidence: float = 0.7,
                    valid_from: Optional[float] = None,
                    valid_to: Optional[float] = None) -> dict:
        if status not in EPISTEMIC_STATUSES:
            raise ValueError(f"status must be one of {EPISTEMIC_STATUSES}")
        current = [f for f in self.ucs.facts(subject, predicate)
                   if f["status"] != "obsolete" and f["valid_to"] is None]
        fid = self.ucs.insert_fact(subject, predicate, obj, status, source, confidence,
                                   valid_from, valid_to)
        out = {"id": fid, "contradiction": False, "superseded": []}
        if self.ucs.is_functional(predicate):
            for f in current:
                if f["object"] == obj:
                    continue
                if (valid_from is not None and f["valid_from"] is not None
                        and valid_from > f["valid_from"]):
                    self.ucs.update_fact(f["id"], valid_to=valid_from)
                    out["superseded"].append(f["id"])
                else:
                    self.ucs.update_fact(f["id"], contested=1)
                    self.ucs.update_fact(fid, contested=1)
                    out["contradiction"] = True
        self.ucs.commit()
        return out

    def query(self, subject: str, predicate: str, at: Optional[float] = None,
              include_obsolete: bool = False) -> List[dict]:
        out = []
        for f in self.ucs.facts(subject, predicate):
            if f["status"] == "obsolete" and not include_obsolete:
                continue
            if at is not None:
                if f["valid_from"] is not None and at < f["valid_from"]:
                    continue
                if f["valid_to"] is not None and at >= f["valid_to"]:
                    continue
            elif f["valid_to"] is not None and not include_obsolete:
                continue
            out.append(dict(f))
        return out

    def contradictions(self) -> List[dict]:
        return [dict(f) for f in self.ucs.db.execute(
            "SELECT * FROM facts WHERE contested=1 ORDER BY subject, predicate, id")]

    def resolve(self, subject: str, predicate: str) -> Optional[dict]:
        """Resolve a contradiction by weight of evidence; losers become obsolete."""
        contested = [dict(f) for f in self.ucs.facts(subject, predicate)
                     if f["contested"] == 1]
        if not contested:
            return None
        score = lambda f: STATUS_WEIGHT.get(f["status"], 0.0) * f["confidence"]  # noqa: E731
        contested.sort(key=lambda f: (score(f), f["id"]), reverse=True)
        winner = contested[0]
        if len(contested) > 1 and score(contested[1]) == score(winner):
            return None  # genuinely undecidable with current evidence
        for f in contested:
            if f["id"] == winner["id"]:
                self.ucs.update_fact(f["id"], contested=0)
            else:
                self.ucs.update_fact(f["id"], contested=0, status="obsolete")
        self.ucs.audit("memory", "resolve_contradiction",
                       {"subject": subject, "predicate": predicate, "winner": winner["id"]})
        self.ucs.commit()
        return winner

    # ========================================================= metacognitive
    def get(self, key: str, default=None):
        return self.ucs.get_meta(key, default)

    def put(self, key: str, value) -> None:
        self.ucs.set_meta(key, value)
        self.ucs.commit()

    # ============================================================ evolution
    def proposals(self, limit: int = 200) -> List[dict]:
        """Decisions of the evolution gate, newest first."""
        out = []
        for r in self.ucs.db.execute("SELECT * FROM proposals ORDER BY id DESC LIMIT ?",
                                     (limit,)):
            d = dict(r)
            d["payload"] = json.loads(d["payload"] or "{}")
            d["evidence"] = json.loads(d["evidence"] or "{}")
            out.append(d)
        return out

    def audit_log(self, limit: int = 100) -> List[dict]:
        """The latest entries of the hash-chained audit log, newest first."""
        out = []
        for r in self.ucs.db.execute(
                "SELECT seq, ts, actor, action, detail, hash FROM audit "
                "ORDER BY seq DESC LIMIT ?", (limit,)):
            d = dict(r)
            d["detail"] = json.loads(d["detail"] or "{}")
            out.append(d)
        return out

    # ================================================================= stats
    def stats(self) -> dict:
        db = self.ucs.db
        one = lambda q: db.execute(q).fetchone()[0]  # noqa: E731
        return {
            "episodes": one("SELECT COUNT(*) FROM episodes"),
            "solved_episodes": one("SELECT COUNT(*) FROM episodes WHERE solved=1"),
            "abstractions": one("SELECT COUNT(*) FROM nodes WHERE kind='abstraction'"),
            "programs": one("SELECT COUNT(*) FROM nodes WHERE kind='program'"),
            "facts": one("SELECT COUNT(*) FROM facts"),
            "library_versions": one("SELECT COUNT(*) FROM library_versions"),
            "audit_entries": one("SELECT COUNT(*) FROM audit"),
            "storage_bytes": self.ucs.storage_bytes(),
        }


def _jsonable(v):
    if isinstance(v, tuple):
        return [_jsonable(e) for e in v]
    return v


def _restore(v, t):
    """JSON value -> ACR runtime value of type ``t``."""
    if T.is_list(t):
        return tuple(_restore(e, t[1]) for e in v)
    return v


def _split_types(s: str) -> List[str]:
    """Split 'int, [int]' at top-level commas."""
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch in "[(":
            depth += 1
        elif ch in "])":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out
