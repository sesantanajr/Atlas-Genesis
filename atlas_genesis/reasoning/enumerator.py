"""Typed bottom-up program search with observational equivalence (OE).

This is the "deliberate reasoning" operator of the Elastic Cognitive Engine.
It enumerates ACR programs by increasing size; two programs that produce the
same values on every example are observationally equivalent and only the
first (smallest) is kept. Function-valued terms are compared by their
behaviour on fixed probe inputs.

Key properties
--------------
* **Anytime / resumable** - the search is a generator. A caller can run it
  with a small candidate budget, inspect the result, and *resume* with a
  larger budget without recomputing anything (state reuse).
* **Library-aware** - learned abstractions are operators of cost 1, so a
  richer library makes deep solutions shallow. This is the mechanism through
  which accumulated knowledge reduces future effort.
* **Hardware-independent effort metric** - ``candidates`` counts every
  program whose values were computed. It is deterministic, so effort can be
  compared across machines; CPU time is measured separately.
"""
from __future__ import annotations

from itertools import product
from typing import Dict, List, Optional, Tuple

from ..representation import types as T
from ..representation.operators import BASE_CONSTANTS

ERR = "<err>"  # marker for a probe on which a function value fails

_COMPOSITIONS: Dict[Tuple[int, int], List[Tuple[int, ...]]] = {}


def compositions(n: int, k: int) -> List[Tuple[int, ...]]:
    """All k-tuples of positive integers summing to n (cached)."""
    key = (n, k)
    if key not in _COMPOSITIONS:
        if k == 1:
            out = [(n,)] if n >= 1 else []
        else:
            out = [(i,) + rest for i in range(1, n - k + 2)
                   for rest in compositions(n - i, k - 1)]
        _COMPOSITIONS[key] = out
    return _COMPOSITIONS[key]


def probe_values(t) -> tuple:
    """Deterministic probe inputs used to fingerprint function values."""
    if t == T.INT:
        return (-3, -1, 0, 1, 2, 3, 4, 7, 10, 25)
    if t == T.BOOL:
        return (False, True)
    if t == T.CHAR:
        return ("a", "B", "z", "Q", "0", "7", " ", "-")
    if T.is_list(t):
        inner = t[1]
        if T.is_list(inner):  # grids: keep them rectangular
            e = probe_values(inner[1])
            n = len(e)
            g = lambda *ix: tuple(e[i % n] for i in ix)  # noqa: E731
            return (
                (g(0, 1), g(2, 3)),
                (g(0, 1, 2), g(3, 4, 5)),
                (g(0),),
                (g(1, 0), g(2, 5), g(3, 3)),
            )
        e = probe_values(inner)
        n = len(e)
        return ((), (e[0],), (e[3 % n], e[1 % n], e[2 % n]),
                (e[4 % n], e[0], e[0], e[2 % n]), tuple(e[: min(6, n)]))
    raise ValueError(f"no probes for type {T.show(t)}")


def relevant_types(types) -> List:
    out: List = [T.INT, T.BOOL]

    def add(t):
        if t in out:
            return
        out.append(t)
        if T.is_list(t):
            add(t[1])

    for t in types:
        add(t)
    return out


class Entry:
    __slots__ = ("expr", "type", "vals", "cost")

    def __init__(self, expr, typ, vals, cost):
        self.expr = expr
        self.type = typ
        self.vals = vals
        self.cost = cost


