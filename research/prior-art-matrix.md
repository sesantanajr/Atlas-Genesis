# Prior-Art Matrix (*Matriz de anterioridade científica*)

*Atlas Genesis research programme · document for v0.1 · companion to the [literature review](literature-review.md) and the [hypotheses](hypotheses.md)*

This document separates, component by component, three things:

- **(A)** what Atlas Genesis uses as-is from existing research;
- **(B)** what it adapts;
- **(C)** what *might* be an original contribution.

It is written to keep the project honest. Most of Atlas Genesis is a careful integration of known ideas, and the matrix says so. The few candidate contributions are stated narrowly, each next to its closest prior art and to what would have to be shown before any novelty could be claimed.

> Design context: [whitepaper](../docs/whitepaper.md) · [architecture](../docs/architecture.md) · [ACR specification](../docs/acr-specification.md) · [benchmarks](../docs/benchmarks.md) · [results](../experiments/results/REPORT.md)

---

## 1. Classification

| Class | Meaning |
|---|---|
| **A — Existing, used as-is** | A published technique, implemented essentially as described in the literature. |
| **B — Adaptation** | A published idea that was modified, combined or re-scoped for Atlas Genesis. The modification is ours; the idea is not. |
| **C — Candidate contribution (provisional)** | We did not find this exact combination in the literature we reviewed. This is **not** a claim of novelty: the search was not exhaustive (§5), and every C entry lists what would have to be shown first. |

