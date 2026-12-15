# Formal architecture and cognitive contracts — v5.0 Phase 0

*Atlas Genesis research programme · v5.0 Phase 0 · 2026-12-15*

This document states exactly what the Phase 0 components promise:

- their syntax;
- their semantics;
- their pre- and postconditions;
- the properties that hold, and why;
- the properties that do not hold.

It describes the code as it is on this branch, not the v5.0 target.

The code is in:

- [cir/model.py](../../atlas_genesis/cir/model.py), [cir/reasoner.py](../../atlas_genesis/cir/reasoner.py), [cir/semantic.py](../../atlas_genesis/cir/semantic.py), [cir/session.py](../../atlas_genesis/cir/session.py);
- [concepts/formation.py](../../atlas_genesis/concepts/formation.py);
- [representation/hdc.py](../../atlas_genesis/representation/hdc.py).

Where a v5.0 requirement is not met, the contract says so.

---

## 1. Architecture of the vertical slice

```mermaid
flowchart LR
    U["Sentence (pt-BR / en)"] --> SC["SemanticCompiler.read"]
    SC -->|"ABSTAIN + reason"| R["Reply: not understood, nothing recorded"]
    SC -->|"OK: Statements (CIR)"| S["CIRSession.say"]
    S -->|"fact / rule"| KB[("KnowledgeBase: facts (bitemporal), rules, attachments")]
    S -->|"query / why"| KB
    KB --> CL["Closure: semi-naive forward chaining, Belnap values, provenance, budgets"]
    CL --> A["Answer: true / false / both / unknown + explanation"]
    S -->|"learn_concept(pred)"| CLR["ConceptLearner.form / validate / refine"]
    CLR -->|"typed search"| EN["Enumerator + Library (ACR)"]
    CLR -->|"attach(pred, classify)"| KB
    CLR -->|"promote (validated only)"| G["Evolution gate (sandbox, policy, audit)"]
    G -->|"accepted"| LIB["Library + abs_name"]
    LIB --> ENG["ElasticEngine.solve: recall, reuse, tiered search"]
```

There is **one loop and no global workspace**. The session is the only coordinator. It owns the compiler, the knowledge base and, optionally, a concept learner bound to one Atlas instance. Everything above runs in one process and one thread.

The knowledge base lives in memory. Phase 0 does not persist facts, rules or concepts. A promoted concept is the exception: it becomes a library operator and is saved with the library in SQLite.

---

## 2. CIR v0.1

### 2.1 Syntax

```text
statement  ::= fact | rule | query | goal | why
fact       ::= literal                          -- ground (no variables)
literal    ::= [ "not " ] atom
atom       ::= predicate "(" term { ", " term } ")"
term       ::= constant | variable
variable   ::= "?" name
rule       ::= literal " :- " literal { ", " literal }
query      ::= "? " literal { ", " literal }
goal       ::= "goal " intent ' "' text '"' { "; " kind ' "' text '"' }
why        ::= "why" [ " " literal { ", " literal } ]
```

**Constants.** Constants are folded to lower-case ASCII, so `SAN-01` and `san-01` are the same constant. A constant is double-quoted when it contains characters outside `[a-z0-9_.-]`. The surface form of each constant is kept for replies.

**Rules.** A rule's body is non-empty. Every variable of the head must occur in the body (range restriction; `Rule.__post_init__` refuses anything else). The body is sorted, so the canonical text and the rule id (`r` + 10 hex characters of SHA-1) do not depend on word order.

**Predicates.**

- Relation names come from a fixed lexicon and are shared by both languages: `depends_on`, `requires`, `has`, `uses`, `runs_on`, `manages`, `contains`, `belongs_to`, `connects_to`.
- Class and property names are the folded words of the sentence. So `critico` and `critical` are different predicates until something maps them.

**Version.** `CIR_VERSION = "0.1"` is part of every serialised statement.

### 2.2 Semantics

A knowledge state at valid time *t* and record time *r* has three parts:

- the live facts **F**(*t*, *r*);
- the live rules **R**(*r*);
- the attachments **A**.

**Liveness.**

- A fact is *live* when both hold:
  - recorded_at ≤ *r* and it was not retracted by *r* (with no `as_of`, it is not retracted at all);
  - valid_from ≤ *t* < valid_to, where each bound is optional.
- A rule is live under the same record-time condition.

**Signed literals.** `not p(c)` is read as a positive atom of a separate predicate *p⁻*. This is *strong* (classical) negation in the sense of Gelfond & Lifschitz (1991), with no consistency constraint. It is not negation as failure: no rule can test that something is *not known*.

