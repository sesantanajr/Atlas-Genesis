# Atlas Genesis — Architecture

## Application 0.8.0

The local command path is **Lab → cognitive worker → Conversation → typed CIR request → evidence or commitments → SQLite**. The worker is the only application writer. The pure reader records the actor scope, thread, intent, arguments, constraints and alternatives. Grounding checks the authorised host inventory and resolves times against the injected clock. A goal accepted by the controlled CIR session also becomes a durable commitment. Proof snapshots are keyed by answer ID within the thread.

The planner records a read-only condition, its source, UTC deadline, local zone, due time and revision. A worker pass checks at most 16 due goals every 15 seconds. A complete observation schedules a check in five minutes. Unavailable data schedules bounded backoff, and permission denial blocks the goal. Every change checks its revision and records an event. Repeated sample IDs have no second effect. A fresh sync is required to close an incident. The final record includes the latest valid sample, gaps and unresolved alerts.

An alert stores the observation time and the original time limit. Editing a goal keeps the incident's time reference intact. A separate SQLite baseline detects cohort replacement or a device clock going backwards. A configuration change can invalidate earlier samples. Routine successful readings stay in the audit trail and have no place in the change cursor. The Lab uses a scope-wide cursor and aggregates from a single read transaction. The companion uses its own goal allowlist. Both clients render the same restricted display fields with a standalone DOM module.

Conversation history stores one user and reply pair per rewrite. A goal reply retains its display snapshot and reference. Authoritative device state stays in the planner. A catalogue choice binds to the current thread, answer ID, original inventory and goal revision. Logic suggestions compile back to the actual inferred claim before being offered.

Procedural memory keeps one episode per attempt and one assessment per effective decision. It groups duplicates logically, retains competing programs and filters refuted versions during search. The gate solves visible inputs before consulting its separate validation identity. Cached CIR retractions recompute the affected predicates when safe. Time-dependent or incomplete closures retain the full path.

Adapters remain outside the core. The optional companion reads a scoped SQLite snapshot through an explicit goal allowlist. The Windows, Graph and OCR adapters are opt-in experiments. No deployment is included. See [ADR 0017](adr/0017-evidence-and-commitments.md), [ADR 0018](adr/0018-isolated-adapters.md), [ADR 0019](adr/0019-incremental-retraction.md), [ADR 0020](adr/0020-calibration-and-time.md) and the [measured results](../experiments/continuity-review/REPORT.md).

## Historical architecture (v0.1)

For the current application, see [Atlas Lab](lab.md), [storage and retention](offline-library.md), [controlled dialogue](conversation.md), [web research](research.md) and the [Windows host](windows-app.md). The architecture below is the original procedural baseline.

