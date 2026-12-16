"""Deterministic synthetic evaluation, separate from historical benchmarks.

python -m benchmarks.evolution_local --profile tiny-2gb
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sqlite3
import time
from collections import Counter
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from atlas_genesis.commitments import Commitments, Device, Group, Scope, Inventory, Snapshot
from atlas_genesis.compute.meter import environment, peak_rss_mb
from atlas_genesis.core.atlas import AtlasGenesis, AtlasConfig
from atlas_genesis.core.task import Task
from atlas_genesis.dialogue.agent import Conversation
from atlas_genesis.dialogue.text import fold
from atlas_genesis.metacognition.calibration import brier, calibration_error
from atlas_genesis.reasoning.engine import generalizes
from benchmarks.phase0_v5 import run_compiler
from examples.monitor_lab import SimulatedFleet

SEED = 913
NOW = SimulatedFleet.start
NAMES = ("Aurora", "Brisa", "Canário", "Duna", "Estrela", "Figueira", "Garça", "Horizonte", "Iris",
         "Jardim", "Kiwi", "Lótus", "Maré", "Nuvem", "Orquídea", "Ponte", "Quati", "Rosa", "Serra", "Trigo")


def requests(i, name):
    """Distinct utterances, each with an expected intent and relevant value."""
    hour = 6 + i % 16
    minutes = 12 + i
    subject = ("oficina", "palestra", "visita", "aula")[i % 4] + " " + name
    remember = ("Lembre", "Anote", "Guarde", "Memorize")[i % 4]
    ask = ("Quando é", "A que horas é", "Que horas é")[i % 3]
    yield f"{remember} que a {subject} é às {hour}h", "remember", f"{hour}h"
    yield f"Quem {'cancelou' if i % 2 else 'desmarcou'} a {subject}?", "recall", "cancelamento"
    yield f"{ask} a {subject}?", "recall", f"{hour}h"
    yield f"lógica: nó-{i} é um dispositivo.", "logic", f"dispositivo(no-{i})"
    q = ("Cada", "Qualquer", "Todo")[i % 3]
    yield f"lógica: {q} dispositivo é protegido pelo grupo {name}.", "logic", f'protects("grupo {name.lower()}", ?x) :- dispositivo(?x)'
    expr = ("Quanto é", "Calcule", "Quanto dá", "Qual é o resultado de")[i % 4]
    yield f"{expr} {minutes} + {i+7}?", "math", f"= {minutes+i+7}"
    verb = ("Monitore", "Acompanhe", "Atlas, acompanhe", "Por favor, monitore")[i % 4]
    yield (f"{verb} {name} até 18:{minutes}. Avise após {minutes} minutos sem sincronizar. "
           "Não faça alterações."), "goal", "active"
    yield f"Pause a meta {i+1}", "goal", "paused"
    yield f"Retome {name}. O que mudou?", "goal", "active"
    yield f"Cancele a meta {i+1}", "goal", "cancelled"


def language(a):
    counts, details, times = Counter(complete=0, wrong=0, clarification=0, refusal=0), [], []
    queries = 0
    def trace(sql):
        nonlocal queries
        if sql.lstrip().upper().startswith(("SELECT", "WITH")):
            queries += 1
    a.memory.ucs.db.set_trace_callback(trace)
    a.inventory = Inventory(Scope(), "synthetic", tuple(Group(n, n, 2, "Linux") for n in NAMES))
    unique = set()
    for i, name in enumerate(NAMES):
        for text, expected, value in requests(i, name):
            unique.add(text)
            before = time.perf_counter()
            reply = Conversation(a, clock=lambda: NOW).handle(text, "pt-BR")
            times.append((time.perf_counter() - before) * 1000)
            kind = reply["intent"]["name"]
            goal = reply.get("goal") or {}
            if kind == "clarify" or goal.get("state") == "clarifying":
                group = "clarification"
            elif kind in ("unknown", "sensitive", "research_none") or (
                    kind == "logic" and not (reply.get("details") or {}).get("readings")):
                group = "refusal"
            elif kind != expected or reply["actions"]:
                group = "wrong"
            elif kind == "goal":
                good = (goal["state"] == value and goal["group"]["name"] == name and
                        goal["seconds"] == (12 + i)*60 and goal["deadline"] == NOW + 4*3600 + (12+i)*60
                        and "read_only" in goal["constraints"])
                group = "complete" if good else "wrong"
            else:
                group = "complete" if fold(value) in fold(reply["text"]) else "wrong"
            counts[group] += 1
            if group != "complete":
                details.append([text, expected, value, group, reply["text"][:110]])
    a.memory.ucs.db.set_trace_callback(None)
    return dict(counts, distinct_requests=len(unique), exceptions=details, median_ms=median(times),
                p95_ms=sorted(times)[math.ceil(len(times)*.95)-1], reads_per_turn=queries/len(times))


def scenarios(cfg):
    """10 failure/normal paths × 3 thresholds. Expected outcomes fixed before observation."""
    cases = []
    for hours in (1, 3, 7):
        for path, result, opened, recovered in (
                ("ambiguous", "clarifying", 0, 0), ("offline", "blocked", 0, 0),
                ("denied", "blocked", 0, 0), ("late", "active", 1, 0), ("boundary", "active", 0, 0),
                ("cancel", "cancelled", 0, 0), ("recover", "completed", 1, 1),
                ("conflict", "active", 0, 0), ("stale", "active", 0, 0), ("retry", "failed", 0, 0)):
            with AtlasGenesis(config=cfg) as a:
                name = NAMES[len(cases) % len(NAMES)]
                group = Group("g", name, hours, "Linux")
                groups = (group, Group("h", name + " extra", hours+1, "Windows")) if path == "ambiguous" else (group,)
                if path != "offline":
                    a.inventory = Inventory(Scope(), "synthetic", groups)
                r = Conversation(a, clock=lambda: NOW).handle(
                    f"Acompanhe {name} até 21h. Avise após {hours} horas sem sincronizar.", "pt-BR")
                g = r["goal"]
                b = a.commitments
                if path == "cancel":
                    g = b.change(g["id"], g["revision"], "cancel", NOW)
                if path not in ("ambiguous", "offline"):
                    for n in range(4 if path == "retry" else 3 if path == "recover" else 1):
                        now = NOW + n*300
                        gap = hours*3600 + int(path != "boundary") if not n else 5
                        devices = tuple(Device(str(d), f"Test-{d}", now - gap if not d else now)
                                        for d in range(hours))
                        if path == "conflict":
                            devices += (Device("0", "Test-0", now),)
                        issue = {"retry": "unavailable", "denied": "denied"}.get(path, "")
                        s = Snapshot(str(n), "g", now - 1800 if path == "stale" else now, devices, issue)
                        g = b.observe(g["id"], g["revision"], s, now)
                        g = b.observe(g["id"], g["revision"], s, now)
                    if path == "recover":
                        g = b.expire(g["id"], g["deadline"])
                alien = Commitments(a.memory, Scope(project="unrelated"))
                events = b.events(g["id"])
                got = (g["state"], g["opened"], g["recovered"])
                checks = {"conflict": "conflict", "stale": "stale", "denied": "denied", "retry": "unavailable"}
                lost = sum(max(0, n - sum(e["kind"] == k for e in events))
                           for n, k in ((opened, "alert"), (recovered, "recovery")))
                cases.append(dict(path=path, hours=hours, correct=got == (result, opened, recovered)
                                  and g["issue"] == checks.get(path, "") and not lost,
                                  false_alerts=max(0, got[1] - opened), lost_alert_events=lost,
                                  actions=len(r["actions"]), leak=bool(alien.list() or alien.events(g["id"])
                                  or alien.notifications(0, NOW)["items"])))
    return {"cases": cases, **{key: sum(c[key] for c in cases) for key in cases[0] if key not in ("hours", "path")}}


def calibration(a):
    rng = random.Random(SEED)
    ps, ys = [], []
    for i in range(48):
        transform = sorted if i % 2 else lambda xs: list(reversed(xs))
        examples = [sorted(rng.sample(range(30), 2), reverse=True) for _ in range(2)]
        if i % 3 == 0:
            examples.append(rng.sample(range(30), 4))
        probe = tuple(rng.sample(range(30), 5))
        t = Task.from_pairs(str(i), [(x, transform(x)) for x in examples],
                            hidden=[((probe,), tuple(transform(probe)))])
        res = a.solve(t, learn=False)
        if res.solved:
            ps.append(res.confidence)
            ys.append(generalizes(res.program, t, a.library))
    return dict(n=len(ps), correct=sum(ys), brier=brier(ps, ys), ece=calibration_error(ps, ys))


def measure(profile):
    start = time.process_time()
    cfg = AtlasConfig(profile=profile)
    report = dict(profile=profile, hardware=environment(), sqlite=sqlite3.sqlite_version, seed=SEED)
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "synthetic.db"
        with AtlasGenesis(str(path), cfg) as a:
            report["pt"] = language(a)
            report["calibration"] = calibration(a)
            goals = a.commitments.list()
        with AtlasGenesis(str(path), cfg) as a:
            report["retained"] = sum(g == a.commitments.get(g["id"]) for g in goals)
            report["audit"] = a.memory.ucs.verify_audit()
        report["bytes"] = path.stat().st_size
    report["monitor"] = scenarios(cfg)
    report["h15"] = run_compiler(False)["by_category"]
    report["cpu_s"] = time.process_time() - start
    report["peak_mib"] = peak_rss_mb()
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default="test")
    parser.add_argument("--windows-limits", action="store_true",
                        help="apply CPU affinity and a per-process private commit limit on Windows x64")
    args = parser.parse_args()
    limits = None
    if args.windows_limits:
        from atlas_genesis.compute.profiles import get_profile
        from benchmarks.windows_limits import constrain
        limits = constrain(get_profile(args.profile))
    print(json.dumps(dict(measure(args.profile), process_limits=limits), indent=2, ensure_ascii=False))
