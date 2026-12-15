# Scientific Hypotheses

> The authoritative text — rationale, operational metrics, falsification criteria and status of each hypothesis — is [`research/hypotheses.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/hypotheses.md). This page summarises it. Outcomes are reported in the [results report](https://github.com/sesantanajr/Atlas-Genesis/blob/main/experiments/results/REPORT.md) and on [Benchmarks and Results](https://github.com/sesantanajr/Atlas-Genesis/wiki/Benchmarks-and-Results).

Atlas Genesis does not assume it works. Each hypothesis names a prediction, the experiment that tests it and what would count against it. Criteria are never adjusted to make results look successful; unsupported hypotheses are reported as such and used to revise the research program. Statuses are filled in from measured results, never inferred from the design.

**About pre-registration.** The hypotheses were written while the v0.1 benchmark suite was running and before its results were inspected. A pilot and tuning run (seed 7, a smaller profile) had been used during development to fix defects and tune the gate, so this is not a fully blind pre-registration. Revisions are appended with their date; the original text stays.

## Decision rules

Paired comparisons use a bootstrap over task instances (paired by seed and task), 2,000 resamples, 95 % percentile intervals.

| Label | Rule |
|---|---|
| **Supported** | the interval of the primary metric excludes 0 in the predicted direction, and any stated threshold is met |
| **Not supported** | the interval includes 0, or a stated threshold is not met |
| **Contradicted** | the interval excludes 0 in the *opposite* direction |
| **Inconclusive** | too little data (e.g. fewer than 10 tasks correct under both conditions) |

Single-seed experiments (`transfer`, `control`, `fewshot`) and the 13-task OE ablation are labelled **exploratory**, whatever their outcome.

## The v0.1 hypotheses

| ID | Hypothesis | Experiment | Primary metric | Counts against it |
|---|---|---|---|---|
| **H1** | (a) After three rounds of learning, the full system needs fewer candidates than the baseline on unseen test tasks; (b) part of that comes from compilation, not memory alone | `cumulative` | paired Δlog₁₀ candidates on tasks correct under both conditions: vs `baseline` (a), vs `memory_only` (b) | interval includes 0 (not supported) or is positive (contradicted); if only (a) holds, the reduction cannot be attributed to compilation |
| **H2** | More unseen tasks are solved correctly within the same budget | `cumulative` | paired Δ correct (pp); anytime AUC | interval includes 0, or lies below 0 |
| **H3** | The evolution gate (a) costs no accuracy relative to ungated promotion and (b) keeps at least half of its effort reduction | `cumulative` | `atlas_full` vs `atlas_ungated` | ungated significantly more accurate; or less than 50 % of the reduction kept. If the two cannot be told apart, the gate's value is reported as *not demonstrated at this scale* |
| **H4** | Abstractions supported by several tasks generalise at least as well as single-task abstractions, at no higher effort | `cumulative` | `atlas_full` vs `atlas_single_task` | single-task abstractions significantly more accurate or cheaper |
| **H5** | Abstractions learned only from lists reduce effort on strings, grids and integers; transfer expected largest for grids, smaller for strings, smallest for integers | `transfer` (exploratory) | pooled Δlog₁₀ candidates; per-domain ordering | interval includes 0, or is positive; strings or integers gaining more than grids |
| **H6** | The benefit is smaller when the task distribution has no latent structure | `control` vs `cumulative` (exploratory) | Δ correct and Δlog₁₀ candidates, unstructured vs structured | gains on the unstructured distribution at least as large |
| **H7** | Online calibration from feedback improves confidence estimates over the hand-set prior | `cumulative` | ECE (10 bins), then Brier score, learned vs prior | learned ECE not lower than the prior's |
| **H8** | No catastrophic forgetting: retention is 1.0 in every round of every seed for the full system | `cumulative` | retention of up to 12 earliest learned tasks, recall and reuse disabled | any round below 1.0 (tasks and cause are then reported) |
| **H9** | With 3 instead of 5 examples, the full system still generalises better than the baseline | `fewshot` (exploratory) | paired Δ correct | interval includes 0, or lies below 0 |
| **H10** | Observational equivalence is a necessary efficiency component | `ablation_oe` (exploratory) | solved count; candidates and bank entries | no-OE solves more tasks, or needs fewer candidates on most tasks both solve |

**Mechanistic expectation behind H5** (derived from the code, not from results): an abstraction's signature is the most specific one covering its observed uses, so an abstraction learned only on integer lists keeps an integer-list signature. It can still help on grids — mapped over the rows — but cannot apply to strings, which are lists of characters.

## Outcomes in v0.1

These are the results of the run of 2026-12-14. The numbers come from the [results report](https://github.com/sesantanajr/Atlas-Genesis/blob/main/experiments/results/REPORT.md), and the full reasoning is in [`research/hypotheses.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/hypotheses.md).