Citations are author–year. Full entries are in the [literature-review bibliography](literature-review.md#16-bibliography), except references used only in this matrix, which are listed in §6. All references were checked against publisher, arXiv or DBLP records in December 2026.

---

## 2. Component matrix

| # | Component (spec name) | What v0.1 implements | Class | Closest prior art | Notes |
|---|---|---|---|---|---|
| 1 | Universal Cognitive Substrate (UCS) | One SQLite store (WAL mode) for nodes, edges, facts, episodes, library versions, proposals and the audit log ([`substrate/graph.py`](../atlas_genesis/substrate/graph.py)) | A + B | Semantic networks and knowledge graphs; blackboard and global-workspace architectures (Baars 1988); Atomspace in OpenCog Hyperon (Goertzel et al. 2023); Soar and ACT-R memories | An engineering integration. A single store makes audit, versioning and rollback uniform. No novelty claimed. |
| 2 | Atlas Cognitive Representation (ACR) | Typed, first-order functional expressions as hashable nested tuples; s-expression syntax; content-addressed concept IDs ([`representation/`](../atlas_genesis/representation/)) | B | Typed lambda-calculus DSLs in DreamCoder (Ellis et al. 2021); Lisp s-expressions; content addressing | Deliberately first-order, with explicit function constructors instead of lambdas, so that enumeration stays total and compatible with observational equivalence. See the [ACR specification](../docs/acr-specification.md). |
| 3 | ACR type system | Polymorphic types with unification; a first-order guard (function types only in explicit function slots) | A | Hindley–Milner type inference (Milner 1978) | Standard. |
| 4 | Elastic Cognitive Engine (ECE): search | Typed bottom-up enumeration with observational equivalence (OE); function values fingerprinted on probe inputs ([`reasoning/enumerator.py`](../atlas_genesis/reasoning/enumerator.py)) | A | Escher (Albarghouthi et al. 2013); TRANSIT (Udupa et al. 2013); survey by Gulwani et al. (2017) | Standard technique. Fingerprinting function-valued terms on probe inputs is a small extension, probably not new; not claimed. |
| 5 | ECE: elastic budget | Recall, then reuse, then budget tiers; CPU deadline; policy clamp on candidates; per-domain escalation statistics ([`reasoning/engine.py`](../atlas_genesis/reasoning/engine.py)) | B | Iterative deepening (Korf 1985); anytime algorithms (Zilberstein 1996); learned halting in ACT and PonderNet; case-based reasoning for recall and reuse (Aamodt & Plaza 1994) | A symbolic analogue of adaptive computation. Not novel. |
| 6 | ECE: ambiguity analysis | Alternative consistent programs (up to 12) run on up to 40 probe inputs; the number of distinct behaviours feeds the confidence calibrator; the input on which they disagree most is returned as a query | B (weak candidate C4) | Version spaces (Mitchell 1982); distinguishing inputs in oracle-guided synthesis (Jha et al. 2010); query by committee (Seung et al. 1992); active-learning survey (Settles 2009) | See C4. |
| 7 | Adaptive Cognitive Compilation (ACC): candidate generation | All sub-programs, plus pairwise anti-unification of same-head sub-programs; at most 3 holes; task inputs always become holes ([`compiler/abstraction.py`](../atlas_genesis/compiler/abstraction.py)) | A + B | Plotkin (1970); Reynolds (1970); babble (Cao et al. 2023) | Syntactic only. Stitch-style top-down search (Bowers et al. 2023) would explore the space more completely. |
| 8 | ACC: scoring | `gain = Σ size saving − w · non-hole size(template)`, with a minimum gain | B | MDL (Rissanen 1978; Grünwald 2007); DreamCoder's Bayesian objective; Stitch's compression objective | Node counts stand in for code length (a uniform code). A crude proxy (see [literature review §2.4](literature-review.md#24-minimum-description-length-mdl)). |
| 9 | ACC: support threshold | A template must occur in the validated solutions of at least `min_tasks` (default 2) distinct tasks | B (weak candidate C2) | Minimum support in frequent-pattern mining (Agrawal & Srikant 1994); compression objectives favour multi-use templates implicitly; Berlot-Attwell et al. (2024) | See C2. |
| 10 | ACC: signature inference | Joint anti-unification of the signatures observed at every use site, then checked by type-inferring the template body under the result | B (weak candidate C3) | Anti-unification of type terms (Plotkin 1970; Reynolds 1970); type inference for new library primitives in typed library learners such as DreamCoder | See C3. |
| 11 | ACC: execution of abstractions | Abstractions compiled into closures; no `eval` or `exec` | A | Standard closure compilation in interpreters | — |
| 12 | Controlled evolution: the gate | Proposal → policy authorisation → sandboxed evaluation on held-out validation tasks → promote, reject or hold for approval → versioned library → hash-chained audit → rollback ([`evolution/gate.py`](../atlas_genesis/evolution/gate.py)) | **C (candidate C1)** | The utility problem and utility evaluation in explanation-based learning (Minton 1990); Soar chunking (Laird et al. 1986); DreamCoder; Voyager's self-verified skill library (Wang et al. 2023); Gödel machines (Schmidhuber 2007); regression testing and CI gates in software engineering | See C1. This is the most defensible candidate, and it is still provisional. |
| 13 | Security policy and protected targets | Frozen policy with a fingerprint. Protected targets: `policy`, `resource_limits`, `permissions`, `objectives`, `audit`, `supervision`. Risk levels map to automatic, human or forbidden decisions ([`security/policy.py`](../atlas_genesis/security/policy.py)) | A + B | Least privilege (Saltzer & Schroeder 1975); contrast with Gödel machines | Engineering practice. Part of the C1 combination. |
| 14 | Audit log | Hash-chained audit entries with chain verification | A | Linked time-stamping (Haber & Stornetta 1991) | Standard tamper evidence (it does not prevent tampering). |
| 15 | Negative evidence | Templates rejected by the gate are not re-proposed for `retry_after_rounds` (2) rounds | A + B | Tabu lists (Glover 1989) | — |
| 16 | Archival | Abstractions unused for `archive_after_rounds` (2) rounds are archived, through the gate | B | Deleting low-utility learned rules (Minton 1990); activation decay in ACT-R (Anderson et al. 2004) | — |
| 17 | Episodic and procedural memory | Episodes table; procedures indexed by type signature; exact recall by task content hash ([`memory/store.py`](../atlas_genesis/memory/store.py)) | A + B | Episodic versus semantic memory (Tulving 1972); the declarative/procedural split in ACT-R; case-based reasoning (Aamodt & Plaza 1994) | — |
| 18 | Semantic memory (facts) | Facts with epistemic status (verified, reported, hypothesis, inferred, obsolete), a contested flag, functional predicates, temporal validity, and resolution weighted by evidence | B | Evidential truth values in NARS (Wang 2013); belief revision (Alchourrón, Gärdenfors & Makinson 1985); temporal databases | A deliberately simple scheme. It is not a formal belief-revision operator. |
| 19 | Continual learning | Additive, versioned library; base operators immutable; regressions blocked at validation; retention measured every round with recall and reuse disabled | B | Catastrophic interference (McCloskey & Cohen 1989); EWC (Kirkpatrick et al. 2017); replay (Rolnick et al. 2019); review by Parisi et al. (2019); utility problem (Minton 1990) | Structural isolation plus measurement. Not novel as an idea. See hypothesis H8. |
| 20 | World model | Action effects induced as ACR programs from interventions, by the same engine and library; active experiments; simulation; BFS planning; counterfactual re-simulation ([`world_model/model.py`](../atlas_genesis/world_model/model.py)) | B (weak candidate C5) | WorldCoder (Tang et al. 2024); AutumnSynth (Das et al. 2023); theory-based reinforcement learning (Tsividis et al. 2021); Pearl (2000/2009); DreamerV3 (Hafner et al. 2025), as the neural counterpart | See C5. |
| 21 | Metacognition: calibration | Logistic calibrator over 8 features with a documented prior, updated online by SGD; Brier score, ECE and reliability tables ([`metacognition/calibration.py`](../atlas_genesis/metacognition/calibration.py)) | A | Logistic (Platt) scaling (Platt 2000); Guo et al. (2017); Naeini et al. (2015) | Standard. "Metacognition" here means only these measurable properties. |
| 22 | Metacognition: strategy monitor | Beta(1,1) success statistics per domain and budget tier, used to decide whether escalation is expected to pay off | A | Beta–Bernoulli success statistics as used in bandit methods; utility learning in ACT-R | — |
| 23 | Cognitive Efficiency Index (CEI) | A profile, not a single score: quality, effort (candidates and CPU-seconds), resources (memory, storage, tokens, cost), two ratios, an anytime curve and its AUC, and a paired bootstrap ([`validation/cei.py`](../atlas_genesis/validation/cei.py)) | B (weak candidate C6) | Chollet (2019); Green AI (Schwartz et al. 2020); anytime performance profiles (Zilberstein 1996) | See C6. |
| 24 | CPU-first runtime | Python standard library only; resource profiles from 2 GB to 16 GB; a deterministic effort metric; a meter for peak RSS, CPU time and optional RAPL energy ([`compute/`](../atlas_genesis/compute/)) | A + B | General engineering practice | Not novel. |
| 25 | Sandbox | Total DSL (no recursion, no I/O); bounded integers, lengths and ranges; no `eval` or `exec`; static security tests | A | Language-based security; capability restriction | — |
| 26 | Language interface | Controlled parsing of examples (`ast.literal_eval`); English glosses of programs ([`language/controlled.py`](../atlas_genesis/language/controlled.py)) | A | Controlled natural languages (Kuhn 2014); programming-by-example interfaces (Gulwani 2011) | Minimal. No natural-language understanding is claimed. |
| 27 | Curriculum | Tasks generated from hidden programs; a structured distribution with latent motifs versus an unstructured control; splits kept disjoint by program text ([`learning/curriculum.py`](../atlas_genesis/learning/curriculum.py)) | B | Synthetic data from symbolic generators (AlphaGeometry: Trinh et al. 2024; Chervonyi et al. 2025); procedurally generated benchmarks | The same team designed the generator and the learner, which is a validity threat ([hypotheses](hypotheses.md), threats to validity). |
| 28 | Neural components | **Not implemented in v0.1** (optional by design) | — | TRM, HRM, Mamba, RWKV, JEPA, Titans, Nested Learning, Coconut, LILO (see the [literature review](literature-review.md)) | Future. They would enter as *proposers*, gated like any other change. |
| 29 | Integration | One representation, one engine and one memory for tasks, procedures, world dynamics and facts | B (weak candidate C7) | Soar; ACT-R; OpenCog Hyperon; NARS; DreamCoder | Unification is an old goal. See C7. |

---

## 3. Candidate contributions in detail

Each candidate is stated as narrowly as the code supports. "Status" refers to the evidence in this repository, not to novelty.

### C1. Gated library learning with governance (the most defensible candidate)

**Claim (scoped to v0.1).** Every change to the cognitive library, whether adding an abstraction or archiving one, goes through a single pipeline:

1. **Authorisation** against an immutable, fingerprinted policy. Protected targets and critical-risk changes are forbidden. Anything above the auto-approval risk level ("low") waits for a human.
2. **Sandboxed evaluation.** The candidate library is compared with the current one on held-out validation tasks, in a fresh engine with no memory access.
3. **Promotion** only if there are **zero regressions** *and* either more validation tasks are solved or search effort falls to **≤ 95 %** of the current library's on the tasks both solve.
4. **Versioned storage** with rollback.
5. A **hash-chained audit** record for every decision.
6. **Negative evidence**: a rejected template is not proposed again for two rounds.

**Closest prior art.**
- *Utility problem* (Minton 1990): learned control knowledge can slow a problem solver down. Minton's response was to estimate the utility of learned rules empirically and discard those with negative utility. This is the nearest conceptual ancestor of our effort criterion.
- *Soar chunking* (Laird, Rosenbloom & Newell 1986): chunks are added automatically when subgoals are resolved. There is no held-out regression test.
- *DreamCoder, Stitch, babble* (Ellis et al. 2021; Bowers et al. 2023; Cao et al. 2023): abstractions are accepted by internal objectives (posterior or compression) over the training corpus.
- *Voyager* (Wang et al. 2023): an LLM agent that adds code skills to a library after a self-verification step on the task at hand.
- *Gödel machines* (Schmidhuber 2007): self-modification is allowed only after a proof that it improves utility.
- *Software engineering*: regression testing and continuous-integration gates. The gate pattern itself is standard practice.

**What may differ.** The specific combination, inside one cumulative learner:
- held-out regression testing plus a measured-effort test as the acceptance criterion for learned *cognitive* abstractions;
- under a policy with protected targets and human approval for higher-risk changes;
- with versioning, rollback and tamper-evident audit.

**What would be needed to claim novelty.**
1. A systematic literature search covering:
   - explanation-based learning and the utility problem;
   - library learning, including LLM skill libraries;
   - self-improving agents;
   - work on bounded and safe self-modification.
2. Evidence that the gate changes outcomes: hypothesis H3 (`atlas_full` vs `atlas_ungated`), at more than one scale.
3. Ideally, adversarial tests showing that proposals cannot reach protected targets.

**Status.** Provisional. H3 (v0.1, three seeds): the gate cost no accuracy and kept 98 % of the ungated effort reduction. However, it could not be told apart from promoting every proposal, and it consumed 58 % of all effort. Evidence that the gate *changes outcomes* is therefore still missing; see the [results report](../experiments/results/REPORT.md).

### C2. A support threshold (`min_tasks`) as an operational line between abstraction and memorisation

**Claim.** A template becomes a proposal only if it appears in the validated solutions of at least `min_tasks` (default 2) *distinct* tasks, in addition to having a positive MDL gain. The effect is measured with the `atlas_single_task` ablation (`min_tasks = 1`) and with per-abstraction reuse counts.

**Closest prior art.**
- Minimum-support thresholds in frequent-pattern mining (Agrawal & Srikant 1994).
- Compression objectives (DreamCoder, Stitch) already favour multi-use templates, because a template must pay for its own description. A template repeated *within one* program can still pay off, which is the case `min_tasks` excludes.
- Berlot-Attwell et al. (2024) show that single-use "libraries" occur in practice, so reuse has to be measured rather than assumed.

**Assessment.** The idea is simple and almost certainly not new. What v0.1 adds is an explicit operational rule, an ablation and per-abstraction reuse counts, all of them measurement rather than invention.

**Status.** No novelty is claimed. H4 (v0.1): `min_tasks` = 1 produced libraries identical to `min_tasks` = 2. With the MDL weight `w` = 1, a positive gain already requires two occurrences, so in these corpora the threshold was redundant.

### C3. Polymorphic signatures from anti-unified use-site signatures

**Claim.** A new abstraction's type signature is the *joint anti-unification* of the concrete signatures observed at each of its use sites, checked by type-inferring the template body under the result. This gives the most specific signature that covers every observed use. It can be *less* general than the body's principal type, which is a conservative choice: generality has to be earned by evidence of use.

**Closest prior art.**
- Anti-unification is defined for arbitrary first-order terms, type expressions included (Plotkin 1970; Reynolds 1970).
- Typed library learners such as DreamCoder assign types to new primitives by type inference over the primitive's body (in the tradition of Milner 1978).

**Assessment.** Likely a variant of known techniques, so novelty is unlikely.

**Consequence for transfer.** The conservative choice has a measurable cost. An abstraction whose observed uses all involve integer lists keeps an integer-list signature, unless those uses happened to involve other element types. Such an abstraction can still reach grids, by being mapped over the rows, but it cannot be applied to strings, which are lists of characters. Hypothesis H5 states this expectation explicitly.

**Status.** Unit test `test_abstraction_transfers_to_another_domain` ([`tests/test_compiler.py`](../tests/test_compiler.py)) uses a hand-specified polymorphic signature. Learned transfer is H5. In v0.1 it was contradicted: abstractions learned from lists only kept integer-list signatures, were never used on other domains and made their search slightly more expensive. This is the cost predicted above.

### C4. Ambiguity detection that produces a disambiguating query inside bottom-up OE search

**Claim.** Alternative programs consistent with the examples, which OE would otherwise collapse, are kept (up to 12) and run on up to 40 probe inputs:
- the number of distinct behaviours is reported and used as a feature of the confidence calibrator;
- the probe input on which they disagree most is returned as a question for the user;
- the world model reuses the same mechanism to choose its next experiment.

**Closest prior art.**
- Version spaces (Mitchell 1982).
- Distinguishing inputs in oracle-guided component-based synthesis (Jha et al. 2010).
- Query by committee (Seung et al. 1992).
- The active-learning literature generally (Settles 2009).

**Assessment.** The underlying idea is well established. At most, v0.1 offers an inexpensive integration with bottom-up OE search and with calibration. We do not claim novelty.

**What would be needed for any claim.** A comparison of query efficiency (how many queries until the intended program is identified) against solver-based distinguishing-input generation. This is not planned for v0.1.

### C5. World-model induction with the shared synthesizer and library

**Claim.** Each action's effect is induced as an ACR program from interventions, using the *same* engine, memory and abstraction library as every other task. Experiments are chosen from ambiguity queries, and planning and counterfactual comparison run on the induced programs.

**Closest prior art.**
- Program synthesis of world models from interaction: WorldCoder (Tang et al. 2024) and AutumnSynth (Das et al. 2023).
- Theory-based reinforcement learning (Tsividis et al. 2021).
- Action-model learning in automated planning.
- Pearl's distinction between interventional and observational learning (Pearl 2000/2009).

**Assessment.** Not novel as an idea. The potentially interesting part is the *measurable benefit of sharing one library* between task solving and dynamics induction, and v0.1 has **not measured** it. There is only a demonstration ([`examples/world_model_demo.py`](../examples/world_model_demo.py)) and unit tests.

**Scope limits.** v0.1 handles deterministic, fully observable environments only. Counterfactuals are re-simulations, a degenerate case of structural counterfactuals.

**What would be needed for any claim.** A benchmark of environments with and without the shared library, with effort per learned action as the metric.

### C6. CEI as a reporting profile

**Claim.** Results are reported as a profile that keeps every component separate:
- quality: generalisation rate, solve rate, precision, Brier score and ECE;
- effort: candidates evaluated (hardware-independent) and CPU-seconds;
- resources: peak memory, storage, local and external tokens, monetary cost;
- two ratios: correct solutions per CPU-second and per million candidates;
- an anytime curve over budgets from 1K to 1M candidates, and its normalised AUC on a log-budget axis;
- paired bootstrap intervals for comparisons.

**Closest prior art.**
- Chollet (2019): intelligence as skill-acquisition efficiency, with a formal measure that accounts for priors and generalisation difficulty, which CEI does **not** compute.
- Green AI (Schwartz et al. 2020): report efficiency next to accuracy.
- Anytime-algorithm performance profiles (Zilberstein 1996).

**Assessment.** A reporting convention, not a scientific contribution in itself. Its value lies in applying it consistently to every condition and future component. Token counts are structurally zero in v0.1 because the core contains no language model; they are reported so that future components are measured with the same instrument.

### C7. Integration of the components

**Claim.** One representation (ACR), one engine (ECE), one memory (UCS) and one governance pipeline serve tasks, procedures, world dynamics and facts.

**Closest prior art.** Soar, ACT-R, OpenCog Hyperon, NARS and DreamCoder all pursue unified substrates or unified learners.

**Assessment.** Unification is an old goal. Whatever value v0.1 has here is as an inspectable, tested and measured reference implementation, not as a new idea.

---

## 4. What is explicitly not claimed

- **Novelty of any individual technique.** Enumeration, observational equivalence, anti-unification, MDL scoring, logistic calibration, hash-chained logs and SQLite persistence are all existing techniques.
- **AGI, ASI, consciousness or understanding.** None is claimed. See the long-horizon section of the [hypotheses](hypotheses.md).
- **Superiority over neural systems.** No comparison with neural or LLM-based systems has been run.
- **ARC performance.** Atlas Genesis has not been evaluated on ARC-AGI.
- **Token or cost savings relative to LLMs.** There is no external-token baseline, so any such goal is "not evaluated".
- **Scalability beyond the measured regime.** The only evidence is the v0.1 synthetic benchmark at the profiles reported.

---

## 5. Search method and limitations of this matrix

- The matrix was compiled from the [literature review](literature-review.md), the project's design notes and the authors' knowledge of the fields involved. It is **not** a systematic review and **not** a patent search: no patent databases were consulted.
- Sources are English-language, peer-reviewed or archival publications and a few widely cited technical posts.
- Every "C" row means "not found in what we reviewed". It can be overturned by a single counter-example. Please report prior art we missed by opening an issue; corrections will be recorded in the changelog.
- Novelty assessments will be revised when the hypotheses they depend on (H3, H4, H5) have results.

---

## 6. References used only in this matrix

All entries below were checked against publisher, arXiv or DBLP records in December 2026. Identifiers are given only for works cited as arXiv preprints.

1. Aamodt, A., & Plaza, E. (1994). *Case-based reasoning: foundational issues, methodological variations, and system approaches.* AI Communications, 7(1), 39–59.
2. Agrawal, R., & Srikant, R. (1994). *Fast algorithms for mining association rules.* VLDB 1994.
3. Alchourrón, C. E., Gärdenfors, P., & Makinson, D. (1985). *On the logic of theory change: Partial meet contraction and revision functions.* Journal of Symbolic Logic, 50(2), 510–530.
4. Das, R., Tenenbaum, J. B., Solar-Lezama, A., & Tavares, Z. (2023). *Combining Functional and Automata Synthesis to Discover Causal Reactive Programs* (AutumnSynth). Proceedings of the ACM on Programming Languages, 7(POPL).
5. Glover, F. (1989). *Tabu Search — Part I.* ORSA Journal on Computing, 1(3), 190–206.
6. Haber, S., & Stornetta, W. S. (1991). *How to time-stamp a digital document.* Journal of Cryptology, 3(2), 99–111.
7. Jha, S., Gulwani, S., Seshia, S. A., & Tiwari, A. (2010). *Oracle-guided component-based program synthesis.* ICSE 2010.
8. Korf, R. E. (1985). *Depth-first iterative-deepening: An optimal admissible tree search.* Artificial Intelligence, 27(1), 97–109.
9. Kuhn, T. (2014). *A Survey and Classification of Controlled Natural Languages.* Computational Linguistics, 40(1), 121–170.
10. Milner, R. (1978). *A theory of type polymorphism in programming.* Journal of Computer and System Sciences, 17(3), 348–375.
11. Minton, S. (1990). *Quantitative results concerning the utility of explanation-based learning.* Artificial Intelligence, 42(2–3), 363–391. (Also in the literature-review bibliography.)
12. Mitchell, T. M. (1982). *Generalization as search.* Artificial Intelligence, 18(2), 203–226.
13. Platt, J. C. (2000). *Probabilities for SV Machines.* In A. J. Smola, P. Bartlett, B. Schölkopf, & D. Schuurmans (Eds.), *Advances in Large-Margin Classifiers* (pp. 61–74). MIT Press. (Widely cited as Platt (1999), under the title *Probabilistic outputs for support vector machines and comparisons to regularized likelihood methods*.)
14. Saltzer, J. H., & Schroeder, M. D. (1975). *The protection of information in computer systems.* Proceedings of the IEEE, 63(9), 1278–1308.
15. Schwartz, R., Dodge, J., Smith, N. A., & Etzioni, O. (2020). *Green AI.* Communications of the ACM, 63(12), 54–63.
16. Settles, B. (2009). *Active Learning Literature Survey.* Computer Sciences Technical Report 1648, University of Wisconsin–Madison.
17. Seung, H. S., Opper, M., & Sompolinsky, H. (1992). *Query by committee.* COLT 1992.
18. Tang, H., Key, D., & Ellis, K. (2024). *WorldCoder, a Model-Based LLM Agent: Building World Models by Writing Code and Interacting with the Environment.* NeurIPS 2024.
19. Tsividis, P. A., et al. (2021). *Human-Level Reinforcement Learning through Theory-Based Modeling, Exploration, and Planning.* arXiv:2107.12544.
20. Tulving, E. (1972). *Episodic and semantic memory.* In E. Tulving & W. Donaldson (Eds.), *Organization of Memory.* Academic Press.
21. Wang, G., et al. (2023). *Voyager: An Open-Ended Embodied Agent with Large Language Models.* arXiv:2305.16291.
22. Zilberstein, S. (1996). *Using anytime algorithms in intelligent systems.* AI Magazine, 17(3), 73–83.
