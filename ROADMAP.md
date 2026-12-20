# Roadmap

## Shipped application

| Version | Available to users |
| --- | --- |
| [0.9.3](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.9.3) | [Windows update panel](docs/windows-app.md), recovery on reload, verified retries and upgrade tests from 0.9.1. |
| [0.9.2](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.9.2) | Public search with citations, follow-up research and per-source controls. |
| [0.9.1](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.9.1) | Natural Portuguese requests, conversation search, editing and shopping comparisons. |
| [0.9.0](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.9.0) | Versioned Canvas, local comparison tools and opt-in presentation controls. |
| [0.8.0](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.8.0) | [Read-only goals](https://github.com/sesantanajr/Atlas-Genesis/wiki/Monitoring-and-Continuity), incident chronology, evidence-preserving feedback and [domain calibration](docs/metacognition.md). |
| [0.7.4](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.7.4) | Verified update flow, offline cache isolation and release checks. |
| [0.6.0](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.6.0) | [Code and study files](docs/conversation.md#files-in-chat), source checks and relevance filtering. |
| [0.5.0](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.5.0) | [Offline Portuguese edition](docs/offline-library.md), rated search results, personal notes with retention and conflict handling, dependency chains and text import. |
| 0.4.0 | [Controlled deduction in chat](docs/conversation.md), adaptive route scoring with a [Rust policy](native/policy.rs) and a Python fallback, temporary web indexing and optional idle review. |
| 0.3.0 and 0.2.0 | Desktop conversation, learned commands and permission-based web research. Storage and runtime choices have since changed. |

See the [current guide](README.md), [guia em português](README.pt-BR.md) and [changelog](CHANGELOG.md). The v5.0 Phase 0 study measured application 0.3.0.

## Research baseline

The nine phases below describe the original **v0.1 research prototype**. Later additions are marked by version. The status labels identify tested scope at that time.

| Status | Meaning |
|---|---|
| **Done** | The deliverables of the phase exist and are checked in. |
| **Implemented (minimal)** | Working, tested code exists for every item, at small scale. |
| **Partial** | Some items exist; others are missing (listed). |
| **Not started** | Nothing beyond design notes. |

## Phase 0 — Scientific foundations · **Done (living documents)**

| Deliverable | Where |
|---|---|
| Whitepaper | [docs/whitepaper.md](docs/whitepaper.md) |
| Scientific hypotheses, success and failure criteria | [research/hypotheses.md](research/hypotheses.md) |
| Literature review | [research/literature-review.md](research/literature-review.md) |
| Prior-art analysis | [research/prior-art-matrix.md](research/prior-art-matrix.md) |
| Mathematical architecture | [docs/acr-specification.md](docs/acr-specification.md), [docs/whitepaper.md](docs/whitepaper.md) §3 |
| Threat model | [docs/security.md](docs/security.md) |
| Experiment definitions | [docs/experimentation.md](docs/experimentation.md), [docs/benchmarks.md](docs/benchmarks.md) |

## Phase 1 — Cognitive birth · **Implemented (minimal)**

- Concept representation: typed combinator expressions with polymorphic types,
  content-addressed identities ([ACR](docs/acr-specification.md)).
- Persistent memory: SQLite substrate with nodes, edges, facts, episodes,
  versioned library and hash-chained audit.
- Fundamental operations: 61 total, sandboxed base operators over integers,
  booleans, characters, lists and grids.
- Initial reasoning: typed bottom-up enumerative synthesis with observational
  equivalence.
- Resource control: resource profiles (2–16 GB), frozen policy, per-task CPU and
  candidate limits.

## Phase 2 — Cumulative learning · **Implemented (minimal)**

- Incremental learning without retraining: every episode is stored; recall and
  reuse are tried before search.
- Consolidation: corpus of verified solutions → abstraction proposals.
- Reusable abstractions with usage statistics and archival of unused ones.
- Retention tests after consolidation and after restart.

- Atlas Lab, a local app to teach, test and observe continual learning. It
  consolidates when idle and runs a controlled learning test against an
  empty memory ([docs/lab.md](docs/lab.md)).

Missing: forgetting/compression of the episodic store at large scale; spaced
consolidation schedules.

## Phase 3 — Cognitive compilation · **Implemented (minimal)**

- Skill synthesis (enumerative), abstraction discovery (anti-unification + MDL),
  composition (abstractions are operators usable by later searches), validation of
  generalization (held-out examples and validation tasks in the evolution gate).

Missing: higher-order abstractions with bound variables (lambda-abstraction),
library refactoring (e-graph or Stitch-style compression), compilation of hot
abstractions to native code.

## Phase 4 — Elastic cognition · **Partial**

- Adaptive processing: cumulative candidate tiers per profile, resumable search,
  CPU deadline.
- Strategy selection: a fixed order recall → reuse → search; success statistics
  per (domain, tier) with Beta(1, 1) posteriors can stop escalation early
  (`min_escalation_probability`, disabled by default).
- Progressive refinement: the search resumes where it stopped when escalating.

Missing: *learned* search guidance (a model that predicts which operators a task
needs), learned escalation policy, parallel search inside one task.

## Phase 5 — Language and world model · **Partial**

- Language: a controlled input language (examples) and English glosses of
  programs. No open-ended natural-language understanding.
- World model: deterministic, fully observable toy environments; actions induced
  as programs from transitions; active experiments to disambiguate; prediction,
  BFS planning and counterfactual simulation.

- Conversation (v0.2): a deterministic, bilingual dialogue layer whose
  vocabulary grows by use — named skills, learned phrase patterns and
  shortcuts ([docs/conversation.md](docs/conversation.md)). Still not
  open-ended natural-language understanding.
- Research and knowledge (v0.3): research of public sources with consent, a
  cited knowledge base (BM25 + glossary + a feature ranker learned from the
  user's ratings), extractive lessons and repairs chosen by the reason of each
  error ([docs/research.md](docs/research.md),
  [ADR-0013](docs/adr/0013-research-knowledge-and-learning-from-errors.md)).
  Lesson quality is not measured yet (next steps, item 11).

Missing: stochastic and partially observable worlds, causal discovery beyond
single-action effects, a broad language interface (a small learned intent
model could use the phrases users teach; not started).

## Phase 6 — Multidisciplinary generalization · **Partial (early evidence only)**

One shared library serves four procedural domains (lists, strings, grids,
integers). A transfer experiment trains on lists only and tests on the other
three domains. Its outcome was **negative**: the list-trained library was never
used on strings, grids or integers and made their search slightly more expensive
(Δlog₁₀ +0.04 candidates, one task lost). The learned abstractions kept
integer-list signatures. See the [experiment report](experiments/results/REPORT.md).
Transfer across real disciplines (mathematics, programming, science) has not been
attempted.

## Phase 7 — Supervised cognitive evolution · **Implemented (for library changes)**

- Proposals are evaluated in a sandbox against the current library on validation
  tasks (no regressions + measurable benefit).
- Risk-based authorization: low risk may be automatic; medium and high risk wait
  for human approval; changes to protected targets are forbidden.
- Versioning, rollback, append-only hash-chained audit.
- In Atlas Lab, every gate decision with its evidence, and one-click restore
  of any library version.

By design, the system does **not** evolve its own engine code, policy or limits.
Missing: an approval command for `pending_approval` proposals; Atlas Lab
shows them but cannot approve them.

## Phase 8 — AGI research · **Not started**

Prerequisites before this phase is meaningful: results on external benchmarks
(e.g. ARC-AGI), multi-domain transfer at scale, comparisons with language-model
baselines and independent replication.

## v5.0 programme — Phase 0 · **Done (proposed decisions)**

The v5.0 proposal asks for its own Phase 0 before anything is built. That
Phase 0 was carried out on the branch `feature/v5-fase0`:

- the proposal reconciled with this code;
- eight pre-registered hypotheses (H11–H18);
- prototypes of a cognitive intermediate representation with four-valued
  deduction, of a controlled compiler and of concept formation;
- real measurements;
- a roadmap reordered by the results.

Index: [research/v5-phase0/README.md](research/v5-phase0/README.md). The roadmap
that follows from it is [research/v5-phase0/roadmap.md](research/v5-phase0/roadmap.md).
Its decisions remain *Proposed*, including the choice of a primary language for the full engine
([ADR-0014](docs/adr/0014-v5-programme-amendment.md)–[0016](docs/adr/0016-concepts-as-synthesized-predicates.md)).

## Next steps (ordered by expected information gain)

1. **A cheaper evolution gate.** In v0.1 the gate consumed 58 % of all effort
   without a measurable benefit at this scale. Candidate designs: evaluate only the
   validation tasks a proposal can affect, share per-task results across
   proposals, or use a sequential statistical test.
2. **Statistical power.** More seeds and larger procedural suites; report
   confidence intervals for every comparison (already computed for the main one).
3. **External benchmark.** Evaluate on public ARC-AGI tasks with a grid-DSL
   extension; report the score whatever it is.
4. **Learned search guidance.** A small CPU-friendly model that predicts
   operator probabilities from task features (in the spirit of DreamCoder's
   recognition model), trained only on the system's own episodes.
5. **Richer abstractions.** Lambda-abstraction and library refactoring;
   signatures that can generalise beyond the types seen in training (H5).
6. **Performance.** Profile, then move the enumerator's hot loop to Rust if the
   profile justifies it ([ADR-0001](docs/adr/0001-python-stdlib-prototype.md)).
7. **World models.** Stochastic transitions, partial observability, interventions
   for causal discovery.
8. **Baselines required by the programme.** Small and frontier language models
   (when accessible), RAG, agent frameworks and symbolic systems, under an
   evaluation harness that counts tokens, cost and energy.
9. **Energy.** RAPL-based energy measurement on Linux; profile sweeps on real
   2/4/8/16 GB machines.
10. **Independent replication** of the main results.
11. **Lesson quality.** A fixed set of questions with reference answers written
    from the official documentation; measure step recall, citation precision
    and how many ratings it takes to fix a wrong lesson; report the numbers,
    good or bad, before claiming that research answers are reliable.

## Technology evaluation

The table tracks the original technology choices and notes subsequent changes.

| Technology | Status | Reason |
|---|---|---|
| Python | Used | Research speed, zero-dependency prototype ([ADR-0001](docs/adr/0001-python-stdlib-prototype.md)). |
| Rust | Deferred in v0.1 | Used since 0.4 for the native policy. For a larger port, [ADR-0014](docs/adr/0014-v5-programme-amendment.md) (proposed) keeps the profiling rule. |
| SQLite | Used | Local, transactional, single-file persistence ([ADR-0007](docs/adr/0007-sqlite-substrate.md)). |
| Graph structures, compact indices | Used (minimal) | Node/edge tables; in-memory banks keyed by cost and type. |
| WebAssembly | Not used | The DSL is total and interpreted by closures; WASM is a candidate if compiled abstractions ever become host code. |
| Z3 | Not used | Candidate for constraint-based synthesis and verification. |
| Datalog | Used (experimental) | v5.0 Phase 0: a semi-naive, Datalog-style reasoner with strong negation and four answer values in `atlas_genesis/cir/` ([ADR-0015](docs/adr/0015-cir-and-deduction.md), proposed). It is not wired into the app yet. |
| SymPy | Not used | The arithmetic domain is integer-only in v0.1. |
| ONNX Runtime, PyTorch | Not used | No neural component in v0.1 ([ADR-0008](docs/adr/0008-no-neural-component-v0-1.md)). |
| Profiling | Used | `time.process_time`, `tracemalloc`, peak RSS, RAPL where readable. |
