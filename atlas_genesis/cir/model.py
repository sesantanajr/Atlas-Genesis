"""Cognitive Intermediate Representation (CIR) for declarative content, v0.1.

The ACR (docs/acr-specification.md) represents *procedures*. The CIR
represents what is *said*: facts, rules, questions and goals, each with the
sentence and source it came from. Structure and relation names (for example
``depends_on``) are shared by Portuguese and English; class and property
names are still the words of the sentence that introduced them, so
"crítico" and "critical" are different predicates until a lexicon maps them.

Canonical text (used for display, tests and serialisation)::

    servidor_de_producao(srv-db1)                   fact
    not critico(srv-web2)                           negative fact (strong negation)
    critico(?x) :- servidor_de_producao(?x)         rule; body atoms sorted
    ? critico(?x), servidor(?x)                     question; atoms sorted
    goal prevent "..."; preserve "..."              goal with a constraint
    why                                             request for an explanation

Constants are folded to lower-case ASCII and double-quoted when they contain
characters other than ``[a-z0-9_.-]``; variables start with ``?``.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

CIR_VERSION = "0.1"

_PLAIN = re.compile(r"^[a-z0-9_.\-]+$")


def fold(text: str) -> str:
    """Lower-case ASCII without accents ("Produção" -> "producao")."""
    folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return " ".join(folded.lower().split())


def show_term(term: str) -> str:
    if term.startswith("?") or _PLAIN.match(term):
        return term
    return '"' + term.replace('"', "'") + '"'


@dataclass(frozen=True)
class Atom:
    predicate: str
    args: Tuple[str, ...]
    positive: bool = True

    def negate(self) -> "Atom":
        return Atom(self.predicate, self.args, not self.positive)

    @property
    def ground(self) -> bool:
        return not any(a.startswith("?") for a in self.args)

    def variables(self) -> set:
        return {a for a in self.args if a.startswith("?")}

    @property
    def key(self) -> tuple:
        return (self.positive, self.predicate, self.args)

    def text(self) -> str:
        sign = "" if self.positive else "not "
        return f"{sign}{self.predicate}({', '.join(show_term(a) for a in self.args)})"

    def __str__(self) -> str:
        return self.text()


@dataclass(frozen=True)
class Rule:
    head: Atom
    body: Tuple[Atom, ...]

    def __post_init__(self):
        if not self.body:
            raise ValueError("a rule needs at least one condition")
        body_vars = set().union(*(b.variables() for b in self.body))
        if not self.head.variables() <= body_vars:
            raise ValueError("every variable of the conclusion must occur in a condition")

    def text(self) -> str:
        return f"{self.head.text()} :- {', '.join(sorted(b.text() for b in self.body))}"

    @property
    def id(self) -> str:
        return "r" + hashlib.sha1(self.text().encode("utf-8")).hexdigest()[:10]

    def __str__(self) -> str:
        return self.text()


@dataclass(frozen=True)
class Goal:
    intent: str                                   # prevent | allow | ensure | enable | disable
    target: str                                   # folded text of the object of the goal
    constraints: Tuple[Tuple[str, str], ...] = ()  # (kind, folded text), e.g. ("preserve", ...)

    def text(self) -> str:
        out = f'goal {self.intent} "{self.target}"'
        for kind, what in self.constraints:
            out += f'; {kind} "{what}"'
        return out


@dataclass
class Statement:
    kind: str                         # fact | rule | query | goal | why
    atom: Optional[Atom] = None
    rule: Optional[Rule] = None
    query: Tuple[Atom, ...] = ()
    goal: Optional[Goal] = None
    text: str = ""                    # the sentence it came from
    lang: str = ""
    source: str = "user"              # user | page:<address> | test ...
    names: Dict[str, str] = field(default_factory=dict)  # constant -> surface form

    def reading(self) -> str:
        if self.kind == "fact":
            return self.atom.text()
        if self.kind == "rule":
            return self.rule.text()
        if self.kind == "query":
            return "? " + ", ".join(sorted(a.text() for a in self.query))
        if self.kind == "goal":
            return self.goal.text()
        if self.kind == "why":
            if not self.query:
                return "why"
            return "why " + ", ".join(sorted(a.text() for a in self.query))
        raise ValueError(f"unknown statement kind {self.kind!r}")

    def to_dict(self) -> dict:
        return {"cir": CIR_VERSION, "kind": self.kind, "reading": self.reading(),
                "text": self.text, "lang": self.lang, "source": self.source}
