# Reconciliation — the v5.0 proposal against the v0.3.0 repository

*Atlas Genesis research programme · v5.0 Phase 0 · 2026-12-15*

## What this document is

The v5.0 proposal ("Adaptive Universal Intelligence") is a review of the owner's **v4.0 specification**: a design document whose main language is Rust. It was not written against this repository. The repository is a Python prototype, released as v0.3.0, with its own completed Phase 0 (hypotheses H1–H10, [REPORT.md](../../experiments/results/REPORT.md)).

As a result, some of the proposal's diagnoses describe the specification and not the code. This document does three things:

1. It checks each claim of the proposal against the code. Every claim gets a file or a measured result as evidence.
2. It maps every v5.0 subsystem and every section of the v5.0 prompt to one of three states:
   - exists in v0.3.0;
   - prototyped on this branch;
   - absent.
3. It lists the points where we disagree with the proposal, and the discrepancies between the repository's documents and its code that turned up along the way.

The feasibility of each subsystem is in [feasibility.md](feasibility.md). The new hypotheses are in [hypotheses.md](hypotheses.md).

---

## 1. Summary

- **The proposal underestimates the repository in five places.**
  - Algorithm synthesis.
  - World model.
  - Learning by experimentation.
  - Controlled evolution.
  - Scientific evaluation.

  Each is marked *absent* in the proposal's table, and each exists in v0.3.0, within stated limits (§2).
- **Most of the premise corrections were already the repository's position.** Of the twelve corrections, nine were already in the code or the documents:
  - no MCTS;
  - no promise that out-of-memory errors are impossible;
  - external evidence is kept;
  - validation is by execution, not by syntax;
  - and others, in §3.

  The other three are about hyperdimensional computing, which v0.3.0 did not implement. This branch now measures them (H13, H14).
- **What is genuinely new, and worth building.**
  - An intermediate representation for statements, with deduction, provenance and time.
  - A language front end that abstains instead of guessing.
  - Concepts learned as executable predicates.
  - A competence model.
  - Lifecycle controls for data.
  - Resource limits enforced by the operating system.

  The first three are prototyped on this branch.
- **One decision belongs to the owner: Rust.**
  - v5.0 §22 says "Preserve Rust as the main language".
  - [ADR-0001](../../docs/adr/0001-python-stdlib-prototype.md) keeps Python until profiling justifies a port.
  - [ADR-0014](../../docs/adr/0014-v5-programme-amendment.md) proposes keeping ADR-0001 and gives the evidence from this phase. It is *Proposed*, not accepted.

---

## 2. The proposal's deficiency table, checked against v0.3.0

The proposal's table rates fifteen capabilities "in v4.0". The third column says what the repository actually has. The last column says what this branch adds.

