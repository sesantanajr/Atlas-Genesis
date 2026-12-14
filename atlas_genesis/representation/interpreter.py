"""Evaluation of ACR expressions.

Expressions are *compiled* into nested Python closures once and then executed
many times (validation, reuse, simulation). This is the executable half of
Adaptive Cognitive Compilation: a validated abstraction becomes a callable
operation with no interpretation overhead per node lookup.

No ``eval``/``exec`` is used: closures are composed only from whitelisted
operator implementations, so a compiled program cannot reach the host.
"""
from __future__ import annotations

from typing import Callable, Sequence

from ..sandbox.limits import EvalError


def _build(e, lib, slot_tag: str) -> Callable:
    tag = e[0]
    if tag == slot_tag:
        i = e[1]
        return lambda env: env[i]
    if tag == "$c":
        v = e[1]
        return lambda env: v
    if tag == "$f":
        op = lib.get(e[1])
        if op.arity != 1:
            raise EvalError(f"&{e[1]} is not a unary operator")
        f = op.fn
        return lambda env: f
    if tag in ("$x", "$h"):
        raise EvalError(f"unexpected {tag} in this context")
    op = lib.get(tag)
    if op.arity != len(e) - 1:
        raise EvalError(f"{tag} expects {op.arity} arguments")
    fn = op.fn
    kids = [_build(c, lib, slot_tag) for c in e[1:]]
    if not kids:
        return lambda env: fn()
    if len(kids) == 1:
        k0 = kids[0]
        return lambda env: fn(k0(env))
    if len(kids) == 2:
        k0, k1 = kids
        return lambda env: fn(k0(env), k1(env))
    return lambda env: fn(*[k(env) for k in kids])


def compile_program(e, lib) -> Callable:
    """Compile a program over task inputs ``x0, x1 ...`` into ``f(*inputs)``."""
    root = _build(e, lib, "$x")
    return lambda *inputs: root(inputs)


def compile_template(body, lib) -> Callable:
    """Compile an abstraction body over holes ``?0, ?1 ...`` into ``f(*args)``."""
    root = _build(body, lib, "$h")
    return lambda *args: root(args)


def run(e, inputs: Sequence, lib):
    """Evaluate once. Raises EvalError (or another exception) on failure."""
    return compile_program(e, lib)(*inputs)


def safe_run(e, inputs: Sequence, lib, default=None):
    try:
        return run(e, inputs, lib)
    except Exception:  # noqa: BLE001 - any failure means "no value"
        return default
