"""ACR type system.

A small, first-order polymorphic type language with unification
(Hindley-Milner style, without let-polymorphism):

    int | bool | char | [T] | (A -> B) | a, b, t0 ...   (type variables)

Types are plain hashable Python values so they can be used as dictionary
keys inside the enumerator's hot loop:

    'int', 'bool', 'char'          base types
    ('list', T)                    homogeneous list
    ('fn', A, B)                   unary function value
    ('var', name)                  type variable
"""
from __future__ import annotations

from typing import Dict, Iterable, Optional, Tuple

INT = "int"
BOOL = "bool"
CHAR = "char"
BASE_TYPES = (INT, BOOL, CHAR)

Type = object  # str | tuple
Subst = Dict[str, object]


def tlist(t):
    return ("list", t)


def tfn(a, b):
    return ("fn", a, b)


def tvar(name: str):
    return ("var", name)


def is_var(t) -> bool:
    return type(t) is tuple and t[0] == "var"


def is_list(t) -> bool:
    return type(t) is tuple and t[0] == "list"


def is_fn(t) -> bool:
    return type(t) is tuple and t[0] == "fn"


def contains_fn(t) -> bool:
    if type(t) is not tuple:
        return False
    if t[0] == "fn":
        return True
    if t[0] == "list":
        return contains_fn(t[1])
    return False


def free_vars(t) -> set:
    if type(t) is not tuple:
        return set()
    if t[0] == "var":
        return {t[1]}
    out = set()
    for c in t[1:]:
        out |= free_vars(c)
    return out


def is_concrete(t) -> bool:
    return not free_vars(t)


# --------------------------------------------------------------------- show
def show(t) -> str:
    if type(t) is str:
        return t
    tag = t[0]
    if tag == "var":
        return t[1]
    if tag == "list":
        return "[" + show(t[1]) + "]"
    if tag == "fn":
        a = show(t[1])
        if is_fn(t[1]):
            a = "(" + a + ")"
        return a + " -> " + show(t[2])
    raise ValueError(f"not a type: {t!r}")


# -------------------------------------------------------------------- parse
def _tokens(s: str):
    i = 0
    while i < len(s):
        ch = s[i]
        if ch.isspace():
            i += 1
        elif ch in "[]()":
            yield ch
            i += 1
        elif s.startswith("->", i):
            yield "->"
            i += 2
        else:
            j = i
            while j < len(s) and (s[j].isalnum() or s[j] == "_"):
                j += 1
            if j == i:
                raise ValueError(f"bad type syntax at {s[i:]!r}")
            yield s[i:j]
            i = j


def parse(s: str):
    """Parse the textual form produced by :func:`show`."""
    toks = list(_tokens(s))
    pos = 0

    def peek():
        return toks[pos] if pos < len(toks) else None

    def take(expected=None):
        nonlocal pos
        tok = toks[pos]
        if expected is not None and tok != expected:
            raise ValueError(f"expected {expected!r} got {tok!r}")
        pos += 1
        return tok

    def atom():
        tok = peek()
        if tok == "[":
            take("[")
            inner = arrow()
            take("]")
            return tlist(inner)
        if tok == "(":
            take("(")
            inner = arrow()
            take(")")
            return inner
        take()
        if tok in BASE_TYPES:
            return tok
        return tvar(tok)

    def arrow():
        left = atom()
        if peek() == "->":
            take("->")
            return tfn(left, arrow())
        return left

    out = arrow()
    if pos != len(toks):
        raise ValueError(f"trailing tokens in type {s!r}")
    return out


# --------------------------------------------------------------- unification
def resolve(t, s: Subst):
    while type(t) is tuple and t[0] == "var" and t[1] in s:
        t = s[t[1]]
    return t


def _occurs(name: str, t, s: Subst) -> bool:
    t = resolve(t, s)
    if type(t) is not tuple:
        return False
    if t[0] == "var":
        return t[1] == name
    return any(_occurs(name, c, s) for c in t[1:])


