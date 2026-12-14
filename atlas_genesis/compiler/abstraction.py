"""Adaptive Cognitive Compilation (ACC): discovering abstractions.

Given a corpus of *validated* solutions, the compiler proposes reusable
operators:

1. **Candidate generation** - every sub-program, and the anti-unification
   (least general generalisation, Plotkin 1970 / Reynolds 1970) of every pair
   of sub-programs with the same head, becomes a template with holes.
   Task inputs are always generalised into holes, so templates are closed.
2. **MDL scoring** - a template is worth adding when rewriting the corpus
   with it shortens the total description length:

       gain = sum(size(p) - size(rewrite(p))) - weight * body_size(template)

   where ``body_size`` counts the template's non-hole nodes (the cost of
   storing the new operator).

   and it is used by at least ``min_tasks`` *different* tasks. The second
   condition operationalises the difference between *abstraction* (reusable
   structure) and *memorisation* (a single stored answer).
3. **Type inference** - the signature of a template is the anti-unification
   of its signatures at every use site, so an abstraction learned on integer
   lists can be polymorphic and later apply to strings or grids.

Proposals are *hypotheses*. They only enter the production library after the
evolution gate (``atlas_genesis.evolution``) validates them empirically.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from ..representation import types as T
from ..representation.expr import (canonical_holes, hole, holes, is_leaf,
                                   replace_inputs_with_holes, size, subtrees,
                                   to_sexpr)
from .library import Library, make_abstraction

MAX_HOLES = 3


# ------------------------------------------------------------ anti-unification
def anti_unify(a, b, table: Dict) -> tuple:
    """Least general generalisation of two ACR expressions."""
    if a == b:
        return a
    if (not is_leaf(a) and not is_leaf(b) and a[0] == b[0] and len(a) == len(b)):
        return (a[0],) + tuple(anti_unify(x, y, table) for x, y in zip(a[1:], b[1:]))
    key = (a, b)
    if key not in table:
        table[key] = hole(len(table))
    return table[key]


def to_template(e) -> tuple:
    return canonical_holes(replace_inputs_with_holes(e, start=10_000))


def nonhole_size(e) -> int:
    return sum(1 for t in subtrees(e) if t[0] != "$h")


def valid_template(t) -> bool:
    if is_leaf(t) or len(t) == 1:
        return False
    if len(holes(t)) > MAX_HOLES:
        return False
    return nonhole_size(t) >= 2


# ------------------------------------------------------------ matching
def match(template, e, binding: Dict[int, tuple]) -> Optional[Dict[int, tuple]]:
    tag = template[0]
    if tag == "$h":
        i = template[1]
        bound = binding.get(i)
        if bound is None:
            binding[i] = e
            return binding
        return binding if bound == e else None
    if tag[0] == "$":
        return binding if template == e else None
    if e[0] != tag or len(e) != len(template):
        return None
    for tc, ec in zip(template[1:], e[1:]):
        if match(tc, ec, binding) is None:
            return None
    return binding


def rewrite(e, template, name: str, arity: int) -> tuple:
    """Replace every (outermost, non-overlapping) instance of ``template``."""
    b = match(template, e, {})
    if b is not None and len(b) == arity:
        return (name,) + tuple(rewrite(b[i], template, name, arity) for i in range(arity))
    if is_leaf(e):
        return e
    return (e[0],) + tuple(rewrite(c, template, name, arity) for c in e[1:])


# ------------------------------------------------------------ type inference
class TypeInferenceError(Exception):
    pass


def infer(e, input_types: Sequence, lib: Library, hole_types: Dict[int, object],
          fresh: T.Fresh, s: dict) -> Tuple[object, dict]:
    tag = e[0]
    if tag == "$x":
        return input_types[e[1]], s
    if tag == "$h":
        if e[1] not in hole_types:
            hole_types[e[1]] = T.tvar(fresh())
        return hole_types[e[1]], s
    if tag == "$c":
        return T.type_of_value(e[1]), s
    if tag == "$f":
        op = lib.get(e[1])
        p, r = fresh.instantiate([op.params[0], op.ret])
        return T.tfn(p, r), s
    op = lib.get(tag)
    sig = fresh.instantiate(list(op.params) + [op.ret])
    for child, p in zip(e[1:], sig[:-1]):
        ct, s = infer(child, input_types, lib, hole_types, fresh, s)
        s = T.unify(p, ct, s)
        if s is None:
            raise TypeInferenceError(f"ill-typed at {to_sexpr(e)}")
    return sig[-1], s


def occurrence_signature(template, binding: Dict[int, tuple], input_types,
                         lib: Library) -> Tuple:
    fresh = T.Fresh("_o")
    s: dict = {}
    hole_types: Dict[int, object] = {}
    for i, b in binding.items():
        bt, s = infer(b, input_types, lib, {}, fresh, s)
        hole_types[i] = bt
    rt, s = infer(template, input_types, lib, hole_types, fresh, s)
    arity = len(binding)
    return tuple(T.substitute(hole_types[i], s) for i in range(arity)) + (T.substitute(rt, s),)


def template_signature(template, occurrences, lib: Library) -> Optional[Tuple]:
    """Generalised (params, ret) for a template, or None if inconsistent."""
    sigs = []
    for prog, input_types in occurrences:
        for t in subtrees(prog):
            b = match(template, t, {})
            if b is not None:
                try:
                    sigs.append(occurrence_signature(template, b, input_types, lib))
                except TypeInferenceError:
                    return None
    if not sigs:
        return None
    gen = T.generalize_signatures(sigs)
    # Sanity check: the body must type-check under the generalised signature.
    fresh = T.Fresh("_c")
    inst = fresh.instantiate(gen)
    arity = len(gen) - 1
    try:
        rt, s = infer(template, (), lib, {i: inst[i] for i in range(arity)}, fresh, {})
    except TypeInferenceError:
        return None
    s = T.unify(rt, inst[-1], s)
    if s is None:
        return None
    final = T.canonical_vars(tuple(T.substitute(t, s) for t in inst))
    params, ret = final[:-1], final[-1]
    # function-typed params must be explicit (first-order search discipline)
    for p in params:
        if not T.is_fn(p) and T.contains_fn(p):
            return None
    return final


# ------------------------------------------------------------ proposals
@dataclass
class AbstractionProposal:
    template: tuple
    params: Tuple
    ret: object
    gain: float
    uses: int
    tasks: List[str]
    operator: object = None
    evidence: dict = field(default_factory=dict)

    @property
    def text(self) -> str:
        return to_sexpr(self.template)


@dataclass
class CorpusItem:
    task: str
    program: tuple
    input_types: Tuple
    domain: str = "general"


def candidate_templates(programs: Sequence[tuple], max_group: int = 120) -> List[tuple]:
    counts: Dict[tuple, int] = {}
    for p in programs:
        for t in subtrees(p):
            if not is_leaf(t) and len(t) > 1:
                counts[t] = counts.get(t, 0) + 1
    cands = set()
    for t in counts:
        tpl = to_template(t)
        if valid_template(tpl):
            cands.add(tpl)
    groups: Dict[Tuple[str, int], List[tuple]] = {}
    for t in counts:
        groups.setdefault((t[0], len(t)), []).append(t)
    for g in groups.values():
        g = sorted(g, key=lambda x: (-counts[x], -size(x), to_sexpr(x)))[:max_group]
        for i in range(len(g)):
            for j in range(i + 1, len(g)):
                tpl = to_template(anti_unify(g[i], g[j], {}))
                if valid_template(tpl):
                    cands.add(tpl)
    return sorted(cands, key=to_sexpr)


def _approx_score(tpl, index: Dict[str, List[Tuple[int, tuple]]], weight: float):
    occ = index.get(tpl[0], [])
    saving = nonhole_size(tpl) - 1
    uses = 0
    progs = set()
    for pi, t in occ:
        if match(tpl, t, {}) is not None:
            uses += 1
            progs.add(pi)
    return uses * saving - weight * nonhole_size(tpl), uses, progs


def propose_abstractions(corpus: Sequence[CorpusItem], lib: Library,
                         max_new: int = 3, min_tasks: int = 2,
                         min_gain: float = 1.0, weight: float = 1.0,
                         shortlist: int = 30, skip: Optional[set] = None) -> Tuple[List[AbstractionProposal], Library]:
    """Greedy MDL compression of the corpus.

    Returns the proposals (in order) and a *candidate* library containing them.
    Nothing here touches the production library.
    """
    items = list(corpus)
    progs = [it.program for it in items]
    proposals: List[AbstractionProposal] = []
    cand_lib = lib
    existing = {to_sexpr(op.body) for op in lib.abstractions} | set(skip or ())
    for _ in range(max_new):
        index: Dict[str, List[Tuple[int, tuple]]] = {}
        for pi, p in enumerate(progs):
            for t in subtrees(p):
                if not is_leaf(t):
                    index.setdefault(t[0], []).append((pi, t))
        scored = []
        for tpl in candidate_templates(progs):
            if to_sexpr(tpl) in existing:
                continue
            sc, uses, ps = _approx_score(tpl, index, weight)
            if len({items[i].task for i in ps}) >= min_tasks and sc >= min_gain:
                scored.append((sc, uses, tpl))
        scored.sort(key=lambda x: (-x[0], -x[1], to_sexpr(x[2])))
        best = None
        for sc, uses, tpl in scored[:shortlist]:
            arity = len(holes(tpl))
            new_progs = [rewrite(p, tpl, "__probe__", arity) for p in progs]
            gain = (sum(size(a) - size(b) for a, b in zip(progs, new_progs))
                    - weight * nonhole_size(tpl))
            using = [items[i].task for i, (a, b) in enumerate(zip(progs, new_progs)) if a != b]
            if gain < min_gain or len(set(using)) < min_tasks:
                continue
            if best is None or gain > best[0]:
                best = (gain, tpl, using)
        if best is None:
            break
        gain, tpl, using = best
        using_set = set(using)
        occurrences = [(progs[i], it.input_types)
                       for i, it in enumerate(items) if it.task in using_set]
        sig = template_signature(tpl, occurrences, cand_lib)
        existing.add(to_sexpr(tpl))
        if sig is None:
            continue
        params, ret = sig[:-1], sig[-1]
        op = make_abstraction(tpl, params, ret, cand_lib,
                              meta={"gain": gain, "tasks": sorted(set(using))[:50],
                                    "uses": len(using)})
        arity = len(params)
        progs = [rewrite(p, tpl, op.name, arity) for p in progs]
        cand_lib = cand_lib.with_abstraction(op)
        proposals.append(AbstractionProposal(tpl, params, ret, gain, len(using),
                                             sorted(set(using)), operator=op))
    return proposals, cand_lib
