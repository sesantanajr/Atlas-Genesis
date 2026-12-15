# Memory

> Source: [`memory/store.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/memory/store.py) over the [Universal Cognitive Substrate](https://github.com/sesantanajr/Atlas-Genesis/wiki/Universal-Cognitive-Substrate) · Demo: [`examples/knowledge_memory.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/examples/knowledge_memory.py)

## Where information lives

| Store | Content | Scope |
| --- | --- | --- |
| Personal SQLite database | Procedures, conversations, logic statements, notes, preferences, ratings and selected web evidence | Per user. Logic and history are scoped to the conversation. |
| Read-only SQLite collection | Indexed titles and introductions in Portuguese | Shared edition installed with the program |
| Working memory | Downloaded page text and temporary search index | Index closed after a research task. Recent responses can remain in RAM. |

[Personal retention and conflicts](https://github.com/sesantanajr/Atlas-Genesis/wiki/Offline-Library) · [Rotas e fontes](https://github.com/sesantanajr/Atlas-Genesis/wiki/Research-and-Knowledge) · [Backup](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App)

## How the procedural engine remembers

The original v0.1 substrate combines recall, reuse, compilation, versioning, confidence calibration and strategy statistics in the personal database. This section covers that engine.

## Dimensions

| Dimension (specification §10) | v0.1 implementation | Status |
|---|---|---|
| Semantic — facts and concepts | `facts` with predicates, sources, confidence and epistemic status; concept `nodes` | implemented |
| Episodic — experiences and events | `episodes`: task, examples, program, strategy, effort, confidence, feedback, library version | implemented |
| Procedural — ways of solving problems | versioned library of abstractions (`library_versions`) + solved programs indexed by type signature (used by reuse) | implemented |
| Causal — cause and effect | action programs induced from interventions by the [world model](https://github.com/sesantanajr/Atlas-Genesis/wiki/World-Model); their episodes are stored, but no causal graph is persisted | minimal |
| Temporal — evolution of states and information | validity intervals of facts, timestamps, library lineage (`parent`) | implemented |
| Abstract — generalised patterns | `abstraction` nodes with `derived_from` links to the tasks they came from | implemented |
| Metacognitive — limitations, errors, strategies | `meta`: calibrator weights, per-domain strategy statistics, rejected templates; per-episode features and feedback | implemented |
| Operational — temporary processing state | the enumerator's value bank (in RAM, per task, discarded afterwards); consolidation bookkeeping in `meta` | partial |

## Epistemic status and contradictions

Every fact carries one of five statuses: `verified`, `reported` (from a third party), `hypothesis`, `inferred` and `obsolete`, plus a source and a confidence.

Predicates can be declared **functional** — at most one value at a time (a country's capital, for example). When a new fact conflicts with a current one on a functional predicate:

- if both have a start of validity and the new one starts later, it is a **succession**, not a contradiction: the old fact receives an end of validity (`valid_to`);
- otherwise both facts are flagged **contested** and kept side by side — nothing is overwritten.

`resolve(subject, predicate)` decides a contradiction by weight of evidence: score = status weight × confidence, with weights verified 1.0, reported 0.6, inferred 0.5, hypothesis 0.3, obsolete 0. The winner is un-flagged, the losers become `obsolete`, and the decision is written to the audit log. A tie returns no winner: the question is genuinely undecidable with the evidence at hand.

Example ([`examples/knowledge_memory.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/examples/knowledge_memory.py)):

| Assertion | Status, confidence, source | Effect |
|---|---|---|
| capital(brazil) = salvador, from 1549 | verified, 0.9, history book | — |
| capital(brazil) = rio, from 1763 | verified, 0.9, history book | succession: salvador's validity ends in 1763 |
| capital(brazil) = brasilia, from 1960 | verified, 0.95, atlas | succession: rio's validity ends in 1960 |
| population_rank(sao_paulo) = 1 | reported, 0.8, website A | — |
| population_rank(sao_paulo) = 2 | hypothesis, 0.4, forum post | contradiction: both kept and flagged |

Queries at a point in time return the fact valid then (rio in 1800, brasilia in 2000). Resolution picks "1" from website A (0.6 × 0.8 = 0.48 against 0.3 × 0.4 = 0.12), marks the forum post obsolete, and the audit chain still verifies.

## Procedural memory and the library

- **Versions.** Each library state is stored with its content-hash version (`base` when there are no abstractions), its parent version, its records (name, body, signature, metadata), the change that produced it and the evidence for it. Exactly one version is `active`; earlier ones become `superseded`.
- **Rollback.** `rollback(version)` re-activates any stored version (the previous active one is marked `rolled_back`), also available from the CLI.
- **Usage.** When a solved program uses an abstraction, the program node is linked to it and its usage counter grows. Usage orders the search (most used first) and drives archival.
- **Reuse index.** Solved programs are indexed by the type signature of their task, most frequently used first.

## Growth control

The specification asks memory growth to be governed by relevance, utility, recurrence, reliability and generalisation capacity, and to archive rarely used experience without discarding important information:

| Mechanism | What it controls |
|---|---|
| Corpus filters (search solutions only, no negative feedback) | reliability of what is compiled |
| MDL gain + `min_tasks` | recurrence and generality of what becomes an abstraction |
| Evolution gate | measurable utility of every library change |
| Archival of unused abstractions (gated) | the size of the active search space, without deleting definitions |
| Episode deduplication | exact duplicates (same task signature, program and outcome) are merged |
| Feedback flags | episodes marked incorrect are excluded from recall, reuse and compilation |
| Obsolete status, version history | nothing is silently deleted |

## Persistence

The procedural state lives in one SQLite file (write-ahead logging for on-disk databases). Competence survives a restart: a new `AtlasGenesis` opened on the same file finds its active library, calibration and episodes (`test_competence_survives_restart`). Everything is stored as text — s-expressions, type strings, JSON — never as pickled objects, so a memory file can move between machines and operating systems.

## Limitations of the v0.1 procedural engine

- Recall is exact and reuse is purely structural; there is no similarity-based retrieval.
- The semantic fact store is not yet used by the reasoning engine.
- No forgetting policy for episodes beyond deduplication; long-running instances will need one.
- The causal dimension is minimal: action models live in the `WorldModel` object; re-inducing them from the same observations after a restart is answered by recall.
