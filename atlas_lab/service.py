"""Operations of Atlas Lab.

Every ``op_*`` function runs on the cognitive worker's thread (``worker.py``)
and receives the live :class:`~atlas_genesis.AtlasGenesis` instance and its
job. Interactive operations return a JSON-ready dict. Background operations
(``job_*``) are generators: they yield progress updates and return a
JSON-ready dict.

Training and the learning test reuse the benchmark protocol of
``atlas_genesis.validation.benchmark``: tasks generated from hidden programs,
correctness judged on hidden examples, teacher feedback, consolidation after
each round, and full-cost accounting of the evolution gate.
"""
from __future__ import annotations

import copy
import math
import secrets
import threading
import time
from typing import List, Optional, Sequence

from atlas_genesis.core.atlas import AtlasConfig, AtlasGenesis
from atlas_genesis.core.task import Task
from atlas_genesis.dialogue import Conversation
from atlas_genesis.dialogue import studio
from atlas_genesis.language.controlled import format_value, parse_examples, parse_inputs
from atlas_genesis.learning.curriculum import build_suite, generate
from atlas_genesis.representation import types as T
from atlas_genesis.representation.expr import operators_used, parse_sexpr
from atlas_genesis.representation.interpreter import run
from atlas_genesis.validation.benchmark import record
from atlas_genesis.validation.cei import bootstrap_diff

DOMAINS = ("list", "string", "integer", "grid")
VALIDATION_SEED = 4242          # fixed generated validation tasks for the gate
MAX_EXAMPLES = 40
MAX_RUN_INPUTS = 20


# ================================================================== parsing
def parse_task(text: str) -> Task:
    """Parse a request typed in the Lab. Runs on the HTTP thread (pure)."""
    task = parse_examples(text, name="lab", domain="general")
    if len(task.examples) > MAX_EXAMPLES:
        raise ValueError(f"at most {MAX_EXAMPLES} examples per task")
    # One name per distinct task: consolidation keeps the latest solution per
    # task name, so every request must not share the same one.
    task.name = "lab-" + task.signature()[:12]
    return task


def parse_program(text: str):
    try:
        return parse_sexpr(text.strip())
    except IndexError:
        raise ValueError("incomplete expression") from None


def input_types_of(signature: str) -> tuple:
    """``"(int, [int]) -> [int]"`` -> the parsed input types."""
    inputs = signature.split(" -> ", 1)[0].strip()
    if not (inputs.startswith("(") and inputs.endswith(")")):
        raise ValueError(f"not a task type signature: {signature!r}")
    parts, depth, cur = [], 0, ""
    for ch in inputs[1:-1]:
        depth += ch in "[("
        depth -= ch in "])"
        if ch == "," and depth == 0:
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur.strip())
    return tuple(T.parse(p) for p in parts)


# ============================================================ interactive
def op_solve(atlas: AtlasGenesis, job, task: Task, learn: bool) -> dict:
    res = atlas.solve(task, learn=learn, verify_reuse=True)
    return result_dict(atlas, task, res)


def result_dict(atlas: AtlasGenesis, task: Task, res) -> dict:
    return {
        "solved": bool(res.solved),
        "program": res.program_text,
        "explanation": atlas.explain(res) if res.solved else None,
        "confidence": round(float(res.confidence), 4),
        "strategy": res.strategy,
        "candidates": int(res.candidates),
        "cpu_s": round(float(res.cpu_s), 4),
        "wall_s": round(float(res.wall_s), 4),
        "tier": res.tier,
        "tiers": list(atlas.profile.tiers),
        "size": res.size,
        "max_cost_reached": res.max_cost_reached,
        "abstractions_used": list(res.abstractions_used),
        "library_version": res.library_version,
        "behaviours": res.behaviours,
        "hypotheses": res.hypotheses, "evidence": res.evidence, "checked": res.checked,
        "alternatives": res.alternatives,
        "query": (", ".join(format_value(v) for v in res.query)
                  if res.query is not None else None),
        "query_options": [format_value(v) for v in res.query_options],
        "limitation": res.limitation,
        "partial": res.partial,
        "episode_id": getattr(res, "episode_id", None),
        "learned": getattr(res, "episode_id", None) is not None,
        "task": {
            "name": task.name,
            "type": task.type_signature(),
            "n_inputs": task.n_inputs,
            "examples": [[", ".join(format_value(v) for v in ins), format_value(out)]
                         for ins, out in task.examples],
        },
    }


