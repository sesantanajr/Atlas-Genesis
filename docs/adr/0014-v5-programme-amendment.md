# ADR-0014: Take v5.0 as a research programme: hypotheses first, Python kept, one package

**Status:** Proposed — 2026-12-15. This ADR needs the owner's decision, above all on point 2 (the implementation language).

## Context

The v5.0 proposal (*Adaptive Universal Intelligence*) was written as a review of the v4.0 specification. It asks for:

- fifteen new subsystems;
- a cognitive intermediate representation and a semantic compiler;
- Rust as the main language (§22);
- a workspace of about eighteen crates (§23);
- sixteen phases (§25);
- Phase 0 before anything else (§26).

**What the repository already is.** v0.3.0 is a tested Python standard-library implementation. [ADR-0001](0001-python-stdlib-prototype.md) chose Python and states concrete triggers for moving a hot path to native code, with Rust as the default candidate.

**What the proposal got wrong about it.** The proposal was written against the specification, not the code. Five of the capabilities it calls absent exist, within stated limits. See the [reconciliation](../../research/v5-phase0/reconciliation.md) §2.

**What Phase 0 measured** (pre-registered hypotheses H11–H18, [report](../../experiments/phase0-v5/REPORT.md)).

Resources are far inside the proposal's targets:

- 25.4 MB idle with every new component loaded;
- a peak of 132.1 MB during a full slice;
- recall of a known skill in 0.68 ms at p95 (H18).

The slowest new path is algorithmic, not a matter of language speed:

- the first answer after a new fact recomputes the whole deductive closure;
- that costs 388 ms at 10,000 facts and 1,565 ms at 20,000 (H16 d);
- the closure itself takes 0.48 CPU-s at 10,000 facts (H16 a).

Incremental maintenance (Gupta, Mumick & Subrahmanian, 1993; Motik et al., 2019) avoids the full recomputation in any language.

**Several of the proposal's corrections hold up:**

- hypervector similarity is not meaning (H13 b);
- a reader that abstains rarely misreads (H15);
- concepts can be formed from a few examples (H11).

One v4.0 premise that the proposal kept is contradicted: that a typo keeps more than 82 % similarity (H13 a).

## Decision

Proposed:

1. **v5.0 is a research programme, not a specification of capabilities.**
   - A subsystem enters the system only with a pre-registered hypothesis, a measurement and a computed label, as in [benchmark-protocol.md](../../research/v5-phase0/benchmark-protocol.md).
   - The sixteen phases are reordered by results in [roadmap.md](../../research/v5-phase0/roadmap.md).
   - A phase is done when its acceptance criteria are measured, not when its modules exist.
2. **ADR-0001 stays in force for the next phase.**
   - New work is in Python with the standard library only.
   - A hot path moves to native code, with Rust as the default, when one of ADR-0001's triggers or one of the triggers below fires.
   - The port must keep the same Python interface and be tested against the Python implementation as its reference.
   - The v5.0 Phase 1 item "Rust workspace" is replaced by a Python foundation phase ([roadmap.md](../../research/v5-phase0/roadmap.md), Phase 1).
3. **One package ([ADR-0002](0002-single-package-layout.md)).**
   - New subsystems are subpackages: `cir/`, `concepts/`, `representation/hdc.py`.
   - A boundary becomes a separate package, or a crate, only when a measured need forces it, such as a native module.
4. **Wording.** Atlas Genesis is not described as AGI, ASI, conscious or "understanding". The proposal's own table of corrected premises is adopted, as checked in the reconciliation §3.
5. **Targets.** The proposal's targets (its §7) are adopted as engineering targets, with the measurable definitions in the reconciliation §6, item 7.

## Alternatives considered

| Alternative | Why it was not chosen |
|---|---|
| Rewrite in Rust now, in about eighteen crates (v5.0 as written) | No measured bottleneck calls for it. It would set aside a tested system (199 tests on this branch) and the small trusted base that makes the static safety tests meaningful. The first phases would be spent rebuilding what exists. It is also what the proposal's own §26 warns against: dozens of subsystems built before the architecture is shown to learn. |
| Python orchestration over a Rust core now (for example, through PyO3) | This is the planned route once a trigger fires. Doing it now adds a native toolchain and a build dependency without a profiled hot path to justify them. |
| Accept v5.0 as a specification of capabilities | Some of its premises are contradicted (H13 a), and some requirements rest on no measurement (the global workspace, §4). |
| Set v5.0 aside | Several of its corrections are right, and Phase 0 supports them: similarity is not meaning, abstention, bitemporal facts, concept formation. |

## Consequences

**Positive**

- The measured system is the released system plus new modules. Results compare directly with v0.1–v0.3.
- Every port decision rests on a measurement.
- Representations stay data-only (CIR atoms and rules, ACR s-expressions). A later port can therefore be checked against the Python implementation, input by input.

**Negative**

- CPython bounds the speed of the closure and of the enumerator. A Rust closure would likely be faster by a constant factor. That has not been measured.
- The default CPython build has no thread-level parallelism, and the package deliberately imports neither `threading` nor `multiprocessing`.
- The proposal's programme order changes: its Phase 1 (Rust workspace) does not happen.

**Risks**

- If distribution as a native binary, or embedding in another product, is a requirement, a port grows larger the longer it waits. Keeping the representations data-only and the interfaces narrow is the mitigation. The owner should say whether such a requirement exists.
- Reordering the phases by results can leave proposed subsystems, such as attention or multimodal perception, unbuilt for a long time. That is intended, but it should be visible: [feasibility.md](../../research/v5-phase0/feasibility.md) lists them.

## Revisit when

- Any trigger of [ADR-0001](0001-python-stdlib-prototype.md) fires.
- After incremental maintenance, the first answer after a new fact still exceeds 100 ms at the knowledge-base size a real user reaches. Measure first what that size is.
- Memory per stored literal becomes the binding constraint for the 4 GB profile. It has not been measured per literal yet.
- The owner sets native distribution or embedding as a requirement.

## References

- Gupta, A., Mumick, I. S., & Subrahmanian, V. S. (1993). Maintaining views incrementally. *Proceedings of ACM SIGMOD 1993*, 157–166.
- Motik, B., Nenov, Y., Piro, R., & Horrocks, I. (2019). Maintenance of datalog materialisations revisited. *Artificial Intelligence*, 269, 76–136.
- Phase 0 documents: [reconciliation](../../research/v5-phase0/reconciliation.md), [hypotheses](../../research/v5-phase0/hypotheses.md), [report](../../experiments/phase0-v5/REPORT.md).
