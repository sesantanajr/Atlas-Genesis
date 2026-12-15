# Roadmap after Phase 0, prioritised by its results

*Atlas Genesis research programme · v5.0 Phase 0 · 2026-12-15 · proposed, pending the owner's decisions on [ADR-0014](../../docs/adr/0014-v5-programme-amendment.md)–[0016](../../docs/adr/0016-concepts-as-synthesized-predicates.md)*

The v5.0 proposal lists sixteen phases in a fixed order (its §25). This roadmap keeps its scope and reorders it by what Phase 0 measured:

1. Defects that make results untrustworthy come first.
2. Next comes making what was demonstrated usable and durable.
3. Then the weakest measured points.
4. Last, the subsystems that have no evidence yet. Each of them starts with a hypothesis that can fail.

Rules for every phase:

- **Entry.** The phase's hypotheses are pre-registered as in [benchmark-protocol.md](benchmark-protocol.md): statement, metric, threshold, decision rule.
- **Exit.** The phase ends when its acceptance criteria are *measured*, whatever the labels turn out to be, and the results are reported.
- **No regressions.** The v0.1 benchmark suite (H1–H10) and the Phase 0 runner (H11–H18) are re-run at the end of every phase. Changes are reported.
- **Language.** Python with the standard library, unless [ADR-0014](../../docs/adr/0014-v5-programme-amendment.md)'s triggers fire.

## What Phase 0 says to prioritise

| Result | Consequence for the plan |
|---|---|
| Consolidation erases a refutation; risk levels are constants; a protected target is missing from its test (reconciliation §7) | Fix before building on them: Phase 1 |
| The first answer after a new fact recomputes everything: 388 ms at 10,000 facts, 1,565 ms at 20,000 (H16 d) | Incremental maintenance: Phase 1 |
| The knowledge base of statements is not persisted, and has no audit log | Persistence with provenance: Phase 1 |
| The compiler never misread, but read only 3 of 19 paraphrases (H15) | Coverage from real and blind sentences, keeping abstention: Phase 4 |
| Concepts from 4 + 4 examples: 0.921. From 2 + 2: 0.672. One H17 run failed; refining by counterexample fixed it in an exploratory follow-up. | Put refinement and the user's questions in the loop, and re-test H17 pre-registered: Phase 2 |
| A concept's confidence is not calibrated | Calibrate on held-out labels: Phase 2 |
| Hypervector similarity is neither meaning (H13 b) nor ≥ 0.82 after a typo (H13 a). HDC lookup is 9× faster than difflib but less accurate (H14 b). | No HDC in the reasoning path. Keep it as an optional lookup accelerator, to be judged only against a lexical baseline: Phase 5 |
| Resources are far inside the targets (H18) | No performance port now (ADR-0014). Re-measure on Linux and on the Nano profile: Phase 1 |
| Every data set was written by the author | Blind and external sets: Phases 3, 4 and 6 |

## Phase 1 — Foundation: correctness, persistence, incremental deduction

*Replaces the proposal's Phase 1 ("Rust workspace"). Covers the proposal's operational foundation.*

