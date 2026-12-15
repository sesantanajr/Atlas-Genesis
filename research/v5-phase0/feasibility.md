# Feasibility of the v5.0 subsystems

*Atlas Genesis research programme · v5.0 Phase 0 · 2026-12-15*

This document gives each subsystem the v5.0 proposal asks for a verdict based on evidence. The evidence comes from:

- this repository's code;
- the Phase 0 measurements ([REPORT.md](../../experiments/phase0-v5/REPORT.md));
- the published literature ([review.md](review.md), and the main [literature review](../literature-review.md)).

What the repository already contains is checked in [reconciliation.md](reconciliation.md). This document asks a different question: can the subsystem be built *as the proposal specifies it*, at the proposal's cost, and what would show it?

## Verdicts

| Verdict | Meaning |
|---|---|
| **Demonstrated, narrow** | A prototype exists and a pre-registered hypothesis about it was supported, within the scope stated. |
| **Exists** | Implemented and measured in v0.1–v0.3. |
| **Feasible, unproven** | A known technique fits the requirement at a plausible cost. Nothing was measured here yet. |
| **Research risk** | No known technique meets the requirement as specified within the constraints (CPU only, no LLM, standard library). It needs a hypothesis tested before any build. |
| **Not feasible as specified** | The requirement conflicts with a measurement or with known results. It must be restated before work starts. |

## 1. The fifteen subsystems

| v5.0 subsystem | Verdict | Evidence | Main risk | Next measurable step | Phase |
|---|---|---|---|---|---|
| 4.1 Semantic compiler | **Demonstrated, narrow.** Open language is a **research risk**. | H15: 0 misreadings in 87 sentences; 20 of 20 out-of-scope sentences abstained; 3 of 19 paraphrases read | Coverage: a hand-written grammar reads only what it was written for. The proposal's Windows 10 → 11 example needs domain knowledge the compiler does not have. | A blind sentence set and real operator sentences; coverage and misreadings per construction | 4 |
| 4.2 Concept genesis | **Demonstrated, narrow**: unary concepts over strings, lists and integers | H11 0.921 from 4 + 4 examples; H12 +6.6 pp for QBC; H17 98 % / 65 % / 98 % | Concepts the ACR cannot express (3 of 20); wrong rules from few examples; no splitting, merging or calibration | Relational concepts over knowledge-base facts; a concept suite written by others | 6 |
| 4.3 Universal world model | Narrow model **exists**. "Universal" is **not feasible as specified**. | v0.3 learns action effects from interventions and answers counterfactuals in its domains. No method learns a world model for every domain at this cost. | Claims beyond the domains measured | Restate as per-domain models with measured prediction accuracy. Express learned effects as CIR rules. | 7 |
| 4.4 Universal reasoner | Deduction **demonstrated** (H16); induction **exists** (synthesis). Abduction **feasible, unproven**. Probabilistic reasoning is a **research risk**. "Universal" is **not feasible as specified**. | H16: 0.48 CPU-s at 10,000 facts; 0 unrelated changes under contradiction | No degrees of belief; probabilistic inference needs calibrated inputs the system does not have | Abduction as "what facts would make this true", over the closure; a rule-reasoning benchmark | 3 |
| 4.5 Skill compiler | **Exists**; concept → skill **demonstrated, narrow** | v0.1 H1, H2, H9; H17 | Of the skill fields v5.0 §10 lists, preconditions, postconditions and a cost estimate are absent. Purpose, tests and efficacy indicators are partial ([contracts.md](contracts.md) §3.6). | Checkable preconditions and a cost estimate per skill; measure reuse | 8 |
| 4.6 Cognitive attention | **Feasible, unproven**; no measured need | The vertical slice runs without it | Building it without a task where it changes the outcome | Define a task where salience-limited retrieval changes cost or accuracy, then test it | 5 |
| 4.7 Imagination engine | Narrow simulation **exists** (world model) | v0.3 simulation and counterfactuals | Simulation outside learned domains is guesswork | Use simulation to pick experiments, and measure the learning gain | 12 |
| 4.8 Curiosity engine | First piece **demonstrated**: questions where hypotheses disagree (H12). The rest is **feasible, unproven**. | H12; v0.3 revisits unsolved tasks | Curiosity that costs the user's time: each question is a label someone must give | Information gain per question asked, in concepts and in the knowledge base | 12 |
| 4.9 Experiential learning | **Exists**, with a defect | v0.2–v0.3 feedback, calibrator, lessons from errors. Reconciliation §7.1: consolidation erases a refutation. | Learning that forgets corrections | Fix §7.1 and test it; retention curves (v0.1 H8) | 1, 10 |
| 4.10 Cognitive compression | **Exists** for procedures; **feasible, unproven** for facts and rules | v0.1 H3 (MDL) | Compressing rules without changing answers | Rule subsumption and redundancy removal, checked by comparing closures | 10 |
| 4.11 Self-competence model | Calibration **exists** for tasks. Concepts and statements are not calibrated. | v0.1 H7 | Few observations per competence | Coverage–error curves per competence; calibrate concept confidence on held-out labels | 11 |
| 4.12 Evolution lab | **Exists**, with gaps | Gate, sandbox, audit and rollback; concepts are promoted through the gate (H17) | Risk levels are constants; a protected target is missing from its test; no quarantine stage; no adversarial tests (reconciliation §7.3–7.4) | Risk estimated from the target and the change; an adversarial suite | 1, 13 |
| 4.13 Multimodal perception | **Research risk**, high | Nothing exists. Useful vision or speech without a neural component or a GPU is not known at the proposal's cost. | It conflicts with [ADR-0008](../../docs/adr/0008-no-neural-component-v0-1.md) and with the resource targets | Decide first whether an optional, separately measured perception model is acceptable (v5.0 itself says to measure it apart) | 14 |
| 4.14 Cognitive economy | **Exists**, partly | Elastic engine (recall → reuse → tiered search), profiles, closure budgets (H16 exploratory) | A fixed order instead of choices by expected value | Choose the strategy from the competence model; measure effort saved | 11 |
| 4.15 Intelligence benchmark | **Exists** for internal hypotheses; external benchmarks **feasible, unproven** | H1–H18 runners | Every data set so far was written by the author | ARC-AGI and rule-reasoning sets ([benchmark-protocol.md](benchmark-protocol.md) §2) | from 3 |