| Capability | Proposal (v4.0) | v0.3.0 repository: evidence | This branch (Phase 0 v5) |
|---|---|---|---|
| Deep semantic understanding | Insufficient | A controlled language for *tasks* ([language/controlled.py](../../atlas_genesis/language/controlled.py), [ADR-0009](../../docs/adr/0009-language-as-interface.md)) and a dialogue layer with fixed verbs ([dialogue/](../../atlas_genesis/dialogue)). Nothing represents the meaning of a statement. | A statement representation (CIR) and a pt-BR/English compiler that abstains. It covers only the constructions it was written for (H15). **Still no open-domain understanding.** |
| Autonomous concept formation | Absent | Library abstractions are *procedural* concepts, found by anti-unification and MDL ([ADR-0005](../../docs/adr/0005-mdl-antiunification-library-learning.md)). There are no categories learned from examples. | Concepts as synthesised predicates: query by committee, held-out validation, refinement by counterexample, relations between concepts (H11, H12). |
| Learning new skills | Partial | Program synthesis from examples, library learning and the gate. H1 and H2 are **supported** ([REPORT.md](../../experiments/results/REPORT.md) §1). | A validated concept is promoted to a library operator and becomes usable in new tasks (H17). |
| Mental models of the world | Absent | **Exists, in a narrow scope.** [world_model/model.py](../../atlas_genesis/world_model/model.py) learns each action's effect as an ACR program from *interventions*. It runs a disambiguating experiment when hypotheses tie, simulates several steps, plans by search, and compares counterfactuals. Scope: deterministic, fully observable, small states. | Bitemporal facts (valid time and record time) in the knowledge base. No causal levels. |
| Deductive, inductive and abductive reasoning | Partial | Induction: program synthesis. No deduction engine. No abduction. | Deduction: forward chaining with provenance, four truth values and budgets. **No abduction.** |
| Generalisation across domains | Experimental | H5 (transfer from lists to other domains) is **contradicted** (exploratory). | Nothing new. |
| Autonomous algorithm synthesis | Absent | **Exists.** Bottom-up typed enumeration with observational equivalence ([ADR-0004](../../docs/adr/0004-bottom-up-enumeration-with-oe.md)), across four domains. Limits: programs of cost ≤ 12–14, combinators only, no general recursion. | Concept learning reuses the same synthesis. |
| Learning by experimentation | Absent | **Exists, in a narrow scope.** The world model chooses interventions and disambiguating experiments. The benchmark lab runs controlled experiments with ablations ([docs/experimentation.md](../../docs/experimentation.md)). | Query by committee chooses the value to ask about (H12). |
| Imagination and scenario simulation | Absent | **Partial.** The world model runs multi-step simulation and counterfactual comparison, in its narrow scope. | Nothing new. |
| Pragmatic understanding of language | Insufficient | None. | None. The compiler abstains on modality, quantifiers, time and similar constructions instead of guessing. |
| Goal-directed curiosity | Absent | The curriculum revisits never-solved tasks after the library improves (`_revisit_failures` in [core/atlas.py](../../atlas_genesis/core/atlas.py), called by `consolidate`). There is no model of knowledge gaps. | A goal is recorded with the phrases it uses that the knowledge base does not know. This is not curiosity. |
| Self-assessment of competence | Insufficient | A learned logistic calibrator (ECE and Brier). H7 is **supported**. "I don't know" when search fails. | Abstention by the compiler; concept status (*hypothesis*, *validated*, *contradicted*). There is no competence model per domain. |
| Controlled evolution of cognitive mechanisms | Absent | **Exists.** The sandboxed evolution gate, risk policy, protected targets, rollback and a hash-chained audit log ([ADR-0006](../../docs/adr/0006-empirical-evolution-gate.md)). H3 holds on safety. Its value is not shown at this scale. | Concepts are promoted through the same gate. |
| Multimodal perception | Absent | Text extraction from HTML for research (v0.3). | Nothing new. |
| Scientific evaluation of intelligence | Absent | **Exists, for internal hypotheses.** H1–H10 with paired bootstrap intervals, ablations, three seeds and a pre-registration caveat. **Missing:** external benchmarks (ARC), external baselines, energy. | H11–H18 with baselines that are not Atlas (an HDC prototype, 1-nearest-neighbour, majority). |

---

## 3. The proposal's premise corrections, checked against v0.3.0

| v4.0 premise | Proposal's correction | Repository's position | Evidence on this branch |
|---|---|---|---|
| Hypervectors represent meaning automatically | Mathematical similarity is not understanding | v0.3.0 had no HDC code. The [literature review](../literature-review.md) §6.1 treats VSA as a representation, not as understanding. | [hdc.py](../../atlas_genesis/representation/hdc.py) is experimental and is not on the solve path. H13 (b) measures similarity against meaning. |
| A spelling error keeps more than 82 % similarity | An experimental hypothesis, not a guarantee | No position (no HDC). | H13 (a), by word length, metric and encoding. |
| No tokenisation means little processing | Byte processing has a cost | No position. | H14 (a). |
| MCTS suits all complex reasoning | One strategy among others | MCTS was considered and rejected for synthesis ([ADR-0004](../../docs/adr/0004-bottom-up-enumeration-with-oe.md)). | — |
| Zero hallucination | Verification, traceability, abstention, error metrics | Answers are checked against the examples. The system says "I don't know" when search fails. Confidence is calibrated (H7). No "zero" claim. | The compiler abstains with a reason. The knowledge base answers *unknown* in an open world. |
| Out-of-memory is impossible | Mitigate with OS limits; promise nothing absolute | Already stated: Python-level limits are not an OS sandbox ([security.md](../../docs/security.md) N6, N7). Budgets per profile ([ADR-0010](../../docs/adr/0010-cpu-first-profiles.md)). | Budgets on the closure (`max_derived`, `max_rounds`) answer "unknown (incomplete)" instead of growing without limit. |
| Preemption under 1 ms | Measurable targets | No such claim. Deadlines are cooperative and checked between chunks (N7). | Not measured in this phase. |
| SQLite without lock contention | WAL still has a single writer | SQLite with WAL and `synchronous=NORMAL` ([substrate/graph.py](../../atlas_genesis/substrate/graph.py)). There is no lock-free claim. | Not measured in this phase. |
| Discard all external evidence | Keep the minimum evidence needed for audit | Research keeps cited sources and lessons with their sources ([ADR-0013](../../docs/adr/0013-research-knowledge-and-learning-from-errors.md)). | Every fact keeps the sentence it came from and its record time. |
| Frequency of use decides importance | Separate relevance, reliability, criticality, frequency | Partly applies. An abstraction unused for some rounds is *archived*, and only if the gate finds no regression. Archiving is reversible. The v4.0 "thermal library" with levels 1–10 does not exist. | Not addressed. |
| Dropping data erases it | Freeing memory does not overwrite | No secure-erase claim. "Forget a topic" marks documents as removed (soft delete, [knowledge/base.py](../../atlas_genesis/knowledge/base.py) `forget_topic`). | Not addressed. Listed as absent in [feasibility.md](feasibility.md). |
| AST validation guarantees working code | Also semantic, behavioural and security tests | AST validation is never used. Programs are accepted by execution on examples. Library changes are accepted by held-out validation tasks in the gate. | Concepts are accepted by held-out accuracy, not by syntax. |