def op_run(atlas: AtlasGenesis, job, program_text: str, inputs_text: str,
           signature: Optional[str]) -> dict:
    prog = parse_program(program_text)
    unknown = sorted({n for n in operators_used(prog) if not atlas.library.has(n)})
    if unknown:
        raise ValueError("unknown operator(s): " + ", ".join(unknown))
    types = input_types_of(signature) if signature else None
    inputs = parse_inputs(inputs_text, types)
    if len(inputs) > MAX_RUN_INPUTS:
        raise ValueError(f"at most {MAX_RUN_INPUTS} inputs at a time")
    rows = []
    for ins in inputs:
        shown = ", ".join(format_value(v) for v in ins)
        try:
            rows.append({"input": shown, "output": format_value(run(prog, ins, atlas.library))})
        except Exception as exc:  # noqa: BLE001 - any failure is reported per input
            rows.append({"input": shown, "error": str(exc) or type(exc).__name__})
    return {"program": program_text.strip(), "rows": rows}


def op_feedback(atlas: AtlasGenesis, job, episode_id: int, correct: bool, event_key=None,
                thread="main") -> dict:
    expected = "local" if thread == "main" else "chat." + thread
    episode = atlas.memory.episode(episode_id)
    if not episode or episode["context"] != expected:
        raise KeyError("unknown episode")
    atlas.feedback_episode(episode_id, correct, event_key)
    return {"episode_id": episode_id, "correct": bool(correct),
            "calibrator_updates": atlas.calibrator.n_updates}


def op_rollback(atlas: AtlasGenesis, job, version: str) -> dict:
    before = atlas.library.version
    atlas.rollback(version)
    return {"before": before, "version": atlas.library.version,
            "active_abstractions": len(atlas.library.active_abstractions())}


def op_autopilot(atlas: AtlasGenesis, job, worker, enabled: bool) -> dict:
    atlas.record_operator_action("autopilot", {"enabled": bool(enabled)})
    worker.set_autopilot(enabled)
    return {"enabled": bool(enabled)}


# ================================================================= chat
class ChatHost:
    """Carries out the actions a conversation asks for, and holds the ones
    that wait for the user's confirmation (tokens expire after 10 minutes)."""

    TTL = 600.0

    def __init__(self, actions=None, research=None, scope=None, device="local-desktop"):
        self.scope, self.device = scope, device
        if actions is None:
            from atlas_desktop.actions import HostActions
            actions = HostActions()
        self.actions = actions
        self.research = research          # an atlas_research.ResearchHost, or None (no internet)
        self._held: dict = {}
        self._lock = threading.Lock()

    def hold(self, action: dict) -> str:
        token = secrets.token_urlsafe(16)
        now = time.monotonic()
        with self._lock:
            self._held = {k: v for k, v in self._held.items() if now - v[0] < self.TTL}
            self._held[token] = (now, copy.deepcopy(action), self.scope, self.device)
        return token

    def take(self, token: str, thread=None) -> Optional[dict]:
        with self._lock:
            item = self._held.pop(token, None)
        if item is None or time.monotonic() - item[0] >= self.TTL:
            return None
        if item[2:] != (self.scope, self.device):
            return None
        if thread is not None and item[1].get("thread", "main") != thread:
            return None
        return item[1]


def op_proof(atlas, job, thread, answer_id, lang):
    return Conversation(atlas, thread=thread).explain_answer(answer_id, lang)


