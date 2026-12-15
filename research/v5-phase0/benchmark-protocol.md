# Benchmark protocol — v5.0

*Atlas Genesis research programme · v5.0 Phase 0 · 2026-12-15*

This protocol says how Atlas Genesis is evaluated under the v5.0 programme. It does three things:

1. It states the rules every evaluation follows.
2. It maps each benchmark area that v5.0 §24 lists to what Phase 0 measured, or to what a later phase must measure, against which baseline.
3. It names what is still missing to make a comparison external and fair.

Phase 0 applies the protocol to H11–H18:

- [hypotheses.md](hypotheses.md): what was predicted;
- [benchmarks/phase0_v5.py](../../benchmarks/phase0_v5.py): how it is run;
- [experiments/phase0-v5/REPORT.md](../../experiments/phase0-v5/REPORT.md): what was measured.

---

## 1. Rules

1. **Pre-registration.** Statements, metrics, thresholds and falsification rules are written before the runner first runs. Any change afterwards is appended with its date. The first-run numbers stay. If pilots were run, the document says so.
2. **Labels are computed, not chosen.** The report applies the decision rules in code: *Supported*, *Not supported*, *Contradicted*, *Inconclusive*, or *exploratory* where no label was registered.
3. **Independent test data.**
   - Test values never occur in training or in the pool.
   - Test tasks are never learned from.
   - Hidden examples are used only for scoring.
4. **Contamination is declared.** Every data set states who wrote it and what they had seen. A data set written by the system's author is not a blind test, and is labelled so. A blind set needs people who have not seen the system.
5. **Seeds and pairing.**
   - Three seeds (7, 11, 23) unless a hypothesis says otherwise.
   - Conditions are compared on the same items.
   - Differences use a paired bootstrap (2,000 resamples, 95 % percentile interval).
6. **Effort beside time.** Candidate counts and derived-fact counts are deterministic and do not depend on the hardware. They are reported next to CPU-seconds and wall-clock latency, which do.
7. **The environment is recorded.** Interpreter, operating system, processor, logical CPUs, code state, and a SHA-256 of the measured code and data.
8. **Raw data is kept.** Every number in a report is generated from the raw JSON of the run. Reports are never edited by hand.
9. **Failures are results.** A threshold that is missed is reported with the same prominence as one that is met.
10. **No claim of superiority without a comparable measurement.** Statements such as "better than ChatGPT, Claude or another AI" need the same tasks, the same scoring and a published baseline. v5.0 §24 says the same.

## 2. The v5.0 benchmark areas

