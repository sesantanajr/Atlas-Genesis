"""ACR operators: the base primitives every Atlas Genesis instance is born with.

An :class:`Operator` couples a polymorphic signature with a pure Python
implementation. Learned abstractions (see ``atlas_genesis.compiler``) are
also Operators, so the reasoning engine treats innate and acquired knowledge
uniformly - one cognitive substrate, not a set of specialised agents.

The base set is deliberately *domain-general*: list/sequence operations work
on integers, characters (strings) and lists (grids) alike, which is what makes
cross-domain transfer of learned abstractions possible at all.
"""
from __future__ import annotations

from typing import Callable, Dict, Optional, Sequence, Tuple

from ..sandbox.limits import MAX_RANGE, EvalError, check_int, check_list
from .types import (BOOL, CHAR, INT, contains_fn, is_concrete, is_fn, is_list,
                    show, substitute, tfn, tlist, tvar, unify)

_MISSING = object()


def _first_order_ok(declared, actual) -> bool:
    """Keep the search space first-order except for explicit function slots."""
    if is_fn(declared):
        return not contains_fn(actual[1]) and not contains_fn(actual[2])
    return not contains_fn(actual)


def _ret_ok(ret) -> bool:
    if not is_concrete(ret):
        return False
    if is_list(ret) and contains_fn(ret):
        return False
    if is_fn(ret) and (contains_fn(ret[1]) or contains_fn(ret[2])):
        return False
    return True


class Operator:
    """A typed, pure, total (inside the sandbox) cognitive operation."""

    __slots__ = ("name", "params", "ret", "fn", "arity", "gloss", "kind",
                 "body", "meta", "_cache")

    def __init__(self, name: str, params: Sequence, ret, fn: Callable,
                 gloss: str = "", kind: str = "primitive", body=None,
                 meta: Optional[dict] = None):
        self.name = name
        self.params = tuple(params)
        self.ret = ret
        self.fn = fn
        self.arity = len(self.params)
        self.gloss = gloss
        self.kind = kind          # 'primitive' | 'abstraction'
        self.body = body          # ACR template for abstractions
        self.meta = meta or {}
        self._cache: Dict[Tuple, object] = {}

    # The enumerator calls this for every combination of argument *types*
    # (not every combination of arguments), so caching makes it ~free.
    def match(self, arg_types: Tuple):
        r = self._cache.get(arg_types, _MISSING)
        if r is not _MISSING:
            return r
        s: Optional[dict] = {}
        for p, t in zip(self.params, arg_types):
            s = unify(p, t, s)
            if s is None:
                break
        out = None
        if s is not None:
            ok = all(_first_order_ok(p, substitute(p, s)) for p in self.params)
            if ok:
                ret = substitute(self.ret, s)
                if _ret_ok(ret):
                    out = ret
        self._cache[arg_types] = out
        return out

    def signature(self) -> str:
        args = ", ".join(show(p) for p in self.params)
        return f"{self.name}({args}) -> {show(self.ret)}"

    def __repr__(self) -> str:
        return f"<Operator {self.signature()}>"


# ----------------------------------------------------------- implementations
def _div(a, b):
    if b == 0:
        raise EvalError("division by zero")
    return a // b


def _mod(a, b):
    if b == 0:
        raise EvalError("modulo by zero")
    return a % b


def _nonempty(t):
    if not t:
        raise EvalError("empty list")
    return t


def _take(n, t):
    if n < 0:
        raise EvalError("negative take")
    return t[:n]


def _drop(n, t):
    if n < 0:
        raise EvalError("negative drop")
    return t[n:]


def _range(n):
    if n < 0 or n > MAX_RANGE:
        raise EvalError("range outside sandbox")
    return tuple(range(n))


def _transpose(g):
    if not g:
        raise EvalError("empty grid")
    w = len(g[0])
    if w == 0 or any(len(r) != w for r in g):
        raise EvalError("ragged grid")
    return tuple(zip(*g))


def _flatten(g):
    out = ()
    for r in g:
        out += r
    return check_list(out)


def _char_op(f):
    def run(c):
        r = f(c)
        if len(r) != 1:
            raise EvalError("non-ASCII case mapping")
        return r
    return run


def _map(f, t):
    return tuple(map(f, t))


def _filter(p, t):
    return tuple(e for e in t if p(e))


def _count(p, t):
    return sum(1 for e in t if p(e))


def _compose(f, g):
    return lambda y: f(g(y))


def _plus_k(k):
    return lambda y: check_int(y + k)


def _times_k(k):
    return lambda y: check_int(y * k)


def _eq_k(k):
    return lambda y: y == k


def _gt_k(k):
    return lambda y: y > k


def _lt_k(k):
    return lambda y: y < k


def _not_f(p):
    return lambda y: not p(y)


def _mapf(f):
    return lambda t: tuple(map(f, t))


a, b, c = tvar("a"), tvar("b"), tvar("c")
LA, LB = tlist(a), tlist(b)
LI = tlist(INT)


def _op(name, params, ret, fn, gloss):
    return Operator(name, params, ret, fn, gloss=gloss)


