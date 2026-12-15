"""A reading-and-reasoning loop over the CIR (v5.0 Phase 0 vertical slice).

``CIRSession.say(text)`` reads one sentence with the controlled compiler
(cir.semantic) and tells or asks the knowledge base (cir.reasoner):

* facts and rules are stored with the sentence and the source that stated
  them;
* questions are answered with four truth values; "Por quê?" / "Why?" returns
  the chain of rules and stated facts behind the last answer;
* goals are recorded together with what the knowledge base does not know
  about them - Phase 0 has no planner for goals;
* a new predicate that differs from a known one only by gender or number
  ("critica" / "critico") produces a clarifying question, never a merge;
* a statement that creates a contradiction is reported with the stated facts
  on each side.

``learn_concept(predicate)`` turns the examples stated as facts
("arara, osso e radar são palíndromos"; "casa e bola não são palíndromos")
into a learned predicate (concepts.formation) that then decides the same
predicate for names it has not seen.

The dialogue agent uses the controlled subset only after an explicit logic prefix.
"""
from __future__ import annotations

import time
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from .model import Atom, Statement
from .reasoner import BOTH, FALSE, TRUE, UNKNOWN, KnowledgeBase
from .semantic import SemanticCompiler

_TEXT = {
    "pt": {
        "abstain": "Não entendi com segurança ({reason}). Nada foi registrado.",
        "fact": "Registrado: {reading}.",
        "rule": "Regra registrada: {reading}.",
        TRUE: "Sim.",
        FALSE: "Não.",
        BOTH: "Contraditório: há suporte para sim e para não.",
        UNKNOWN: "Não sei: nada do que foi dito sustenta a resposta nem o contrário.",
        "incomplete": "Não sei: o raciocínio parou no limite de orçamento.",
        "rows": "{items}.",
        "none": "Nenhum caso conhecido.",
        "no_last": "Não há resposta anterior para explicar.",
        "no_support": "Nada sustenta {atom} nem o contrário.",
        "goal": "Objetivo registrado: {reading}.",
        "goal_unknown": ("Não há fatos, regras ou habilidades sobre {terms}: não consigo "
                         "planejar nem verificar este objetivo."),
        "similar": "'{new}' é parecido com {known}; mantive separados. São a mesma coisa?",
        "related": ("Conheço {known}, mas não sei se isso implica '{new}'. Se sim, diga, por "
                    "exemplo: \"Todo {example} é um {word}.\""),
        "unknown_pred": "Não conheço '{pred}'.",
        "contradiction": "Contradição em {atom}. A favor: {pro}. Contra: {con}.",
        "and": " e ",
    },
    "en": {
        "abstain": "I could not read that safely ({reason}). Nothing was recorded.",
        "fact": "Recorded: {reading}.",
        "rule": "Rule recorded: {reading}.",
        TRUE: "Yes.",
        FALSE: "No.",
        BOTH: "Contradictory: there is support for yes and for no.",
        UNKNOWN: "I don't know: nothing that was said supports the answer or its opposite.",
        "incomplete": "I don't know: reasoning stopped at its budget.",
        "rows": "{items}.",
        "none": "No known case.",
        "no_last": "There is no previous answer to explain.",
        "no_support": "Nothing supports {atom} or its opposite.",
        "goal": "Goal recorded: {reading}.",
        "goal_unknown": ("There are no facts, rules or skills about {terms}: I cannot plan or "
                         "check this goal."),
        "similar": "'{new}' looks like {known}; I kept them apart. Are they the same?",
        "related": ("I know {known}, but not whether that implies '{new}'. If it does, say, "
                    "for example: \"Every {example} is a {word}.\""),
        "unknown_pred": "I don't know '{pred}'.",
        "contradiction": "Contradiction on {atom}. For: {pro}. Against: {con}.",
        "and": " and ",
    },
}


def conjunction(values: Sequence[str]) -> str:
    """Meet in the truth order of Belnap's four values (unknown ∧ both = false)."""
    out = TRUE
    for v in values:
        v = UNKNOWN if v.startswith(UNKNOWN) else v
        if out == TRUE:
            out = v
        elif v == TRUE or v == out:
            continue
        else:
            out = FALSE
    return out


