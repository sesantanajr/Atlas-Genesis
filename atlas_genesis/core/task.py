"""Problems presented to Atlas Genesis.

A Task is a few input/output examples. Optional ``hidden`` examples are kept
apart and are *never* given to the reasoning engine: benchmarks use them to
measure generalisation and to calibrate confidence.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any, List, Optional, Sequence, Tuple

from ..representation import types as T


def _default_vars(t):
    """Replace unresolved type variables (e.g. from empty lists) by int."""
    return T.substitute(t, {v: T.INT for v in T.free_vars(t)})


def normalize_value(v):
    """Convert user-facing values (lists, strings) to ACR runtime values.

    A Python string of length one is ambiguous (a character or a one-letter
    string). On its own it is read as a character; inside a list that also
    holds longer strings it is read as a string. Use :func:`normalize_column`
    to resolve the ambiguity across examples.
    """
    if isinstance(v, bool) or isinstance(v, int):
        return v
    if isinstance(v, str):
        return v if len(v) == 1 else tuple(v)
    if isinstance(v, (list, tuple)):
        if any(isinstance(e, str) and len(e) != 1 for e in v):
            return tuple(tuple(e) if isinstance(e, str) else normalize_value(e) for e in v)
        return tuple(normalize_value(e) for e in v)
    raise TypeError(f"unsupported value {v!r}")


def normalize_column(values: Sequence[Any]) -> List[Any]:
    """Normalise the values found at one position (an input slot or the output).

    If any string in the column has a length other than one, every string in
    the column is read as a string (a list of characters); otherwise the
    column is read as characters. ``("abc" -> "cba", "Q" -> "Q")`` is
    therefore a string task, not a type error.
    """
    as_text = any(isinstance(v, str) and len(v) != 1 for v in values)
    return [tuple(v) if as_text and isinstance(v, str) else normalize_value(v)
            for v in values]


@dataclass
class Task:
    name: str
    examples: List[Tuple[Tuple[Any, ...], Any]]
    domain: str = "general"
    hidden: List[Tuple[Tuple[Any, ...], Any]] = field(default_factory=list)
    input_types: Optional[Tuple] = None
    output_type: Any = None
    meta: dict = field(default_factory=dict)
    context: str = "local"

    def __post_init__(self):
        if not self.examples:
            raise ValueError("a task needs at least one example")
        n_in = len(self.examples[0][0])
        if any(len(ins) != n_in for ins, _ in self.examples):
            raise ValueError("all examples must have the same number of inputs")
        visible = self.examples
        if self.input_types is None:
            self.input_types = tuple(
                _default_vars(T.unify_value_types([ins[i] for ins, _ in visible]))
                for i in range(n_in)
            )
        if self.output_type is None:
            self.output_type = _default_vars(
                T.unify_value_types([out for _, out in visible]))
        self.input_types = tuple(self.input_types)

    @property
    def n_inputs(self) -> int:
        return len(self.input_types)

    def signature(self) -> str:
        """Content hash used for exact episodic recall."""
        h = hashlib.sha1()
        h.update(repr(tuple(T.show(t) for t in self.input_types)).encode())
        h.update(T.show(self.output_type).encode())
        for ins, out in sorted(self.examples, key=repr):
            h.update(repr((ins, out)).encode())
        return h.hexdigest()[:20]

    def evaluation_signature(self) -> str:
        """Exact evaluation inputs. Only the gate consumes this identifier."""
        payload = (self.domain, self.type_signature(), self.examples, self.hidden)
        return hashlib.sha256(repr(payload).encode()).hexdigest()

    def type_signature(self) -> str:
        ins = ", ".join(T.show(t) for t in self.input_types)
        return f"({ins}) -> {T.show(self.output_type)}"

    @classmethod
    def from_pairs(cls, name: str, pairs: Sequence[Tuple[Any, Any]], **kw) -> "Task":
        """Convenience constructor for single-input tasks given as (in, out)."""
        ins = normalize_column([i for i, _ in pairs])
        outs = normalize_column([o for _, o in pairs])
        return cls(name, [((i,), o) for i, o in zip(ins, outs)], **kw)
