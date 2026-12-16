"""Atlas Genesis - the integrated cognitive runtime.

One identity, one memory, one library, one reasoning engine, one evolution
gate. Every domain (lists, text, numbers, grids, world dynamics) is handled by
the same machinery; there are no domain-specific agents.

    atlas = AtlasGenesis("atlas.db")
    result = atlas.solve(task)          # reason (elastic), remember the episode
    atlas.consolidate(validation)       # compile experience into abstractions
    atlas.close()                       # everything persists across restarts
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import List, Optional, Sequence

from ..commitments import Commitments, Inventory, Scope
from ..compiler.abstraction import propose_abstractions
from ..compiler.library import Library, make_abstraction
from ..compute.profiles import get_profile
from ..evolution.gate import EvolutionGate, Proposal
from ..language.controlled import describe
from ..memory.store import Memory
from ..metacognition.calibration import Calibrator, StrategyMonitor
from ..reasoning.engine import ElasticEngine, EngineConfig, SolveResult, generalizes
from ..representation.expr import operators_used, to_sexpr
from ..representation import types as T
from ..security.policy import Policy, PolicyGuard


@dataclass
class AtlasConfig:
    profile: str = "reference-12gb"
    use_recall: bool = True
    use_reuse: bool = True
    use_compiler: bool = True
    gate_enabled: bool = True
    ambiguity_check: bool = True
    verify_reuse: bool = False
    min_tasks: int = 2
    max_new_abstractions: int = 4
    mdl_weight: float = 1.0
    min_gain: float = 1.0
    min_effort_gain: float = 0.05
    archive_after_rounds: int = 2
    retry_after_rounds: int = 2
    revisit_failures: bool = True
    revisit_limit: int = 12
    revisit_max_tier: int = 1
    consolidate_min_new: int = 8
    learn_calibration: bool = True


class AtlasGenesis:
    def __init__(self, db: str = ":memory:", config: Optional[AtlasConfig] = None,
                 policy: Optional[Policy] = None, scope: Scope = Scope()):
        self.config = config or AtlasConfig()
        self.profile = get_profile(self.config.profile)
        self.guard = PolicyGuard(policy or Policy())
        self.memory = Memory(db)
        self.scope = scope
        bound = self.memory.get("workspace.scope")
        if (bound is not None and bound != asdict(scope)) or (
                bound is None and scope != Scope() and
                self.memory.ucs.db.execute(
                    """SELECT 1 FROM meta WHERE key!='evidence_schema' UNION ALL SELECT 1 FROM audit
                       UNION ALL SELECT 1 FROM facts UNION ALL SELECT 1 FROM episodes
                       UNION ALL SELECT 1 FROM nodes LIMIT 1""").fetchone()):
            self.memory.close()
            raise PermissionError("use a separate database for this workspace")
        if bound is None:
            self.memory.put("workspace.scope", asdict(scope))
        self.commitments = Commitments(self.memory, scope)
        self.inventory = Inventory(scope)
        lib = self.memory.active_library()
        if lib is None:
            lib = Library()
            self.memory.save_library(lib, None, {"kind": "genesis"}, {}, "active")
            self.memory.ucs.audit("atlas", "genesis", {"policy": self.guard.policy.fingerprint(),
                                                       "profile": self.profile.name})
            self.memory.commit()
        self.library: Library = lib
        self.calibrator = Calibrator.from_dict(self.memory.get("calibrator"))
        self.monitor = StrategyMonitor(self.memory.get("strategy_monitor"))
        self.gate = EvolutionGate(self.guard, self.profile,
                                  min_effort_gain=self.config.min_effort_gain,
                                  enabled=self.config.gate_enabled)

    # ------------------------------------------------------------- reasoning
    def engine(self, **overrides) -> ElasticEngine:
        """A reasoning engine over the current library and memory.

        ``overrides`` set :class:`EngineConfig` fields for this engine only
        (for example ``verify_reuse=True``).
        """
        cfg = self.config
        options = dict(use_recall=cfg.use_recall, use_reuse=cfg.use_reuse,
                       ambiguity_check=cfg.ambiguity_check, verify_reuse=cfg.verify_reuse)
        options.update(overrides)
        return ElasticEngine(self.library, self.profile, memory=self.memory,
                             calibrator=self.calibrator, monitor=self.monitor,
                             guard=self.guard, config=EngineConfig(**options),
                             usage=self.memory.abstraction_uses())

    def solve(self, task, learn: bool = True, **engine_options) -> SolveResult:
        result = self.engine(**engine_options).solve(task)
        if learn:
            result.episode_id = self.memory.record_episode(task, result, result.features)
            self.memory.put("strategy_monitor", self.monitor.to_dict())
        return result

    def feedback(self, result: SolveResult, correct: bool, event_key=None) -> None:
        eid = getattr(result, "episode_id", None)
        if eid is not None:
            self.feedback_episode(eid, correct, event_key, origin="evaluation")
        elif self.config.learn_calibration and result.solved and result.features:
            self.calibrator.update(result.features, correct, result.calibration)
            self.memory.put("calibrator", self.calibrator.to_dict())

    def feedback_episode(self, episode_id: int, correct: bool, event_key=None,
                         origin="operator") -> bool:
        """One atomic decision, including its audit entry and calibration update."""
        with self.memory.ucs.db:
            changed = self.memory.set_feedback(episode_id, correct, event_key, origin, commit=False)
            if not changed:
                return False
            row = self.memory.episode(episode_id)
            features = json.loads(row["features"] or "[]")
            if not self.config.learn_calibration or not row["solved"] or not features:
                return True
            updated = Calibrator.from_dict(self.calibrator.to_dict())
            stratum = json.loads(row["analysis"] or "{}").get("calibration", "general")
            updated.update(features, correct, stratum)
            self.memory.ucs.set_meta("calibrator", updated.to_dict())
        self.calibrator = updated
        return True

    def record_operator_action(self, action: str, detail: dict) -> None:
        """Append an action taken by a human operator to the audit log."""
        self.memory.ucs.audit("operator", action, detail)
        self.memory.commit()

    def explain(self, result_or_program) -> str:
        prog = getattr(result_or_program, "program", result_or_program)
        return describe(prog, self.library) if prog is not None else "no solution"

    # --------------------------------------------------------- consolidation
    def consolidate(self, validation_tasks: Sequence) -> dict:
        """Offline consolidation: compile experience, gate it, version it."""
        report = {"proposed": [], "promoted": [], "rejected": [], "archived": [],
                  "library_before": self.library.version}
        rnd = int(self.memory.get("consolidation_round", 0)) + 1
        self.memory.put("consolidation_round", rnd)
        if not self.config.use_compiler:
            report["skipped"] = "compiler disabled"
            return report
        corpus = self.memory.corpus(limit=self.profile.consolidation_corpus)
        # Negative evidence: templates rejected recently are not re-tested until
        # `retry_after_rounds` rounds have passed (new experience may change them).
        rejected = self.memory.get("rejected_templates", {})
        skip = {t for t, r in rejected.items() if rnd - r < self.config.retry_after_rounds}
        proposals, _ = propose_abstractions(
            corpus, self.library, max_new=self.config.max_new_abstractions,
            min_tasks=self.config.min_tasks, min_gain=self.config.min_gain,
            weight=self.config.mdl_weight, skip=skip)
        lib = self.library
        for prop in proposals:
            body_text = to_sexpr(prop.template)
            entry = {"name": prop.operator.name, "body": body_text,
                     "signature": ", ".join(T.show(p) for p in prop.params)
                     + " -> " + T.show(prop.ret),
                     "mdl_gain": prop.gain, "uses": prop.uses}
            report["proposed"].append(entry)
            missing = [n for n in operators_used(prop.template) if not lib.has(n)]
            if missing:
                entry["reason"] = f"depends on rejected abstraction(s) {missing}"
                report["rejected"].append(entry)
                continue
            meta = dict(prop.operator.meta)
            meta["round"] = rnd
            op = make_abstraction(prop.template, prop.params, prop.ret, lib,
                                  name=prop.operator.name, meta=meta)
            candidate = lib.with_abstraction(op)
            proposal = Proposal("add_abstraction", "library", "low",
                                f"add {op.name} := {body_text}", payload=entry)
            rep = self.gate.evaluate(proposal, lib, candidate, validation_tasks)
            entry["gate"] = rep.to_dict()
            self._log_proposal(proposal, rep)
            if rep.accepted:
                parent = lib.version
                lib = candidate
                self.memory.save_library(lib, parent, {"kind": "add_abstraction", **entry},
                                         rep.to_dict(), "active")
                report["promoted"].append(entry)
            else:
                entry["reason"] = rep.reason
                report["rejected"].append(entry)
                rejected[body_text] = rnd
        self.memory.put("rejected_templates", rejected)
        self.library = lib
        report["archived"] = self._archive_unused(rnd, validation_tasks)
        if report["promoted"] and self.config.revisit_failures:
            report["revisited"] = self._revisit_failures(self.config.revisit_limit)
        report["deduplicated_episodes"] = self.memory.deduplicate_episodes()
        report["library_after"] = self.library.version
        self.memory.put("last_consolidated_episode", self.memory.last_episode_id())
        return report

    def should_consolidate(self) -> bool:
        """Consolidate only when there is enough new experience to justify the
        cost (no busy work while idle)."""
        last = int(self.memory.get("last_consolidated_episode", 0))
        return self.memory.solved_since(last) >= self.config.consolidate_min_new

    def _revisit_failures(self, limit: int) -> List[dict]:
        """Retry previously unsolved tasks with the improved library, at a
        capped budget. New solutions feed the next consolidation."""
        out = []
        engine = self.engine()
        engine.config.max_tier = self.config.revisit_max_tier
        for row in self.memory.unsolved_tasks(limit):
            task = self.memory.task_from_row(row)
            res = engine.solve(task)
            res.episode_id = self.memory.record_episode(task, res, res.features)
            out.append({"task": task.name, "solved": res.solved,
                        "candidates": res.candidates, "program": res.program_text})
        return out

    def _archive_unused(self, rnd: int, validation_tasks) -> List[str]:
        uses = self.memory.abstraction_uses()
        archived = []
        for op in list(self.library.active_abstractions()):
            age = rnd - int(op.meta.get("round", rnd))
            if age < self.config.archive_after_rounds or uses.get(op.name, 0) > 0:
                continue
            candidate = self.library.with_archived(op.name)
            proposal = Proposal("archive_abstraction", "library", "low",
                                f"archive unused {op.name}", payload={"name": op.name})
            rep = self.gate.evaluate(proposal, self.library, candidate, validation_tasks)
            self._log_proposal(proposal, rep)
            if rep.accepted:
                parent = self.library.version
                self.library = candidate
                self.memory.save_library(candidate, parent,
                                         {"kind": "archive_abstraction", "name": op.name},
                                         rep.to_dict(), "active")
                archived.append(op.name)
        return archived

    def _log_proposal(self, proposal: Proposal, rep) -> None:
        import time
        self.memory.ucs.db.execute(
            """INSERT INTO proposals(kind, target, risk, payload, status, evidence,
                 created_at, decided_at, decided_by) VALUES(?,?,?,?,?,?,?,?,?)""",
            (proposal.kind, proposal.target, proposal.risk,
             json.dumps(proposal.payload, default=str), rep.decision,
             json.dumps(rep.to_dict(), default=str), time.time(), time.time(), "gate"))
        self.memory.ucs.audit("evolution", proposal.kind,
                              {"description": proposal.description, "decision": rep.decision,
                               "reason": rep.reason})
        self.memory.commit()

    def adopt(self, proposal: Proposal, candidate, validation_tasks: Sequence):
        """Submit one library change proposed outside consolidation (for example
        a validated concept) to the evolution gate, and promote it if accepted.

        Same path as consolidation: gate evaluation in a sandbox, proposal log,
        audit entry, a new library version only on acceptance.
        """
        rep = self.gate.evaluate(proposal, self.library, candidate, validation_tasks)
        self._log_proposal(proposal, rep)
        if rep.accepted:
            parent = self.library.version
            self.library = candidate
            self.memory.save_library(candidate, parent, {"kind": proposal.kind, **proposal.payload},
                                     rep.to_dict(), "active")
            self.memory.commit()
        return rep

    def rollback(self, version: str) -> None:
        self.guard.check()
        self.library = self.memory.rollback(version)
        self.memory.ucs.audit("operator", "rollback", {"version": version})
        self.memory.commit()

    # ------------------------------------------------------------ evaluation
    def retention(self, tasks: Sequence) -> float:
        """Fraction of tasks still solved *by reasoning* (recall disabled)."""
        if not tasks:
            return 1.0
        engine = ElasticEngine(self.library, self.profile, memory=None, guard=self.guard,
                               config=EngineConfig(use_recall=False, use_reuse=False,
                                                   ambiguity_check=False))
        ok = 0
        for t in tasks:
            r = engine.solve(t)
            ok += int(r.solved and generalizes(r.program, t, self.library) is not False)
        return ok / len(tasks)

    def stats(self) -> dict:
        s = self.memory.stats()
        s.update({
            "library_version": self.library.version,
            "active_abstractions": len(self.library.active_abstractions()),
            "base_operators": len(self.library.base),
            "profile": self.profile.name,
            "policy_fingerprint": self.guard.policy.fingerprint()[:16],
            "audit_chain_valid": self.memory.ucs.verify_audit(),
            "calibrator_updates": self.calibrator.n_updates,
        })
        return s

    def abstractions(self) -> List[dict]:
        uses = self.memory.abstraction_uses()
        return [{"name": op.name, "body": to_sexpr(op.body),
                 "signature": ", ".join(T.show(p) for p in op.params) + " -> " + T.show(op.ret),
                 "uses": uses.get(op.name, 0), "archived": bool(op.meta.get("archived")),
                 "description": describe(op.body, self.library)}
                for op in self.library.abstractions]

    def close(self) -> None:
        self.memory.put("calibrator", self.calibrator.to_dict())
        self.memory.put("strategy_monitor", self.monitor.to_dict())
        self.memory.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


def config_dict(cfg: AtlasConfig) -> dict:
    return asdict(cfg)