class CIRSession:
    """Tell and ask in controlled Portuguese or English; learn concepts from examples."""

    def __init__(self, kb: Optional[KnowledgeBase] = None,
                 compiler: Optional[SemanticCompiler] = None, learner=None, lang: str = "pt"):
        self.kb = kb if kb is not None else KnowledgeBase()
        self.compiler = compiler or SemanticCompiler()
        self.learner = learner
        self.lang = lang
        self.concepts: Dict[str, object] = {}
        self.goals: List[dict] = []
        self.last: List[Atom] = []
        self.log: List[dict] = []

    def _t(self, lang: str, key: str, **kw) -> str:
        return _TEXT.get(lang, _TEXT["en"])[key].format(**kw)

    # --------------------------------------------------------------- input
    def say(self, text: str, lang: Optional[str] = None, source: str = "user") -> dict:
        reading = self.compiler.read(text, lang, source)
        lg = reading.lang or lang or self.lang
        out = {"text": text, "status": reading.status, "lang": lg,
               "readings": reading.readings(), "reason": reading.reason, "replies": [],
               "answers": [], "explanations": [], "notes": [], "clarify": [],
               "contradictions": []}
        if not reading.ok:
            out["replies"].append(self._t(lg, "abstain", reason=reading.reason))
            self.log.append(out)
            return out
        changes = any(st.kind in ("fact", "rule") for st in reading.statements)
        before = {c["atom"] for c in self.kb.contradictions()} if changes else set()
        for st in reading.statements:
            self.kb.remember_names(st.names)
            getattr(self, "_on_" + st.kind)(st, out, lg)
        if changes:
            for c in self.kb.contradictions():
                if c["atom"] not in before:
                    out["contradictions"].append(c)
                    out["notes"].append(self._t(lg, "contradiction", atom=c["atom"],
                                                pro="; ".join(c["for"]),
                                                con="; ".join(c["against"])))
        self.log.append(out)
        return out

    def _similar(self, predicate: str, out: dict, lg: str, exclude=()) -> None:
        sims = [p for p in self.kb.similar_predicates(predicate) if p not in exclude]
        if sims:
            out["clarify"].append({"new": predicate, "known": sims})
            out["notes"].append(self._t(lg, "similar", new=predicate,
                                        known=", ".join(f"'{s}'" for s in sims)))
        related = [p for p in self.kb.related_predicates(predicate) if p not in exclude]
        if related:
            word = predicate.replace("_", " ")
            example = related[0].replace("_", " ")
            out["clarify"].append({"new": predicate, "related": related})
            out["notes"].append(self._t(lg, "related", new=predicate,
                                        known=", ".join(f"'{r}'" for r in related),
                                        example=example, word=word))

    def _on_fact(self, st: Statement, out: dict, lg: str) -> None:
        if st.atom.predicate not in self.kb.predicates():
            self._similar(st.atom.predicate, out, lg)
        self.kb.tell_fact(st.atom, st.source, st.text)
        out["replies"].append(self._t(lg, "fact", reading=st.reading()))

    def _on_rule(self, st: Statement, out: dict, lg: str) -> None:
        known = self.kb.predicates()
        own = {a.predicate for a in (st.rule.head,) + st.rule.body}
        for a in (st.rule.head,) + st.rule.body:
            if a.predicate not in known:
                self._similar(a.predicate, out, lg, exclude=own)
                known = dict(known, **{a.predicate: len(a.args)})
        self.kb.tell_rule(st.rule, st.source, st.text)
        out["replies"].append(self._t(lg, "rule", reading=st.reading()))

    def _on_query(self, st: Statement, out: dict, lg: str) -> None:
        atoms = list(st.query)
        known = self.kb.predicates()
        for a in atoms:
            if a.predicate not in known:
                out["notes"].append(self._t(lg, "unknown_pred", pred=a.predicate))
                self._similar(a.predicate, out, lg)
        if all(a.ground for a in atoms):
            answers = [self.kb.ask(a) for a in atoms]
            value = conjunction([x["value"] for x in answers])
            if value == UNKNOWN and any(not x["complete"] for x in answers):
                key = "incomplete"
            else:
                key = value
            out["answers"].append({"value": value, "atoms": [a.text() for a in atoms]})
            out["replies"].append(self._t(lg, key))
            self.last = atoms
            return
        rows = self.kb.query(atoms)
        variables = sorted({v for a in atoms for v in a.variables()})
        items = []
        for row in rows:
            shown = ", ".join(self.kb.names.get(row["bindings"][v], row["bindings"][v])
                              for v in variables)
            items.append(shown + (" (?)" if row["contested"] else ""))
        out["answers"].append({"rows": [r["bindings"] for r in rows],
                               "contested": [r["contested"] for r in rows]})
        out["replies"].append(self._t(lg, "rows", items="; ".join(items)) if items
                              else self._t(lg, "none"))
        self.last = [Atom(a.predicate, tuple(r["bindings"].get(x, x) for x in a.args),
                          a.positive) for r in rows[:5] for a in atoms]

    def _on_why(self, st: Statement, out: dict, lg: str) -> None:
        atoms = list(st.query) or self.last
        if not atoms:
            out["replies"].append(self._t(lg, "no_last"))
            return
        for a in atoms:
            lines = self.kb.explain(a)
            out["explanations"].append(lines)
            if lines:
                out["replies"].extend(lines)
            else:
                out["replies"].append(self._t(lg, "no_support", atom=a.text()))
        self.last = atoms

    def _on_goal(self, st: Statement, out: dict, lg: str) -> None:
        g = st.goal
        known = [set(p.replace("_", " ").split()) for p in self.kb.predicates()]
        known += [set(c.split()) for c in self.kb.constants()]
        phrases = [g.target] + [what for _, what in g.constraints]
        unknown = [p for p in phrases if not any(k and k <= set(p.split()) for k in known)]
        self.goals.append({"goal": g.text(), "text": st.text, "at": time.time(),
                           "unknown": unknown})
        out["replies"].append(self._t(lg, "goal", reading=st.reading()))
        if unknown:
            terms = self._t(lg, "and").join(f"'{p}'" for p in unknown)
            out["replies"].append(self._t(lg, "goal_unknown", terms=terms))

    # ------------------------------------------------------------ concepts
    def examples(self, predicate: str) -> Tuple[List[str], List[str]]:
        """Names stated to be (and not to be) instances of a unary predicate."""
        pos: List[str] = []
        neg: List[str] = []
        for f in self.kb.facts.values():
            a = f["atom"]
            if f["retracted_at"] is None and a.predicate == predicate and len(a.args) == 1:
                (pos if a.positive else neg).append(a.args[0])
        return pos, neg

    def learn_concept(self, predicate: str, *, pool: Sequence = (),
                      oracle: Optional[Callable[[object], bool]] = None, queries: int = 0,
                      strategy: str = "qbc", seed: int = 0):
        """Form a concept from the stated examples and let it decide ``predicate``.

        ``oracle`` answers the learner's questions; in an interactive session
        that is the user, in tests and benchmarks a labelled reference.
        """
        if self.learner is None:
            raise RuntimeError("learn_concept needs a ConceptLearner")
        pos, neg = self.examples(predicate)
        concept = self.learner.form(predicate, pos, neg, pool=pool, oracle=oracle,
                                    queries=queries, strategy=strategy, seed=seed)
        self.concepts[predicate] = concept
        if concept.program is not None:
            self.concept_changed(predicate)
        return concept

    def concept_changed(self, predicate: str) -> None:
        """(Re)attach a concept after it was formed, validated or refined."""
        concept = self.concepts[predicate]
        learner = self.learner
        if concept.program is None:
            self.kb.detach(predicate)
            return

        def decide(name: str) -> Optional[bool]:
            return learner.classify(concept, name)

        def detail() -> str:
            return (f"learned concept {concept.name} := {concept.definition} "
                    f"(revision {concept.revision}, {concept.status})")

        self.kb.attach(predicate, decide, detail)