---

## 4. The fifteen proposed subsystems

| v5.0 subsystem | In v0.3.0 | Prototype on this branch | State after Phase 0 |
|---|---|---|---|
| 4.1 `semantic-compiler` | Task language, dialogue verbs | [cir/semantic.py](../../atlas_genesis/cir/semantic.py): pt-BR/English, abstains, guesses the language | **Prototype**: controlled grammar, measured (H15) |
| 4.2 `concept-genesis` | Procedural abstractions | [concepts/formation.py](../../atlas_genesis/concepts/formation.py) | **Prototype**: forming, refining and relating concepts. No splitting or merging. |
| 4.3 `universal-world-model` | Learned dynamics, interventions, counterfactuals (narrow) | Bitemporal facts in [cir/reasoner.py](../../atlas_genesis/cir/reasoner.py) | **Partial.** Not integrated with the CIR. No causal levels. |
| 4.4 `universal-reasoner` | Induction by synthesis | Deduction with Belnap values, provenance, budgets | **Partial.** Deduction and induction only. |
| 4.5 `skill-compiler` | ACR, synthesis, library learning, gate | A concept becomes a skill | **Exists.** The skill fields required by v5.0 §10 are only partly present. |
| 4.6 `cognitive-attention` | — | — | **Absent** |
| 4.7 `imagination-engine` | World-model simulation (narrow) | — | **Partial**, narrow |
| 4.8 `curiosity-engine` | Revisiting unsolved tasks | Goals with unknown phrases | **Absent** as specified |
| 4.9 `experiential-learning` | Feedback, calibrator, lessons from errors | — | **Partial** |
| 4.10 `cognitive-compression` | MDL with anti-unification | — | **Exists**, for procedures only |
| 4.11 `self-competence-model` | Calibrator | Abstention, concept status | **Partial** |
| 4.12 `evolution-lab` | Gate, sandbox, audit, rollback | Concept promotion through the gate | **Exists.** No quarantine stage; no adversarial tests. |
| 4.13 `multimodal-perception` | HTML text | — | **Absent** |
| 4.14 `cognitive-economy` | Elastic engine: recall → reuse → tiered search; profiles | Budgets on the closure | **Partial.** Fixed order, no expected-utility choice. |
| 4.15 `intelligence-benchmark` | H1–H10 runner | H11–H18 runner | **Exists** for internal hypotheses. External benchmarks absent. |

---

## 5. The v5.0 prompt, section by section