| ID | Status | Key evidence |
|---|---|---|
| H1 | **Supported** | Δlog₁₀ −0.806 [−1.030, −0.583] vs `baseline` and −0.218 [−0.312, −0.127] vs `memory_only`. Search answers only: −0.276 [−0.404, −0.165]. The median task is unchanged (0.99×); the saving is in the hard tasks. |
| H2 | **Supported** | +5.0 pp [0.8, 9.2]. 7 tasks solved only by Atlas Genesis, 1 only by the baseline. Anytime AUC 0.734 vs 0.619. |
| H3 | (a) and (b) hold; **value not demonstrated** | `atlas_full` vs `atlas_ungated`: Δ correct 0.0 [−2.5, 2.5], Δlog₁₀ +0.015 [−0.018, 0.056]. The gate kept 98 % of the ungated reduction and cost 46.6 M candidates, 58 % of the total. The only retention drop (11 of 12) happened without it. |
| H4 | **Not supported** | `min_tasks` = 1 produced identical libraries. With `w` = 1, `min_gain` ≥ 1 already needs two occurrences. |
| H5 | **Contradicted** (exploratory) | Δlog₁₀ +0.037 [+0.025, +0.051]; Δ correct −3.3 pp; no abstraction used. Grids came out worst (0.79×). As expected from the code, the abstractions kept integer-list signatures, and they were not used on grids either. |
| H6 | **Not supported** (exploratory) | Control: Δlog₁₀ −0.919 and +5.0 pp. Structured, same seed: −0.641 and +7.5 pp. The generator's recurring short compositions are structure that the compiler can exploit. |
| H7 | **Supported** | ECE 0.145 → 0.059 for `atlas_full`; improved in every condition. |
| H8 | **Supported** | Retention 1.0 in every round of every seed for `atlas_full`. |
| H9 | **Not supported** (exploratory) | +5.0 pp [0.0, 12.5]. Precision 84.2 % vs 88.2 %. Effort 16.7× lower on the median task. |
| H10 | **Supported** (exploratory) | 13 vs 12 tasks solved. With OE, up to 10× fewer candidates and 36× fewer bank entries. |

## v5.0 Phase 0 hypotheses (H11–H18)

The v5.0 proposal's Phase 0 added eight hypotheses about new prototypes:

- a four-valued deductive reasoner;
- a controlled compiler that abstains;
- concept formation;
- binary hyperdimensional computing.

They were pre-registered with thresholds before the full run. The authoritative text is [`research/v5-phase0/hypotheses.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/v5-phase0/hypotheses.md), the numbers are in the [Phase 0 report](https://github.com/sesantanajr/Atlas-Genesis/blob/main/experiments/phase0-v5/REPORT.md), and the full Phase 0 is indexed in [`research/v5-phase0/README.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/v5-phase0/README.md). The data sets were written by the author, so none of this is a blind or external evaluation.

| ID | Prediction | First run (2026-12-15) | Status |
|---|---|---|---|
| H11 | Concepts learned from 4 + 4 examples as ACR predicates: accuracy ≥ 0.90, above a hypervector prototype and 1-NN | 0.921, against 0.553 and 0.592 | **Supported** |
| H12 | Questions by committee beat random questions by ≥ 5 pp after 4 queries | +6.6 pp [+1.5, +11.8], with fewer labels asked | **Supported** |
| H13 | (a) One typo keeps ≥ 0.82 similarity only for long words; (b) similarity does not track meaning | (a) 0.667–0.781 Hamming; (b) AUC 0.012 | (a) **Not supported**; (b) **Supported** |
| H14 | (a) Byte-level HDC encoding costs ≥ 10× whitespace splitting; (b) HDC typo lookup against difflib | (a) 1,140×; (b) 85.6 % vs 94.3 % top-1, 4.55 vs 41.73 ms p95 | (a) **Supported**; (b) exploratory |
| H15 | A controlled compiler that abstains: misreadings < 5 %, out-of-scope abstained ≥ 90 %, language ≥ 95 % | 0 %, 100 %, 100 %; 3 of 19 paraphrases read | **Supported**; (c) exploratory |
| H16 | Deduction at 10,000 facts: closure ≤ 2 CPU-s, ask and explain p95 ≤ 20 ms, contradictions change no unrelated answer | 0.48 CPU-s; 0.004 and 0.039 ms; 0 changed | **Supported** |
| H17 | A validated concept becomes a skill: ≥ 80 % of new tasks after promotion, ≤ 20 % before | 98 %, 65 % and 98 % after; 0 % before | **Not supported** |
| H18 | Resources within the proposal's targets: idle ≤ 150 MB, peak ≤ 500 MB, dispatch p95 ≤ 100 ms | 25.4 MB, 132.1 MB, 0.68 ms | **Supported** |

