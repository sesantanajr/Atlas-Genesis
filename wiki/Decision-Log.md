# Decision Log

These records describe decisions at the time they were written. The proposed v5.0 programme has its own status. For shipped behaviour, see the [release history](https://github.com/sesantanajr/Atlas-Genesis/blob/main/CHANGELOG.md), [offline storage](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/offline-library.md) and [runtime](https://github.com/sesantanajr/Atlas-Genesis/wiki/CPU-First-Runtime).

Architectural decisions are recorded as Architecture Decision Records (ADRs) in [`docs/adr/`](https://github.com/sesantanajr/Atlas-Genesis/tree/main/docs/adr). Each ADR states the context, the decision, the alternatives considered, the consequences and the evidence that would justify revisiting it. For every decision the project asks the specification's question: *is there a more efficient way to perform this operation?*

## Index

| ADR | Title | In one sentence | Status |
|---|---|---|---|
| [0001](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0001-python-stdlib-prototype.md) | Python standard-library prototype | Python ≥ 3.9 with zero dependencies for the research phase; the enumerator moves to native code (Rust is the default candidate) only if profiling shows its inner loop dominates and larger programs are needed. | Accepted, 2026-12-14 |
| [0002](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0002-single-package-layout.md) | One installable package instead of hyphenated top-level folders | The specification's suggested folders become subpackages of one importable package, `atlas_genesis` — one runtime, internally modular. | Accepted, 2026-12-14 |
| [0003](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0003-acr-typed-combinators.md) | ACR as typed combinators without lambdas | Typed combinator expressions with no variable binding, no general recursion and no I/O keep enumeration tractable and evaluation terminating, at a documented cost in expressiveness. | Accepted, 2026-12-14 |
| [0004](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0004-bottom-up-enumeration-with-oe.md) | Bottom-up enumeration with observational equivalence | Deterministic, resumable, size-ordered search whose effort (candidates) is the same on every machine. | Accepted, 2026-12-14 |
| [0005](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0005-mdl-antiunification-library-learning.md) | Library learning by anti-unification and MDL | Templates from sub-programs and their least general generalisations, scored by description-length gain, with a multi-task requirement separating abstraction from memorisation. | Accepted, 2026-12-14 |
| [0006](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0006-empirical-evolution-gate.md) | Empirical evolution gate with policy-level protection | Proposal → authorisation → sandboxed evaluation → decision → versioned promotion or rejection → audit → rollback, under a frozen policy. | Accepted, 2026-12-14 |
| [0007](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0007-sqlite-substrate.md) | SQLite as the Universal Cognitive Substrate store | One local SQLite file per instance (WAL mode), JSON payloads and s-expressions, nothing pickled. | Accepted, 2026-12-14 |
| [0008](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0008-no-neural-component-v0-1.md) | No neural component in v0.1 | Attribute any improvement to symbolic library learning and keep effort deterministic; the only learned numeric model is the 8-feature confidence calibrator. | Accepted, 2026-12-14 |
| [0009](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0009-language-as-interface.md) | Language as an interface, not as the substrate of thought | A controlled example syntax in, English glosses out; all reasoning happens on ACR; no language model, no tokens. | Accepted, 2026-12-14 |
| [0010](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0010-cpu-first-profiles.md) | CPU-first resource profiles | Named, frozen budgets per class of machine (2–16 GB), chosen explicitly, with `reference-12gb` (6 vCPUs, 12 GB) as the default. | Accepted, 2026-12-14 |
| [0011](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0011-local-lab-app.md) | Atlas Lab, a local web app in a separate package | The test app lives in its own package (`atlas_lab`): a standard-library HTTP server bound to loopback, one worker thread owning the cognitive system, and a web app with no build step, so the core keeps no network or threading code. | Accepted, 2026-12-14 |
| [0012](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0012-conversation-and-windows-app.md) | A symbolic conversation that grows its language, and a Windows app | Deterministic bilingual dialogue rules whose vocabulary grows by use (named skills, learned phrases, shortcuts); actions are descriptors that a host executes from fixed tables; an MSI with no new dependencies. | Accepted, 2026-12-14 |
| [0013](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0013-research-knowledge-and-learning-from-errors.md) | Research with consent, a cited knowledge base, and learning from errors | Internet research in a host package after consent, free public sources only, extractive lessons whose every sentence has a source, and repairs chosen by the reason of each error. | Accepted, 2026-12-14 |
| [0014](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0014-v5-programme-amendment.md) | Take v5.0 as a research programme: hypotheses first, Python kept, one package | Subsystems of the v5.0 proposal enter only with pre-registered, measured hypotheses; ADR-0001's port rule stays, so a full engine port waits for a measured trigger. The numeric policy already uses Rust. **The owner decides.** | Proposed, 2026-12-15 |
| [0015](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0015-cir-and-deduction.md) | A cognitive intermediate representation with four-valued deduction, read by a controlled compiler that abstains | Statements and rules with provenance, semi-naive deduction in an open world with Belnap's four values and budgets, and a pt-BR/English grammar that abstains instead of guessing. | Proposed, 2026-12-15 |
| [0016](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0016-concepts-as-synthesized-predicates.md) | Concepts as synthesised predicates promoted through the gate; hypervectors as an auxiliary representation | Concepts are smallest consistent ACR predicates, validated on held-out values and promoted through the evolution gate; hypervector similarity is never taken as meaning. | Proposed, 2026-12-15 |
| 0017 | Evidence and commitments | Keep feedback across copies and goals across restarts. | Proposed, 2026-12-16 |
| 0018 | Isolated adapters | Restrict the optional companion to explicitly granted read capabilities. | Proposed, 2026-12-16 |
| 0019 | Incremental retraction | Recompute dependent predicates where safe and compare with full closure. | Proposed, 2026-12-16 |
| 0020 | Domain calibration and time evidence | Keep program confidence within its measured population. Compare reported times to immutable incident thresholds. | Proposed, 2026-12-16 |
| [0021](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0021-studio.md) | Studio preview | Use bounded native analysis, explicit saves and scoped presentation or goal control. | Proposed, 2026-12-19 |

The repository's [ADR index](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/README.md) explains how the decisions fit together.

## Writing a new ADR

Following the rules in [`docs/adr/README.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/README.md):

1. Take the next free number (`00NN-short-slug.md`) and copy the structure of an existing ADR.
2. Sections, in order: **Status**, **Context**, **Decision**, **Alternatives considered** (each with the reason it was rejected), **Consequences** (positive, negative, risks), **Revisit when** (concrete, checkable triggers) and, when the decision rests on published work, **References**.
3. Cite only work you have read and can identify unambiguously; do not cite numbers you have not verified.
4. Never rewrite the *Decision* of an accepted ADR. Write a new ADR that supersedes it and set the old one's status to `Superseded by ADR-00NN`. Status values: `Proposed`, `Accepted`, `Deprecated`, `Superseded by ADR-00NN`.
5. Add the ADR to the repository index and to this page.

```markdown
# ADR-00NN: Title

**Status:** Proposed — YYYY-MM-DD

## Context
What problem, constraint or evidence forces a decision?

## Decision
What we will do.

## Alternatives considered
Each alternative, and why it was rejected.

## Consequences
Positive, negative, and the risks we accept.

## Revisit when
Concrete, checkable triggers.

## References
Published work the decision rests on.
```
