"""Read-only views of the memory for the Lab's pages.

These run on the HTTP threads, each with its own short-lived *read-only*
SQLite connection (``Memory(path, readonly=True)``): they never wait for the
cognitive worker and cannot write, whatever happens. In WAL mode they see the
last committed state while the worker keeps writing.
"""
from __future__ import annotations

import json
from contextlib import contextmanager
from typing import Iterator, List, Optional

from atlas_genesis.compute.profiles import get_profile
from atlas_genesis.knowledge import KnowledgeBase
from atlas_genesis.language.controlled import describe
from atlas_genesis.memory.store import Memory
from atlas_genesis.metacognition.calibration import (brier, calibration_error,
                                                     reliability_table)
from atlas_genesis.representation.expr import parse_sexpr, to_sexpr
from atlas_genesis.representation import types as T
from atlas_genesis.sandbox import limits
from atlas_genesis.security.policy import PROTECTED_TARGETS, Policy

RECENT = 50          # window for "recent" indicators


class Views:
    def __init__(self, db_path: str, profile: str, consolidate_min_new: int):
        self.db_path = db_path
        self.profile = profile
        self.consolidate_min_new = consolidate_min_new

    @contextmanager
    def memory(self) -> Iterator[Memory]:
        m = Memory(self.db_path, readonly=True)
        try:
            yield m
        finally:
            m.close()

    # ----------------------------------------------------------------- chat
    def chat_history(self, limit: int = 200, thread="main") -> list:
        with self.memory() as m:
            return (m.get("dialogue.history" + ("" if thread == "main" else "." + thread)) or [])[-limit:]

    def chats(self):
        with self.memory() as m:
            return [dict(r) for r in m.ucs.db.execute(
                "SELECT * FROM atlas_dialogues WHERE title<>'' OR id='main' ORDER BY updated DESC")]

    def search_chats(self, query):
        """Search recent transcripts locally without sending the whole archive to the UI."""
        from atlas_genesis.dialogue.text import fold
        needle = fold(query)
        if len(needle) < 2:
            return []
        hits = []
        with self.memory() as m:
            for row in m.ucs.db.execute("SELECT id,title FROM atlas_dialogues WHERE title<>'' "
                                        "ORDER BY updated DESC LIMIT 100"):
                key = "dialogue.history" + ("" if row["id"] == "main" else "." + row["id"])
                history = m.get(key) or []
                for idx in reversed(range(len(history))):
                    text = " ".join(str(history[idx].get("text", "")).split())
                    i = fold(text).find(needle)
                    if i < 0:
                        continue
                    start = max(i-26, 0)
                    hits.append(dict(row, index=idx, snippet=("…" if start else "")+text[start:start+110]))
                    break
                else:
                    if needle in fold(row["title"]):
                        hits.append(dict(row))
                if len(hits) >= 24:
                    break
        return hits

    def library(self, policy, query=""):
        import time
        from atlas_genesis.knowledge.library import describe, search
        from atlas_genesis.knowledge.notebook import listing, weights
        now = time.time()
        with self.memory() as m:
            db = m.ucs.db
            notes = listing(db, now, query)
            counts = dict(db.execute("SELECT CASE WHEN alternative IS NOT NULL THEN 'review' ELSE state END k, "
                                     "count(*) FROM atlas_notes WHERE valid_until IS NULL OR valid_until>? "
                                     "GROUP BY k", (now,)))
            votes = db.execute("SELECT count(*) FROM atlas_picks").fetchone()[0]
            scores = weights(db, query, now, policy) if query else {}
        return {"edition": describe(), "notes": notes, "counts": counts, "votes": votes,
                "results": search(query, weights=scores, limit=8) if query else []}

    def brain(self, policy):
        from atlas_genesis.knowledge.adaptive import Adaptive
        with self.memory() as m:
            return Adaptive(m, policy).summary()

    def skills(self, thread='main') -> dict:
        suffix = '' if thread == 'main' else '.' + thread
        with self.memory() as m:
            skills = m.get("dialogue.skills" + suffix) or {}
            aliases = m.get("dialogue.aliases" + suffix) or {}
        return {"skills": sorted(skills.values(), key=lambda s: s.get("name", "")),
                "aliases": sorted(aliases.values(), key=lambda a: a.get("phrase", ""))}

    # ------------------------------------------------------------ knowledge
    def knowledge(self) -> dict:
        """What research taught: documents, sources and their trust, the
        errors the user pointed out and what was learned, corrections, the
        study queue and how the way of choosing changed."""
        with self.memory() as m:
            db = m.ucs.db
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='kb_docs'").fetchone() is None:
                return {"stats": None, "sources": [], "documents": [], "errors": [], "fixes": [], "notes": [],
                        "queue": [], "ranker": None, "lessons": []}
            kb = KnowledgeBase(m)
            fixes = [dict(r) for r in db.execute(
                "SELECT f.id, f.time, f.item, f.text, f.question, p.heading, d.title, d.url FROM kb_fixes f"
                " LEFT JOIN kb_passages p ON p.id = f.passage_id LEFT JOIN kb_docs d ON d.id = p.doc_id"
                " WHERE f.active=1 ORDER BY f.id DESC LIMIT 30")]
            notes = [dict(r) for r in db.execute(
                "SELECT d.id, d.title, d.fetched, (SELECT p.text FROM kb_passages p WHERE p.doc_id = d.id"
                " ORDER BY p.id LIMIT 1) AS text FROM kb_docs d WHERE d.engine='user' AND d.status<>'removed'"
                " ORDER BY d.id DESC LIMIT 30")]
            lessons = [dict(r) for r in db.execute(
                "SELECT id, time, question, origin, confidence, verdict FROM kb_lessons ORDER BY id DESC LIMIT 20")]
            ranker = kb.ranker()
            return {"stats": kb.stats(), "sources": kb.sources(40), "documents": kb.topics(40),
                    "errors": kb.errors(30), "fixes": fixes, "notes": notes, "queue": kb.queue(limit=30),
                    "lessons": lessons,
                    "ranker": {"weights": ranker["weights"], "bias": ranker["bias"], "updates": ranker["updates"],
                               "history": ranker.get("history", [])[-10:]}}

    # ---------------------------------------------------------------- pulse
    def pulse(self) -> dict:
        """Cheap counters that change whenever the memory does; the app polls
        them and refreshes the page it shows when they change."""
        with self.memory() as m:
            db = m.ucs.db
            episodes, judged = db.execute(
                "SELECT COALESCE(MAX(id), 0), COUNT(correct) FROM episodes").fetchone()
            versions = db.execute("SELECT COUNT(*) FROM library_versions").fetchone()[0]
            audit = db.execute("SELECT COALESCE(MAX(seq), 0) FROM audit").fetchone()[0]
        return {"episodes": episodes, "judged": judged, "versions": versions, "audit": audit}

    # ------------------------------------------------------------- overview
    def overview(self) -> dict:
        with self.memory() as m:
            stats = m.stats()
            versions = m.library_versions()
            timeline = m.timeline(limit=100_000)
            last = int(m.get("last_consolidated_episode", 0) or 0)
            new_solved = m.solved_since(last)
            calibrator = m.get("calibrator") or {}
            audit_valid = m.ucs.verify_audit()
        active = next((v for v in versions if v["status"] == "active"), None)
        solved = [e for e in timeline if e["solved"]]
        first, recent = solved[:RECENT], solved[-RECENT:]
        judged = [e for e in timeline if e["solved"] and e["correct"] is not None]
        ps = [e["confidence"] for e in judged]
        ys = [bool(e["correct"]) for e in judged]
        return {
            "stats": stats,
            "library": {
                "version": active["version"] if active else "base",
                "active_abstractions": active["active_abstractions"] if active else 0,
                "versions": len(versions),
                "sizes": [{"t": v["created_at"], "n": v["active_abstractions"],
                           "status": v["status"]} for v in versions],
            },
            "episodes": {
                "total": len(timeline),
                "solved": len(solved),
                "recent_rate": _rate(timeline[-RECENT:]),
                "median_candidates_first": _median([e["candidates"] for e in first]),
                "median_candidates_recent": _median([e["candidates"] for e in recent]),
                "recent_from_memory": _share(recent, ("recall", "reuse")),
                "window": RECENT,
            },
            "calibration": {
                "judged": len(judged),
                "brier": _round(brier(ps, ys)),
                "ece": _round(calibration_error(ps, ys)),
                "reliability": reliability_table(ps, ys, bins=5) if len(judged) >= 10 else [],
                "updates": calibrator.get("n_updates", 0),
            },
            "consolidation": {"new_solved": new_solved, "min_new": self.consolidate_min_new,
                              "last_episode": last},
            "audit_valid": audit_valid,
        }

    # ------------------------------------------------------------- timeline
    def timeline(self, limit: int = 5_000) -> dict:
        with self.memory() as m:
            rows = m.timeline(limit=limit)
            versions = m.library_versions()
        points = [{"id": e["id"], "t": e["created_at"], "domain": e["domain"],
                   "task": e["task"], "solved": bool(e["solved"]), "strategy": e["strategy"],
                   "candidates": e["candidates"], "confidence": e["confidence"],
                   "correct": e["correct"], "version": e["library_version"]} for e in rows]
        events = []
        for v in versions:
            change = v["change"] or {}
            kind = change.get("kind", "")
            if kind in ("add_abstraction", "archive_abstraction"):
                events.append({"t": v["created_at"], "kind": kind, "version": v["version"],
                               "name": change.get("name"), "body": change.get("body"),
                               "active_abstractions": v["active_abstractions"]})
        return {"points": points, "events": events}

    # ------------------------------------------------------------- episodes
    def episodes(self, limit: int = 100, solved: Optional[bool] = None,
                 domain: Optional[str] = None, query: str = "") -> List[dict]:
        with self.memory() as m:
            rows = m.episodes(solved=solved, limit=10_000)
        out = []
        q = query.strip().lower()
        for e in rows:
            if domain and e["domain"] != domain:
                continue
            if q and q not in (e["task"] or "").lower() and q not in (e["program"] or "").lower():
                continue
            out.append(_episode_summary(e))
            if len(out) >= limit:
                break
        return out

    def episode(self, episode_id: int) -> Optional[dict]:
        with self.memory() as m:
            e = m.episode(episode_id)
            if e is None:
                return None
            lib = m.library_at(e["library_version"]) or m.active_library()
        out = _episode_summary(e)
        examples = json.loads(e["examples"] or "[]")
        out["examples"] = [[", ".join(_show(v) for v in ex[:-1]), _show(ex[-1])]
                           for ex in examples]
        out["type"] = e["type_sig"]
        out["explanation"] = None
        if e["program"] and lib is not None:
            try:
                out["explanation"] = describe(parse_sexpr(e["program"]), lib)
            except (KeyError, ValueError):
                out["explanation"] = None
        return out

    # --------------------------------------------------------- abstractions
    def abstractions(self) -> List[dict]:
        with self.memory() as m:
            lib = m.active_library()
            uses = m.abstraction_uses()
        if lib is None:
            return []
        out = []
        for op in lib.abstractions:
            meta = op.meta or {}
            out.append({
                "name": op.name, "body": to_sexpr(op.body),
                "signature": ", ".join(T.show(p) for p in op.params) + " -> " + T.show(op.ret),
                "description": describe(op.body, lib),
                "uses": uses.get(op.name, 0), "archived": bool(meta.get("archived")),
                "round": meta.get("round"), "mdl_gain": meta.get("gain"),
                "derived_from": len(meta.get("tasks", [])),
            })
        return out

    def versions(self) -> List[dict]:
        with self.memory() as m:
            versions = m.library_versions()
        out = []
        for v in reversed(versions):
            ev = v["evidence"] or {}
            out.append({
                "version": v["version"], "parent": v["parent"], "status": v["status"],
                "created_at": v["created_at"], "change": v["change"],
                "active_abstractions": v["active_abstractions"],
                "gate": {k: ev.get(k) for k in ("decision", "reason", "current_correct",
                                                "candidate_correct", "n_tasks",
                                                "effort_ratio")} if ev else None,
            })
        return out

    def proposals(self, limit: int = 200) -> List[dict]:
        with self.memory() as m:
            rows = m.proposals(limit)
        out = []
        for p in rows:
            ev = p["evidence"] or {}
            out.append({
                "id": p["id"], "kind": p["kind"], "target": p["target"], "risk": p["risk"],
                "status": p["status"], "created_at": p["created_at"],
                "body": (p["payload"] or {}).get("body") or (p["payload"] or {}).get("name"),
                "name": (p["payload"] or {}).get("name"),
                "reason": ev.get("reason"), "current_correct": ev.get("current_correct"),
                "candidate_correct": ev.get("candidate_correct"),
                "n_tasks": ev.get("n_tasks"), "effort_ratio": ev.get("effort_ratio"),
                "regressions": len(ev.get("regressions") or []),
            })
        return out

    # ---------------------------------------------------------------- safety
    def audit(self, limit: int = 100) -> dict:
        with self.memory() as m:
            entries = m.audit_log(limit)
            valid = m.ucs.verify_audit()
            total = m.ucs.db.execute("SELECT COUNT(*) FROM audit").fetchone()[0]
        return {"valid": valid, "total": total, "entries": entries}

    def safety(self) -> dict:
        policy = Policy()
        prof = get_profile(self.profile)
        return {
            "policy": {
                "fingerprint": policy.fingerprint(),
                "allow_network": policy.allow_network,
                "allow_host_code_execution": policy.allow_host_code_execution,
                "allow_self_replication": policy.allow_self_replication,
                "allow_infrastructure_acquisition": policy.allow_infrastructure_acquisition,
                "max_candidates_per_task": policy.max_candidates_per_task,
                "max_cpu_seconds_per_task": policy.max_cpu_seconds_per_task,
                "auto_approve_max_risk": policy.auto_approve_max_risk,
                "protected": list(PROTECTED_TARGETS),
            },
            "profile": {
                "name": prof.name, "ram_gb": prof.ram_gb, "vcpus": prof.vcpus,
                "tiers": list(prof.tiers), "max_cost": prof.max_cost,
                "max_entries": prof.max_entries,
                "cpu_seconds_per_task": prof.cpu_seconds_per_task,
                "consolidation_corpus": prof.consolidation_corpus,
            },
            "sandbox": {"max_int": limits.MAX_INT, "max_len": limits.MAX_LEN,
                        "max_range": limits.MAX_RANGE},
        }


def _episode_summary(e: dict) -> dict:
    return {"id": e["id"], "t": e["created_at"], "task": e["task"], "domain": e["domain"],
            "solved": bool(e["solved"]), "program": e["program"], "strategy": e["strategy"],
            "candidates": e["candidates"], "cpu_s": e["cpu_s"],
            "confidence": e["confidence"], "correct": e["correct"],
            "version": e["library_version"]}


def _show(v) -> str:
    """Format a JSON-stored value the way the Lab shows values."""
    if isinstance(v, list) and v and all(isinstance(c, str) and len(c) == 1 for c in v):
        return repr("".join(v))
    if isinstance(v, list):
        return "[" + ", ".join(_show(x) for x in v) + "]"
    return repr(v)


def _rate(rows: List[dict]) -> Optional[float]:
    return round(sum(1 for e in rows if e["solved"]) / len(rows), 4) if rows else None


def _share(rows: List[dict], strategies) -> Optional[float]:
    return round(sum(1 for e in rows if e["strategy"] in strategies) / len(rows), 4) \
        if rows else None


def _median(xs: List[float]) -> Optional[float]:
    xs = sorted(xs)
    if not xs:
        return None
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


def _round(x, k: int = 4):
    return round(x, k) if x is not None else None