**Closure.** Under this reading, **F** ∪ **R** is a definite (Horn) program without function symbols. Its least Herbrand model *C* exists, is unique and is finite, because every derived argument is a constant that already appears in **F** or in a rule head. *C* is the closure. An attachment *a* for predicate *p* contributes the literal *p*(*c*) or *p⁻*(*c*) for each constant *c* of the state on which *a*(*c*) is `True` or `False`.

**Answers.** For a ground atom *b* the answer is one of Belnap's four values (Belnap 1977):

| *b* ∈ *C* | *b⁻* ∈ *C* | Answer |
|---|---|---|
| yes | no | `true` |
| no | yes | `false` |
| yes | yes | `both`: a contradiction, reported with the stated facts behind each side |
| no | no | `unknown` (open world); `unknown (incomplete)` if the closure was cut by a budget |

**Conjunction.** A conjunctive question (`CIRSession`) is answered with the meet in Belnap's truth order: F < N, B < T, with N and B incomparable. So unknown ∧ both = false. A conjunction is true only if every part is true.

**Computation.** `KnowledgeBase.closure` is semi-naive forward chaining:

- each round fires only rule instances that use at least one literal new in the previous round;
- joins go through an index on (sign, predicate, argument position, value);
- literals found in a round are added at the end of the round, so a literal's first support is a shallowest derivation.

### 2.3 Properties

**P1 — Soundness of partial results.**

- What holds: every literal in a closure, complete or not, is in the least model.
- Why: a budget only stops the fixpoint iteration early. It never adds a literal.
- In practice:
  - `true`, `false` and `both` answers from an incomplete closure are sound;
  - `unknown (incomplete)` is never reported as `false`.

**P2 — Locality of contradictions (complete closures).**

- Claim: let *C* be the closure of a state and *C′* the closure after adding one fact φ. The answer for an atom *b* can change only if *b* or *b⁻* is in *C′* \ *C*. Every derivation of such a literal uses φ.
- Proof sketch:
  1. The least-model operator is monotone, so *C* ⊆ *C′*.
  2. A literal of *C′* with a derivation that does not use φ is already in *C*.
- Consequence: a contradiction on one atom changes only the atoms in its *forward cone*. There is no rule that derives everything from a contradiction (no "explosion").
- Limits:
  - P2 does **not** hold for closures cut by a budget: which literals are reached before the budget runs out can change when a fact is added.
  - H16 (c) tests P2 empirically on complete closures.

**P3 — Termination.**