def unify(a, b, s: Optional[Subst]) -> Optional[Subst]:
    """Return an extended substitution unifying ``a`` and ``b`` or ``None``."""
    if s is None:
        return None
    a = resolve(a, s)
    b = resolve(b, s)
    if a == b:
        return s
    if is_var(a):
        if _occurs(a[1], b, s):
            return None
        s2 = dict(s)
        s2[a[1]] = b
        return s2
    if is_var(b):
        return unify(b, a, s)
    if type(a) is not tuple or type(b) is not tuple:
        return None
    if a[0] != b[0] or len(a) != len(b):
        return None
    for x, y in zip(a[1:], b[1:]):
        s = unify(x, y, s)
        if s is None:
            return None
    return s


def substitute(t, s: Subst):
    t = resolve(t, s)
    if type(t) is not tuple or t[0] == "var":
        return t
    return (t[0],) + tuple(substitute(c, s) for c in t[1:])


def rename(t, mapping: Dict[str, str]):
    if type(t) is not tuple:
        return t
    if t[0] == "var":
        return tvar(mapping.get(t[1], t[1]))
    return (t[0],) + tuple(rename(c, mapping) for c in t[1:])


class Fresh:
    """Generator of fresh type variable names."""

    def __init__(self, prefix: str = "_v"):
        self.prefix = prefix
        self.n = 0

    def __call__(self) -> str:
        self.n += 1
        return f"{self.prefix}{self.n}"

    def instantiate(self, types: Iterable) -> Tuple:
        types = tuple(types)
        names = set()
        for t in types:
            names |= free_vars(t)
        mapping = {n: self() for n in sorted(names)}
        return tuple(rename(t, mapping) for t in types)


# ------------------------------------------------------ anti-unification
def antiunify(a, b, table: Dict) -> object:
    """Least general generalisation of two types (shared ``table``)."""
    if a == b and is_concrete(a):
        return a
    if (
        type(a) is tuple
        and type(b) is tuple
        and a[0] == b[0]
        and a[0] != "var"
        and len(a) == len(b)
    ):
        return (a[0],) + tuple(antiunify(x, y, table) for x, y in zip(a[1:], b[1:]))
    key = (a, b)
    if key not in table:
        table[key] = tvar(f"t{len(table)}")
    return table[key]


def generalize_signatures(sigs) -> Tuple:
    """Anti-unify a list of signatures (tuples of types) jointly."""
    sigs = list(sigs)
    out = sigs[0]
    for sig in sigs[1:]:
        table: Dict = {}
        out = tuple(antiunify(x, y, table) for x, y in zip(out, sig))
    return canonical_vars(out)


def canonical_vars(types: Tuple) -> Tuple:
    """Rename variables to a, b, c ... in order of first appearance."""
    order = []

    def walk(t):
        if type(t) is not tuple:
            return
        if t[0] == "var":
            if t[1] not in order:
                order.append(t[1])
            return
        for c in t[1:]:
            walk(c)

    for t in types:
        walk(t)
    letters = "abcdefghijklmnopqrstuvwxyz"
    mapping = {n: letters[i] if i < 26 else f"t{i}" for i, n in enumerate(order)}
    return tuple(rename(t, mapping) for t in types)


# ------------------------------------------------------ values -> types
def type_of_value(v):
    """Infer the ACR type of a runtime value (``None`` when ambiguous)."""
    if type(v) is bool:
        return BOOL
    if type(v) is int:
        return INT
    if type(v) is str and len(v) == 1:
        return CHAR
    if type(v) is tuple:
        elem = None
        for e in v:
            te = type_of_value(e)
            if te is None:
                continue
            if elem is None:
                elem = te
            else:
                s = unify(elem, te, {})
                if s is None:
                    raise TypeError(f"heterogeneous list: {v!r}")
                elem = substitute(elem, s)
        return tlist(elem if elem is not None else tvar("a"))
    raise TypeError(f"unsupported value: {v!r}")


def unify_value_types(values) -> object:
    """Most specific common type for several runtime values."""
    fresh = Fresh("_u")
    s: Subst = {}
    current = None
    for v in values:
        t = fresh.instantiate([type_of_value(v)])[0]
        if current is None:
            current = t
            continue
        s = unify(current, t, s)
        if s is None:
            raise TypeError("examples have inconsistent types")
    return substitute(current, s)
