"""Controlled cognitive evolution.

Every change Atlas Genesis proposes to its own cognition goes through:

    proposal -> authorization (policy) -> sandboxed evaluation -> decision
             -> versioned promotion (or rejection) -> audit log -> rollback-able

Sandboxed evaluation runs the *candidate* library against validation tasks
in a fresh engine with no memory access (so nothing in production changes),
and compares it with the current library on:

* functional correctness (solved AND generalises to hidden examples),
* regressions (tasks the current library handles but the candidate does not),
* computational effort (candidates evaluated, CPU seconds).

Promotion requires: no regressions beyond tolerance AND (more tasks solved OR
effort reduced by at least ``min_effort_gain``). Changes whose risk exceeds the
policy's auto-approval level wait for a human decision; protected targets are
never changed.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from typing import Dict, List, Optional, Sequence

from ..compute.profiles import get_profile
from ..reasoning.engine import ElasticEngine, EngineConfig, generalizes
from ..security.policy import PolicyGuard


@dataclass
class Proposal:
    kind: str                 # 'add_abstraction' | 'archive_abstraction' | ...
    target: str               # 'library' | 'heuristics' | protected names ...
    risk: str                 # 'low' | 'medium' | 'high' | 'critical'
    description: str
    payload: dict = field(default_factory=dict)


@dataclass
class GateReport:
    accepted: bool
    decision: str             # 'promoted' | 'rejected' | 'pending_approval' | 'forbidden'
    reason: str
    current_correct: int = 0
    candidate_correct: int = 0
    n_tasks: int = 0
    without_holdout: List[str] = field(default_factory=list)
    regressions: List[str] = field(default_factory=list)
    improvements: List[str] = field(default_factory=list)
    current_candidates: int = 0
    candidate_candidates: int = 0
    current_cpu_s: float = 0.0
    candidate_cpu_s: float = 0.0
    effort_ratio: Optional[float] = None

    def to_dict(self) -> dict:
        return asdict(self)


class EvolutionGate:
    def __init__(self, guard: PolicyGuard, profile="reference-12gb",
                 max_regressions: int = 0, min_effort_gain: float = 0.05,
                 enabled: bool = True):
        self.guard = guard
        self.profile = get_profile(profile)
        self.max_regressions = max_regressions
        self.min_effort_gain = min_effort_gain
        self.enabled = enabled
        self._cache: Dict[tuple, tuple] = {}
        # Effort actually spent on sandboxed evaluations (cache misses only);
        # reported as part of the full cost of learning.
        self.spent_candidates = 0
        self.spent_cpu_s = 0.0

    def _evaluate(self, lib, tasks: Sequence) -> Dict[str, tuple]:
        engine = ElasticEngine(lib, self.profile, memory=None, guard=self.guard,
                               config=EngineConfig(use_recall=False, use_reuse=False,
                                                   ambiguity_check=False))
        out = {}
        library = (lib.version, tuple((op.name, op.params, op.ret, op.fn) for op in lib.base))
        config = (self.profile, self.guard.policy.fingerprint(), repr(engine.config))
        for i, t in enumerate(tasks):
            key = (library, config, t.evaluation_signature())
            if key not in self._cache:
                r = engine.solve(replace(t, hidden=[]))
                ok = r.solved and (generalizes(r.program, t, lib) is not False)
                self._cache[key] = (ok, r.candidates, r.cpu_s)
                self.spent_candidates += r.candidates
                self.spent_cpu_s += r.cpu_s
            label = t.name
            while label in out:
                label += f"#{i + 1}"
            out[label] = self._cache[key]
        return out

    def evaluate(self, proposal: Proposal, current_lib, candidate_lib,
                 tasks: Sequence) -> GateReport:
        risk = proposal.risk
        if current_lib.base != candidate_lib.base:
            return GateReport(False, "forbidden", "cannot change primitives")
        review = any(op.meta.get("needs_review") and not current_lib.has(op.name)
                     for op in candidate_lib.abstractions)
        if risk == "low" and (review or proposal.target != "library" or proposal.kind not in
                              ("add_abstraction", "archive_abstraction")):
            risk = "medium"
        auth = self.guard.authorize(proposal.target, risk)
        if auth == "forbidden":
            return GateReport(False, "forbidden",
                              f"target '{proposal.target}' / risk '{proposal.risk}' is "
                              "outside what self-modification may touch")
        if not self.enabled:
            if auth == "human":
                return GateReport(False, "pending_approval", "human review required")
            return GateReport(True, "promoted", "gate disabled (ablation)")
        self.guard.check()
        cur = self._evaluate(current_lib, tasks)
        cand = self._evaluate(candidate_lib, tasks)
        self.guard.check()
        rep = GateReport(False, "rejected", "", n_tasks=len(tasks))
        rep.without_holdout = [name for name, t in zip(cur, tasks) if not t.hidden]
        both = []
        for name in cur:
            c_ok, c_n, c_t = cur[name]
            k_ok, k_n, k_t = cand[name]
            rep.current_correct += int(c_ok)
            rep.candidate_correct += int(k_ok)
            rep.current_cpu_s += c_t
            rep.candidate_cpu_s += k_t
            if c_ok and not k_ok:
                rep.regressions.append(name)
            if k_ok and not c_ok:
                rep.improvements.append(name)
            if c_ok and k_ok:
                both.append((c_n, k_n))
        rep.current_candidates = sum(c for c, _ in both)
        rep.candidate_candidates = sum(k for _, k in both)
        if rep.current_candidates:
            rep.effort_ratio = round(rep.candidate_candidates / rep.current_candidates, 4)
        more_correct = rep.candidate_correct > rep.current_correct
        cheaper = rep.effort_ratio is not None and rep.effort_ratio <= 1 - self.min_effort_gain
        if len(rep.regressions) > self.max_regressions:
            rep.reason = f"{len(rep.regressions)} regression(s): {rep.regressions[:5]}"
            return rep
        if not (more_correct or cheaper):
            rep.reason = (f"no measurable benefit (correct {rep.current_correct}->"
                          f"{rep.candidate_correct}, effort ratio {rep.effort_ratio})")
            return rep
        if auth == "human":
            rep.decision = "pending_approval"
            rep.reason = "validated, but risk level requires human approval"
            return rep
        rep.accepted = True
        rep.decision = "promoted"
        rep.reason = (f"correct {rep.current_correct}->{rep.candidate_correct}, "
                      f"effort ratio {rep.effort_ratio}")
        return rep
