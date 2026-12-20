# Roadmap

> Repository version: [`ROADMAP.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/ROADMAP.md) · Changes per release: [`CHANGELOG.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/CHANGELOG.md)

## Released application

[0.9.3](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.9.3) adds a visible Windows update flow, recovery after page reload and checks of the installed version on restart. [0.9.2](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.9.2) added public source discovery, citations and web settings. Versions 0.9.0 and 0.9.1 introduced Canvas, local analysis and conversation tools.

[0.8.0](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.8.0) adds [read-only monitoring](https://github.com/sesantanajr/Atlas-Genesis/wiki/Monitoring-and-Continuity), reviewable proofs and corrections that persist across sessions. [0.7.4](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.7.4) established update and offline-cache checks.

[0.6.0](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.6.0) added [reviewable files](https://github.com/sesantanajr/Atlas-Genesis/wiki/Files-in-chat), study plans, HTML revisions and relevance checks for web evidence.

[0.5.0](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.5.0) includes the Portuguese [offline library](https://github.com/sesantanajr/Atlas-Genesis/wiki/Offline-Library), personal notes with expiry and conflict review, dependency chains and search feedback. The 0.4 series introduced controlled logic in chat, short-lived web indexing and the Rust policy for adaptive decisions. Source and Windows downloads are available from [Home](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home).

## Research milestones

The specification defines nine phases. They are research milestones, not promises: each phase becomes meaningful only when the previous ones have produced measurable evidence, and new hypotheses are investigated only on the basis of results obtained.

**Status labels.** *Done*: the phase's deliverables exist and are checked in. *Implemented (minimal)*: working, tested code exists for every item, at small scale — not finished research. *Partial*: some items exist, others are missing. *Not started*: nothing beyond design notes.

## Phases and v0.1 status

| Phase | Scope (from the specification) | v0.1 status |
|---|---|---|
| **0 — Scientific foundations** | whitepaper, scientific hypotheses, literature review, prior-art analysis, mathematical architecture, threat model, experiment definitions, success and failure criteria | **Done** (living documents): [whitepaper](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/whitepaper.md), [hypotheses](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/hypotheses.md), [literature review](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/literature-review.md), [prior-art matrix](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/prior-art-matrix.md), [ACR specification](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/acr-specification.md), [threat model](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/security.md), [experiment definitions](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/benchmarks.md) |
| **1 — Cognitive birth** | the smallest functional core: concept representation, persistent memory, fundamental operations, initial reasoning, resource control | **Implemented (minimal)**: ACR with content-addressed identities, SQLite substrate, 61 sandboxed base operators, typed enumerative synthesis with observational equivalence, resource profiles and a frozen policy |
| **2 — Cumulative learning** | incremental learning, consolidation, reusable abstractions, retention tests | **Implemented (minimal)**: every episode stored; recall and reuse before search; consolidation into abstractions with usage statistics and archival; retention tests after consolidation and after restart. Missing: compression of the episodic store at scale, spaced consolidation schedules |
| **3 — Cognitive compilation** | skill synthesis, abstraction discovery, composition, validation of generalisation | **Implemented (minimal)**: anti-unification + MDL, abstractions usable by later searches, validation on hidden examples in the gate. Missing: abstractions with bound variables, library refactoring (e-graph or Stitch-style compression), native compilation of hot abstractions |
| **4 — Elastic cognition** | adaptive processing, strategy selection, progressive refinement, computational optimisation | **Partial**: cumulative candidate tiers, resumable search, CPU deadline; fixed order recall → reuse → search with per-domain success statistics (early stopping available, disabled by default). Missing: learned search guidance, learned escalation policy, parallel search within a task |
| **5 — Language and world model** | language interfaces, causal representation, prediction, planning, simulation | **Partial**: controlled example language with English glosses; deterministic, fully observable toy world models with active experiments, prediction, planning and counterfactuals. Missing: stochastic and partially observable worlds, causal discovery beyond single-action effects, a broad language interface |
| **6 — Multidisciplinary generalisation** | transfer between disciplines without specialised agents | **Partial (early evidence only)**: one shared library across four procedural domains and a lists → strings/grids/integers transfer experiment, whose outcome was negative (the list-trained library was never used elsewhere and made search slightly more expensive). Real disciplines (mathematics, programming, science) not attempted |
| **7 — Supervised cognitive evolution** | experimentation with improvements, independent evaluation, version control, supervised incorporation | **Implemented (for library changes)**: sandboxed evaluation against the current library, risk-based authorisation, versioning, rollback, hash-chained audit. Medium- and high-risk changes are recorded as pending, but there is no approval workflow yet. By design the system does not evolve its own engine, policy or limits |
| **8 — AGI research** | generalised capabilities on unseen problems, unknown environments, multidisciplinary tasks | **Not started**. Prerequisites: results on external benchmarks (e.g. ARC-AGI), transfer at scale, comparisons with language-model baselines, independent replication |

## The v5.0 programme — Phase 0

The v5.0 proposal (*Adaptive Universal Intelligence*) asks for its own Phase 0 before anything is built. That Phase 0 was carried out against this repository. It covers:

- a reconciliation of the proposal with the code;
- eight pre-registered hypotheses;
- prototypes of four-valued deduction, a controlled compiler and concept formation;
- real measurements;
- a roadmap reordered by the results.

The roadmap starts with correctness and persistence, then brings the vertical slice into the app. Each later phase starts with hypotheses it can fail. The decisions behind it are *Proposed*, Rust included, and wait for the owner. See [`research/v5-phase0/roadmap.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/v5-phase0/roadmap.md) and the [Decision Log](https://github.com/sesantanajr/Atlas-Genesis/wiki/Decision-Log).

## Next steps

Ordered by expected information gain, as in [`ROADMAP.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/ROADMAP.md). Each ships only with measurements, including negative ones.

1. **A cheaper evolution gate.** In v0.1 the gate consumed 58 % of all effort without a measurable benefit at this scale. Options include evaluating only the validation tasks a proposal can affect, sharing per-task results across proposals, or a sequential statistical test.
2. **Statistical power and larger corpora.** More seeds, larger suites and longer curricula, with confidence intervals for every comparison; characterise saturation and library growth.
3. **External benchmark.** Evaluate on the public ARC-AGI tasks with a grid extension of the operator set (objects, colours, connected components, cropping), under their terms of use, and report the score whatever it is.
4. **Learned search guidance.** A small CPU-friendly model that predicts operator probabilities from task features — in the spirit of DreamCoder's recognition model — trained only on the system's own episodes, run with and without it, its cost counted.
5. **Richer abstractions.** Abstractions with bound variables, library refactoring, and signatures that can generalise beyond the types seen in training (the v0.1 transfer failure).
6. **Performance.** Profile, then move the enumerator's hot loop to Rust if the profile justifies it (ADR 0001); candidate counts must stay identical.
7. **World models.** Stochastic transitions, partial observability, interventions for causal discovery.
8. **Baselines required by the programme.** Small and frontier language models (when accessible), RAG, agent frameworks and symbolic systems, under a harness that counts tokens, cost and energy for every side.
9. **Energy and real machines.** RAPL-based energy measurement on Linux; profile sweeps on real 2, 4, 8 and 16 GB machines.
10. **Independent replication** of the main results.

Also tracked in the [Decision Log](https://github.com/sesantanajr/Atlas-Genesis/wiki/Decision-Log) revisit criteria: a human-approval workflow with an authenticated approver recorded in the audit log (ADR 0006), an optional local language component with its tokens counted (ADR 0009), and schema versioning for the memory database (ADR 0007).

## Technologies

| Technology | v0.1 | Reason |
|---|---|---|
| Python, SQLite | used | zero-dependency prototype; local transactional persistence |
| Graph structures, compact indices | used (minimal) | node and edge tables; in-memory banks keyed by size and type |
| Rust | deferred in v0.1 | Now used for the numeric policy. Porting the synthesis engine remains a separate proposal. |
| WebAssembly | not used | the ACR is total and run as closures; a candidate if compiled abstractions ever become host code |
| Z3, Datalog, SymPy | not used | candidates for constraint-based synthesis, rule inference over facts and richer arithmetic |
| ONNX Runtime, PyTorch | not used | no neural component in v0.1 (ADR 0008) |

## Not on the roadmap

Autonomous replication, acquisition of infrastructure, unrestricted code execution, self-modification of safety controls, and autonomous release decisions by the application. Maintainers can publish installers through the tag workflow. These are excluded by design, not deferred.
