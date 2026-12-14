"""ACR expressions.

Programs and abstraction bodies are immutable, hashable nested tuples:

    ('$x', i)              task input i                     printed  x0
    ('$c', v)              constant (int, bool or char)     printed  3  #t  'a'
    ('$f', name)           unary operator as a value        printed  &square
    ('$h', i)              hole / parameter of a template   printed  ?0
    (name, a1, ..., ak)    application of operator `name`   printed  (name a1 ... ak)

Operator names never start with ``$``. Tuples are used (instead of classes)
because they hash and compare in C, which matters in the enumerator and in
the compiler's pattern matching.
"""
from __future__ import annotations

import hashlib
from typing import Dict, Iterator, List, Tuple

Expr = tuple


def inp(i: int) -> Expr:
    return ("$x", i)


def const(v) -> Expr:
    return ("$c", v)


def fval(name: str) -> Expr:
    return ("$f", name)


def hole(i: int) -> Expr:
    return ("$h", i)


def app(name: str, *args: Expr) -> Expr:
    if name.startswith("$"):
        raise ValueError("operator names cannot start with '$'")
    return (name,) + tuple(args)


def is_leaf(e: Expr) -> bool:
    return e[0][0] == "$"


def is_hole(e: Expr) -> bool:
    return e[0] == "$h"


def size(e: Expr) -> int:
    if e[0][0] == "$":
        return 1
    return 1 + sum(size(c) for c in e[1:])


def depth(e: Expr) -> int:
    if is_leaf(e):
        return 1
    return 1 + max(depth(c) for c in e[1:])


def subtrees(e: Expr) -> Iterator[Expr]:
    yield e
    if not is_leaf(e):
        for c in e[1:]:
            yield from subtrees(c)


def operators_used(e: Expr) -> List[str]:
    out = []
    for t in subtrees(e):
        if t[0] == "$f":
            out.append(t[1])
        elif not is_leaf(t):
            out.append(t[0])
    return out


def holes(e: Expr) -> List[int]:
    seen: List[int] = []
    for t in subtrees(e):
        if t[0] == "$h" and t[1] not in seen:
            seen.append(t[1])
    return seen


def contains_input(e: Expr) -> bool:
    return any(t[0] == "$x" for t in subtrees(e))


def replace_inputs_with_holes(e: Expr, start: int = 0) -> Expr:
    mapping: Dict[int, int] = {}

    def go(t):
        if t[0] == "$x":
            if t[1] not in mapping:
                mapping[t[1]] = start + len(mapping)
            return hole(mapping[t[1]])
        if is_leaf(t):
            return t
        return (t[0],) + tuple(go(c) for c in t[1:])

    return go(e)


def canonical_holes(e: Expr) -> Expr:
    """Renumber holes 0..k-1 in order of first (pre-order) appearance."""
    mapping: Dict[int, int] = {}

    def go(t):
        if t[0] == "$h":
            if t[1] not in mapping:
                mapping[t[1]] = len(mapping)
            return hole(mapping[t[1]])
        if is_leaf(t):
            return t
        return (t[0],) + tuple(go(c) for c in t[1:])

    return go(e)


def substitute_holes(e: Expr, args: Tuple[Expr, ...]) -> Expr:
    if e[0] == "$h":
        return args[e[1]]
    if is_leaf(e):
        return e
    return (e[0],) + tuple(substitute_holes(c, args) for c in e[1:])


# ------------------------------------------------------------------ printing
def _show_const(v) -> str:
    if type(v) is bool:
        return "#t" if v else "#f"
    if type(v) is int:
        return str(v)
    if type(v) is str and len(v) == 1:
        if v == "'":
            return "'\\''"
        if v == "\\":
            return "'\\\\'"
        return "'" + v + "'"
    raise ValueError(f"unsupported constant {v!r}")


def to_sexpr(e: Expr) -> str:
    tag = e[0]
    if tag == "$x":
        return f"x{e[1]}"
    if tag == "$c":
        return _show_const(e[1])
    if tag == "$f":
        return "&" + e[1]
    if tag == "$h":
        return f"?{e[1]}"
    return "(" + " ".join([tag] + [to_sexpr(c) for c in e[1:]]) + ")"


def _tokenize(s: str) -> List[str]:
    out: List[str] = []
    i = 0
    while i < len(s):
        ch = s[i]
        if ch.isspace():
            i += 1
        elif ch in "()":
            out.append(ch)
            i += 1
        elif ch == "'":
            if s[i + 1] == "\\":
                out.append("'" + s[i + 2] + "'")
                i += 4
            else:
                out.append(s[i : i + 3])
                i += 3
        else:
            j = i
            while j < len(s) and not s[j].isspace() and s[j] not in "()":
                j += 1
            out.append(s[i:j])
            i = j
    return out


def _atom(tok: str) -> Expr:
    if tok.startswith("'"):
        return const(tok[1])
    if tok == "#t":
        return const(True)
    if tok == "#f":
        return const(False)
    if tok.startswith("&"):
        return fval(tok[1:])
    if tok.startswith("?"):
        return hole(int(tok[1:]))
    if tok.startswith("x") and tok[1:].isdigit():
        return inp(int(tok[1:]))
    try:
        return const(int(tok))
    except ValueError:
        raise ValueError(f"unknown atom {tok!r}") from None


def parse_sexpr(s: str) -> Expr:
    toks = _tokenize(s)
    pos = 0

    def read():
        nonlocal pos
        tok = toks[pos]
        pos += 1
        if tok == "(":
            name = toks[pos]
            pos += 1
            args = []
            while toks[pos] != ")":
                args.append(read())
            pos += 1
            return app(name, *args)
        if tok == ")":
            raise ValueError("unexpected ')'")
        return _atom(tok)

    out = read()
    if pos != len(toks):
        raise ValueError("trailing tokens in expression")
    return out


def concept_id(e: Expr, kind: str = "expr") -> str:
    """Content-addressed, persistent identifier of an ACR expression."""
    h = hashlib.sha1((kind + ":" + to_sexpr(e)).encode("utf-8")).hexdigest()
    return h[:16]