def op_goals(atlas, job, action, args, lang):
    from atlas_genesis.dialogue.goals import card, describe
    book = atlas.commitments
    if action != "list":
        book.change(args["id"], args["revision"], action, atlas.clock(),
                    source=atlas.inventory.source, deadline=args["deadline"], seconds=args["seconds"])
    result = []
    for g in book.list():
        events = book.events(g["id"])
        changes = book.changes(g["id"]) if len(events) == 50 else events
        result.append(dict(g, events=events, card=card(g, changes), description=describe(g, changes, lang == "pt-BR")))
    return {"goals": result}


def op_chat(atlas: AtlasGenesis, job, host: ChatHost, message: str, lang: Optional[str], thread="main") -> dict:
    research = host.research
    conversation = Conversation(atlas, clock=getattr(atlas, "clock", time.time), thread=thread)
    conversation.internet = research.mode() if research is not None else "deny"

    def act(reply: dict) -> None:
        studies = [a for a in reply["actions"] if a["kind"] == "research"]
        if studies:
            _research(atlas, host, studies)
        for a in reply["actions"]:
            if a["kind"] == "research":
                continue
            if a["kind"] in ("consolidate", "navigate"):
                a["status"] = "client"          # the page does these itself
                continue
            # Effects determine confirmation. The payload cannot lower the risk.
            if a["kind"] not in ("open_url", "open_app", "open_folder", "sysinfo"):
                a["status"] = "denied"
                continue
            if a["kind"] == "open_url":
                a["confirm"] = True
            if a.get("confirm"):
                a["thread"] = thread
                a["token"] = host.hold(a)
                a["status"] = "pending"
                continue
            out = host.actions.execute(a, reply["lang"])
            a["status"] = out["status"]
            atlas.memory.ucs.audit("desktop", a["kind"], {"status": out["status"]})
            if out.get("message"):
                reply["text"] += "\n" + out["message"]
    return conversation.handle(message, lang, act=act)


def _research(atlas: AtlasGenesis, host: ChatHost, actions: List[dict]) -> None:
    """Research is the only thing that reaches the internet: it runs only with
    the user's consent (asked each time, or "always" in the settings)."""
    research = host.research
    mode = research.mode() if research is not None else "deny"
    # A global search-engine preference cannot grant a new retailer access.
    if mode == "allow" and any(a.get("shopping") or a.get("reason")=="proposal" for a in actions):
        mode = "ask"
    if mode == "allow":
        for a, rid in zip(actions, research.start_many(actions)):
            a["status"], a["research_id"] = "running", rid
    elif mode == "ask":
        token = host.hold({"kind": "research", "target": actions[0]["query"],
                           "thread": actions[0].get("thread", "main"), "requests": [dict(a) for a in actions]})
        for a in actions:
            a["status"], a["token"] = "consent", token
    else:
        for a in actions:
            a["status"] = "denied"
    atlas.memory.ucs.audit("research", "request", {"count": len(actions),
                                                   "status": actions[0]["status"]})


def op_research_consent(atlas: AtlasGenesis, job, queries: List[str], always: bool, granted: bool) -> dict:
    atlas.memory.ucs.audit("research", "consent", {"count": len(queries), "granted": granted,
                                                   "always": bool(always)})
    return {"granted": granted}


def op_study(atlas: AtlasGenesis, job, docs: List[dict], request: dict, trace: Optional[dict]) -> dict:
    """Learn what the research read, and answer the question with a lesson."""
    job.progress = {"stage": "learn", "documents": len(docs)}
    atlas.memory.ucs.audit("research", "read", {"pages": len(docs)})
    conv = Conversation(atlas, thread=request.get("thread", "main"))
    reply = conv.study(docs, request, trace)
    # Add a transient second reading only after the lesson's retention policy
    # has run. Never promote a rejected page or persist raw research passages.
    lesson = reply.get("lesson") or {}
    allowed = {s["url"] for s in lesson.get("sources", []) if s.get("url")}
    sources = [{"title": (doc.get("title") or doc["url"])[:160], "url": doc["url"],
                "procedure": request.get("intent") == "howto",
                "body": "\n".join(b["text"][:800] for b in doc.get("blocks", [])[:40]
                                  if b.get("kind") == "para" and b.get("text"))[:4000]}
               for doc in docs if doc.get("url") in allowed][:10]
    if sources and not lesson.get("conflicts"):
        focus = request.get("keywords") or request.get("query") or ""
        analysis = studio.execute(conv.brain, "review", "", focus[:180],
                                  reply.get("lang", "pt-BR"), sources=sources)
        if analysis["output"]:
            reply["review"] = analysis["output"]
    return reply


