"""Deductive reasoning over the CIR, with provenance and local contradictions.

* **Forward chaining**, semi-naive: each round fires only rule instances that
  use at least one literal derived in the previous round, and joins through
  an index on (predicate, argument position, value). Rules are Horn clauses
  over literals with *strong* negation (``not p(x)`` is a literal of its
  own, never "p(x) is not known"), so the closure is monotonic and finite.
* **Four truth values** (Belnap 1977): for a ground atom the answer is
  ``true``, ``false``, ``both`` (the atom and its negation are both supported)
  or ``unknown`` (open world: nothing supports either). A contradiction is
  *local*: rules only match literals, so ``both`` on one atom never makes an
  unrelated atom true - there is no explosion.
* **Provenance**: every literal keeps the first support found (an asserted
  fact, a rule with its premises, or a computation by a learned concept).
  Breadth-first rounds make that support a shallowest derivation; the facts
  it rests on are collected on demand.
* **Bitemporal facts**: valid time (``valid_from``/``valid_to``: when the
  fact holds in the world) and record time (``recorded_at``/``retracted_at``:
  when the system believed it). ``ask(..., at=t, as_of=r)`` answers "what did
  we believe at r about time t". Retraction keeps the fact; it only closes its
  record interval.
* **Budgets**: ``max_derived`` and ``max_rounds`` bound the closure; when a
  bound is hit the closure is marked incomplete and an underivable atom is
  reported as ``unknown (incomplete)`` instead of ``unknown``.
* **Computed predicates**: ``attach(predicate, fn)`` lets a learned concept
  decide a unary predicate for constants (``fn(name) -> True/False/None``).
  Its answers are literals like any other, so a stated fact that disagrees
  with the concept shows up as a contradiction to resolve.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .model import Atom, Rule, fold

TRUE, FALSE, BOTH, UNKNOWN = "true", "false", "both", "unknown"

Key = Tuple[bool, str, Tuple[str, ...]]


@dataclass
class Support:
    kind: str                                  # asserted | derived | computed
    fact_id: Optional[int] = None
    rule_id: Optional[str] = None
    premises: Tuple[Key, ...] = ()
    depth: int = 0
    detail: str = ""


class _Index:
    """Literals by (sign, predicate) and by (sign, predicate, position, value)."""

    __slots__ = ("by_pred", "by_arg")

    def __init__(self):
        self.by_pred: Dict[Tuple[bool, str], List[Tuple[str, ...]]] = {}
        self.by_arg: Dict[Tuple[bool, str, int, str], List[Tuple[str, ...]]] = {}

    def add(self, key: Key) -> None:
        pos, pred, args = key
        self.by_pred.setdefault((pos, pred), []).append(args)
        for i, a in enumerate(args):
            self.by_arg.setdefault((pos, pred, i, a), []).append(args)

    def candidates(self, atom: Atom, subst: Dict[str, str]) -> Sequence[Tuple[str, ...]]:
        for i, a in enumerate(atom.args):
            v = subst.get(a) if a.startswith("?") else a
            if v is not None:
                return self.by_arg.get((atom.positive, atom.predicate, i, v), ())
        return self.by_pred.get((atom.positive, atom.predicate), ())


@dataclass
class Closure:
    literals: Dict[Key, Support]
    complete: bool
    rounds: int
    derived: int
    cpu_s: float
    constants: List[str] = field(default_factory=list)
    index: _Index = field(default_factory=_Index)


def _match(pattern: Atom, args: Tuple[str, ...], subst: Dict[str, str]) -> Optional[Dict[str, str]]:
    if len(pattern.args) != len(args):
        return None
    out = subst
    for p, a in zip(pattern.args, args):
        if p.startswith("?"):
            bound = out.get(p)
            if bound is None:
                if out is subst:
                    out = dict(subst)
                out[p] = a
            elif bound != a:
                return None
        elif p != a:
            return None
    return out


def _ground(atom: Atom, subst: Dict[str, str]) -> Key:
    return (atom.positive, atom.predicate, tuple(subst.get(a, a) for a in atom.args))


def key_text(key: Key) -> str:
    return Atom(key[1], key[2], key[0]).text()


class KnowledgeBase:
    """Facts, rules and computed predicates; answers with explanations."""

    def __init__(self, max_derived: int = 200_000, max_rounds: int = 1_000,
                 clock: Callable[[], float] = time.time):
        self.max_derived = max_derived
        self.max_rounds = max_rounds
        self.clock = clock
        self.facts: Dict[int, dict] = {}
        self.rules: Dict[str, dict] = {}
        self.attachments: Dict[str, dict] = {}
        self.names: Dict[str, str] = {}            # constant -> first surface form
        self._next_id = 1
        self._timed = 0                            # facts with a valid-time bound
        self._cached: Optional[Closure] = None

    # ------------------------------------------------------------ telling
    def tell_fact(self, atom: Atom, source: str = "user", text: str = "",
                  valid_from: Optional[float] = None, valid_to: Optional[float] = None,
                  recorded_at: Optional[float] = None) -> int:
        if not atom.ground:
            raise ValueError("a fact cannot contain variables")
        fid = self._next_id
        self._next_id += 1
        self.facts[fid] = {"atom": atom, "source": source, "text": text,
                           "valid_from": valid_from, "valid_to": valid_to,
                           "recorded_at": self.clock() if recorded_at is None else recorded_at,
                           "retracted_at": None}
        if valid_from is not None or valid_to is not None:
            self._timed += 1
        self._cached = None
        return fid

    def tell_rule(self, rule: Rule, source: str = "user", text: str = "",
                  recorded_at: Optional[float] = None) -> str:
        if rule.id not in self.rules or self.rules[rule.id]["retracted_at"] is not None:
            self.rules[rule.id] = {"rule": rule, "source": source, "text": text,
                                   "recorded_at": self.clock() if recorded_at is None else recorded_at,
                                   "retracted_at": None}
            self._cached = None
        return rule.id

    def retract(self, item, at: Optional[float] = None) -> None:
        """Stop believing a fact (by id) or a rule (by id) from ``at`` on."""
        record = self.facts.get(item) if isinstance(item, int) else self.rules.get(item)
        if record is None:
            raise KeyError(f"unknown fact or rule {item!r}")
        record["retracted_at"] = self.clock() if at is None else at
        before = self._cached
        self._cached = None
        if before and before.complete and not self._timed and not self.attachments:
            predicate = record["atom"].predicate if "atom" in record else record["rule"].head.predicate
            self._rederive(before, predicate)

    def _rederive(self, before: Closure, predicate: str) -> None:
        """Invalidate the downstream predicate set, including cycles and alternate proofs."""
        start = time.process_time()
        rules = [r["rule"] for r in self.rules.values() if self._live_rule(r, None)]
        affected = {predicate}
        while True:
            new = {r.head.predicate for r in rules if any(b.predicate in affected for b in r.body)}
            if new <= affected:
                break
            affected.update(new)
        selected = [r for r in rules if r.head.predicate in affected]
        lits = {}
        constants = {}
        for fid, fact in self.facts.items():
            if fact["retracted_at"] is None:
                atom = fact["atom"]
                lits.setdefault(atom.key, Support("asserted", fact_id=fid))
                constants.update(dict.fromkeys(atom.args))
        for rule in rules:
            constants.update(dict.fromkeys(c for c in rule.head.args if not c.startswith("?")))
        preserved = {k: s for k, s in before.literals.items()
                     if k[1] not in affected and s.kind == "derived"}
        lits.update(preserved)
        idx = _Index()
        for key in lits:
            idx.add(key)
        result = self._derive(selected, lits, idx, list(lits), constants, start, len(preserved))
        if result.complete:
            self._cached = result

    def attach(self, predicate: str, fn: Callable[[str], Optional[bool]], detail) -> None:
        """Let ``fn`` decide the unary ``predicate`` for constants.

        ``detail`` (a string, or a callable returning one) says where the
        answers come from; it is shown in explanations.
        """
        self.attachments[predicate] = {"fn": fn, "detail": detail}
        self._cached = None

    def detach(self, predicate: str) -> None:
        self.attachments.pop(predicate, None)
        self._cached = None

    @staticmethod
    def _detail(att: dict) -> str:
        d = att["detail"]
        return d() if callable(d) else str(d)

    def remember_names(self, names: Dict[str, str]) -> None:
        for k, v in names.items():
            self.names.setdefault(k, v)

    # -------------------------------------------------------------- closure
    def _live_fact(self, f: dict, at: float, as_of: Optional[float]) -> bool:
        if as_of is not None:
            if f["recorded_at"] > as_of:
                return False
            if f["retracted_at"] is not None and f["retracted_at"] <= as_of:
                return False
        elif f["retracted_at"] is not None:
            return False
        if f["valid_from"] is not None and at < f["valid_from"]:
            return False
        if f["valid_to"] is not None and at >= f["valid_to"]:
            return False
        return True

    def _live_rule(self, r: dict, as_of: Optional[float]) -> bool:
        if as_of is not None:
            return r["recorded_at"] <= as_of and (r["retracted_at"] is None
                                                  or r["retracted_at"] > as_of)
        return r["retracted_at"] is None

    def closure(self, at: Optional[float] = None, as_of: Optional[float] = None) -> Closure:
        current = at is None and as_of is None
        if current and self._cached is not None:
            return self._cached
        c0 = time.process_time()
        when = self.clock() if at is None else at
        lits: Dict[Key, Support] = {}
        idx = _Index()
        constants: Dict[str, None] = {}

        def add(key: Key, support: Support) -> bool:
            if key in lits:
                return False
            lits[key] = support
            idx.add(key)
            return True

        delta: List[Key] = []
        for fid, f in self.facts.items():
            if not self._live_fact(f, when, as_of):
                continue
            a = f["atom"]
            for c in a.args:
                constants.setdefault(c, None)
            if add(a.key, Support("asserted", fact_id=fid)):
                delta.append(a.key)
        rules = [r["rule"] for r in self.rules.values() if self._live_rule(r, as_of)]
        for rule in rules:
            for c in rule.head.args:
                if not c.startswith("?"):
                    constants.setdefault(c, None)
        for pred, att in self.attachments.items():
            detail = self._detail(att)
            for c in list(constants):
                value = att["fn"](c)
                if value is None:
                    continue
                key = (bool(value), pred, (c,))
                if add(key, Support("computed", detail=detail)):
                    delta.append(key)

        result = self._derive(rules, lits, idx, delta, constants, c0)
        if current and not self._timed:
            self._cached = result
        return result

    def _derive(self, rules, lits, idx, delta, constants, c0, derived=0):
        rounds, complete = 0, True
        while delta:
            if rounds >= self.max_rounds:
                complete = False
                break
            rounds += 1
            fresh: Dict[Tuple[bool, str], List[Tuple[str, ...]]] = {}
            for k in delta:
                fresh.setdefault((k[0], k[1]), []).append(k[2])
            pending: Dict[Key, Support] = {}
            complete = self._fire(rules, fresh, lits, idx, pending,
                                  self.max_derived - derived)
            for k, sup in pending.items():
                lits[k] = sup
                idx.add(k)
            derived += len(pending)
            if not complete:
                break
            delta = list(pending)
        return Closure(lits, complete, rounds, derived, time.process_time() - c0,
                       list(constants), idx)

    def _fire(self, rules: Sequence[Rule], fresh, lits: Dict[Key, Support], idx: _Index,
              pending: Dict[Key, Support], room: int) -> bool:
        """One semi-naive round. False if the derivation budget ran out."""
        if room <= 0:
            return False
        for rule in rules:
            for i, atom in enumerate(rule.body):
                for args in fresh.get((atom.positive, atom.predicate), ()):
                    s = _match(atom, args, {})
                    if s is None:
                        continue
                    for subst, used in self._join(rule.body, i, s, idx):
                        head = _ground(rule.head, subst)
                        if head in lits or head in pending:
                            continue
                        depth = 1 + max(lits[p].depth for p in used)
                        pending[head] = Support("derived", rule_id=rule.id,
                                                premises=tuple(used), depth=depth)
                        if len(pending) >= room:
                            return False
        return True

    def _join(self, body: Sequence[Atom], fixed: int, subst: Dict[str, str],
              idx: _Index) -> Iterable[Tuple[Dict[str, str], List[Key]]]:
        """All substitutions matching every body atom (atom ``fixed`` is bound)."""
        order = [j for j in range(len(body)) if j != fixed]
        first = _ground(body[fixed], subst)

        def go(k: int, s: Dict[str, str], used: List[Key]):
            if k == len(order):
                yield s, used
                return
            atom = body[order[k]]
            for args in idx.candidates(atom, s):
                s2 = _match(atom, args, s)
                if s2 is not None:
                    yield from go(k + 1, s2, used + [(atom.positive, atom.predicate, args)])

        for s, used in go(0, subst, []):
            yield s, [first] + used

    # -------------------------------------------------------------- asking
    def ask(self, atom: Atom, at: Optional[float] = None,
            as_of: Optional[float] = None) -> dict:
        """Four-valued answer for a ground atom, with its supports."""
        if not atom.ground:
            raise ValueError("ask() needs a ground atom; use query() for variables")
        cl = self.closure(at, as_of)
        pos = cl.literals.get((True, atom.predicate, atom.args))
        neg = cl.literals.get((False, atom.predicate, atom.args))
        att = self.attachments.get(atom.predicate)
        if att is not None and len(atom.args) == 1 and pos is None and neg is None:
            v = att["fn"](atom.args[0])
            if v is not None:
                sup = Support("computed", detail=self._detail(att))
                pos, neg = (sup, None) if v else (None, sup)
        if pos and neg:
            value = BOTH
        elif pos:
            value = TRUE
        elif neg:
            value = FALSE
        else:
            value = UNKNOWN if cl.complete else UNKNOWN + " (incomplete)"
        if not atom.positive and value in (TRUE, FALSE):
            value = FALSE if value == TRUE else TRUE
        return {"atom": atom.text(), "value": value, "for": pos, "against": neg,
                "complete": cl.complete}

    def query(self, atoms: Sequence[Atom], at: Optional[float] = None,
              as_of: Optional[float] = None, limit: int = 200) -> List[dict]:
        """All bindings that satisfy every atom (conjunction), with contradictions flagged."""
        cl = self.closure(at, as_of)
        out: List[dict] = []

        def go(k: int, s: Dict[str, str]):
            if len(out) >= limit:
                return
            if k == len(atoms):
                keys = [_ground(a, s) for a in atoms]
                contested = [key_text(kk) for kk in keys
                             if (not kk[0], kk[1], kk[2]) in cl.literals]
                out.append({"bindings": dict(sorted(s.items())), "contested": contested})
                return
            a = atoms[k]
            for args in sorted(cl.index.candidates(a, s)):
                s2 = _match(a, args, s)
                if s2 is not None:
                    go(k + 1, s2)

        go(0, {})
        return out

    def explain(self, atom: Atom, at: Optional[float] = None,
                as_of: Optional[float] = None, max_depth: int = 8) -> List[str]:
        """Indented lines: why the atom (and, if contested, its negation) holds."""
        cl = self.closure(at, as_of)
        lines: List[str] = []

        def show(key: Key, depth: int, seen: frozenset):
            pad = "  " * depth
            sup = cl.literals.get(key)
            if sup is None:
                att = self.attachments.get(key[1])
                if att is not None and len(key[2]) == 1 and att["fn"](key[2][0]) == key[0]:
                    lines.append(f"{pad}{key_text(key)} - computed by {self._detail(att)}")
                return
            if sup.kind == "asserted":
                f = self.facts[sup.fact_id]
                said = f' "{f["text"]}"' if f["text"] else ""
                when = time.strftime("%Y-%m-%d %H:%M", time.localtime(f["recorded_at"]))
                lines.append(f"{pad}{key_text(key)} - stated by {f['source']}{said} ({when})")
            elif sup.kind == "computed":
                lines.append(f"{pad}{key_text(key)} - computed by {sup.detail}")
            else:
                r = self.rules[sup.rule_id]
                said = f' "{r["text"]}"' if r["text"] else ""
                lines.append(f"{pad}{key_text(key)} - by rule {r['rule'].text()}{said}")
                if depth < max_depth and key not in seen:
                    for p in sup.premises:
                        show(p, depth + 1, seen | {key})

        for k in ((atom.positive, atom.predicate, atom.args),
                  (not atom.positive, atom.predicate, atom.args)):
            show(k, 0, frozenset())
        return lines

    def grounds(self, key: Key, cl: Optional[Closure] = None) -> Tuple[Set[int], Set[str]]:
        """Stated facts (ids) and computations a literal rests on."""
        cl = cl or self.closure()
        facts: Set[int] = set()
        computed: Set[str] = set()
        stack, seen = [key], set()
        while stack:
            k = stack.pop()
            if k in seen:
                continue
            seen.add(k)
            sup = cl.literals.get(k)
            if sup is None:
                continue
            if sup.kind == "asserted":
                facts.add(sup.fact_id)
            elif sup.kind == "computed":
                computed.add(sup.detail)
            else:
                stack.extend(sup.premises)
        return facts, computed

    def contradictions(self, at: Optional[float] = None,
                       as_of: Optional[float] = None) -> List[dict]:
        """Atoms supported both ways, with the stated facts behind each side."""
        cl = self.closure(at, as_of)
        out = []
        for key in cl.literals:
            if not key[0] or (False, key[1], key[2]) not in cl.literals:
                continue
            out.append({"atom": key_text(key),
                        "for": self._describe(key, cl),
                        "against": self._describe((False, key[1], key[2]), cl)})
        return sorted(out, key=lambda c: c["atom"])

    def _describe(self, key: Key, cl: Closure) -> List[str]:
        facts, computed = self.grounds(key, cl)
        out = [f"#{fid} {self.facts[fid]['atom'].text()} ({self.facts[fid]['source']})"
               for fid in sorted(facts)]
        out += [f"computed by {d}" for d in sorted(computed)]
        return out

    # ------------------------------------------------------------ utilities
    def predicates(self) -> Dict[str, int]:
        """Known predicates and their arities (facts, rule heads and bodies, attachments)."""
        out: Dict[str, int] = {}
        for f in self.facts.values():
            out.setdefault(f["atom"].predicate, len(f["atom"].args))
        for r in self.rules.values():
            for a in (r["rule"].head,) + r["rule"].body:
                out.setdefault(a.predicate, len(a.args))
        for p in self.attachments:
            out.setdefault(p, 1)
        return out

    def constants(self) -> Set[str]:
        out: Set[str] = set()
        for f in self.facts.values():
            out.update(f["atom"].args)
        for r in self.rules.values():
            out.update(a for a in r["rule"].head.args if not a.startswith("?"))
            for b in r["rule"].body:
                out.update(a for a in b.args if not a.startswith("?"))
        return out

    def similar_predicates(self, predicate: str) -> List[str]:
        """Known predicates that differ only in a final vowel or plural mark
        ("critica" vs "critico") - candidates for a clarifying question,
        never merged silently."""
        def stem(p: str) -> str:
            p = p[:-1] if p.endswith("s") else p
            return p[:-1] if p[-1:] in ("a", "o", "e") else p
        target = stem(predicate)
        return sorted(p for p in self.predicates() if p != predicate and stem(p) == target)

    def related_predicates(self, predicate: str) -> List[str]:
        """Known compound class names built on this word ("servidor" ->
        "servidor_de_producao"; "server" -> "production_server"). Whether one
        implies the other is the user's call - a "servidor falso" is not a
        servidor - so this only feeds a clarifying question."""
        return sorted(p for p in self.predicates() if p != predicate
                      and (p.startswith(predicate + "_") or p.endswith("_" + predicate)))

    def stats(self) -> dict:
        cl = self.closure()
        return {"facts": sum(1 for f in self.facts.values() if f["retracted_at"] is None),
                "rules": sum(1 for r in self.rules.values() if r["retracted_at"] is None),
                "literals": len(cl.literals), "derived": cl.derived, "rounds": cl.rounds,
                "complete": cl.complete, "closure_cpu_s": round(cl.cpu_s, 4),
                "contradictions": len(self.contradictions())}


def constant(text: str) -> str:
    """Canonical constant for a surface form (folded, spaces collapsed)."""
    return fold(text).strip(" '\"")
