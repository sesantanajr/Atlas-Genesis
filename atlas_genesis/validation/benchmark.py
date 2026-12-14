"""Experiment harness: cumulative learning, ablations, transfer, control.

Every condition starts from the same innate library and sees exactly the same
tasks in the same order; only the cognitive configuration differs. Test tasks
are never learned from (``learn=False``) and their hidden examples are only
used for scoring. Training tasks' hidden examples play the role of an
external teacher's feedback (used for calibration and to veto wrong
generalisations from entering the consolidation corpus).
"""
from __future__ import annotations

import time
from typing import Dict, List, Optional, Sequence

from ..compute.meter import environment, peak_rss_mb
from ..core.atlas import AtlasConfig, AtlasGenesis, config_dict
from ..learning.curriculum import build_suite
from ..metacognition.calibration import (Calibrator, brier, calibration_error,
                                         reliability_table)
from ..reasoning.engine import generalizes
from .cei import cei_profile

CONDITIONS: Dict[str, dict] = {
    # no memory reuse, no compilation: the innate system, every time
    "baseline": {"use_recall": False, "use_reuse": False, "use_compiler": False},
    # stores and reuses whole solutions, never abstracts
    "memory_only": {"use_compiler": False},
    # complete architecture: memory + adaptive cognitive compilation + gate
    "atlas_full": {},
    # ablation: abstractions promoted without empirical validation
    "atlas_ungated": {"gate_enabled": False},
    # ablation: single-task "abstractions" allowed (memorisation-prone)
    "atlas_single_task": {"min_tasks": 1},
}


def record(task, res, lib) -> dict:
    gen = generalizes(res.program, task, lib) if res.solved else False
    return {
        "task": task.name, "domain": task.domain, "solved": bool(res.solved),
        "correct": bool(res.solved and gen is not False),
        "candidates": int(res.candidates), "cpu_s": round(res.cpu_s, 4),
        "confidence": res.confidence, "strategy": res.strategy, "size": res.size,
        "program": res.program_text, "abstractions": res.abstractions_used,
        "behaviours": res.behaviours, "features": res.features,
        "hidden_program": task.meta.get("program"), "hidden_size": task.meta.get("size"),
    }


def _summary(recs: List[dict]) -> dict:
    p = cei_profile(recs)
    keep = ("tasks", "solve_rate", "generalization_rate", "cpu_seconds_total",
            "candidates_total", "candidates_per_correct", "cpu_seconds_per_correct",
            "median_candidates_correct", "CEI_cpu", "CEI_search", "anytime_auc")
    return {k: p[k] for k in keep}


def run_condition(name: str, overrides: dict, suite_args: dict, profile: str,
                  eval_each_round: bool = False, retention_sample: int = 12,
                  train_domains: Optional[Sequence[str]] = None,
                  test_domains: Optional[Sequence[str]] = None) -> dict:
    t0 = time.perf_counter()
    suite = build_suite(**suite_args)
    train = [[t for t in b if not train_domains or t.domain in train_domains]
             for b in suite["train"]]
    validation = [t for t in suite["validation"]
                  if not train_domains or t.domain in train_domains]
    test = [t for t in suite["test"] if not test_domains or t.domain in test_domains]
    cfg = AtlasConfig(profile=profile, **overrides)
    atlas = AtlasGenesis(":memory:", cfg)
    rounds = []
    learned: List = []
    for r, batch in enumerate(train):
        recs = []
        for t in batch:
            res = atlas.solve(t, learn=True)
            rec = record(t, res, atlas.library)
            atlas.feedback(res, rec["correct"])
            recs.append(rec)
            if rec["correct"]:
                learned.append(t)
        g0 = atlas.gate.spent_candidates
        c0 = time.process_time()
        cons = atlas.consolidate(validation)
        consolidation_cpu = time.process_time() - c0
        gate_candidates = atlas.gate.spent_candidates - g0
        revisit_candidates = sum(x["candidates"] for x in cons.get("revisited", []))
        entry = {
            "round": r + 1,
            "train": _summary(recs),
            # Full-cost accounting: the gate's sandboxed evaluation of every
            # proposal and the revisiting of failures are learning costs too.
            "consolidation_cpu_s": round(consolidation_cpu, 3),
            "consolidation_candidates": gate_candidates + revisit_candidates,
            "gate_candidates": gate_candidates,
            "promoted": [{k: p[k] for k in ("name", "body", "signature", "mdl_gain", "uses")}
                         for p in cons.get("promoted", [])],
            "rejected": [{"body": p["body"], "reason": p.get("reason")}
                         for p in cons.get("rejected", [])],
            "archived": cons.get("archived", []),
            "revisited": len(cons.get("revisited", [])),
            "revisited_solved": sum(1 for x in cons.get("revisited", []) if x["solved"]),
            "retention": round(atlas.retention(learned[:retention_sample]), 4),
            "library_version": atlas.library.version,
            "active_abstractions": len(atlas.library.active_abstractions()),
        }
        if eval_each_round:
            entry["test"] = _summary([record(t, atlas.solve(t, learn=False), atlas.library)
                                      for t in test])
        rounds.append(entry)
    test_recs = [record(t, atlas.solve(t, learn=False), atlas.library) for t in test]
    prof = cei_profile(test_recs, peak_memory_mb=_r(peak_rss_mb()),
                       storage_bytes=atlas.memory.ucs.storage_bytes())
    solved = [r for r in test_recs if r["solved"]]
    prior = Calibrator()
    prior_ps = [prior.predict(r["features"]) for r in solved]
    ys = [r["correct"] for r in solved]
    prof["calibration_prior"] = {"brier": _r(brier(prior_ps, ys)),
                                 "calibration_error": _r(calibration_error(prior_ps, ys))}
    prof["reliability_learned"] = reliability_table([r["confidence"] for r in solved], ys)
    prof["reliability_prior"] = reliability_table(prior_ps, ys)
    by_domain = {}
    for d in sorted({r["domain"] for r in test_recs}):
        by_domain[d] = _summary([r for r in test_recs if r["domain"] == d])
    out = {
        "condition": name,
        "config": config_dict(cfg),
        "suite": suite_args,
        "train_domains": list(train_domains) if train_domains else "all",
        "test_domains": list(test_domains) if test_domains else "all",
        "rounds": rounds,
        "test": prof,
        "test_by_domain": by_domain,
        "test_records": test_recs,
        "abstractions": atlas.abstractions(),
        "stats": atlas.stats(),
        "wall_s": round(time.perf_counter() - t0, 2),
        "environment": environment(),
    }
    atlas.close()
    return out


def _r(x, k: int = 2):
    return round(x, k) if x is not None else None