def op_study_failed(atlas: AtlasGenesis, job, request: dict, error: str) -> dict:
    atlas.memory.ucs.audit("research", "failed", {"status": "failed"})
    return Conversation(atlas, thread=request.get("thread", "main")).research_failed(request, error)


def op_chat_record(atlas: AtlasGenesis, job, entry: dict, audit: Optional[dict] = None, thread="main") -> dict:
    if audit:
        atlas.memory.ucs.audit("desktop", audit["kind"], {"status": audit["status"]})
    Conversation(atlas, thread=thread).record(entry)
    return entry


def op_profile(atlas, job, changes, reset):
    from atlas_genesis.knowledge.adaptive import Adaptive
    brain = Adaptive(atlas.memory, atlas.route_policy)
    if reset:
        atlas.memory.ucs.set_meta("atlas.preferences", {})
        atlas.memory.ucs.set_meta("atlas.style_stats", {})
    profile = {**brain.profile(), **changes}
    if not profile.get("topic_learning"):
        profile["evidence_cache"] = False
        brain.themes.clear(topics=True)
    elif not profile.get("evidence_cache"):
        brain.themes.clear()
    atlas.memory.put("atlas.profile", profile)
    return profile


def op_new_chat(atlas, job):
    thread = secrets.token_hex(8)
    atlas.memory.ucs.db.execute("INSERT INTO atlas_dialogues VALUES(?,'',?)", (thread, time.time()))
    atlas.memory.commit()
    return {"thread": thread}


def op_notebook(atlas, job, action, args):
    from atlas_genesis.knowledge.adaptive import Adaptive
    from atlas_genesis.knowledge.notebook import Notebook, private
    from atlas_genesis.knowledge.library import open_index
    from contextlib import closing
    import sqlite3
    book = Notebook(Adaptive(atlas.memory, atlas.route_policy))
    if action in ("pin", "observe"):
        result = book.report(*args, pin=action == "pin", origin="library")
    elif action == "vote":
        query, rid, helpful = args
        if not query or private(query):
            return {"status": "invalid"}
        try:
            with closing(open_index()) as db:
                if not db.execute("SELECT 1 FROM articles WHERE id=?", (rid,)).fetchone():
                    return {"status": "invalid"}
        except sqlite3.Error:
            return {"status": "invalid"}
        book.vote(query, rid, helpful)
        result = {"status": "voted"}
    elif action == "clear_votes":
        book.db.execute("DELETE FROM atlas_picks")
        result = {"status": "cleared"}
    else:
        result = book.decide(*args, action)
    atlas.memory.commit()
    return result


def op_chat_clear(atlas: AtlasGenesis, job, thread="main") -> dict:
    from . import canvas
    conv = Conversation(atlas, thread=thread)
    canvas.erase(atlas.memory, thread, canvas.read(atlas.memory, thread)["revision"])
    conv.clear_history()
    return {"cleared": True}


# ============================================================= background
def validation_tasks(atlas: AtlasGenesis, confirmed: int = 12, per_domain: int = 2) -> List[Task]:
    """What the evolution gate checks a proposal against: tasks whose solution
    was confirmed correct (no regression allowed on them) plus a fixed set of
    generated tasks with hidden examples (generalisation)."""
    tasks = list(atlas.memory.confirmed_tasks(confirmed))
    seen = {t.signature() for t in tasks}
    for i, d in enumerate(DOMAINS):
        for t in generate(d, per_domain, VALIDATION_SEED * 7919 + i, [2, 3], True,
                          prefix="val-"):
            if t.signature() not in seen:
                seen.add(t.signature())
                tasks.append(t)
    return tasks