| § | Topic | Repository and branch | Note |
|---|---|---|---|
| 1 | Mission | Consistent with the [manifesto](../../docs/manifesto.md) | — |
| 2 | Keep the ten v4.0 subsystems | Hardware governor: CPU profiles. HDC: experimental on this branch. DAG orchestration: no. Identity and workspaces: no. Thermal library: no. Procedural research: yes (v0.3). Causal planning: the narrow world model. Consolidation (REM): yes, `consolidate`. Persona: dialogue. Tool bridge: Atlas Lab, host package. | Several v4.0 subsystems were never built. They are not part of this phase. |
| 3 | Constitution, laws 1–12 | Laws 2, 3, 5, 7, 8, 10 and 11 already hold: no LLM; no subword tokeniser; no GPU; audit; nothing unverified promoted; consent for the network; protected targets. Laws 1 and 9 hold in part. Law 12 is the evaluation stance of H1–H18. | Law 8 has one exception: the store labels search results "verified" before any feedback (§7, item 2). |
| 4 | Cognitive kernel, global workspace | Absent. The literature review takes only the *pattern* of a shared workspace, in the substrate ([§7.5](../literature-review.md#75-global-workspace-theory)). | The Phase 0 vertical slice uses a plain session loop. Whether a workspace is needed is a hypothesis, not a requirement. See [ADR-0015](../../docs/adr/0015-cir-and-deduction.md). |
| 5 | CIR | **Prototype, v0.1**: entities, properties, relations, rules, goals, strong negation, contradiction, provenance, valid and record time. **Missing:** events, plans, actions, pre- and postconditions, quantifiers beyond universal rules, uncertainty degrees. | It follows "do not use Hamming similarity as proof of semantic equivalence". |
| 6 | Semantic compiler | **Prototype.** Has: lexical rules, singularisation, conjunction, negation, intent for goals, abstention with a reason, language detection. **Missing:** adaptive grammars, reference resolution, named-entity recognition, pragmatics, context. | Uses no HDC. Similarity is used only for "did you mean", never to merge predicates. |
| 7 | Concept genesis | **Prototype.** Has: operational definition, positive and negative examples, confidence, revision history, relations (subsumption, overlap, disjointness), promotion through validation. **Missing:** essential and contingent features, causal relations, hypervector representation, applicability conditions, splitting and merging. | Promotion uses held-out validation, not similarity, as §7 requires. |
| 8 | World model | v0.3 dynamics model (narrow) plus bitemporal facts | No observation/association/causality levels. |
| 9 | Reasoning engine | Forward chaining, unification, budgets → "incomplete", provenance, local contradictions. **Missing:** backward chaining, SAT/SMT, Bayesian inference, MCTS, abduction, analogy. | "Anytime" is partly met: a budget-limited closure returns sound partial results, marked incomplete. |
| 10 | ACCE and skills | ACR is a typed DSL; search is bounded; refinement is CEGIS-like for concepts. **Missing skill fields:** preconditions, postconditions, side effects, rollback per skill, cost estimate per skill. | — |
| 11 | Multi-layer memory | Episodic, procedural and semantic (knowledge base, v0.3) memory exist. Negative memory exists as refutations, but consolidation can erase them (§7, item 1). **Missing:** sensory, working, prospective, causal and metacognitive memory. | — |
| 12 | Experiential learning | Feedback, calibrator, lessons from errors. H8 (no forgetting) is supported within the benchmark. **Missing:** detection of distribution shift. | — |
| 13 | Compression | MDL anti-unification. | The gate tests the H4 question (support from several tasks). The answer was *not supported*. |
| 14 | Imagination | World-model simulation, narrow. | — |
| 15 | Curiosity | Absent as specified. | — |
| 16 | Metacognition | Calibration with ECE and Brier. **Missing:** competence per domain, coverage/error curves. | — |
| 17 | Cognitive economy | Recall → reuse → search in tiers is close to C0 → C1 → C2. **Missing:** C3, C4 as policies, admission control, process isolation. | — |
| 18 | Evolution lab | Gate, validation, versioning, rollback, protected targets, risk policy. **Missing:** quarantine stage, adversarial tests, a kill switch independent of the core. | See §7, item 3, on risk levels. |
| 19 | Multimodal perception | HTML text only. | — |
| 20 | Language and communication | Template replies in pt-BR and English. A reply can only render what the knowledge base or solver produced. | Phase 0 session replies follow the same rule. |
| 21 | Zero-trust security | Consent for the network, SSRF checks, page text treated as data, sandboxed evaluation, protected targets, audit chain. **Missing:** capability tokens, taint tracking across the CIR, OS-level limits, credential storage, an independent kill switch. | Threat-model delta in [docs/security.md](../../docs/security.md). |
| 22 | Portability and persistence | Windows MSI, Linux and macOS in CI; SQLite with WAL. **Missing:** migrations, encrypted backup, export and import. Rust: see §1. | — |
| 23 | Workspace of 18 crates | Not adopted. One package ([ADR-0002](../../docs/adr/0002-single-package-layout.md)). | The proposal itself allows consolidation. |
| 24 | Scientific evaluation | Internal hypotheses with statistics. | See [benchmark-protocol.md](benchmark-protocol.md). |
| 25 | Sixteen phases | — | Reprioritised by results in [roadmap.md](roadmap.md). |
| 26 | Phase 0 command | This branch | Deliverables are indexed in [README.md](README.md). |

---

## 6. Where we disagree with the proposal

1. **Factual errors about the system.** Five capabilities marked absent exist (§2): algorithm synthesis, world model, experimentation, controlled evolution and scientific evaluation. They exist within the limits stated there. The proposal saw the specification, not the code.
2. **Rust.** v5.0 §22 keeps Rust as normative. The repository's rule ([ADR-0001](../../docs/adr/0001-python-stdlib-prototype.md)) is to port only what profiling shows is a bottleneck.
   - The Phase 0 measurements (H16, H18) are the first such evidence for the new components.
   - [ADR-0014](../../docs/adr/0014-v5-programme-amendment.md) proposes keeping Python for the next phase. **The owner decides.**
3. **Eighteen crates (§23)** before any of them is proven is the "dozens of isolated subsystems" that §26 itself warns against. We keep one package until a boundary is forced by a measured need.
4. **Global workspace (§4)** is required by the proposal but supported by no measurement. We treat it as a hypothesis for a later phase.
5. **"Continual Learning — Systematic Review, 2026"** in the proposal's reference list could not be identified. It is not cited here until its exact reference is known. The [review](review.md) uses surveys we could verify.
6. **The Windows 10 → 11 example (§4.1)** expects the compiler to infer "required capabilities". That needs domain knowledge the compiler does not have. The Phase 0 compiler records the goal and the phrases it does not know, and asks.
7. **Targets.** We adopt the proposal's targets (§7 of the proposal) as engineering targets, defined so they can be measured:
   - idle memory: measured as resident set (H18);
   - "hot memory retrieval": measured as a knowledge-base `ask` (H16);
   - "simple skill dispatch": measured as recall of a solved task (H18).

   The definitions are ours. They are stated so others can disagree with them.

---

## 7. Discrepancies between the repository's documents and its code

These were found while reconciling. Each was checked in the code, and item 1 by running it.

1. **Consolidation erases a refutation.**
   - What happens:
     - `deduplicate_episodes` keeps the newest row of each (signature, program, solved) group ([memory/store.py](../../atlas_genesis/memory/store.py)).
     - When a refuted program is found again by search, the newer row has no feedback. Deduplication then deletes the older row, which held the refutation.
     - Recall then returns the refuted program.
   - Reproduced on this branch (`reverse` task):
     1. Mark the episode incorrect.
     2. Solve again.
     3. Consolidate's deduplication removes 1 row.
     4. `recall` returns `(reverse x0)`.
   - Related claims:
     - [docs/metacognition.md](../../docs/metacognition.md) already says search does not blacklist refuted programs.
     - It also says the consolidation corpus ignores them. That stops being true after deduplication.
   - Fix (Phase 1): deduplicate without losing feedback. For example, group by `correct` too, or carry the minimum `correct` forward.
2. **"Verified" before verification.** Search results are stored with status `verified` before any feedback (`record_episode` in [memory/store.py](../../atlas_genesis/memory/store.py)). Here "verified" means "reproduces the visible examples". Constitution law 8 asks for a distinction between that and a confirmed fact.
3. **Risk levels are constants.**
   - What the code does:
     - `authorize` returns "human" for medium and high risk, and that is tested ([security/policy.py](../../atlas_genesis/security/policy.py); `test_medium_risk_waits_for_a_human`).
     - But each of the three places that create a proposal passes `"low"`:
       - adding an abstraction;
       - archiving an abstraction;
       - promoting a concept.
     - Nothing estimates risk.
   - Effect on the docs: README goal 12 ("medium and high risk wait for a human") describes the mechanism correctly. Every real change still takes the automatic path.
4. **A protected target is not in its test.** `supervision` is a protected target ([security/policy.py](../../atlas_genesis/security/policy.py)). The loop in `test_protected_targets_are_forbidden` ([tests/test_evolution.py](../../tests/test_evolution.py)) does not include it.
5. **A stale document.** [docs/architecture.md](../../docs/architecture.md) is still titled v0.1 and counts "7 test modules". There are 12 at v0.3.0, and 15 on this branch.

Items 1 to 4 are listed for Phase 1 in [roadmap.md](roadmap.md). None of them was changed on this branch, so that the measured system is the released one plus the new modules.