BASE_OPERATORS = [
    # ---- integer arithmetic
    _op("add", [INT, INT], INT, lambda x, y: check_int(x + y), "{0} plus {1}"),
    _op("sub", [INT, INT], INT, lambda x, y: check_int(x - y), "{0} minus {1}"),
    _op("mul", [INT, INT], INT, lambda x, y: check_int(x * y), "{0} times {1}"),
    _op("div", [INT, INT], INT, _div, "{0} divided by {1}"),
    _op("mod", [INT, INT], INT, _mod, "{0} modulo {1}"),
    _op("max2", [INT, INT], INT, max, "the larger of {0} and {1}"),
    _op("min2", [INT, INT], INT, min, "the smaller of {0} and {1}"),
    _op("inc", [INT], INT, lambda x: check_int(x + 1), "{0} plus one"),
    _op("dec", [INT], INT, lambda x: check_int(x - 1), "{0} minus one"),
    _op("double", [INT], INT, lambda x: check_int(2 * x), "twice {0}"),
    _op("halve", [INT], INT, lambda x: x // 2, "half of {0}"),
    _op("square", [INT], INT, lambda x: check_int(x * x), "{0} squared"),
    _op("negate", [INT], INT, lambda x: -x, "minus {0}"),
    _op("abs", [INT], INT, abs, "the absolute value of {0}"),
    # ---- predicates and logic
    _op("is_even", [INT], BOOL, lambda x: x % 2 == 0, "{0} is even"),
    _op("is_odd", [INT], BOOL, lambda x: x % 2 == 1, "{0} is odd"),
    _op("is_pos", [INT], BOOL, lambda x: x > 0, "{0} is positive"),
    _op("is_neg", [INT], BOOL, lambda x: x < 0, "{0} is negative"),
    _op("is_zero", [INT], BOOL, lambda x: x == 0, "{0} is zero"),
    _op("eq", [a, a], BOOL, lambda x, y: x == y, "{0} equals {1}"),
    _op("lt", [INT, INT], BOOL, lambda x, y: x < y, "{0} is less than {1}"),
    _op("gt", [INT, INT], BOOL, lambda x, y: x > y, "{0} is greater than {1}"),
    _op("not", [BOOL], BOOL, lambda x: not x, "not {0}"),
    _op("and", [BOOL, BOOL], BOOL, lambda x, y: x and y, "{0} and {1}"),
    _op("or", [BOOL, BOOL], BOOL, lambda x, y: x or y, "{0} or {1}"),
    # ---- sequences (polymorphic: integers, strings, grids)
    _op("length", [LA], INT, len, "the length of {0}"),
    _op("reverse", [LA], LA, lambda t: t[::-1], "{0} reversed"),
    _op("sort", [LA], LA, lambda t: tuple(sorted(t)), "{0} sorted"),
    _op("head", [LA], a, lambda t: _nonempty(t)[0], "the first element of {0}"),
    _op("last", [LA], a, lambda t: _nonempty(t)[-1], "the last element of {0}"),
    _op("tail", [LA], LA, lambda t: _nonempty(t)[1:], "{0} without its first element"),
    _op("init", [LA], LA, lambda t: _nonempty(t)[:-1], "{0} without its last element"),
    _op("take", [INT, LA], LA, _take, "the first {0} elements of {1}"),
    _op("drop", [INT, LA], LA, _drop, "{1} without its first {0} elements"),
    _op("append", [LA, LA], LA, lambda s, t: check_list(s + t), "{0} followed by {1}"),
    _op("cons", [a, LA], LA, lambda x, t: check_list((x,) + t), "{0} prepended to {1}"),
    _op("unique", [LA], LA, lambda t: tuple(dict.fromkeys(t)), "{0} without duplicates"),
    _op("sum", [LI], INT, lambda t: check_int(sum(t)), "the sum of {0}"),
    _op("maximum", [LI], INT, lambda t: max(_nonempty(t)), "the maximum of {0}"),
    _op("minimum", [LI], INT, lambda t: min(_nonempty(t)), "the minimum of {0}"),
    _op("range", [INT], LI, _range, "the numbers from 0 below {0}"),
    _op("flatten", [tlist(LA)], LA, _flatten, "{0} flattened"),
    _op("transpose", [tlist(LA)], tlist(LA), _transpose, "{0} transposed"),
    # ---- higher-order (function slots are explicit)
    _op("map", [tfn(a, b), LA], LB, _map, "{0} applied to each element of {1}"),
    _op("filter", [tfn(a, BOOL), LA], LA, _filter, "the elements of {1} for which {0}"),
    _op("count", [tfn(a, BOOL), LA], INT, _count, "how many elements of {1} satisfy {0}"),
    _op("compose", [tfn(b, c), tfn(a, b)], tfn(a, c), _compose, "{0} after {1}"),
    _op("plus_k", [INT], tfn(INT, INT), _plus_k, "add {0}"),
    _op("times_k", [INT], tfn(INT, INT), _times_k, "multiply by {0}"),
    _op("eq_k", [a], tfn(a, BOOL), _eq_k, "equal to {0}"),
    _op("gt_k", [INT], tfn(INT, BOOL), _gt_k, "greater than {0}"),
    _op("lt_k", [INT], tfn(INT, BOOL), _lt_k, "less than {0}"),
    _op("not_f", [tfn(a, BOOL)], tfn(a, BOOL), _not_f, "not ({0})"),
    _op("mapf", [tfn(a, b)], tfn(LA, LB), _mapf, "({0} on every element)"),
    # ---- characters
    _op("upper", [CHAR], CHAR, _char_op(str.upper), "{0} in upper case"),
    _op("lower", [CHAR], CHAR, _char_op(str.lower), "{0} in lower case"),
    _op("is_upper", [CHAR], BOOL, str.isupper, "{0} is upper case"),
    _op("is_lower", [CHAR], BOOL, str.islower, "{0} is lower case"),
    _op("is_digit", [CHAR], BOOL, str.isdigit, "{0} is a digit"),
    _op("is_alpha", [CHAR], BOOL, str.isalpha, "{0} is a letter"),
    _op("is_space", [CHAR], BOOL, str.isspace, "{0} is a space"),
]

BASE_BY_NAME: Dict[str, Operator] = {op.name: op for op in BASE_OPERATORS}

# Constants available as leaves of every search, per type.
BASE_CONSTANTS = {INT: (0, 1, 2, 3), CHAR: (" ",)}