## Threats to validity

The authoritative list is in [`research/hypotheses.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/hypotheses.md) §3. In short: the curriculum, its motifs and the learner were designed by the same team; evaluation is in-distribution (no external benchmark yet); samples are small; the CPU deadline can make outcomes hardware-dependent when it binds; "correct" means consistent with 10 examples; calibration and retention are estimated on small samples; the harness itself could contain bugs (raw per-task records are published to allow checking); and there is no neural or language-model baseline, so nothing here supports a claim of superiority over other approaches.

## Initial goals of the specification

The specification set these as experimental goals, not as achievements:

| Goal | Status in v0.1 | Evidence and conditions |
|---|---|---|
| Core operation without a dedicated GPU | **Met** | Pure CPU code. Every experiment ran on a laptop CPU, with no GPU. |
| Execution within 6 vCPUs and 12 GB of RAM | **Met, emulated** | At most 307 MB per single-threaded job at the reference profile, six jobs in parallel. Limits were enforced in process on a Windows laptop, not on a 6 vCPU / 12 GB Linux machine. |
| No mandatory dependency on external APIs | **Met** | None exist in the code (static test). 0 tokens, $0. |
| Incremental learning without full retraining | **Met** | The library is additive and nothing is retrained. |
| Competences persist after restarts | **Met** | `test_competence_survives_restart` |
| Cognitive reuse across different tasks | **Met in distribution; not across domains** | 34 % of correct test solutions use a learned abstraction. No transfer from lists to other domains (H5). |
| ≥ 90 % reduction of external tokens on reusable tasks versus an explicit baseline | **Not evaluable** | The core uses no tokens, and no token-consuming baseline was run. |
| Progressive reduction of computational cost per correctly solved task | **Partly met** | Search effort per correct solution is 2.5× lower (H1). But the median task is unchanged, and with learning counted total compute is 1.6× the baseline's, with break-even after about 700 tasks. |
| Quality maintained on repeated tasks after compilation | **Met** | Retention 100 % (H8) |
| Competence from few examples, when demonstrably possible | **Not demonstrated** | With 3 examples the gain is not significant (H9). |
| Evolution demonstrated by generalisation metrics | **Met in distribution** | +5.0 pp on unseen tasks with hidden checks (H2); not across domains (H5). |
| No promotion of a critical change without validation and authorisation | **Met: enforced and tested** | `test_protected_targets_are_forbidden`, `test_medium_risk_waits_for_a_human`, `test_policy_tampering_is_detected` |

## Long-horizon questions

Listed as L1–L8 in [`research/hypotheses.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/hypotheses.md) §4, each with the evidence it would need and what would refute it. **v0.1 provides no evidence for any of them.**

- **L1–L3** — open-ended cumulative improvement across heterogeneous domains; compounding abstraction (abstractions built on abstractions); search effort that stays tractable as the library grows (the "utility problem").
- **L4** — CPU-first sufficiency for broad problem-solving competence.
- **L5–L6** — bounded, auditable self-improvement as more targets become modifiable; neural components added as gated proposers without losing auditability.
- **L7** — AGI, operationally defined (for example, human-level skill-acquisition efficiency over a broad, externally curated scope of tasks, in the sense of Chollet, 2019).
- **L8** — ASI: no prediction is made; the item exists only so that the term is never used without its evidentiary requirements.

Standing rule: no document in the repository may describe Atlas Genesis as AGI, ASI, conscious, sentient or "understanding" anything; capability statements must cite a measured result or name the hypothesis that would have to be confirmed.