def job_consolidate(atlas: AtlasGenesis, job, origin: str = "user"):
    validation = validation_tasks(atlas)
    if origin == "user":
        atlas.record_operator_action("consolidate", {"validation_tasks": len(validation)})
    yield {"progress": {"phase": "consolidating", "validation_tasks": len(validation)}}
    return _consolidate(atlas, validation, origin)


def _consolidate(atlas: AtlasGenesis, validation: Sequence[Task], origin: str) -> dict:
    g0 = atlas.gate.spent_candidates
    c0, w0 = time.process_time(), time.perf_counter()
    rep = atlas.consolidate(validation)
    revisited = rep.get("revisited", [])
    return {
        "origin": origin,
        "library_before": rep["library_before"],
        "library_after": rep["library_after"],
        "changed": rep["library_before"] != rep["library_after"],
        "proposed": len(rep["proposed"]),
        "promoted": [_proposal(p) for p in rep["promoted"]],
        "rejected": [_proposal(p) for p in rep["rejected"]],
        "archived": list(rep["archived"]),
        "revisited": len(revisited),
        "revisited_solved": sum(1 for x in revisited if x["solved"]),
        "deduplicated_episodes": rep.get("deduplicated_episodes", 0),
        "validation_tasks": len(validation),
        "gate_candidates": atlas.gate.spent_candidates - g0,
        "cpu_s": round(time.process_time() - c0, 3),
        "wall_s": round(time.perf_counter() - w0, 3),
        "active_abstractions": len(atlas.library.active_abstractions()),
    }


def _proposal(p: dict) -> dict:
    gate = p.get("gate") or {}
    return {
        "name": p.get("name"), "body": p.get("body"), "signature": p.get("signature"),
        "mdl_gain": p.get("mdl_gain"), "uses": p.get("uses"), "reason": p.get("reason"),
        "gate": {k: gate.get(k) for k in ("decision", "reason", "current_correct",
                                          "candidate_correct", "n_tasks", "effort_ratio")}
                if gate else None,
    }


def job_train(atlas: AtlasGenesis, job, rounds: int, per_domain: int, seed: int,
              domains: Sequence[str]):
    """Curriculum training with the benchmark protocol (see module docstring)."""
    domains = tuple(domains)
    suite = build_suite(seed=seed, domains=domains, rounds=rounds,
                        train_per_domain=per_domain, val_per_domain=2, test_per_domain=0)
    atlas.record_operator_action("train", {"rounds": rounds, "per_domain": per_domain,
                                           "seed": seed, "domains": list(domains)})
    total = sum(len(b) for b in suite["train"])
    done = solved = correct = 0
    summaries = []
    for r, batch in enumerate(suite["train"]):
        recs = []
        for t in batch:
            res = atlas.solve(t, learn=True)
            rec = record(t, res, atlas.library)
            atlas.feedback(res, rec["correct"])
            recs.append(rec)
            done += 1
            solved += int(rec["solved"])
            correct += int(rec["correct"])
            yield {
                "progress": {"phase": "training", "round": r + 1, "rounds": rounds,
                             "done": done, "total": total, "solved": solved,
                             "correct": correct},
                "log": [{"type": "task", "round": r + 1, "task": t.name, "domain": t.domain,
                         "solved": rec["solved"], "correct": rec["correct"],
                         "candidates": rec["candidates"], "strategy": rec["strategy"],
                         "program": rec["program"], "cpu_s": rec["cpu_s"]}],
            }
        yield {"progress": {"phase": "consolidating", "round": r + 1, "rounds": rounds,
                            "done": done, "total": total, "solved": solved,
                            "correct": correct}}
        cons = _consolidate(atlas, suite["validation"], "training")
        summary = {
            "type": "round", "round": r + 1, "tasks": len(recs),
            "solved": sum(x["solved"] for x in recs),
            "correct": sum(x["correct"] for x in recs),
            "candidates": sum(x["candidates"] for x in recs),
            "median_candidates_correct": _median([x["candidates"] for x in recs
                                                  if x["correct"]]),
            "consolidation": cons,
        }
        summaries.append(summary)
        yield {"progress": {"phase": "training", "round": r + 1, "rounds": rounds,
                            "done": done, "total": total, "solved": solved,
                            "correct": correct},
               "log": [summary]}
    return {"rounds": summaries, "tasks": total, "solved": solved, "correct": correct,
            "library_version": atlas.library.version,
            "active_abstractions": len(atlas.library.active_abstractions())}


