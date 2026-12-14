"""Language interface (v0.1): a controlled language, not natural-language
understanding.

Language is used to *communicate*, not to think: requests are parsed into a
Task (ACR values), all reasoning happens on ACR structures, and results are
rendered back into English. No language model, no tokens.

Accepted request syntax (one example per line or separated by ';')::

    [1, 2, 3] -> [2, 4, 6]
    "hello" -> "olleh"
    5 -> 25
    [[1, 2], [3, 4]] -> [[3, 1], [4, 2]]
    3, [1, 2] -> [4, 5]          (several inputs, separated by top-level commas)

Values are read with :func:`ast.literal_eval` (data only, never code).
"""
from __future__ import annotations

import ast
from typing import List, Optional, Tuple

from ..core.task import Task, normalize_column, normalize_value
from ..representation import types as T


def _split_top(s: str, sep: str) -> List[str]:
    out, depth, cur, quote = [], 0, "", None
    i = 0
    while i < len(s):
        ch = s[i]
        if quote:
            cur += ch
            if ch == "\\" and i + 1 < len(s):
                cur += s[i + 1]
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            cur += ch
        elif ch in "[(":
            depth += 1
            cur += ch
        elif ch in "])":
            depth -= 1
            cur += ch
        elif depth == 0 and s.startswith(sep, i):
            out.append(cur)
            cur = ""
            i += len(sep)
            continue
        else:
            cur += ch
        i += 1
    out.append(cur)
    return [p.strip() for p in out]


def parse_value(text: str):
    return normalize_value(ast.literal_eval(text.strip()))


def parse_examples(text: str, name: str = "request", domain: str = "general") -> Task:
    lines: List[str] = []
    for raw in text.replace(";", "\n").splitlines():
        raw = raw.strip()
        if raw and not raw.startswith("#"):
            lines.append(raw)
    raw: List[Tuple[list, object]] = []
    for line in lines:
        parts = _split_top(line, "->")
        if len(parts) != 2:
            raise ValueError(f"expected 'input -> output' in line: {line!r}")
        raw.append(([ast.literal_eval(p.strip()) for p in _split_top(parts[0], ",")],
                    ast.literal_eval(parts[1].strip())))
    if not raw:
        raise ValueError("no examples given")
    n_in = len(raw[0][0])
    if any(len(ins) != n_in for ins, _ in raw):
        raise ValueError("all examples must have the same number of inputs")
    # Resolve one-character strings per position across all examples.
    cols = [normalize_column([ins[i] for ins, _ in raw]) for i in range(n_in)]
    outs = normalize_column([out for _, out in raw])
    examples: List[Tuple[tuple, object]] = [
        (tuple(col[j] for col in cols), outs[j]) for j in range(len(raw))]
    return Task(name, examples, domain=domain)


def parse_inputs(text: str, input_types: Optional[Tuple] = None) -> List[tuple]:
    """Parse input tuples, one per line (or separated by ';'), written like the
    left-hand side of an example: ``[3, 1, 2]`` or ``3, [1, 2]``.

    With ``input_types`` (for example a solved task's), values are converted
    to those types, so ``"a"`` is read as a one-letter string where a string
    is expected. Values are read with :func:`ast.literal_eval` (data only).
    """
    rows: List[list] = []
    for raw in text.replace(";", "\n").splitlines():
        raw = raw.strip()
        if raw and not raw.startswith("#"):
            rows.append([ast.literal_eval(p.strip()) for p in _split_top(raw, ",")])
    if not rows:
        raise ValueError("no inputs given")
    n_in = len(rows[0])
    if any(len(r) != n_in for r in rows):
        raise ValueError("all inputs must have the same number of values")
    if input_types is not None and len(input_types) != n_in:
        raise ValueError(f"expected {len(input_types)} input value(s) per line, got {n_in}")
    cols = [normalize_column([r[i] for r in rows]) for i in range(n_in)]
    if input_types is not None:
        cols = [[_coerce(v, t) for v in col] for col, t in zip(cols, input_types)]
    return [tuple(col[j] for col in cols) for j in range(len(rows))]


def _coerce(v, t):
    """Read a normalised value as type ``t`` where the syntax is ambiguous."""
    if T.is_list(t):
        if isinstance(v, str):
            v = (v,)
        if isinstance(v, tuple):
            return tuple(_coerce(e, t[1]) for e in v)
    elif t == T.CHAR and isinstance(v, tuple) and len(v) == 1:
        return v[0]
    return v


def format_value(v) -> str:
    if isinstance(v, tuple) and v and all(isinstance(e, str) and len(e) == 1 for e in v):
        return repr("".join(v))
    if isinstance(v, tuple):
        return "[" + ", ".join(format_value(e) for e in v) + "]"
    if isinstance(v, str):
        return repr(v)
    return repr(v)


def _max_input(e) -> int:
    """Highest input index the expression reads (-1 if none)."""
    if e[0] == "$x":
        return e[1]
    if e[0] in ("$c", "$h", "$f"):
        return -1
    return max((_max_input(c) for c in e[1:]), default=-1)


def describe(e, lib, numbered: Optional[bool] = None) -> str:
    """Render an ACR expression as an English phrase.

    Inputs are called "the input" when the expression reads only the first
    one, and "input 1", "input 2", ... when it reads any other.
    """
    if numbered is None:
        numbered = _max_input(e) > 0
    tag = e[0]
    if tag == "$x":
        return f"input {e[1] + 1}" if numbered else "the input"
    if tag == "$c":
        return format_value(e[1])
    if tag == "$h":
        return "ABCDEFGH"[e[1]] if e[1] < 8 else f"arg{e[1]}"
    if tag == "$f":
        op = lib.get(e[1])
        return e[1] if op.kind == "abstraction" else e[1].replace("_", " ")
    op = lib.get(tag)
    args = [describe(c, lib, numbered) for c in e[1:]]
    if op.kind == "abstraction":
        return f"{op.name}({', '.join(args)})"
    if op.gloss and "{" in op.gloss:
        try:
            return op.gloss.format(*args)
        except (IndexError, KeyError):
            pass
    return f"{tag}({', '.join(args)})"