1. **Fix the four defects** of [reconciliation §7](reconciliation.md#7-discrepancies-between-the-repositorys-documents-and-its-code), each with a regression test:
   - deduplication keeps feedback;
   - "reproduces the examples" is kept apart from "confirmed by the user";
   - risk is estimated from the target and the change, and a concept that was ever contradicted needs a human;
   - `supervision` is added to the protected-targets test.

   Also update the stale [architecture.md](../../docs/architecture.md).
2. **Persist the CIR knowledge base** in the SQLite substrate. Facts and rules are stored with source, sentence, record time and retraction. Statements are audited in the hash chain.
3. **Incremental maintenance** of the closure: counting or delete-and-rederive (Gupta et al., 1993; Motik et al., 2019).
4. **Measurements on Linux** and under a 2 vCPU / 4 GB limit; energy counters where they can be read.
5. **An adversarial suite for statements:** poisoned rules, contradictions at scale, budget exhaustion. See the [threat model](../../docs/security.md#statements-rules-and-learned-concepts-v50-phase-0-experimental).

**Acceptance**

- Every defect has a failing-then-passing test.
- On randomised sequences of assertions and retractions, the incremental closure equals the full recomputation.
- The first answer after a new fact meets the proposal's hot-retrieval target (p95 ≤ 20 ms) at 10,000 facts, or the shortfall is reported with a profile.
- H1–H18 do not regress.

## Phase 2 — The vertical slice in the product

*Covers parts of the proposal's Phases 2 and 6.*

1. **The CIR session in the dialogue and in Atlas Lab.** Statements, questions, explanations and contradictions are reachable from the app.
2. **Refinement and questions in the loop.**
   - A statement that contradicts a concept ("reviver não é palíndromo") is offered as a counterexample.
   - Questions chosen by committee are asked of the user, with a cap on how many.
3. **Promotion needs the user's approval.** A concept becomes a skill only with the user's consent (medium risk, so a human decides, once Phase 1 fixes risk levels).
4. **Calibrated concept confidence** on held-out labels.

**Acceptance (to be pre-registered)**

- H17 re-tested with refinement, on new seeds: ≥ 80 % of new tasks per concept.
- Calibration error of concept confidence reported against a threshold fixed beforehand.
- The vertical slice runs in the app with the same transcript as the runner.

## Phase 3 — Reasoning beyond deduction, against external data

*The proposal's Phase 3.*

1. **An external open-world rule-reasoning set**, such as ProofWriter's theories (Tafjord et al., 2021), first as CIR and then as text.
2. **Abduction:** "what facts would make this true?", computed over the closure, with every candidate labelled as an assumption.
3. **Temporal intervals** (Allen, 1983) on top of the bitemporal facts.
4. **Defaults** ("normally", "unless"), only if real sentences from Phase 2 ask for them. They would need stratified negation.

**Acceptance**

- External accuracy is reported against a published baseline.
- No answer is "true" or "false" without a derivation.
- Abduction candidates are checked by re-deriving the goal.

## Phase 4 — Language coverage without misreadings

*The proposal's Phase 4.*

1. **A blind sentence set**, written by people who have not seen the system, and anonymised real operator sentences from Phase 2, collected with consent.
2. **The grammar grows from what users actually said.** Each new construction comes with its own tests.
3. **Measure coverage and misreadings per construction.** A learned component is considered only if it can abstain, and only after [ADR-0008](../../docs/adr/0008-no-neural-component-v0-1.md) is revisited.

**Acceptance**

- Misreadings stay below 5 % on the blind set.
- Coverage is reported per category, whatever it is.

## Phase 5 — Memory and retrieval

*The proposal's Phase 5.*

1. Memory layers with measured latency against size.
2. Lexical baselines (BM25, difflib) for every retrieval claim. HDC lookup stays only if it beats them on cost at equal accuracy.
3. **Attention**, only with a hypothesis it can fail: a task where limiting what is retrieved by salience changes cost or accuracy.

## Phases 6 to 15

These follow the proposal's order. Each starts with its own pre-registered hypotheses, and its scope is restated where [feasibility.md](feasibility.md) found it infeasible as specified.

| Phase | Scope, restated where needed | Entry condition |
|---|---|---|
| 6 Concepts | Relational concepts over knowledge-base facts; splitting and merging; a concept suite written by others | Phase 2 |
| 7 World model | Learned effects expressed as CIR rules; prediction accuracy per domain. *Not* a universal world model. | Phases 1, 3 |
| 8 Skill compilation | Checkable preconditions and a cost estimate per skill ([contracts.md](contracts.md) §3.6); ARC grids through an adapter | Phase 6 |
| 9 Research and tools | v0.3 research joined to CIR statements. Page text is never compiled into rules without the user's confirmation. | Phases 2, 4 |
| 10 Continual learning | Retention curves; rule compression checked by comparing closures | Phase 1 |
| 11 Metacognition and economy | Calibration per competence; strategy chosen by expected value | Phases 2, 10 |
| 12 Imagination and curiosity | Experiments chosen by expected information gain, in the world model and in concepts | Phases 7, 11 |
| 13 Supervised evolution | Quarantine stage; an adversarial suite for the gate | Phase 1 |
| 14 Perception and communication | First decide whether an optional, separately measured perception model is acceptable. v5.0 itself says to measure it apart. | Owner's decision |
| 15 Integral validation | Soak tests, portability, adversarial security, independent replication | All |

## Decisions that only the owner can take

1. **Rust** ([ADR-0014](../../docs/adr/0014-v5-programme-amendment.md)): keep Python until a trigger fires, or port now for reasons other than speed, such as distribution or embedding.
2. **Neural perception** (Phase 14): acceptable as an optional, separately measured component, or out of scope.
3. **Acceptance of ADR-0015 and ADR-0016**, which make the CIR and concepts part of the architecture.

## References

- Allen, J. F. (1983). Maintaining knowledge about temporal intervals. *Communications of the ACM*, 26(11), 832–843.
- Gupta, A., Mumick, I. S., & Subrahmanian, V. S. (1993). Maintaining views incrementally. *Proceedings of ACM SIGMOD 1993*, 157–166.
- Motik, B., Nenov, Y., Piro, R., & Horrocks, I. (2019). Maintenance of datalog materialisations revisited. *Artificial Intelligence*, 269, 76–136.
- Tafjord, O., Dalvi, B., & Clark, P. (2021). ProofWriter: Generating implications, proofs, and abductive statements over natural language. *Findings of ACL-IJCNLP 2021*, 3621–3634.
