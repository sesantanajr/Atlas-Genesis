"""Elastic Cognitive Engine (ECE).

Spends computation in proportion to need. Strategies are *operations of one
intelligence* sharing the same library, memory and representation - not
separate agents:

1. **recall**   identical task seen before -> verify stored program (cost ~1)
2. **reuse**    analogy by application: try known procedures of the same type
3. **search**   typed bottom-up synthesis over the current library, in
                escalating, resumable budget tiers (state is reused between
                tiers, never recomputed)

After a solution is found the engine spends a small, bounded extra budget
looking for *alternative* explanations of the examples. If alternatives
behave differently on probe inputs, the task is ambiguous: confidence drops
and the engine proposes a *query* - an input whose answer would disambiguate.

When the budget is exhausted the engine says so, reports its closest
hypothesis and how much of the evidence it explains - it never returns an
unverified answer as if it were a solution.
"""
from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from itertools import islice, product
from typing import Any, List, Optional

from ..compute.meter import Meter
from ..compute.profiles import ResourceProfile, get_profile
from ..metacognition.calibration import SEQUENCE, Calibrator, StrategyMonitor, features
from ..representation import types as T
from ..representation.expr import operators_used, parse_sexpr, size, to_sexpr
from ..representation.interpreter import compile_program
from ..security.policy import Policy, PolicyGuard
from .enumerator import ERR, Enumerator, probe_values


@dataclass
class EngineConfig:
    use_recall: bool = True
    use_reuse: bool = True
    ambiguity_check: bool = True
    # When a stored procedure fits (reuse), also look for competing programs with a
    # small search and run the ambiguity analysis over all of them. Off by default:
    # it costs a search per reuse; the world model, which can run experiments to
    # settle the question, turns it on.
    verify_reuse: bool = False
    reuse_limit: int = 200
    min_escalation_probability: float = 0.0  # 0 = always escalate to last tier
    chunk: int = 100_000
    max_tier: Optional[int] = None           # cap escalation (e.g. for background work)


@dataclass
class SolveResult:
    task: str
    domain: str
    solved: bool
    program: Optional[tuple] = None
    strategy: str = "none"
    candidates: int = 0
    cpu_s: float = 0.0
    wall_s: float = 0.0
    tier: int = -1
    max_cost_reached: int = 0
    confidence: float = 0.0
    alternatives: int = 0
    behaviours: int = 0
    hypotheses: List[str] = field(default_factory=list)
    checked: bool = False
    evidence: str = "none"
    calibration: str = "general"
    query: Optional[tuple] = None
    query_options: List[Any] = field(default_factory=list)
    partial: Optional[dict] = None
    abstractions_used: List[str] = field(default_factory=list)
    library_version: str = "base"
    limitation: Optional[str] = None
    features: List[float] = field(default_factory=list)

    @property
    def program_text(self) -> Optional[str]:
        return to_sexpr(self.program) if self.program is not None else None

    @property
    def size(self) -> int:
        return size(self.program) if self.program is not None else 0

    def to_dict(self) -> dict:
        d = asdict(self)
        d["program"] = self.program_text
        return d


def fits(program, task, lib) -> bool:
    try:
        f = compile_program(program, lib)
        return all(f(*ins) == out for ins, out in task.examples)
    except Exception:  # noqa: BLE001
        return False


def generalizes(program, task, lib) -> Optional[bool]:
    """Correctness on hidden examples (None if the task has none)."""
    if not task.hidden:
        return None
    try:
        f = compile_program(program, lib)
        return all(f(*ins) == out for ins, out in task.hidden)
    except Exception:  # noqa: BLE001
        return False