> **Scope.** This document describes the code in `atlas_genesis/` at version
> 0.1.0. It is descriptive, not aspirational: everything below exists and is
> exercised by the test suite, and what does not exist is listed in
> [§10](#10-intentionally-missing-in-v01). Where this document and the code
> disagree, the code is authoritative and the document has a bug.

Related documents: [ACR specification](acr-specification.md) ·
[Runtime](runtime.md) · [Metacognition](metacognition.md) ·
[Security](security.md) · [Benchmarks](benchmarks.md) ·
[Whitepaper](whitepaper.md) · [Architecture decision records](adr/) ·
[Measured results](../experiments/results/REPORT.md)

---

## 1. Design principles

| # | Principle | How v0.1 realises it | Spec section |
|---|---|---|---|
| P1 | **One integrated intelligence** | One `AtlasGenesis` instance owns one library, one memory, one engine configuration and one evolution gate. Lists, strings, integers, grids and world dynamics all go through the same code path. Recall, reuse and search are stages of one procedure, not agents. | §3, §8 |
| P2 | **Reasoning over an executable representation** | Problems, solutions, learned concepts and action models are ACR values and expressions: typed, total and sandboxed. Language is only an interface. | §6, §7 |
| P3 | **Effort is a measured quantity** | Every solve reports *candidates evaluated* (deterministic, hardware-independent) and CPU seconds. Budgets are explicit per resource profile. Failures report their cause. | §8, §19 |
| P4 | **Experience compiles into operators** | Validated solutions → anti-unification and MDL → typed abstractions → compiled closures that the search uses at cost 1. | §9 |
| P5 | **Every self-change is a hypothesis** | Library changes pass a sandboxed, regression-tested gate, and are versioned, audited and reversible. | §15 |
| P6 | **A fixed safety envelope** | The policy, resource limits and audit log are outside the set of things the system can propose to change. | §15 |
| P7 | **CPU-first and local** | Python standard library only. No GPU, no network access, no language model, zero external tokens. | §4, §7 |
| P8 | **Report what is measured** | Positive and negative results are produced by scripts and kept under `experiments/results/`. | §19, §20 |

---

## 2. Layered view

Atlas Genesis is a single Python package with six internal layers.
Dependencies mostly point downwards, with one deliberate exception: the
memory layer rebuilds `Library` objects, corpus items and tasks from stored
records, so it imports `compiler.library`, `compiler.abstraction` and
(lazily) `core.task`. Inside the core,
the evolution gate reuses the reasoning engine to evaluate candidate
libraries in a sandbox.

```mermaid
flowchart TB
    subgraph IF["Interface"]
        CLI["CLI: atlas_genesis/__main__.py"]
        LANG["Controlled language: language/controlled.py"]
        API["Python API: AtlasGenesis, Task"]
    end
    subgraph CORE["Cognitive core"]
        ATLAS["AtlasGenesis: core/atlas.py"]
        ENGINE["ElasticEngine: reasoning/engine.py"]
        ENUM["Enumerator: reasoning/enumerator.py"]
        COMP["Abstraction compiler: compiler/abstraction.py"]
        LIB["Library, immutable: compiler/library.py"]
        GATE["EvolutionGate: evolution/gate.py"]
        META["Calibrator and StrategyMonitor: metacognition/"]
        WORLD["WorldModel: world_model/model.py"]
    end
    subgraph REP["Representation (ACR)"]
        ACR["types.py, expr.py, operators.py, interpreter.py"]
    end
    subgraph MEMORY["Substrate and memory"]
        MEM["Memory: memory/store.py"]
        UCS["Substrate on SQLite: substrate/graph.py"]
    end
    subgraph SAFE["Policy, sandbox and compute"]
        POL["Policy and PolicyGuard: security/policy.py"]
        LIM["Value limits: sandbox/limits.py"]
        CMP["Resource profiles and Meter: compute/"]
    end
    subgraph VALID["Validation (offline)"]
        VAL["CEI and experiment harness: validation/"]
        CUR["Procedural curriculum: learning/curriculum.py"]
    end
    CLI --> LANG
    CLI --> ATLAS
    LANG --> API
    API --> ATLAS
    WORLD --> ATLAS
    ATLAS --> ENGINE
    ATLAS --> COMP
    ATLAS --> GATE
    ATLAS --> MEM
    ENGINE --> ENUM
    ENGINE --> META
    ENGINE --> MEM
    GATE --> ENGINE
    ENUM --> LIB
    COMP --> LIB
    LIB --> ACR
    ENUM --> ACR
    MEM --> UCS
    ENGINE --> POL
    GATE --> POL
    ATLAS --> POL
    ACR --> LIM
    ENGINE --> CMP
    VAL --> ATLAS
    VAL --> CUR
```

| Layer | What it contains | Key property |
|---|---|---|
| Interface | CLI (`solve`, `learn`, `stats`, `abstractions`, `history`, `rollback`, `profiles`), the controlled-language parser and renderer, and the public Python API | Language only *communicates*. Values are parsed with `ast.literal_eval`, so text is read as data and never executed. |
| Cognitive core | `AtlasGenesis` (orchestration, consolidation, feedback, rollback), `ElasticEngine` and `Enumerator` (reasoning), abstraction compiler and `Library`, `EvolutionGate`, calibration and strategy statistics, `WorldModel` | One instance owns one library, one memory and one gate. |
| Representation (ACR) | Types, expressions, the 61 base operators, the closure compiler | Every program terminates and every value is bounded. See the [ACR specification](acr-specification.md). |
| Substrate and memory | `Memory`, which provides the memory dimensions, on top of `Substrate`, a single SQLite file in WAL mode | Persistent across restarts. Versioned, with provenance and a hash-chained audit log. |
| Policy, sandbox, compute | Frozen `Policy` with fingerprint, value limits, resource profiles, measurement | Not reachable by self-modification. |
| Validation | Procedural curriculum, benchmark harness, CEI profile | Used by `benchmarks/` and the tests, never by the solve path |

---

## 3. Runtime paths

### 3.1 Solve path

`AtlasGenesis.solve(task, learn=True)` builds an `ElasticEngine` over the
current library and memory, runs `ElasticEngine.solve`, and, if `learn` is
true, writes the episode to memory.

```mermaid
flowchart TD
    T["Task: visible examples, inferred types"] --> R{"recall: same task signature solved before and not refuted?"}
    R -->|stored program fits| F["finish: abstractions used, features, calibrated confidence"]
    R -->|no| U{"reuse: stored procedures with the same type signature, up to 200"}
    U -->|one fits all examples| F
    U -->|none fits| S["elastic search: resumable Enumerator, cumulative budget tiers of the profile"]
    S -->|solution found| A["alternatives: extra budget min(alt_budget_cap, max(2000, candidates/4))"]
    A --> AM{"distinct behaviours of the alternatives on probe inputs"}
    AM -->|one| F
    AM -->|more than one| Q["ambiguous: confidence drops, a disambiguating query is proposed"]
    Q --> F
    S -->|budget, CPU deadline, bank cap or space exhausted| L["honest failure: limitation text and closest partial hypothesis"]
    F --> W["memory write if learn: episode row, task and program nodes, edges, use counts"]
    L --> W
```

1. **Recall** (`Memory.recall`): exact episodic recall by `Task.signature()`, a
   content hash of the types and the example set. The stored program must
   still fit the examples. Counted as one candidate.
2. **Reuse** (`Memory.procedures_for`): programs of solved, non-refuted
   episodes with the same type signature, most frequent first. Each check
   counts as one candidate.
3. **Search** (`Enumerator` driven by `ElasticEngine._solve`): typed bottom-up
   enumeration with observational equivalence, in cumulative budget tiers,
   with the policy clamp and a CPU deadline. See [Runtime](runtime.md).
4. **Ambiguity check** (`ElasticEngine._ambiguity`): a bounded extra search for
   other consistent programs. Their behaviours are compared on probe inputs;
   disagreement lowers confidence and yields a query.
5. **Finish** (`ElasticEngine._finish`): confidence comes from the
   `Calibrator` over observable features. See
   [Metacognition](metacognition.md).
6. **Memory write** (`Memory.record_episode`): an `episodes` row, a `task:` node,
   a `prog:` node, a `solved_by` edge, `uses` edges to abstractions, and
   abstraction use counters. Unsolved attempts are recorded too
   (`solved = 0`), so they can be revisited later.

### 3.2 Feedback path

`AtlasGenesis.feedback(result, correct)` sets `episodes.correct`. Episodes
marked incorrect are excluded from recall, reuse and the consolidation
corpus. If the result was solved and `learn_calibration` is on, one SGD step
updates the calibrator, whose weights are persisted in `meta`.

### 3.3 Consolidation and evolution path

`AtlasGenesis.consolidate(validation_tasks)` is explicit: the caller decides
when it runs (`should_consolidate()` is the trigger predicate; see
[Runtime §7](runtime.md#7-consolidation-scheduling)).

```mermaid
flowchart TD
    C["corpus: latest validated search solution per task, at most consolidation_corpus"] --> G["candidate templates: sub-programs plus pairwise anti-unification of same-head sub-programs"]
    G --> M["MDL ranking: approximate score, shortlist of 30, exact gain by rewriting the corpus"]
    M --> K{"gain at least min_gain and used by at least min_tasks distinct tasks?"}
    K -->|no| X["not proposed"]
    K -->|yes| TY["signature: anti-unification of the use-site signatures"]
    TY --> P["Proposal: add_abstraction, target library, risk low"]
    P --> AU{"PolicyGuard.authorize"}
    AU -->|forbidden| LOG["proposals table and audit entry"]
    AU -->|auto or human| SB["sandboxed evaluation: current vs candidate library on validation tasks, no memory"]
    SB --> D{"no regressions and (more correct or effort ratio at most 0.95)?"}
    D -->|yes, auto| V["new active library version, parent recorded"]
    D -->|yes, needs human| PA["pending_approval"]
    D -->|no| RJ["rejected, template skipped for retry_after_rounds rounds"]
    V --> LOG
    PA --> LOG
    RJ --> LOG
    LOG --> AR["archive unused abstractions, each through the gate"]
    AR --> RV["revisit never-solved tasks at tier 1 or lower, if something was promoted"]
    RV --> DD["deduplicate episodes, store last_consolidated_episode"]
```

| Step | Function | Default parameters (`AtlasConfig`) |
|---|---|---|
| Corpus | `Memory.corpus` | `profile.consolidation_corpus` (400 for `reference-12gb`) |
| Negative evidence | `rejected_templates` in `meta` | `retry_after_rounds = 2` |
| Proposals | `compiler.abstraction.propose_abstractions` | `max_new_abstractions = 4`, `min_tasks = 2`, `min_gain = 1.0`, `mdl_weight = 1.0` |
| Gate | `EvolutionGate.evaluate` | `max_regressions = 0`, `min_effort_gain = 0.05` |
| Versioning | `Memory.save_library` | previous active version becomes `superseded` |
| Archival | `AtlasGenesis._archive_unused` | `archive_after_rounds = 2`, zero recorded uses |
| Revisit | `AtlasGenesis._revisit_failures` | `revisit_limit = 12`, `revisit_max_tier = 1` |
| Trigger | `AtlasGenesis.should_consolidate` | `consolidate_min_new = 8` solved episodes |

Proposals are evaluated one at a time, each against the library that
includes the proposals already promoted in the same round. A proposal whose
body refers to an abstraction rejected earlier in the round is rejected
without evaluation.

### 3.4 World-model path

`WorldModel` (in `world_model/model.py`) frames the effect of each action as
a task, *state → next state*. It induces that task with the same
`AtlasGenesis.solve`, then uses the induced programs for prediction,
simulation, breadth-first planning and counterfactual comparison. When the
engine reports ambiguity, `explore()` performs the proposed query as an
intervention, at most 3 per action, and re-induces. No separate world-model
machinery exists.

---

## 4. The ACC cycle (spec §9) in code

The specification defines a 12-step Adaptive Cognitive Compilation flow. The
table maps each step to the code that implements it. **Partial** means that
the step exists in a narrower form than the specification describes.

| # | Step (spec §9) | Implementation | Status |
|---|---|---|---|
| 1 | Identify the problem | `language.controlled.parse_examples`, `core.task.Task` (types inferred, content signature) | **Partial.** Problems must be stated as input/output examples (programming by example). There is no open-ended problem identification from natural language. |
| 2 | Build an internal representation | `Task` → ACR values and types (`normalize_value`, `types.unify_value_types`). Hypotheses are ACR expressions. | Implemented for the ACR value domain (ints, bools, chars, nested lists) |
| 3 | Retrieve relevant concepts | `Memory.recall` (exact signature), `Memory.procedures_for` (same type signature), `ElasticEngine.operator_order` (abstractions first, most used first) | **Partial.** Retrieval is by identity or type, not by similarity. |
| 4 | Propose hypotheses | `Enumerator`: every well-typed candidate program is a hypothesis, and observational equivalence removes redundant ones. Reuse candidates. | Implemented, enumeratively. There is no learned proposal distribution. |
| 5 | Find candidate solutions | `Enumerator._add` (solution check), `ElasticEngine._solve` (tiers, stop conditions) | Implemented |
| 6 | Validate the solutions | `reasoning.engine.fits` (all visible examples), `ElasticEngine._ambiguity`, `generalizes` (hidden examples, in benchmarks and the gate), `AtlasGenesis.feedback` | **Partial.** Consistency with the visible examples is checked exactly. Generalisation can be checked only when held-out examples or feedback exist. |
| 7 | Identify reusable patterns | `compiler.abstraction.candidate_templates`, `_approx_score` | Implemented |
| 8 | Extract abstractions | `propose_abstractions` (MDL gain, `min_tasks`), `template_signature` | Implemented |
| 9 | Compile abstractions into executable operations | `compiler.library.make_abstraction` → `interpreter.compile_template` → `Operator` (cost 1 in the search) | Implemented |
| 10 | Test generalisation | `EvolutionGate.evaluate` on validation tasks with hidden examples: no regressions, and either more correct or ≥ 5 % less effort | Implemented |
| 11 | Incorporate approved competences into memory | `Memory.save_library` (versioned, `active`), abstraction nodes, `derived_from` edges, `proposals` table, audit entry | Implemented |
| 12 | Reuse competences in future problems | Abstractions are ordinary operators for `Enumerator` (and function values inside `map`/`filter`/`count`). Also `_revisit_failures` and `_archive_unused`. | Implemented |

The spec also lists methods to investigate. The v0.1 compiler uses program
synthesis, anti-unification, MDL and library learning. Rule induction,
invariant discovery, e-graphs, algebraic simplification and learned search
heuristics are **not** implemented (see [§10](#10-intentionally-missing-in-v01)).

---

## 5. Module map

Line counts are physical lines including docstrings and blank lines, counted
with `wc -l` at v0.1.0.

| Subpackage | Responsibility | Key classes and functions | Lines |
|---|---|---|---:|
| `core/` | Integrated runtime: library, memory, engine factory, consolidation, feedback, rollback, retention; task model | `AtlasGenesis`, `AtlasConfig`, `Task` | 356 |
| `representation/` | ACR types (unification, anti-unification), expressions (s-expressions, identity), base operators, closure compiler | `unify`, `antiunify`, `generalize_signatures`, `parse_sexpr`, `to_sexpr`, `concept_id`, `Operator`, `BASE_OPERATORS`, `compile_program` | 913 |
| `reasoning/` | Elastic Cognitive Engine and typed bottom-up enumerator | `ElasticEngine`, `EngineConfig`, `SolveResult`, `Enumerator`, `probe_values` | 565 |
| `compiler/` | Adaptive Cognitive Compilation (templates, MDL, signature inference) and the immutable library | `propose_abstractions`, `anti_unify`, `rewrite`, `template_signature`, `Library`, `make_abstraction` | 423 |
| `memory/` | Memory dimensions over the substrate: episodes, recall and reuse, corpus, library versions, facts with contradictions | `Memory` | 332 |
| `substrate/` | SQLite schema; nodes, edges, facts and meta; hash-chained audit log | `Substrate`, `EPISTEMIC_STATUSES` | 247 |
| `validation/` | CEI profile, anytime curve, paired bootstrap, experiment harness | `cei_profile`, `anytime_curve`, `bootstrap_diff`, `run_condition`, `CONDITIONS` | 245 |
| `learning/` | Procedural curriculum from hidden programs; disjoint splits | `build_suite`, `generate`, `make_task` | 240 |
| `compute/` | Resource profiles and measurement | `ResourceProfile`, `PROFILES`, `Meter`, `peak_rss_mb` | 185 |
| `world_model/` | Action models induced as ACR programs; prediction, planning, counterfactuals, active experiments | `WorldModel` | 152 |
| `evolution/` | Proposal authorization, sandboxed comparison, decision | `EvolutionGate`, `Proposal`, `GateReport` | 134 |
| `metacognition/` | Calibrated confidence, Brier and ECE, strategy statistics | `Calibrator`, `features`, `brier`, `calibration_error`, `StrategyMonitor` | 133 |
| `language/` | Controlled-language parsing and English rendering | `parse_examples`, `describe`, `format_value` | 111 |
| `security/` | Frozen policy, fingerprint, risk-based authorization | `Policy`, `PolicyGuard`, `PROTECTED_TARGETS` | 70 |
| `sandbox/` | Value limits of ACR evaluation | `MAX_INT`, `MAX_LEN`, `MAX_RANGE`, `EvalError` | 29 |
| package root | Public API and CLI | `__init__.py`, `__main__.py` | 148 |
| **Total** | | | **4,283** |

Outside the package are `tests/` (7 test modules), `benchmarks/`
(experiment runner, OE ablation, memory measurement, report generator),
`examples/` (4 runnable scripts) and `experiments/results/` (raw JSON and the
generated report).

---

## 6. Repository layout and spec §24

Spec §24 proposes hyphenated top-level folders and allows a different
organisation "if a more efficient organisation is demonstrated". Hyphenated
names cannot be imported as Python packages. v0.1 therefore uses one
importable package, `atlas_genesis/`, with one subpackage per component. The
rationale is in [ADR 0002](adr/0002-single-package-layout.md).

| Spec §24 folder | Location in v0.1 |
|---|---|
| `core/` | `atlas_genesis/core/` |
| `cognitive-substrate/` | `atlas_genesis/substrate/` |
| `cognitive-representation/` | `atlas_genesis/representation/` |
| `cognitive-compiler/` | `atlas_genesis/compiler/` |
| `adaptive-reasoning/` | `atlas_genesis/reasoning/` |
| `continual-learning/` | `atlas_genesis/learning/` (curriculum); consolidation, revisiting and archival live in `core/atlas.py` |
| `memory/` | `atlas_genesis/memory/` |
| `world-model/` | `atlas_genesis/world_model/` |
| `language/` | `atlas_genesis/language/` |
| `neural/` | **Not created.** v0.1 has no neural component, and the spec forbids empty modules ([ADR 0008](adr/0008-no-neural-component-v0-1.md)). |
| `metacognition/` | `atlas_genesis/metacognition/` |
| `cognitive-evolution/` | `atlas_genesis/evolution/` |
| `compute/`, `validation/`, `security/`, `sandbox/` | `atlas_genesis/<same name>/` |
| `benchmarks/`, `experiments/`, `tests/`, `research/`, `docs/`, `examples/` | top level, as specified |

---

## 7. Persistence

All persistent state lives in **one SQLite file**. The file defaults to
`atlas.db` in the CLI; `:memory:` is used in tests and benchmarks. File
databases use `PRAGMA journal_mode=WAL` and `synchronous=NORMAL`. The schema
is created idempotently by `Substrate` (`substrate/graph.py`).

### 7.1 Tables

| Table | Columns | Purpose |
|---|---|---|
| `nodes` | `id` (PK), `kind`, `label`, `acr`, `type`, `status` (default `hypothesis`), `confidence` (default 0.5), `provenance` (JSON), `uses`, `data` (JSON), `created_at`, `updated_at`; index on `kind` | Concepts of the knowledge graph. In v0.1: `task:<signature>`, `prog:<concept_id>`, `abs:<name>`. |
| `edges` | `src`, `rel`, `dst` (composite PK), `weight` (accumulates when re-linked), `provenance`, `created_at`; index on `(dst, rel)` | Typed relations: `solved_by` (task → program), `uses` (program → abstraction), `derived_from` (abstraction → `taskname:<name>`, a name reference rather than a node row) |
| `predicates` | `name` (PK), `functional` | Declares whether a predicate admits one value at a time. This decides whether a conflicting assertion is a contradiction. |
| `facts` | `id`, `subject`, `predicate`, `object`, `status`, `source`, `confidence`, `valid_from`, `valid_to`, `contested`, `created_at`; index on `(subject, predicate)` | Propositional knowledge with epistemic status (`verified`, `reported`, `hypothesis`, `inferred`, `obsolete`), provenance and validity interval |
| `episodes` | `id`, `task`, `domain`, `signature`, `type_sig`, `examples` (JSON), `solved`, `program`, `strategy`, `candidates`, `cpu_s`, `confidence`, `correct` (NULL until feedback), `library_version`, `features` (JSON), `created_at`; indexes on `signature` and `(type_sig, solved)` | Episodic memory: every attempt, with method, effort and outcome |
| `library_versions` | `version` (PK), `parent`, `records` (JSON), `status` (`active`, `superseded` or `rolled_back`), `change` (JSON), `evidence` (JSON gate report), `created_at` | Procedural memory, versioned. Exactly one row is `active`. |
| `proposals` | `id`, `kind`, `target`, `risk`, `payload`, `status` (gate decision), `evidence`, `created_at`, `decided_at`, `decided_by` | Every self-modification proposal and its decision, including rejected and forbidden ones |
| `meta` | `key` (PK), `value` (JSON) | Metacognitive and operational state: `calibrator`, `strategy_monitor`, `consolidation_round`, `rejected_templates`, `last_consolidated_episode` |
| `audit` | `seq`, `ts`, `actor`, `action`, `detail`, `prev_hash`, `hash` | Append-only, hash-chained log. `hash = SHA-256` of the canonical JSON of `{ts, actor, action, detail, prev}`, and the chain starts at `"genesis"`. Actors in v0.1: `atlas` (genesis), `evolution` (proposal decisions), `operator` (rollback), `memory` (contradiction resolution). |

### 7.2 Memory dimensions

| Dimension (spec §10) | Where it lives |
|---|---|
| Semantic | `facts`, `predicates`, `nodes` |
| Episodic | `episodes` |
| Procedural | `library_versions` (abstractions) and solved programs (reuse by type signature) |
| Temporal | `facts.valid_from` / `valid_to`, timestamps, library version lineage (`parent`) |
| Abstract | `abs:` nodes, linked to the programs that use them and to the tasks they were derived from |
| Metacognitive | `meta` (calibrator weights, strategy statistics, rejected templates), `episodes.correct` |
| Causal | **Partial.** Action-effect programs induced from interventions by `WorldModel` are stored as `world`-domain episodes and program nodes. There is no general causal graph. |
| Operational | **In RAM only.** The enumerator's value bank and the gate's evaluation cache. They are not persisted, by design. |

### 7.3 UCS coverage in v0.1

Spec §5 lists what the Universal Cognitive Substrate should represent. The
v0.1 status of each item:

| Item | v0.1 representation | Status |
|---|---|---|
| Concepts, abstract patterns | abstraction nodes and ACR templates | ✓ |
| Entities, relations | node and fact subjects; `edges`; `facts` | ✓ (no entity resolution) |
| Events | `episodes` | ✓ |
| States, actions | ACR values; action programs of `WorldModel` | partial (deterministic, fully observable) |
| Procedural knowledge | programs and library versions | ✓ |
| Temporal information | validity intervals, timestamps, versions | ✓ |
| Hypotheses, evidence | status `hypothesis`; `proposals`; gate reports in `evidence` | ✓ |
| Probabilities, uncertainty | confidence columns; calibrated confidence; ambiguity count | partial (no probabilistic logic) |
| Contradictions | `facts.contested`, resolution by weight of evidence | ✓ |
| Causal relations | action programs learned from interventions | partial |
| Goals, constraints, intentions | goals are Python predicates passed to `WorldModel.plan` and are not persisted | ✗ |

---

## 8. Key invariants

| # | Invariant | Enforced by | Tested by |
|---|---|---|---|
| I1 | **The library is immutable.** Adding or archiving an abstraction returns a *new* `Library`. Sandboxed evaluation therefore cannot alter the production library, and a rollback re-activates a stored version. | `compiler/library.py` (no mutators), `Memory.rollback` | `tests/test_evolution.py` |
| I2 | **Identifiers are content-addressed.** Concept IDs are SHA-1 prefixes of the canonical s-expression; abstraction names derive from their body; task signatures derive from types and examples. The same content gets the same identifier in every run and on every machine. | `expr.concept_id`, `Task.signature` | `tests/test_representation.py` |
| I3 | **The audit log is append-only and hash-chained.** The code only inserts into `audit`, and `verify_audit()` recomputes the chain. Editing or deleting a past entry breaks verification. This makes the log tamper-*evident*, not tamper-*proof*: someone who can rewrite the whole file can rebuild the chain (see [Security](security.md)). | `Substrate.audit`, `Substrate.verify_audit` | `tests/test_memory.py` |
| I4 | **Contradictions are kept, not overwritten.** A conflicting value for a functional predicate marks both facts `contested`, unless it is a temporal succession, in which case the older fact's interval is closed. Resolution weighs evidence: losers become `obsolete` and are never deleted, and ties stay unresolved. | `Memory.assert_fact`, `Memory.resolve` | `tests/test_memory.py` |
| I5 | **Protected targets cannot be changed by the system.** `Policy` is a frozen dataclass whose SHA-256 fingerprint `PolicyGuard` records at start-up and re-checks on authorization, around gate evaluations and before rollback. Proposals that target `policy`, `resource_limits`, `permissions`, `objectives`, `audit` or `supervision`, or that carry risk `critical`, are `forbidden`. Only risk `low` is auto-approved. | `security/policy.py`, `EvolutionGate.evaluate` | `tests/test_evolution.py` |
| I6 | **ACR programs cannot reach the host.** Programs compile to closures over whitelisted operator implementations. There is no `eval`, `exec`, `compile` or `__import__`, and no network, process or serialisation imports in the package. | `representation/interpreter.py` | `tests/test_security.py` (static scan) |
| I7 | **Refuted solutions are not reused.** Recall, reuse and the consolidation corpus only consider episodes with `correct IS NULL OR correct = 1`. | `Memory.recall`, `procedures_for`, `corpus` (SQL filters) | review (no dedicated test yet) |
| I8 | **"Unsolved" means no program.** A failed solve returns `program = None` with a limitation message and, at most, a clearly labelled partial hypothesis. | `ElasticEngine._solve` | `tests/test_reasoning.py` |
| I9 | **Search effort is deterministic.** The same task, library and profile give the same candidate count and the same program. Only CPU time varies. | `Enumerator` (ordered banks, no randomness) | `tests/test_reasoning.py` |
| I10 | **Held-out data never reaches the search.** The enumerator sees only `task.examples`, and benchmark test tasks are solved with `learn=False`. One caveat: `Task` infers its *types* from visible and hidden examples together, so hidden examples can fix an element type that the visible ones leave open (for example, when all visible outputs are empty lists). | `Enumerator.__init__`, `validation/benchmark.py`, `core/task.py` | review |

---

## 9. Extension points

| To add… | Where | Notes |
|---|---|---|
| A base operator | `BASE_OPERATORS` in `representation/operators.py` | It must be pure and total inside the sandbox: use `check_int`/`check_list` wherever values can grow, and raise `EvalError` on invalid input. Give it a gloss. This changes the search space, so benchmark baselines must be re-run (see the [ACR compatibility policy](acr-specification.md#13-versioning-and-compatibility-policy)). |
| A task domain | `GENERATORS` and `sample_input` in `learning/curriculum.py` | Domains share one representation. A new domain must not need new agents, only data and, possibly, operators. |
| A resource profile | `PROFILES` in `compute/profiles.py` | Derive `max_entries` from `benchmarks/measure_memory.py`. |
| A reasoning stage | `ElasticEngine._solve` before the search | It must count its work in `candidates` and respect the policy and profile budgets. |
| A proposal kind | `Proposal(kind, target, risk, …)` → `EvolutionGate.evaluate` | Risk above `low` yields `pending_approval`. Protected targets are always `forbidden`. |
| A calibration feature | `features()` and `PRIOR_WEIGHTS` in `metacognition/calibration.py` | Keep both lengths in sync. Weights persisted by an older version have a different length and must be reset. |
| An environment for the world model | any callable `env(state, action) -> next_state` | States must be ACR values: ints, bools, chars or nested tuples. |
| A memory dimension | `SCHEMA` in `substrate/graph.py` plus `Memory` methods | Keep writes auditable when they change knowledge status. |

---

## 10. Intentionally missing in v0.1

These are deliberate omissions. Each has a place in the roadmap and, where
relevant, an ADR.

- **Neural components.** There is no learned search prior, no embedding and no
  neural language interface ([ADR 0008](adr/0008-no-neural-component-v0-1.md)).
  Search guidance is only the operator order by usage.
- **A native (Rust) core.** The hot loop is CPython
  ([ADR 0001](adr/0001-python-stdlib-prototype.md)), so absolute throughput
  is far below what a compiled enumerator would reach.
- **Stochastic or partially observable world models**, and causal discovery
  from observational data. `WorldModel` handles deterministic, fully
  observable environments with ACR-valued states.
- **Open-ended natural language.** The language layer is a controlled syntax
  for examples plus a gloss-based English renderer
  ([ADR 0009](adr/0009-language-as-interface.md)).
- **Similarity-based retrieval, e-graphs, constraint solving (Z3),
  Datalog-style inference and symbolic algebra.** Spec §22 suggests these as
  options. v0.1 does not adopt them, and none is needed by the current task
  domains.
- **Background or idle consolidation inside the core.** The core
  consolidates only when called, and `should_consolidate()` tells the host
  when enough new experience exists. Atlas Lab is such a host: it
  consolidates when the app is idle (§11).
- **A human-approval workflow.** The gate can return `pending_approval`, but
  v0.1 has no command to approve such a proposal. All proposals v0.1
  generates are low-risk library changes, so this path is exercised only by
  tests.
- **Parallel search.** The engine is single-threaded, and the package imports
  no threading or multiprocessing module (checked by the static safety test).
  Parallelism exists only in the benchmark runner, which runs one process per
  experiment job.

---

## 11. The local test app (`atlas_lab`)

Atlas Lab is a separate package around the core
([ADR-0011](adr/0011-local-lab-app.md)). The core never imports it, so the
rules above, and the static tests that enforce them, still hold for
`atlas_genesis/`.

```text
browser ──HTTP, loopback only──► atlas_lab.server (stdlib ThreadingHTTPServer)
                                   ├─ request guards, static files, JSON API
                                   ├─ views: read-only Memory (SQLite mode=ro)
                                   └─ CognitiveWorker: one thread owns AtlasGenesis
                                        interactive jobs → solve, run, feedback, rollback
                                        background jobs  → consolidate, train, learning test
                                        idle + should_consolidate() → automatic consolidation
```

The worker calls the same public API as the CLI:

- `solve`, `record` and `feedback`;
- `consolidate` (through the evolution gate);
- `rollback`.

The pages read the memory through `Memory(path, readonly=True)`. The guide,
the API and the security model are in [lab.md](lab.md).