- What holds: the closure terminates.
- Why: the Herbrand base is finite, so the closure has at most |predicates| × |constants|^arity literals.
- What else bounds it: `max_derived` (default 200,000) and `max_rounds` (default 1,000) bound it further. The [H16 chain experiment](../../experiments/phase0-v5/REPORT.md#5-h16--deduction-at-scale-and-local-contradictions) shows the budget being hit.

**P4 — Provenance.**

- What holds: every literal has a support.
- The kinds of support:
  - `asserted`: the fact id, with its sentence, source and record time;
  - `derived`: the rule id, plus its premises;
  - `computed`: the concept's definition and revision.
- How it is used:
  - `grounds()` collects the stated facts and computations behind a literal;
  - `explain()` prints the support tree, at most 8 levels deep.
- Only the first support is kept, so an explanation shows *one* shallowest derivation, not all of them.

**P5 — Bitemporality.**

- What holds: retraction closes a record interval and deletes nothing.
- How it is used: `ask(…, at=t, as_of=r)` answers "what did we believe at *r* about time *t*".
- Cost: when any fact has a valid-time bound, the closure is not cached and is recomputed on every question (H16 measures the cost without valid times).

**Not provided.** The v5.0 CIR (§5) also asks for things v0.1 does not provide:

- events and states with duration;
- plans and actions;
- pre- and postconditions;
- quantifiers other than universal rules;
- degrees of uncertainty;
- expected and observed results;
- hypervectors as an auxiliary representation.

The vocabulary is not yet language-independent. Relation names are shared, but class names are words.

---

## 3. Component contracts

### 3.1 `SemanticCompiler.read(text, lang=None, source="user") -> Reading`

| | |
|---|---|
| **Pre** | `text` is a string. `lang` is `None`, `"pt"` or `"en"`; any other value raises `ValueError`. |
| **Post** | `status` is `OK` or `ABSTAIN`. With `ABSTAIN`: no statements and a non-empty `reason`. With `OK`: one or more statements, each with the original text, language, source and the surface form of each constant. |
| **Guarantees** | Pure: no state, no side effects. Deterministic. It abstains when it cannot decide: a whole family of constructions it does not cover triggers abstention. That covers quantifiers other than *todo/todos/nenhum* and *every/all/no*, modality, tense and time expressions, frequency, comparison, disjunction, counting, pronouns, negated relative clauses, conditionals and several sentences at once. It also abstains when two languages parse with different readings. |
| **Does not guarantee** | That a reading is what the speaker meant. The misreading rate is measured, not proven (H15). |
| **Known gaps (v5.0 §6)** | No adaptive grammar, reference resolution, named-entity recognition, pragmatics or context. HDC is not used. |

### 3.2 `KnowledgeBase`

| Operation | Contract |
|---|---|
| `tell_fact(atom, source, text, valid_from, valid_to, recorded_at) -> id` | **Pre:** the atom is ground. **Post:** the fact is stored with its record time; the cached closure is dropped. Nothing is overwritten or deleted. |
| `tell_rule(rule, source, text, recorded_at) -> id` | **Pre:** the rule is range-restricted with a non-empty body (enforced by `Rule`). Idempotent per rule id while the rule is live. |
| `retract(id, at)` | Closes the record interval of a fact or rule. History is kept. Raises `KeyError` for unknown ids. |
| `attach(pred, fn, detail)` | `fn(constant) -> True / False / None` must be pure and fast. It is called for every constant at closure time, and again at question time for constants the closure has not seen. `detail` names the source in explanations. |
| `closure(at, as_of) -> Closure` | Follows §2.2. `complete` is false if and only if a budget stopped it. Cached only for current-time questions and only while no fact has valid-time bounds. |
| `ask(atom, at, as_of) -> dict` | **Pre:** the atom is ground. **Post:** `value` ∈ {`true`, `false`, `both`, `unknown`, `unknown (incomplete)`}, with the supports *for* and *against*. For a negative atom, the true and false values are swapped. |
| `query(atoms, …) -> rows` | All bindings that satisfy the conjunction (up to `limit`). Rows that rest on a contested literal are flagged. |
| `explain(atom) -> lines` | One support tree. Each line says whether the literal was stated (with the sentence and the date), derived (with the rule and its sentence) or computed (with the concept and its revision). |
| **Invariants** | Every literal has a support. Supports refer to live facts and rules. A stated fact is never replaced by a derived or computed literal: they coexist, and a disagreement is a reported contradiction. |

### 3.3 Concept (data)

A concept has these fields:

- `name`;
- `input_type` (an ACR type);
- `program`, the definition: an ACR predicate `x0 -> bool`, or `None`;
- `positives` and `negatives`;
- `status`;
- `confidence`;
- `revision`;
- `history`: one entry per revision, with the reason, definition, previous definition, number of examples, time and the questions asked;
- `evidence`:
  - candidates and CPU-seconds;
  - committee size and behaviours on the pool;
  - limitation;
  - validation report;
  - promotion decision.

The id is a content hash of the definition and the input type.

**Status transitions:**

```text
form ─┬─> hypothesis ──validate(no error, n ≥ 10)──> validated ──promote──> (gate decides)
      │        └──────validate(any error or undefined)──> contradicted
      └─> undefined (no consistent program within budget; the limitation says why)
refine(counterexample) ──> new revision ──> hypothesis | undefined
```

**`confidence` is not a calibrated probability for concepts.** It comes from the task calibrator, applied to features of the search. That calibrator was fitted on program-synthesis tasks, not on concepts. v5.0 §16 ("no arbitrary numbers as reliable probabilities") is therefore **not met** for concepts. Phase 0 reports held-out accuracy instead.

**Missing relative to v5.0 §7:**

- essential and contingent features;
- causal relations;
- a hypervector representation;
- calibrated confidence;
- applicability conditions;
- splitting and merging.

The missing applicability condition has a concrete consequence: an attached concept answers for every constant, including names outside its domain. The [hypotheses](hypotheses.md#4-scientific-risks) list this as risk R10.

### 3.4 `ConceptLearner`

| Operation | Contract |
|---|---|
| `form(name, positives, negatives, *, pool, oracle, queries, strategy, seed)` | **Pre:** at least one positive and one negative example; all values of one ACR type; `strategy` ∈ {`qbc`, `random`}. **Post:** the *smallest* program consistent with every example, by size order, or `undefined` with a limitation. **Budget:** at most (1 + `queries`) searches, each with at most `budget` + `alt_budget` candidates (60,000 + 4,000 by default), within the profile's CPU limit. **Queries:** at most `queries`. Query by committee asks about the pool value on which the consistent programs disagree most, and stops early when they agree on the whole pool. |
| `validate(concept, labelled, min_examples=10)` | Sets `validated` only if there is no error, no value is undefined and n ≥ 10. Otherwise sets `contradicted` and returns the counterexamples. |
| `refine(concept, value, label, pool)` | Does nothing if the current definition already agrees. Otherwise adds the counterexample, searches again and records a new revision. |
| `relation(a, b, values)` | An empirical relation on a sample: `equivalent`, `a_subsumed_by_b`, `b_subsumed_by_a`, `disjoint` or `overlap`. The result names its basis ("empirical, *n* values"). **It is never a proof.** |
| `usage_tasks(concept, labelled, …)` | Filter and count tasks whose outputs come from the given labels, not from the concept. |
| `promote(concept, tasks)` | Offers only validated concepts. The evolution gate decides on measured benefit. The proposal's risk is `low` (see [reconciliation §7](reconciliation.md#7-discrepancies-between-the-repositorys-documents-and-its-code), item 3). |

### 3.5 `CIRSession`

| Operation | Contract |
|---|---|
| `say(text)` | An abstained sentence records nothing and is answered with the reason. A read sentence is applied statement by statement. Contradictions that appear are reported with both sides. An unknown predicate is never silently merged with a similar one. The session says that it does not know the word, then: <ul><li>for a similar spelling, asks whether the two are the same;</li><li>for a compound class name, asks for the rule that relates them.</li></ul> |
| `learn_concept(pred, …)` | Uses only the stated facts of that unary predicate as examples. If a definition is found, it is attached so it decides the predicate. Any oracle answers are recorded in the concept's history. |
| **Reply rule** | Replies are templates filled with values, bindings and explanations from the knowledge base. There is no free text generation, so a reply cannot contain a fact the knowledge base does not hold (v5.0 §20). |

### 3.6 Skills (ACR abstractions) against v5.0 §10

| Field required by v5.0 | Present | Where |
|---|---|---|
| ID and version | yes | Operator name. Content-addressed program. Library version. |
| Purpose | partly | Generated English gloss (`describe`) |
| Input and output types | yes | Typed signature |
| Preconditions / postconditions | **no** | Types only. Runtime errors make the operator undefined on that value. |
| Dependencies | yes | Operators used |
| Security scope / side effects | n/a | Pure functions, evaluated inside sandbox value limits |
| Evidence | yes | Gate report, audit log |
| Positive and negative tests | partly | The gate's validation tasks. A concept's labelled examples. |
| Cost estimate | **no** | Only measured cost per episode |
| Efficacy indicators | partly | Use counts |
| Rollback | yes | Library versions, `rollback(version)` |

---

## 4. The vertical slice against the v5.0 cycle (§10)

| v5.0 step | Phase 0 slice | Status |
|---|---|---|
| 1. Understand the problem | Controlled compiler. Abstains outside its coverage. | partial |
| 2. Retrieve related knowledge | Closure over stated facts and rules. Did-you-mean and related-predicate notes. | partial |
| 3. Formulate hypotheses | The committee of consistent programs | yes, for concepts |
| 4. Select strategies | Fixed order. No strategy selection. | no |
| 5. Experiment in an authorised environment | Questions to an oracle (query by committee) | yes, in a narrow scope |
| 6. Evaluate results | Held-out validation | yes |
| 7–9. Extract patterns, generalise, synthesise a procedure | The smallest consistent ACR program | yes |
| 10. Generate tests | Usage tasks built from labelled values | partial |
| 11. Validate with independent examples | Held-out values; the gate's validation tasks | yes |
| 12. Consolidate the skill | Promotion through the gate | yes |
| 13. Monitor future results | Only through a stated fact that contradicts the concept, reported as a contradiction | partial |
| 14. Revise or invalidate | `refine` from a counterexample. Library rollback. | partial |

---

## 5. Outside these contracts

- Concurrency: everything is single-threaded.
- Persistence of the knowledge base and of concepts that were not promoted.
- Access control on statements: every `source` is trusted equally. [docs/security.md](../../docs/security.md) has the threat-model delta.
- Units, numbers and comparisons in statements: the compiler abstains on them.

---

## References

- Belnap, N. D. (1977). A useful four-valued logic. In J. M. Dunn & G. Epstein (Eds.), *Modern Uses of Multiple-Valued Logic* (pp. 5–37). Reidel.
- Gelfond, M., & Lifschitz, V. (1991). Classical negation in logic programs and disjunctive databases. *New Generation Computing*, 9(3–4), 365–385.
- Abiteboul, S., Hull, R., & Vianu, V. (1995). *Foundations of Databases*. Addison-Wesley. (Least-model semantics of Datalog; semi-naive evaluation.)
- Snodgrass, R. T., & Ahn, I. (1985). A taxonomy of time in databases. *Proceedings of ACM SIGMOD 1985*, 236–246. (Valid time and transaction time.)
