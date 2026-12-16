"""Concept formation: concepts as learned, validated predicates (v5.0 Phase 0).

A concept is an ACR predicate ``x0 -> bool`` found by the same typed search
that learns every other skill, from positive **and** negative examples. It is
not a separate learner: the definition is a program, so it is executable,
glossed in English, content-addressed, and - once promoted into the library
through the evolution gate - usable by every later search, for example inside
``filter`` or ``count``.

Life cycle
----------
``form``      examples -> the programs consistent with them (bottom-up search,
              smallest first) -> optionally, queries: the unlabelled value on
              which those programs disagree most is labelled by an oracle (the
              user or a test harness) and the search runs again (query by
              committee)
``validate``  held-out labelled values; a single error marks the definition
              "contradicted" and returns the counterexamples
``refine``    a counterexample is added and the definition is searched again
              (a new revision; the history is kept)
``relation``  subsumption, equivalence or disjointness measured on a sample of
              values - empirical evidence, never a proof
``promote``   the definition becomes a library abstraction, only if the
              evolution gate measures a benefit on validation tasks

Limits (Phase 0): one input; a concept must be expressible in the ACR within
the search budget; the committee is the set of consistent programs that the
observational-equivalence search keeps, which is a subset of the version
space; relations are empirical.
"""
from __future__ import annotations

import math
import random
import re
import time
import unicodedata
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from ..compiler.library import make_abstraction
from ..core.task import Task, normalize_column
from ..evolution.gate import GateReport, Proposal
from ..language.controlled import describe, format_value
from ..metacognition.calibration import features
from ..reasoning.enumerator import Enumerator
from ..representation import types as T
from ..representation.expr import (concept_id, operators_used, parse_sexpr,
                                   replace_inputs_with_holes, size, to_sexpr)
from ..representation.interpreter import compile_program

UNDEFINED, HYPOTHESIS, VALIDATED, CONTRADICTED = (
    "undefined", "hypothesis", "validated", "contradicted")


def slug(name: str) -> str:
    """ASCII identifier for a concept name ("palíndromo" -> "palindromo")."""
    folded = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", folded.lower()).strip("_") or "concept"


def _coerce(value, t):
    """Type-directed conversion of a user value (lists, strings) to an ACR value."""
    if T.is_list(t):
        inner = t[1]
        if isinstance(value, str):
            return tuple(value) if inner == T.CHAR else value
        if isinstance(value, (list, tuple)):
            return tuple(_coerce(v, inner) for v in value)
    return value


def _to_json(v):
    return [_to_json(x) for x in v] if isinstance(v, tuple) else v


def _from_json(v):
    return tuple(_from_json(x) for x in v) if isinstance(v, list) else v


@dataclass
class Concept:
    name: str
    input_type: object
    program: Optional[tuple] = None
    positives: List[object] = field(default_factory=list)
    negatives: List[object] = field(default_factory=list)
    status: str = UNDEFINED
    confidence: float = 0.0
    revision: int = 0
    history: List[dict] = field(default_factory=list)
    evidence: Dict[str, object] = field(default_factory=dict)

    @property
    def definition(self) -> Optional[str]:
        return to_sexpr(self.program) if self.program is not None else None

    @property
    def id(self) -> str:
        if self.program is None:
            return ""
        return concept_id(self.program, "concept:" + T.show(self.input_type))

    def to_dict(self) -> dict:
        return {"name": self.name, "input_type": T.show(self.input_type),
                "definition": self.definition, "status": self.status,
                "confidence": self.confidence, "revision": self.revision,
                "positives": [_to_json(v) for v in self.positives],
                "negatives": [_to_json(v) for v in self.negatives],
                "history": self.history, "evidence": self.evidence, "id": self.id}

    @classmethod
    def from_dict(cls, d: dict) -> "Concept":
        return cls(d["name"], T.parse(d["input_type"]),
                   parse_sexpr(d["definition"]) if d.get("definition") else None,
                   [_from_json(v) for v in d.get("positives", [])],
                   [_from_json(v) for v in d.get("negatives", [])],
                   d.get("status", UNDEFINED), d.get("confidence", 0.0),
                   d.get("revision", 0), list(d.get("history", [])),
                   dict(d.get("evidence", {})))


def _entropy(p: float) -> float:
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return -(p * math.log2(p) + (1 - p) * math.log2(1 - p))


