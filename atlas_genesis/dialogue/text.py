"""Text utilities of the dialogue layer: normalisation and literal scanning.

A message such as ``transforme "abc" em "ABC" e "oi" em "OI"`` mixes words
(which carry the intent) with data literals (which carry the task). The
scanner finds the literals in the original text - case and spacing preserved -
and produces a *skeleton* of the message where each literal is replaced by the
placeholder ``§``. Intent rules match the skeleton; the literals are parsed
with :func:`ast.literal_eval`, so data is never executed.
"""
from __future__ import annotations

import ast
import re
import unicodedata
from dataclasses import dataclass
from typing import Any, List, Optional, Tuple

PLACEHOLDER = "§"
MAX_LITERAL_CHARS = 4_000
_INT_RE = re.compile(r"(?<![\w.,])-?\d{1,18}(?![\w.]|,\d)")
_SPACES = re.compile(r"\s+")


def fold(text: str) -> str:
    """Lower case, no accents, single spaces: the form intent rules see."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("’", "'").replace("“", '"').replace("”", '"')
    return _SPACES.sub(" ", text.lower()).strip()


@dataclass
class Literal:
    start: int
    end: int
    source: str
    value: Any


def _closing(text: str, i: int) -> Optional[int]:
    """Index just after the bracketed literal that opens at ``text[i]``."""
    depth, quote, j = 0, None, i
    while j < len(text) and j - i <= MAX_LITERAL_CHARS:
        ch = text[j]
        if quote:
            if ch == "\\":
                j += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch in "[(":
            depth += 1
        elif ch in "])":
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    return None


def _string_end(text: str, i: int) -> Optional[int]:
    quote = text[i]
    close = {"“": "”", "«": "»"}.get(quote, quote)
    j = i + 1
    while j < len(text) and j - i <= MAX_LITERAL_CHARS:
        if text[j] == "\\" and close in "\"'":
            j += 2
            continue
        if text[j] == close:
            return j + 1
        j += 1
    return None


def _string_value(src: str):
    if src[0] in "“«":
        return src[1:-1]
    return ast.literal_eval(src)


def scan_literals(text: str) -> List[Literal]:
    """Every data literal in ``text``: lists, grids, strings and integers."""
    out: List[Literal] = []
    i = 0
    while i < len(text):
        ch = text[i]
        end = None
        if ch == "[":
            end = _closing(text, i)
        elif ch in "\"“«" or (ch == "'" and (i == 0 or not text[i - 1].isalnum())):
            end = _string_end(text, i)
        if end is not None:
            src = text[i:end]
            try:
                value = _string_value(src) if ch != "[" else ast.literal_eval(src)
            except (ValueError, SyntaxError, TypeError, RecursionError, MemoryError):
                value = None
            else:
                out.append(Literal(i, end, src, value))
                i = end
                continue
        i += 1
    taken = [(lit.start, lit.end) for lit in out]
    for m in _INT_RE.finditer(text):
        if any(a <= m.start() < b for a, b in taken):
            continue
        out.append(Literal(m.start(), m.end(), m.group(), int(m.group())))
    out.sort(key=lambda lit: lit.start)
    return out


def skeleton(text: str, literals: List[Literal]) -> str:
    """``text`` folded, with each literal replaced by the placeholder."""
    parts, pos = [], 0
    for lit in literals:
        parts.append(text[pos:lit.start])
        parts.append(f" {PLACEHOLDER} ")
        pos = lit.end
    parts.append(text[pos:])
    return fold("".join(parts))


def between(text: str, a: Literal, b: Literal) -> str:
    """The folded words between two literals."""
    return fold(text[a.end:b.start])


def strip_quotes(s: str) -> str:
    s = s.strip().strip(".!?;:").strip()
    if len(s) >= 2 and s[0] in "\"'“«" and s[-1] in "\"'”»":
        s = s[1:-1].strip()
    return s


def tokens(folded: str) -> Tuple[str, ...]:
    return tuple(re.findall(r"[a-z0-9]+", folded))