class Enumerator:
    """Resumable bottom-up enumerator for one task."""

    def __init__(self, library, task, max_cost: int = 14,
                 max_entries: int = 1_500_000, operator_order=None,
                 observational_equivalence: bool = True, excluded=frozenset()):
        self.excluded = excluded
        self.lib = library
        self.task = task
        self.E = len(task.examples)
        self.target_type = task.output_type
        self.target = tuple(out for _, out in task.examples)
        self.inputs = [tuple(ins[i] for ins, _ in task.examples)
                       for i in range(task.n_inputs)]
        self.types = relevant_types(list(task.input_types) + [task.output_type])
        ops = operator_order if operator_order is not None else library.operators()
        self.ops = [op for op in ops if op.arity >= 1]
        self.nullary = [op for op in ops if op.arity == 0]
        self.unary = [op for op in ops if op.arity == 1]
        self.max_cost = max_cost
        self.max_entries = max_entries
        self.oe = observational_equivalence
        self.bank: Dict[int, Dict[object, List[Entry]]] = {}
        self.seen = set()
        self.n_entries = 0
        self.candidates = 0
        self.cost_done = 0
        self.exhausted = False
        self.memory_limited = False
        self.solutions: List[Tuple[tuple, int]] = []
        self.best_partial: Tuple[int, Optional[tuple]] = (0, None)
        self._probe_cache: Dict[object, tuple] = {}
        self._limit = 0
        self._pause = False
        self._stop_at_solution = True
        self._gen = self._search()

    # ------------------------------------------------------------ public API
    def run(self, extra_candidates: int, stop_at_solution: bool = True) -> bool:
        """Advance the search by up to ``extra_candidates``.

        Returns True if (at least one) solution is known afterwards.
        """
        self._limit = self.candidates + max(1, extra_candidates)
        self._stop_at_solution = stop_at_solution
        n_before = len(self.solutions)
        while not self.exhausted and self.candidates < self._limit:
            self._pause = False
            try:
                next(self._gen)
            except StopIteration:
                self.exhausted = True
                break
            if self.memory_limited:
                break
            if stop_at_solution and len(self.solutions) > n_before:
                break
        return bool(self.solutions)

    @property
    def current_cost(self) -> int:
        return self.cost_done + 1

    # --------------------------------------------------------------- helpers
    def _probes(self, t) -> tuple:
        p = self._probe_cache.get(t)
        if p is None:
            p = probe_values(t)
            self._probe_cache[t] = p
        return p

    def _fkey(self, ret, vals):
        ps = self._probes(ret[1])
        rows = []
        memo = {}
        for f in vals:
            r = memo.get(id(f))
            if r is None:
                out = []
                for p in ps:
                    try:
                        out.append(f(p))
                    except Exception:  # noqa: BLE001
                        out.append(ERR)
                r = tuple(out)
                memo[id(f)] = r
            rows.append(r)
        return (ret, tuple(rows))

    def _add(self, expr, typ, vals, cost) -> None:
        """Insert a candidate (OE check, solution check, partial tracking)."""
        is_target = typ == self.target_type
        if is_target and vals == self.target and expr not in self.excluded:
            self.solutions.append((expr, cost))
            if self._stop_at_solution:
                self._pause = True
        if self.oe:
            key = self._fkey(typ, vals) if T.is_fn(typ) else (typ, vals)
            if key in self.seen:
                return
            self.seen.add(key)
        if self.n_entries >= self.max_entries:
            self.memory_limited = True
            self._pause = True
            return
        self.bank.setdefault(cost, {}).setdefault(typ, []).append(
            Entry(expr, typ, vals, cost))
        self.n_entries += 1
        if is_target and not self.solutions and expr not in self.excluded:
            m = 0
            for v, t in zip(vals, self.target):
                if v == t:
                    m += 1
            if m > self.best_partial[0]:
                self.best_partial = (m, expr)

    def _level1(self) -> None:
        E = self.E
        for i, t in enumerate(self.task.input_types):
            self.candidates += 1
            self._add(("$x", i), t, self.inputs[i], 1)
        for t in self.types:
            for v in BASE_CONSTANTS.get(t, ()):
                self.candidates += 1
                self._add(("$c", v), t, (v,) * E, 1)
        for op in self.nullary:
            try:
                v = op.fn()
            except Exception:  # noqa: BLE001
                continue
            for typ in self._instantiations(op.ret):
                self.candidates += 1
                self._add((op.name,), typ, (v,) * E, 1)
        for op in self.unary:
            for typ in self._instantiations(T.tfn(op.params[0], op.ret)):
                self.candidates += 1
                self._add(("$f", op.name), typ, (op.fn,) * E, 1)

    def _instantiations(self, typ) -> List:
        """Concrete, first-order instances of a (function) type."""
        if T.is_concrete(typ):
            return [typ] if self._first_order(typ) else []
        if not T.is_fn(typ):
            return []
        out = []
        for r in self.types:
            s = T.unify(typ[1], r, {})
            if s is None:
                continue
            inst = T.substitute(typ, s)
            if T.is_concrete(inst) and self._first_order(inst) and inst not in out:
                out.append(inst)
        return out

    @staticmethod
    def _first_order(typ) -> bool:
        if T.is_fn(typ):
            return not T.contains_fn(typ[1]) and not T.contains_fn(typ[2])
        return not T.contains_fn(typ)

    # ---------------------------------------------------------------- search
    def _search(self):
        self._level1()
        self.cost_done = 1
        yield
        bank = self.bank
        for c in range(2, self.max_cost + 1):
            for op in self.ops:
                k = op.arity
                rem = c - 1
                if k > rem:
                    continue
                fn = op.fn
                name = op.name
                for parts in compositions(rem, k):
                    if any(p not in bank for p in parts):
                        continue
                    type_lists = [list(bank[p].keys()) for p in parts]
                    for types in product(*type_lists):
                        ret = op.match(types)
                        if ret is None:
                            continue
                        lists = [bank[p][t] for p, t in zip(parts, types)]
                        if k == 1:
                            for e0 in lists[0]:
                                self.candidates += 1
                                try:
                                    vals = tuple(map(fn, e0.vals))
                                except Exception:  # noqa: BLE001
                                    vals = None
                                if vals is not None:
                                    self._add((name, e0.expr), ret, vals, c)
                                if self._pause or self.candidates >= self._limit:
                                    yield
                        elif k == 2:
                            l1 = lists[1]
                            for e0 in lists[0]:
                                v0 = e0.vals
                                for e1 in l1:
                                    self.candidates += 1
                                    try:
                                        vals = tuple(map(fn, v0, e1.vals))
                                    except Exception:  # noqa: BLE001
                                        vals = None
                                    if vals is not None:
                                        self._add((name, e0.expr, e1.expr), ret, vals, c)
                                    if self._pause or self.candidates >= self._limit:
                                        yield
                        else:
                            for args in product(*lists):
                                self.candidates += 1
                                try:
                                    vals = tuple(map(fn, *[a.vals for a in args]))
                                except Exception:  # noqa: BLE001
                                    vals = None
                                if vals is not None:
                                    self._add((name,) + tuple(a.expr for a in args),
                                              ret, vals, c)
                                if self._pause or self.candidates >= self._limit:
                                    yield
            self.cost_done = c
            yield