def job_experiment(atlas: AtlasGenesis, job, per_domain: int, seed: int):
    """The learning test: unseen generated tasks, solved by the current memory
    and by an empty one, recording nothing. Correctness uses hidden examples."""
    tasks: List[Task] = []
    for i, d in enumerate(DOMAINS):
        tasks += generate(d, per_domain, 500_000 + seed * 101 + i, [2, 3], True, prefix="test-")
    atlas.record_operator_action("learning_test", {"per_domain": per_domain, "seed": seed,
                                                   "tasks": len(tasks)})
    fresh = AtlasGenesis(":memory:", AtlasConfig(profile=atlas.config.profile))
    rows = []
    try:
        for k, t in enumerate(tasks):
            cur = record(t, atlas.solve(t, learn=False), atlas.library)
            emp = record(t, fresh.solve(t, learn=False), fresh.library)
            row = {"task": t.name, "domain": t.domain,
                   "current": _slim(cur), "empty": _slim(emp)}
            rows.append(row)
            yield {"progress": {"phase": "testing", "done": k + 1, "total": len(tasks)},
                   "log": [{"type": "task", **row}]}
    finally:
        fresh.close()
    return {"rows": rows, "summary": summarize_experiment(rows), "seed": seed,
            "per_domain": per_domain, "library_version": atlas.library.version}


def _slim(rec: dict) -> dict:
    return {k: rec[k] for k in ("solved", "correct", "candidates", "cpu_s", "strategy",
                                "program")}


def summarize_experiment(rows: Sequence[dict]) -> dict:
    n = len(rows)
    cur_ok = [int(r["current"]["correct"]) for r in rows]
    emp_ok = [int(r["empty"]["correct"]) for r in rows]
    both = [r for r in rows if r["current"]["correct"] and r["empty"]["correct"]]
    log_emp = [math.log10(max(1, r["empty"]["candidates"])) for r in both]
    log_cur = [math.log10(max(1, r["current"]["candidates"])) for r in both]
    acc = bootstrap_diff(emp_ok, cur_ok)            # mean(current - empty)
    eff = bootstrap_diff(log_emp, log_cur)          # mean(log10 current - log10 empty)
    return {
        "tasks": n,
        "correct_current": sum(cur_ok),
        "correct_empty": sum(emp_ok),
        "rate_current": round(sum(cur_ok) / n, 4) if n else None,
        "rate_empty": round(sum(emp_ok) / n, 4) if n else None,
        "delta_rate": acc["mean"],
        "delta_rate_ci95": acc["ci95"],
        "both_correct": len(both),
        "median_candidates_current": _median([r["current"]["candidates"] for r in both]),
        "median_candidates_empty": _median([r["empty"]["candidates"] for r in both]),
        "delta_log10_candidates": eff["mean"],
        "delta_log10_ci95": eff["ci95"],
        "by_strategy": _count(r["current"]["strategy"] for r in rows
                              if r["current"]["correct"]),
    }


def _count(values) -> dict:
    out: dict = {}
    for v in values:
        out[v] = out.get(v, 0) + 1
    return out


def _median(xs: Sequence[float]) -> Optional[float]:
    xs = sorted(xs)
    if not xs:
        return None
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2