| v5.0 §24 area | Measured so far | Planned measure and data | Baselines | Phase |
|---|---|---|---|---|
| ARC-AGI and unseen abstraction problems | No. The grid domain of the curriculum is ARC-*like*, not ARC. | The public ARC-AGI evaluation sets, through an adapter from ARC grids to the ACR grid type. Report the solved fraction and the effort per task. | Published program-synthesis results on the same sets | after object-level grid operators |
| Logical reasoning | H16, on a synthetic inventory | Rule-reasoning sets with open-world labels (true, false, unknown), such as the theories of ProofWriter (Tafjord, Dalvi & Clark, 2021). Feed them directly as CIR first, then as text through the compiler. | A plain Datalog engine; published results | Phase 3 |
| Mathematics | No (integer operators only) | Arithmetic word problems in controlled language; symbolic identities | Computer-algebra results as ground truth | later |
| Causal inference | No (the v0.3 world model is untested against external data) | Interventional tasks with known structural models | Pearl-style identification on the same models | Phase 7 |
| Language understanding | H15, on the author's own sentence set | A **blind** sentence set from other people and real operator sentences. Report coverage and misreadings per category. | A keyword-rule baseline; a learned semantic parser, where one can be run locally | Phase 4 |
| Few-shot skill acquisition | H11 (concepts), H17 (skills); v0.1 H9 | Larger concept suites, including concepts written by others; string-transformation benchmarks from the syntax-guided synthesis competitions (Alur et al., 2013) | 1-NN, HDC prototype, majority; published synthesisers | Phase 6 |
| Transfer between domains | v0.1 H5, contradicted (exploratory) | The same protocol with more seeds and domains | `baseline` (no library) | Phase 8 |
| Program synthesis | v0.1 H1, H2, H10 | Syntax-guided synthesis benchmarks | Published solvers | Phase 8 |
| Retention after incremental learning | v0.1 H8 | Retention curves over long runs, with replay | No-replay condition | Phase 10 |
| Confidence calibration | v0.1 H7 (tasks). Concepts are not calibrated. | ECE, Brier score and coverage-error curves per competence | The prior; the un-calibrated score | Phase 11 |
| Factual precision | No | Answers checked against synthetic knowledge bases with known closure. For research lessons, user ratings with the rating protocol stated. | — | Phase 3 / 9 |
| Security | Static network scan; unit tests of the gate and the policy | An adversarial suite: poisoned statements, rule injection through pages, gate bypass attempts, resource exhaustion | — | Phase 1 |
| RAM | H18 (idle, peak); v0.1 per-job peaks | The same on Linux, with RSS, under the Nano, Core and Advanced profiles | — | Phase 1 |
| CPU-seconds per task | H11 (per concept), H17; v0.1 per correct answer | Per competence, with candidate counts | — | every phase |
| Energy per task | **No.** No energy counter on the measurement machine (`environment()` reports it). | RAPL counters on Linux, where available | — | Phase 1 |
| Retrieval efficiency | H16 (ask, explain), H14 (b) (lookup) | Latency against store size for every memory layer | Lexical lookup (difflib); BM25 (v0.3 knowledge base) | Phase 5 |
| Resilience under hardware pressure | No | Runs under OS memory and CPU limits (cgroups on Linux, Job objects on Windows), reporting how quality degrades | — | Phase 1 |
| Memory growth over time | No | Soak tests over days of synthetic use, with growth curves | — | Phase 15 |

## 3. Baselines

v5.0 §24 asks for four kinds of baseline. This is where they stand.

- **Simple symbolic systems.**
  - Phase 0: majority (chance) and 1-nearest-neighbour by string similarity (H11).
  - Later: a plain Datalog engine for H16-style tasks.
- **HDC alone.**
  - Phase 0: a prototype classifier (H11) and nearest-neighbour lookup (H14 b), from the project's own HDC module.
- **Lexical retrieval.**
  - `difflib` (H14 b).
  - BM25 already exists in the v0.3 knowledge base and should be the baseline for any retrieval claim.
- **Conventional architectures.**
  - A language model may be run *only as an external baseline* in a separate harness. It is never a dependency, and its version and settings must be reported.
  - None was run in Phase 0.

## 4. What still blocks an external comparison

1. **No external data set has been run yet.** Every Phase 0 data set was written by the system's author. ARC and the rule-reasoning sets are the first candidates.
2. **No blind language set.** H15 cannot separate "the grammar covers it" from "the system understands it".
3. **One machine, one operating system.** The resource targets of v5.0 (Nano 4 GB / 2 vCPU, and so on) need measurements on those profiles, on Linux.
4. **No energy measurement** on this machine.

## References

- Alur, R., Bodík, R., Juniwal, G., Martin, M. M. K., Raghothaman, M., Seshia, S. A., Singh, R., Solar-Lezama, A., Torlak, E., & Udupa, A. (2013). Syntax-guided synthesis. *Proceedings of FMCAD 2013*, 1–8.
- Chollet, F. (2019). On the measure of intelligence. arXiv:1911.01547.
- Tafjord, O., Dalvi, B., & Clark, P. (2021). ProofWriter: Generating implications, proofs, and abductive statements over natural language. *Findings of ACL-IJCNLP 2021*, 3621–3634.
