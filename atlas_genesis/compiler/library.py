"""The cognitive library: innate operators plus compiled abstractions.

A Library is immutable from the outside: adding an abstraction returns a new
Library. This makes sandboxed evaluation of a proposed change trivial (the
production library is never touched) and makes rollback a pointer swap.
"""
from __future__ import annotations

import hashlib
from typing import Dict, Iterable, List, Optional, Sequence

from ..representation import types as T
from ..representation.expr import concept_id, parse_sexpr, to_sexpr
from ..representation.interpreter import compile_template
from ..representation.operators import BASE_OPERATORS, Operator


class Library:
    def __init__(self, abstractions: Iterable[Operator] = (),
                 base: Sequence[Operator] = BASE_OPERATORS):
        self.base: List[Operator] = list(base)
        self.abstractions: List[Operator] = list(abstractions)
        self._by_name: Dict[str, Operator] = {}
        for op in self.base + self.abstractions:
            if op.name in self._by_name:
                raise ValueError(f"duplicate operator name {op.name}")
            self._by_name[op.name] = op

    # ----------------------------------------------------------------- access
    def get(self, name: str) -> Operator:
        try:
            return self._by_name[name]
        except KeyError:
            raise KeyError(f"unknown operator {name!r}") from None

    def has(self, name: str) -> bool:
        return name in self._by_name

    def operators(self) -> List[Operator]:
        """Operators available to search (archived abstractions excluded)."""
        return self.base + [a for a in self.abstractions if not a.meta.get("archived")]

    def active_abstractions(self) -> List[Operator]:
        return [a for a in self.abstractions if not a.meta.get("archived")]

    def __len__(self) -> int:
        return len(self._by_name)

    @property
    def version(self) -> str:
        if not self.abstractions:
            return "base"
        h = hashlib.sha1()
        for op in sorted(self.abstractions, key=lambda o: o.name):
            h.update(op.name.encode())
            h.update(to_sexpr(op.body).encode())
            h.update(b"A" if op.meta.get("archived") else b"-")
        return h.hexdigest()[:12]

    # ---------------------------------------------------------------- changes
    def with_abstraction(self, op: Operator) -> "Library":
        return Library(self.abstractions + [op], self.base)

    def with_archived(self, name: str, archived: bool = True) -> "Library":
        """Archive (or restore) an abstraction. Its definition stays resolvable,
        so programs that use it keep working, but search no longer tries it."""
        out = []
        for a in self.abstractions:
            if a.name == name:
                meta = dict(a.meta)
                meta["archived"] = archived
                a = Operator(a.name, a.params, a.ret, a.fn, gloss=a.gloss,
                             kind=a.kind, body=a.body, meta=meta)
            out.append(a)
        return Library(out, self.base)

    # ---------------------------------------------------------- persistence
    def to_records(self) -> List[dict]:
        return [abstraction_record(op) for op in self.abstractions]

    @classmethod
    def from_records(cls, records: Iterable[dict]) -> "Library":
        lib = cls()
        for r in records:
            op = make_abstraction(
                parse_sexpr(r["body"]),
                [T.parse(p) for p in r["params"]],
                T.parse(r["ret"]),
                lib,
                name=r["name"],
                meta=r.get("meta") or {},
            )
            lib = lib.with_abstraction(op)
        return lib


def abstraction_record(op: Operator) -> dict:
    return {
        "name": op.name,
        "body": to_sexpr(op.body),
        "params": [T.show(p) for p in op.params],
        "ret": T.show(op.ret),
        "meta": op.meta,
    }


def make_abstraction(body, params, ret, lib: Library, name: Optional[str] = None,
                     meta: Optional[dict] = None) -> Operator:
    """Compile an ACR template into a reusable, executable Operator."""
    name = name or ("abs_" + concept_id(body, "abstraction")[:6])
    fn = compile_template(body, lib)
    if not params:
        # A closed fragment: evaluate lazily but only once.
        cache: list = []

        def thunk():
            if not cache:
                cache.append(fn())
            return cache[0]

        call = thunk
    else:
        call = fn
    gloss = "{" + "}, {".join(str(i) for i in range(len(params))) + "}" if params else ""
    return Operator(name, params, ret, call, gloss=f"{name}({gloss})" if params else name,
                    kind="abstraction", body=body, meta=dict(meta or {}))