class ConceptLearner:
    """Forms, validates, refines, relates and promotes concepts for one Atlas."""

    def __init__(self, atlas, budget: int = 60_000, alt_budget: int = 4_000,
                 committee: int = 24, chunk: int = 50_000):
        self.atlas = atlas
        self.budget = budget
        self.alt_budget = alt_budget
        self.committee = committee
        self.chunk = chunk
        self._compiled: Dict[Tuple[str, str], Callable] = {}

    # --------------------------------------------------------------- search
    def _task(self, concept: Concept) -> Task:
        examples = ([((x,), True) for x in concept.positives]
                    + [((x,), False) for x in concept.negatives])
        return Task("concept:" + slug(concept.name), examples, domain="concept",
                    input_types=(concept.input_type,), output_type=T.BOOL)

    def hypotheses(self, task: Task) -> Tuple[List[tuple], dict]:
        """Programs consistent with every example, smallest first."""
        atlas = self.atlas
        lib, prof = atlas.library, atlas.profile
        order = list(lib.active_abstractions()) + list(lib.base)
        en = Enumerator(lib, task, max_cost=prof.max_cost, max_entries=prof.max_entries,
                        operator_order=order)
        budget = atlas.guard.clamp_candidates(self.budget)
        c0 = time.process_time()
        deadline = c0 + min(prof.cpu_seconds_per_task, atlas.guard.policy.max_cpu_seconds_per_task)
        timed_out = False
        while en.candidates < budget and not en.exhausted and not en.memory_limited:
            if en.run(min(budget - en.candidates, self.chunk)):
                break
            if time.process_time() > deadline:
                timed_out = True
                break
        if en.solutions:
            en.run(self.alt_budget, stop_at_solution=False)
        programs: List[tuple] = []
        for prog, _ in en.solutions:
            if prog not in programs:
                programs.append(prog)
            if len(programs) >= self.committee:
                break
        limitation = None
        if not programs:
            why = ("CPU-time limit" if timed_out else "memory (bank) limit" if en.memory_limited
                   else "search space exhausted" if en.exhausted else "candidate budget")
            limitation = (f"no predicate consistent with all {len(task.examples)} examples "
                          f"({en.candidates} candidates, programs up to size {en.cost_done}); "
                          f"stopped by {why}")
        return programs, {"candidates": en.candidates, "cpu_s": time.process_time() - c0,
                          "limitation": limitation}

    def _search(self, concept: Concept, totals: dict) -> List[tuple]:
        programs, info = self.hypotheses(self._task(concept))
        totals["candidates"] += info["candidates"]
        totals["cpu_s"] += info["cpu_s"]
        totals["searches"] += 1
        totals["limitation"] = info["limitation"]
        return programs

    def _fn(self, program) -> Callable:
        key = (to_sexpr(program), self.atlas.library.version)
        f = self._compiled.get(key)
        if f is None:
            f = compile_program(program, self.atlas.library)
            self._compiled[key] = f
        return f

    def _votes(self, programs: Sequence[tuple], x) -> List[bool]:
        out = []
        for p in programs:
            try:
                out.append(bool(self._fn(p)(x)))
            except Exception:  # noqa: BLE001 - undefined on this value
                continue
        return out

    def _choose(self, programs, unlabelled, strategy: str, rng: random.Random):
        if not unlabelled:
            return None
        if strategy == "random" or not programs:
            return rng.choice(unlabelled)
        if strategy != "qbc":
            raise ValueError("strategy must be 'qbc' or 'random'")
        best, best_h = None, 0.0
        for x in unlabelled:
            votes = self._votes(programs, x)
            if len(votes) < 2:
                continue
            h = _entropy(sum(votes) / len(votes))
            if h > best_h:
                best, best_h = x, h
        return best  # None: every hypothesis agrees on every candidate value

    def _behaviours(self, programs, values) -> int:
        if len(programs) < 2 or not values:
            return 1
        rows = set()
        for p in programs:
            row = []
            for x in values:
                try:
                    row.append(bool(self._fn(p)(x)))
                except Exception:  # noqa: BLE001
                    row.append(None)
            rows.add(tuple(row))
        return len(rows)

    def _define(self, concept: Concept, programs, totals: dict, reason: str,
                probe_values=(), queries=()) -> None:
        n = len(concept.positives) + len(concept.negatives)
        before = concept.definition
        if programs:
            concept.program = programs[0]
            concept.status = HYPOTHESIS
            behaviours = self._behaviours(programs, list(probe_values))
            uses = any(name.startswith("abs_") for name in operators_used(concept.program))
            x = features(size(concept.program), n, behaviours, uses, "search")
            concept.confidence = round(self.atlas.calibrator.predict(x), 4)
            concept.evidence["behaviours_on_pool"] = behaviours
        else:
            concept.program, concept.status, concept.confidence = None, UNDEFINED, 0.0
        concept.revision += 1
        concept.evidence.update({"examples": n, "committee": len(programs),
                                 "candidates": totals["candidates"],
                                 "cpu_s": round(totals["cpu_s"], 4),
                                 "searches": totals["searches"],
                                 "limitation": totals.get("limitation")})
        concept.history.append({
            "revision": concept.revision, "reason": reason, "definition": concept.definition,
            "previous": before, "examples": n, "at": time.time(),
            "queries": [[format_value(v), bool(y)] for v, y in queries]})

    # ------------------------------------------------------------ life cycle
    def form(self, name: str, positives: Sequence, negatives: Sequence, *,
             pool: Sequence = (), oracle: Optional[Callable[[object], bool]] = None,
             queries: int = 0, strategy: str = "qbc", seed: int = 0) -> Concept:
        """Learn a concept from examples, asking up to ``queries`` questions.

        ``pool`` holds unlabelled candidate values; with an ``oracle`` (a
        callable returning the true label) the learner asks about the pool
        value its hypotheses disagree on most (``strategy="qbc"``) or about a
        random one (``strategy="random"``, the comparison baseline).
        """
        if not positives or not negatives:
            raise ValueError("a concept needs at least one positive and one negative example")
        values = normalize_column(list(positives) + list(negatives) + list(pool))
        npos, nneg = len(positives), len(negatives)
        pos, neg = values[:npos], values[npos:npos + nneg]
        pool_values = values[npos + nneg:]
        probe = Task("probe", [((v,), True) for v in pos + neg + pool_values])
        concept = Concept(name, probe.input_types[0], positives=list(pos), negatives=list(neg))
        totals = {"candidates": 0, "cpu_s": 0.0, "searches": 0}
        rng = random.Random(seed)
        labelled = set(pos) | set(neg)
        asked: List[Tuple[object, bool]] = []
        programs = self._search(concept, totals)
        for _ in range(queries if oracle is not None else 0):
            x = self._choose(programs, [v for v in pool_values if v not in labelled],
                             strategy, rng)
            if x is None:
                break
            y = bool(oracle(x))
            (concept.positives if y else concept.negatives).append(x)
            labelled.add(x)
            asked.append((x, y))
            programs = self._search(concept, totals)
        concept.evidence["queries"] = len(asked)
        concept.evidence["strategy"] = strategy if asked else None
        self._define(concept, programs, totals, "formed", pool_values, asked)
        return concept

    @staticmethod
    def coerce(concept: Concept, value):
        """A user value in the concept's input type (strings -> character tuples)."""
        return _coerce(value, concept.input_type)

    def classify(self, concept: Concept, value) -> Optional[bool]:
        """True or False under the current definition; None if it does not apply."""
        if concept.program is None:
            return None
        try:
            return bool(self._fn(concept.program)(self.coerce(concept, value)))
        except Exception:  # noqa: BLE001 - outside the definition's domain
            return None

    def validate(self, concept: Concept, labelled: Sequence[Tuple[object, bool]],
                 min_examples: int = 10) -> dict:
        """Check the definition on held-out labelled values."""
        rows = [(self.coerce(concept, v), bool(y)) for v, y in labelled]
        preds = [(v, y, self.classify(concept, v)) for v, y in rows]
        errors = [(v, y) for v, y, p in preds if p is not None and p != y]
        undefined = [v for v, _, p in preds if p is None]
        n = len(preds)
        correct = n - len(errors) - len(undefined)
        if errors or (undefined and concept.program is not None):
            concept.status = CONTRADICTED
            concept.evidence["ever_contradicted"] = True
        elif concept.program is not None and n >= min_examples:
            concept.status = VALIDATED
        report = {"n": n, "correct": correct, "accuracy": correct / n if n else None,
                  "errors": [[format_value(v), y] for v, y in errors[:10]],
                  "undefined": len(undefined), "status": concept.status,
                  "revision": concept.revision}
        concept.evidence["validation"] = report
        report["counterexamples"] = errors
        return report

    def refine(self, concept: Concept, value, label: bool, pool: Sequence = ()) -> bool:
        """Learn from a counterexample. Returns True if the definition changed."""
        v = self.coerce(concept, value)
        if self.classify(concept, v) == bool(label):
            return False
        (concept.positives if label else concept.negatives).append(v)
        totals = {"candidates": 0, "cpu_s": 0.0, "searches": 0}
        programs = self._search(concept, totals)
        before = concept.definition
        self._define(concept, programs, totals, "counterexample",
                     [self.coerce(concept, p) for p in pool], [(v, bool(label))])
        return concept.definition != before

    def relation(self, a: Concept, b: Concept, values: Sequence) -> dict:
        """Empirical relation between two concepts on a sample of values."""
        table = {"both": 0, "a_only": 0, "b_only": 0, "neither": 0, "undefined": 0}
        for v in values:
            pa, pb = self.classify(a, v), self.classify(b, v)
            if pa is None or pb is None:
                table["undefined"] += 1
            elif pa and pb:
                table["both"] += 1
            elif pa:
                table["a_only"] += 1
            elif pb:
                table["b_only"] += 1
            else:
                table["neither"] += 1
        if not table["a_only"] and not table["b_only"]:
            label = "equivalent"
        elif not table["a_only"]:
            label = "a_subsumed_by_b"
        elif not table["b_only"]:
            label = "b_subsumed_by_a"
        elif not table["both"]:
            label = "disjoint"
        else:
            label = "overlap"
        n = sum(table.values()) - table["undefined"]
        return {"relation": label, "table": table, "basis": f"empirical, {n} values"}

    # -------------------------------------------------------------- promotion
    def usage_tasks(self, concept: Concept, labelled: Sequence[Tuple[object, bool]],
                    n_tasks: int = 2, seed: int = 0, visible: int = 5,
                    hidden: int = 3) -> List[Task]:
        """Validation tasks that need the concept: filter by it, count it."""
        rng = random.Random(seed)
        pos = [self.coerce(concept, v) for v, y in labelled if y]
        neg = [self.coerce(concept, v) for v, y in labelled if not y]
        if not pos or not neg:
            raise ValueError("usage tasks need positive and negative values")
        tasks = []
        for i in range(n_tasks):
            kind = ("filter", "count")[i % 2]
            examples = []
            for _ in range(visible + hidden):
                k = rng.randint(3, 6)
                items = [rng.choice(pos), rng.choice(neg)] + \
                    [rng.choice(pos + neg) for _ in range(k - 2)]
                rng.shuffle(items)
                keep = tuple(x for x in items if x in pos)
                examples.append(((tuple(items),), keep if kind == "filter" else len(keep)))
            tasks.append(Task(f"concept-use:{slug(concept.name)}:{kind}:{i}",
                              examples[:visible], domain="concept-use",
                              hidden=examples[visible:]))
        return tasks

    def promote(self, concept: Concept, validation_tasks: Sequence[Task]) -> GateReport:
        """Offer the concept to the library through the evolution gate.

        Only a *validated* concept may be offered; the gate then decides on
        measured benefit, exactly as for abstractions found by consolidation.
        """
        if concept.status != VALIDATED or concept.program is None:
            return GateReport(False, "rejected",
                              f"concept '{concept.name}' is {concept.status}; only validated "
                              "concepts are offered to the library")
        lib = self.atlas.library
        name = "abs_" + slug(concept.name)
        if lib.has(name):
            name = f"{name}_r{concept.revision}"
        body = replace_inputs_with_holes(concept.program)
        meta = {"kind": "concept", "concept": concept.name, "concept_id": concept.id,
                "revision": concept.revision,
                "needs_review": bool(concept.evidence.get("ever_contradicted")) or
                any(item.get("reason") == "counterexample" for item in concept.history)}
        op = make_abstraction(body, [concept.input_type], T.BOOL, lib, name=name, meta=meta)
        payload = {"name": name, "body": to_sexpr(body), "concept": concept.name,
                   "signature": f"{T.show(concept.input_type)} -> bool",
                   "meaning": describe(concept.program, lib)}
        proposal = Proposal("add_abstraction", "library", "medium" if meta["needs_review"] else "low",
                            f"add concept {concept.name} := {to_sexpr(body)}", payload=payload)
        report = self.atlas.adopt(proposal, lib.with_abstraction(op), validation_tasks)
        concept.evidence["promotion"] = {"decision": report.decision, "reason": report.reason,
                                         "operator": name}
        return report