## 2. The core sections of the v5.0 prompt

| v5.0 section | Verdict | Evidence and notes |
|---|---|---|
| §4 Cognitive kernel, global workspace | Kernel **exists** (the Atlas loop and the session). The global workspace is a **research risk without a stated need**. | The vertical slice works with one loop. A workspace should come with a hypothesis it can fail ([ADR-0015](../../docs/adr/0015-cir-and-deduction.md)). |
| §5 CIR | v0.1 **demonstrated, narrow** | Atoms, rules, queries, goals, provenance and bitemporal facts. Not yet present: degrees of belief, events, modality, causal relations, quantifiers other than universal ([contracts.md](contracts.md) §2.4). |
| §11 Multilayer memory | **Exists**, partly | One SQLite file holds episodes, library versions, facts and the cited knowledge base. The CIR knowledge base is not persisted yet. A hot/warm/cold library is partly there: abstractions can be archived. |
| §20 Language and communication | **Exists**, narrow | The v0.2 dialogue and the CIR session. Replies come from templates. Explanations quote the user's own sentences. |
| §21 Zero-trust security | **Exists**, partly | Policy, gate, static scans, loopback lab and research consent. Not yet present: an OS-level sandbox, authentication, an external anchor for the audit log ([security.md](../../docs/security.md), N1, N6, N10). The new attack surface is in the threat-model delta there. |
| §22 Portability; Rust | Portability **exists** (Windows installer, CI on Linux, Windows and macOS). Rust is **the owner's decision** ([ADR-0014](../../docs/adr/0014-v5-programme-amendment.md)). | No Phase 0 measurement shows a bottleneck that a language change would fix better than an algorithmic one. |
| Proposal §7, resource targets | **Met at Phase 0 scale** on one Windows machine | See §3. |

## 3. The proposal's resource targets, measured

The targets are the proposal's own (its §7, "engineering goals, not proven performance"). The definitions used are in [reconciliation.md](reconciliation.md) §6, item 7.

| Target | Proposal | Measured (H16, H18) | Verdict |
|---|---|---|---|
| Idle memory of the core | ≤ 150 MB | 25.4 MB | Met |
| Memory during light operations | 150–500 MB | Peak 132.1 MB | Met (below the range) |
| Dedicated GPU | none | none | Met |
| Billable LLM tokens; LLM dependency | zero; none | zero; none | Met |
| Basic offline operation | required | The whole Phase 0 runs offline | Met |
| Hot memory retrieval, p95 | ≤ 20 ms | 0.004 ms (`ask`, warm). After a new fact: 388 ms at 10,000 facts. | Met when warm. Not met for the first answer after a change, until incremental maintenance exists. |
| Simple skill dispatch, p95 | ≤ 100 ms | 0.68 ms | Met |
| Learning without global retraining | required | Concepts, rules and facts are added without retraining | Met |
| Traceability of sensitive actions | 100 % | Library changes are audited in a hash chain. Statements keep their source and record time, but the CIR knowledge base has no audit log. | Partly met |
| Critical regressions accepted in evolution | zero in the defined tests | The gate rejects regressions on its validation tasks | Met for the defined tests |

Caveats:

- These are measurements on one Windows 11 machine, with knowledge bases of up to 20,000 facts.
- They are not measurements on the Nano profile (2 vCPU) or on Linux.
- Persistence and larger knowledge bases will change them.

## 4. What this changes in the plan

1. **Build on what was demonstrated:** the compiler that abstains, deduction with provenance, and concepts that become skills. These form the core of the next phases.
2. **Fix what is broken before adding:** the four code defects found in reconciliation §7.
3. **Restate what is not feasible as specified:** a universal world model, a universal reasoner, multimodal perception without neural components. Restate each as a scoped claim that can be measured.
4. **Defer what has no stated need:** attention and the global workspace. Each needs a hypothesis it can fail first.

The order is in [roadmap.md](roadmap.md).