class ElasticEngine:
    def __init__(self, library, profile="reference-12gb", memory=None,
                 calibrator: Optional[Calibrator] = None,
                 monitor: Optional[StrategyMonitor] = None,
                 guard: Optional[PolicyGuard] = None,
                 config: Optional[EngineConfig] = None,
                 usage: Optional[dict] = None):
        self.lib = library
        self.profile: ResourceProfile = get_profile(profile)
        self.memory = memory
        self.calibrator = calibrator or Calibrator()
        self.monitor = monitor or StrategyMonitor()
        self.guard = guard or PolicyGuard(Policy())
        self.config = config or EngineConfig()
        self.usage = usage or {}

    # ---------------------------------------------------------------- order
    def operator_order(self):
        abstractions = sorted(self.lib.active_abstractions(),
                              key=lambda op: (-self.usage.get(op.name, 0), op.name))
        return abstractions + list(self.lib.base)

    # ---------------------------------------------------------------- solve
    def solve(self, task) -> SolveResult:
        meter = Meter()
        with meter:
            res = self._solve(task)
        res.cpu_s = meter.cpu_s
        res.wall_s = meter.wall_s
        return res

    def _finish(self, task, res: SolveResult) -> SolveResult:
        res.library_version = self.lib.version
        if res.solved:
            res.abstractions_used = sorted({n for n in operators_used(res.program)
                                            if n.startswith("abs_")})
            version = self.lib.version if res.abstractions_used else "acr1"
            verdict = self.memory.verdict(task, res.program_text, version) if self.memory else None
            res.evidence = "confirmed" if verdict == 1 else "fits_examples"
            if not res.hypotheses:
                res.hypotheses = [res.program_text]
            res.features = features(res.size, len(set(map(repr, task.examples))), max(1, res.behaviours),
                                    bool(res.abstractions_used), res.strategy)
            if (task.input_types == (T.tlist(T.INT),) and task.output_type in (T.INT, T.tlist(T.INT))
                    and res.checked and not res.abstractions_used):
                res.calibration = SEQUENCE
            res.confidence = round(self.calibrator.predict(res.features, res.calibration), 4)
        return res

    def _solve(self, task) -> SolveResult:
        res = SolveResult(task=task.name, domain=task.domain, solved=False)
        cfg = self.config
        excluded = self.memory.refutations(task, self.lib.version) if self.memory else set()
        if cfg.use_recall and self.memory is not None:
            row = self.memory.recalled_episode(task.signature(), task.domain, task.context, self.lib.version)
            res.candidates += 1
            if row:
                prog = parse_sexpr(row["program"])
                if prog not in excluded and fits(prog, task, self.lib):
                    res.solved, res.program, res.strategy = True, prog, "recall"
                    saved = json.loads(row["analysis"] or "{}")
                    if saved.get("checked") and row["library_version"] == self.lib.version:
                        programs = [parse_sexpr(s) for s in saved["programs"]]
                        self._compare(task, res, [p for p in programs if p not in excluded])
                    elif cfg.ambiguity_check:
                        self._verify_reuse(task, prog, res, excluded)
                    else:
                        res.behaviours = max(1, saved.get("behaviours", 1))
                    return self._finish(task, res)
        if cfg.use_reuse and self.memory is not None:
            for prog in self.memory.procedures_for(task.type_signature(), cfg.reuse_limit, task.context):
                res.candidates += 1
                if prog not in excluded and fits(prog, task, self.lib):
                    res.solved, res.program, res.strategy = True, prog, "reuse"
                    res.behaviours = 1
                    prior = self.memory.recalled_episode(task.signature(), task.domain,
                                                         task.context, self.lib.version)
                    saved = json.loads(prior["analysis"] or "{}") if prior else {}
                    if saved.get("checked") and prior["library_version"] == self.lib.version:
                        committee = [parse_sexpr(s) for s in saved["programs"]]
                        self._compare(task, res, [prog] + [p for p in committee if p not in excluded])
                    elif cfg.verify_reuse and cfg.ambiguity_check:
                        self._verify_reuse(task, prog, res, excluded)
                    return self._finish(task, res)
        # 3. search in elastic tiers --------------------------------------
        prof = self.profile
        policy = self.guard.policy
        en = Enumerator(self.lib, task, max_cost=prof.max_cost,
                        max_entries=prof.max_entries, operator_order=self.operator_order(),
                        excluded=excluded)
        deadline = time.process_time() + min(prof.cpu_seconds_per_task,
                                             policy.max_cpu_seconds_per_task)
        base = res.candidates
        timed_out = stopped = False
        tier_used = -1
        tiers = prof.tiers if cfg.max_tier is None else prof.tiers[: cfg.max_tier + 1]
        for i, budget in enumerate(tiers):
            budget = self.guard.clamp_candidates(budget)
            tier_used = i
            found = False
            while en.candidates < budget and not en.exhausted and not en.memory_limited:
                if en.run(min(budget - en.candidates, cfg.chunk)):
                    found = True
                    break
                if time.process_time() > deadline:
                    timed_out = True
                    break
            self.monitor.record(task.domain, i, found)
            if found or timed_out or en.exhausted or en.memory_limited:
                break
            if (i + 1 < len(tiers) and
                    self.monitor.p_success(task.domain, i + 1) < cfg.min_escalation_probability):
                stopped = True
                break
        res.tier = tier_used
        res.max_cost_reached = en.cost_done
        if en.solutions:
            res.solved, res.strategy = True, "search"
            res.program = en.solutions[0][0]
            if cfg.ambiguity_check:
                extra = min(prof.alt_budget_cap, max(2_000, en.candidates // 4))
                en.run(extra, stop_at_solution=False)
                programs = [s for s, _ in en.solutions]
                self._compare(task, res, programs)
            else:
                res.behaviours = 1
            res.candidates = base + en.candidates
            return self._finish(task, res)
        res.candidates = base + en.candidates
        m, expr = en.best_partial
        if expr is not None:
            res.partial = {"matched": m, "total": len(task.examples),
                           "program": to_sexpr(expr)}
        why = ("CPU-time limit" if timed_out else "memory (bank) limit" if en.memory_limited
               else "search space exhausted" if en.exhausted
               else "low expected benefit of escalation" if stopped else "candidate budget")
        res.limitation = (
            f"No program consistent with all {len(task.examples)} examples was found "
            f"({res.candidates} candidates, programs up to size {en.cost_done}, "
            f"profile {prof.name}); stopped by {why}.")
        return self._finish(task, res)

    # ------------------------------------------------------------ ambiguity
    def _verify_reuse(self, task, prog, res: SolveResult, excluded) -> None:
        """Search a small budget for other programs that fit the examples and
        compare their behaviour with the reused one."""
        prof = self.profile
        en = Enumerator(self.lib, task, max_cost=prof.max_cost,
                        max_entries=prof.max_entries, operator_order=self.operator_order(),
                        excluded=excluded)
        en.run(min(prof.alt_budget_cap, 2_000), stop_at_solution=False)
        res.candidates += en.candidates
        others = [s for s, _ in en.solutions if s != prog]
        self._compare(task, res, [prog] + others)

    def _compare(self, task, res, programs):
        programs = list(dict.fromkeys(programs))[:12]
        res.hypotheses = [to_sexpr(p) for p in programs]
        res.alternatives = len(programs) - 1
        res.checked = True
        res.behaviours, res.query, res.query_options = self._ambiguity(task, programs)

    def _ambiguity(self, task, programs, limit: int = 12, max_options: int = 6):
        """How many distinct behaviours the fitting programs have on probe
        inputs, the most informative probe to ask about, and the distinct
        answers the programs give for it (at most ``max_options``)."""
        programs = programs[:limit]
        if len(programs) < 2:
            return 1, None, []
        pools = [probe_values(t) for t in task.input_types]
        probe_inputs = list(islice(product(*pools), 40))
        rows = []
        for prog in programs:
            try:
                f = compile_program(prog, self.lib)
            except Exception:  # noqa: BLE001
                continue
            row = []
            for ins in probe_inputs:
                try:
                    row.append(f(*ins))
                except Exception:  # noqa: BLE001
                    row.append(ERR)
            rows.append(tuple(row))
        distinct = len(set(rows))
        query, options = None, []
        if distinct > 1:
            # Prefer probes with multiple usable answers. An exception is not an answer.
            def gain(k):
                return len({r[k] for r in rows if r[k] != ERR})
            j = max(range(len(probe_inputs)), key=gain)
            if gain(j) < 2:
                return distinct, None, []
            query = probe_inputs[j]
            for r in rows:
                if r[j] is not ERR and r[j] not in options:
                    options.append(r[j])
            options = options[:max_options]
        return distinct, query, options
