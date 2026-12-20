# Architecture Decision Records

The entries describe choices made or proposed at a specific time. For the current implementation see [release history](../../CHANGELOG.md), [offline storage](../offline-library.md) and the [Rust policy](../../native/policy.rs). A proposal to change the main language of the project is separate from the shipped numeric policy.

An Architecture Decision Record (ADR) captures one significant decision: the
context that forced it, what was decided, the alternatives that were rejected
and why, and the consequences we accept. ADRs are written so that a future
contributor can disagree with a decision *on its own terms* and know exactly
what evidence would justify revisiting it.

| ADR | Title | Status | Date |
|---|---|---|---|
| [0001](0001-python-stdlib-prototype.md) | Python standard-library prototype | Accepted | 2026-12-14 |
| [0002](0002-single-package-layout.md) | One installable package instead of hyphenated top-level folders | Accepted | 2026-12-14 |
| [0003](0003-acr-typed-combinators.md) | ACR as typed combinators without lambdas | Accepted | 2026-12-14 |
| [0004](0004-bottom-up-enumeration-with-oe.md) | Bottom-up enumeration with observational equivalence | Accepted | 2026-12-14 |
| [0005](0005-mdl-antiunification-library-learning.md) | Library learning by anti-unification and MDL | Accepted | 2026-12-14 |
| [0006](0006-empirical-evolution-gate.md) | Empirical evolution gate with policy-level protection | Accepted | 2026-12-14 |
| [0007](0007-sqlite-substrate.md) | SQLite as the Universal Cognitive Substrate store | Accepted | 2026-12-14 |
| [0008](0008-no-neural-component-v0-1.md) | No neural component in v0.1 | Accepted | 2026-12-14 |
| [0009](0009-language-as-interface.md) | Language as an interface, not as the substrate of thought | Accepted | 2026-12-14 |
| [0010](0010-cpu-first-profiles.md) | CPU-first resource profiles | Accepted | 2026-12-14 |
| [0011](0011-local-lab-app.md) | Atlas Lab, a local web app in a separate package | Accepted | 2026-12-14 |
| [0012](0012-conversation-and-windows-app.md) | A symbolic conversation that grows its language, and a Windows app | Accepted | 2026-12-14 |
| [0013](0013-research-knowledge-and-learning-from-errors.md) | Research with consent, a cited knowledge base, and learning from errors | Accepted | 2026-12-14 |
| [0014](0014-v5-programme-amendment.md) | Take v5.0 as a research programme: hypotheses first, Python kept, one package | Proposed | 2026-12-15 |
| [0015](0015-cir-and-deduction.md) | A cognitive intermediate representation with four-valued deduction, read by a controlled compiler that abstains | Proposed | 2026-12-15 |
| [0016](0016-concepts-as-synthesized-predicates.md) | Concepts as synthesised predicates promoted through the gate; hypervectors as an auxiliary representation | Proposed | 2026-12-15 |
| [0017](0017-evidence-and-commitments.md) | Evidência, intenção e compromissos duráveis | Proposed | 2026-12-16 |
| [0018](0018-isolated-adapters.md) | Adaptadores opcionais e acesso privado | Proposed | 2026-12-16 |
| [0019](0019-incremental-retraction.md) | Retração incremental na CIR | Proposed | 2026-12-16 |
| [0020](0020-calibration-and-time.md) | Calibração por domínio e evidência temporal | Proposed | 2026-12-16 |
| [0021](0021-studio.md) | Bounded Rust inference, Canvas revisions and paired controls | Proposed | 2026-12-19 |

## How the decisions fit together

- **What the system thinks in** — the Atlas Cognitive Representation (ADR
  [0003](0003-acr-typed-combinators.md)), executed by closure compilation
  inside value limits.
- **How it reasons** — typed bottom-up search with observational equivalence
  (ADR [0004](0004-bottom-up-enumeration-with-oe.md)) under named CPU budgets
  (ADR [0010](0010-cpu-first-profiles.md)).
- **How it accumulates competence** — anti-unification + MDL proposals
  (ADR [0005](0005-mdl-antiunification-library-learning.md)) that only enter
  the production library through an empirical, regression-tested gate under a
  frozen policy (ADR [0006](0006-empirical-evolution-gate.md)).
- **Where it remembers** — one SQLite file (ADR [0007](0007-sqlite-substrate.md)).
- **What it deliberately does not contain in v0.1** — neural networks (ADR
  [0008](0008-no-neural-component-v0-1.md)) and natural-language understanding
  (ADR [0009](0009-language-as-interface.md)).
- **How it is built** — Python standard library only (ADR
  [0001](0001-python-stdlib-prototype.md)), as one installable package (ADR
  [0002](0002-single-package-layout.md)).
- **How people try it** — Atlas Lab, a loopback-only web app in its own
  package, so that the core keeps no network or threading code (ADR
  [0011](0011-local-lab-app.md)), and talk to it in a conversation that grows
  its own language (ADR [0012](0012-conversation-and-windows-app.md)).
- **How it learns about the world** — research of public sources with the
  user's consent, in a host package, into a cited knowledge base that learns
  from the user's corrections (ADR [0013](0013-research-knowledge-and-learning-from-errors.md)).
- **Proposed for v5.0 (Phase 0)** — take the v5.0 proposal as a research
  programme whose subsystems enter only with measured hypotheses, keeping
  Python and one package (ADR [0014](0014-v5-programme-amendment.md)); reason
  over the user's statements with four-valued deduction and a compiler that
  abstains (ADR [0015](0015-cir-and-deduction.md)); and form concepts as
  synthesised predicates that become skills through the gate, with
  hypervectors only as an auxiliary representation (ADR
  [0016](0016-concepts-as-synthesized-predicates.md)).

## Writing a new ADR

1. Copy the structure of an existing ADR and take the next free number
   (`00NN-short-slug.md`).
2. Sections, in order: **Status**, **Context**, **Decision**, **Alternatives
   considered** (each with the reason it was rejected), **Consequences**
   (positive / negative / risks), **Revisit when** (concrete, checkable
   triggers), and **References** when the decision rests on published work.
3. Cite only work you have read and can identify unambiguously (authors,
   title, venue, year, DOI or arXiv id). Do not cite numbers you have not
   verified.
4. Never rewrite the *Decision* of an accepted ADR. If the decision changes,
   write a new ADR that supersedes it and set the old one's status to
   `Superseded by ADR-00NN`.
5. Add the ADR to the table above and to the
   [Decision Log](https://github.com/sesantanajr/Atlas-Genesis/wiki/Decision-Log)
   wiki page.

Status values: `Proposed`, `Accepted`, `Deprecated`, `Superseded by ADR-00NN`.
