# Benchmarks and Results

> Harness: [`validation/benchmark.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/validation/benchmark.py) · Runners: [`benchmarks/`](https://github.com/sesantanajr/Atlas-Genesis/tree/main/benchmarks) · Generated report: [`experiments/results/REPORT.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/experiments/results/REPORT.md) · Methodology: [`docs/benchmarks.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/benchmarks.md) · Hypotheses: [Scientific Hypotheses](https://github.com/sesantanajr/Atlas-Genesis/wiki/Scientific-Hypotheses)

The v0.1 evaluation asks whether experience makes Atlas Genesis **cheaper per correct answer on problems it has never seen**, which component is responsible, what learning itself costs, whether the effect transfers across domains, and whether it depends on the world having reusable structure. Every number is produced by scripts in the repository from committed raw files; nothing is hand-edited.

## Tasks

Procedurally generated from hidden programs in four domains — integer lists, strings, integers and small grids — with disjoint training, validation and test splits (see [Continual Learning](https://github.com/sesantanajr/Atlas-Genesis/wiki/Continual-Learning)):

| Split | Programs | Use |
|---|---|---|
| Training, round 1 | 1–2 stages | solved with learning enabled; hidden examples act as teacher feedback |
| Training, rounds 2–3 | 1–3 stages | same |
| Validation | 2–3 stages | used **only** by the evolution gate |
| Test | 2–3 stages | solved with learning disabled; hidden examples used only for scoring |

Each task shows 5 examples (3 in the few-shot experiment) and keeps 5 hidden examples for scoring generalisation.

## Conditions

Every condition starts from the same innate library and sees exactly the same tasks in the same order; only the cognitive configuration differs.

| Condition | Recall | Reuse | Compilation | Gate | `min_tasks` | Question it answers |
|---|---|---|---|---|---|---|
| `baseline` | — | — | — | — | — | what does the innate search achieve, every time from scratch? |
| `memory_only` | ✓ | ✓ | — | — | — | is storing and reusing whole solutions enough? |
| `atlas_full` | ✓ | ✓ | ✓ | ✓ | 2 | the complete architecture |
| `atlas_ungated` | ✓ | ✓ | ✓ | — | 2 | does empirical validation of abstractions matter? |
| `atlas_single_task` | ✓ | ✓ | ✓ | ✓ | 1 | does requiring reuse across tasks matter (abstraction vs. memorisation)? |

## Protocol (per job)

1. Build the suite from a seed.
2. For each training round: solve every training task (recording episodes), give teacher feedback from its hidden examples, then consolidate using the validation tasks. Record promoted, rejected and archived abstractions, revisited tasks, retention, and the candidates and CPU spent on consolidation and the gate.
3. Solve every test task **without learning from it** (`learn=False`); score generalisation on its hidden examples.
4. Report the [CEI profile](https://github.com/sesantanajr/Atlas-Genesis/wiki/Cognitive-Efficiency-Index) of the test phase, per-domain summaries, calibration of the prior and of the learned confidence model, the final library, peak memory, storage, wall time and a description of the machine.

Each job runs in a fresh process, so peak-memory figures are per job.

## Experiments

| Experiment | Seeds | Conditions | Suite |
|---|---|---|---|
| `cumulative` (main) | 7, 11, 23 | all five | 3 rounds × 10 training tasks per domain; 6 validation and 10 test tasks per domain → per seed 120 training, 24 validation and 40 test tasks |
| `transfer` | 7 | baseline, atlas_full | training and validation on **lists only** (3 rounds × 20 tasks; 8 validation tasks); test: 10 tasks each in strings, grids and integers |
| `control` | 7 | baseline, atlas_full | main-suite sizes, **unstructured** distribution (no latent motifs) |
| `fewshot` | 7 | baseline, atlas_full | main suite with **3 visible examples** instead of 5 (still 5 hidden) |
| `profiles` | 7 | baseline, atlas_full | main suite under `tiny-2gb`, `small-4gb`, `medium-8gb` and `large-16gb` (the reference profile is covered by `cumulative`) |

All jobs except the profile sweep use the `reference-12gb` profile. Two separate scripts complete the picture:

| Script | What it measures |
|---|---|
| `benchmarks/ablation_oe.py` | observational equivalence on vs. off: 13 hand-written tasks across the four domains, innate library, 300,000 candidates per task |
| `benchmarks/measure_memory.py` | bytes per value-bank entry per domain, and worst-case bank memory per profile |

## Metrics

| Metric | Definition |
|---|---|
| Correct on unseen tasks | share of test tasks whose program also fits the 5 hidden examples |
| Solve rate, precision | share with a program fitting the visible examples; correct ÷ solved |
| Candidates and CPU-s per correct | test effort ÷ correct test tasks (unsolved tasks included in the effort) |
| `CEI_cpu`, `CEI_search` | correct solutions per CPU-second; per million candidates |
| Anytime curve and AUC | share correct within budgets from 1,000 to 1,000,000 candidates |
| Brier score, ECE | calibration on solved test tasks, for the documented prior and the learned calibrator |
| Retention | share of up to 12 earlier learned training tasks still solved correctly with recall and reuse disabled, after each consolidation |
| Full cost of learning | candidates and CPU-s spent on training, on consolidation and the gate, and on test; learning overhead versus the baseline; break-even number of further tasks |
| Resources | peak RAM per job, memory-database size, tokens (0), external cost ($0) |

Paired comparisons (per task and seed) use a bootstrap with 2,000 resamples and 95 % percentile intervals. The decision labels — *supported*, *not supported*, *contradicted*, *inconclusive*, and *exploratory* for single-seed experiments — are defined in [`research/hypotheses.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/hypotheses.md).

## Reproducing

```bash
python benchmarks/run_benchmarks.py --experiment all --seeds 7 11 23 --workers 6
python benchmarks/ablation_oe.py
python benchmarks/measure_memory.py
python benchmarks/make_report.py
```

`run_benchmarks.py` writes one JSON file per (experiment, condition, seed) to `experiments/results/raw/` and skips jobs whose file already exists (`--force` recomputes them); `--experiment` also accepts `cumulative`, `transfer`, `control`, `fewshot` or `profiles`. `make_report.py` regenerates `experiments/results/SUMMARY.json`, `experiments/results/REPORT.md` and the figures in `docs/assets/` (light and dark variants) from those files.

Candidate counts are deterministic: with the same code and seeds they reproduce exactly on any machine, **as long as the per-task CPU deadline does not cut a search short**. CPU-seconds and memory depend on the machine and on how many jobs run in parallel.

## Latest results

Run of 2026-12-14 on the v0.1 code. The [generated report](https://github.com/sesantanajr/Atlas-Genesis/blob/main/experiments/results/REPORT.md) has the full tables: per-domain breakdowns, every gate decision and every learned abstraction. Hypothesis statuses are on [Scientific Hypotheses](https://github.com/sesantanajr/Atlas-Genesis/wiki/Scientific-Hypotheses).

### Main experiment: cumulative learning (3 seeds, 120 unseen test tasks)

| Condition | Correct on unseen tasks | Precision | Candidates per correct | Anytime AUC | Retention (min) | Abstractions promoted / rejected |
|---|---|---|---|---|---|---|
| `baseline` | 87.5 % | 95.5 % | 104,109 | 0.619 | 100 % | — |
| `memory_only` | 87.5 % | 95.5 % | 103,265 | 0.648 | 100 % | — |
| `atlas_full` | **92.5 %** | 94.9 % | **41,663** | **0.734** | 100 % | 16 / 15 |
| `atlas_ungated` | 92.5 % | 94.1 % | 34,408 | 0.741 | 91.7 % | 31 / 0 |
| `atlas_single_task` | 92.5 % | 94.9 % | 41,663 | 0.734 | 100 % | 16 / 15 |

<picture><source media="(prefers-color-scheme: dark)" srcset="https://github.com/sesantanajr/Atlas-Genesis/raw/main/docs/assets/fig-anytime-dark.svg"><img alt="Share of unseen tasks solved correctly within N candidates, by condition" src="https://github.com/sesantanajr/Atlas-Genesis/raw/main/docs/assets/fig-anytime-light.svg"></picture>

**Paired comparisons** (95 % bootstrap intervals):

| Comparison | Δ correct (pp) | Δlog₁₀ candidates, both correct | Δlog₁₀, both answered by search | Median effort factor |
|---|---|---|---|---|
| `atlas_full` vs `baseline` | +5.0 [0.8, 9.2] | −0.806 [−1.030, −0.583] | −0.276 [−0.404, −0.165] | 0.99× |
| `atlas_full` vs `memory_only` | +5.0 [0.8, 9.2] | −0.218 [−0.312, −0.127] | −0.278 [−0.405, −0.167] | 0.99× |
| `memory_only` vs `baseline` | 0.0 [0.0, 0.0] | −0.582 [−0.804, −0.364] | +0.002 [+0.001, +0.002] | 1.00× |
| `atlas_full` vs `atlas_ungated` | 0.0 [−2.5, 2.5] | +0.015 [−0.018, +0.056] | +0.019 [−0.022, +0.070] | 1.00× |
| `atlas_full` vs `atlas_single_task` | 0.0 | 0.000 (identical libraries) | 0.000 | 1.00× |

How to read this table:

- **The reuse shortcut.** Reuse answers skip the ambiguity check, which costs every search answer at least 2,000 candidates. That alone gives `memory_only` −0.58 against the baseline, although its total test effort barely changes (10.84 M against 10.93 M candidates).
- **What the library adds.** The search-only column removes that effect. The saving that remains comes from the library.
- **The median task.** A median factor of about 0.99× means the typical task costs the same, or slightly more, with the larger library. The saving is in the hard tasks, which dominate the totals.

**Full cost of learning** (candidates, summed over 3 seeds):

| Condition | Training | Consolidation & gate | Test | Total | Break-even (further tasks) |
|---|---|---|---|---|---|
| `baseline` | 39.4 M | 0 | 10.9 M | 50.3 M | — |
| `memory_only` | 39.0 M | 0 | 10.8 M | 49.8 M | 0 |
| `atlas_full` | 29.4 M | 46.6 M | 4.6 M | 80.6 M | ≈ 700 (≈ 6,000 in CPU-seconds) |
| `atlas_ungated` | 25.7 M | 1.9 M | 3.8 M | 31.4 M | 0 (≈ 840 in CPU-seconds) |

The gate is the dominant cost of learning, and it showed no measurable benefit at this scale. The only retention drop happened without it.

**Calibration.** For `atlas_full`, the prior gave ECE 0.145 and Brier 0.102; learning improved them to ECE 0.059 and Brier 0.064. Every condition improved.

### Secondary experiments (one seed, exploratory)

| Experiment | `baseline` correct | `atlas_full` correct | Δ correct (pp) | Δlog₁₀ candidates | Median effort factor | Outcome |
|---|---|---|---|---|---|---|
| Transfer: lists → strings, grids, integers | 90.0 % | 86.7 % | −3.3 [−10.0, 0.0] | +0.037 [+0.025, +0.051] | 0.92× | worse; no abstraction used (H5 contradicted) |
| Control: no planted motifs | 90.0 % | 95.0 % | +5.0 [0.0, 12.5] | −0.919 [−1.305, −0.555] | 2.11× | gains as large as on structured tasks (H6 not supported) |
| Few-shot: 3 examples | 75.0 % | 80.0 % | +5.0 [0.0, 12.5] | −1.391 [−1.892, −0.876] | 16.7× | gain not significant; precision 84.2 % vs 88.2 % (H9 not supported) |
| Structured reference: same seed, 5 examples | 85.0 % | 92.5 % | +7.5 [0.0, 17.5] | −0.641 [−1.016, −0.288] | 0.98× | — |

**Resource profiles** (seed 7, 40 test tasks each):

| Profile | Max candidates per task | `baseline` correct | `atlas_full` correct | `atlas_full` peak RAM per job |
|---|---|---|---|---|
| `tiny-2gb` | 150,000 | 80.0 % | 82.5 % | 111 MB |
| `small-4gb` | 300,000 | 82.5 % | 92.5 % | 203 MB |
| `medium-8gb` | 500,000 | 82.5 % | 92.5 % | 276 MB |
| `reference-12gb` | 700,000 | 85.0 % | 92.5 % | 286 MB |
| `large-16gb` | 1,000,000 | 87.5 % | 92.5 % | 412 MB |

Under every profile, total effort including learning is about twice the baseline's.

**Observational-equivalence ablation** (13 tasks, 300,000 candidates). With OE, 13 tasks are solved; without it, 12. OE needs up to 10× fewer candidates and keeps up to 36× fewer bank entries (H10 supported, exploratory).

## How to read the results — caveats

- **Author-designed distributions.** The same team designed the operators, the task generator, its motifs and the learner; every hidden program is expressible by construction. The `control` experiment addresses this only partially; an external benchmark is needed.
- **Disjoint by text, not by meaning.** Two different hidden programs can compute the same function on the sampled inputs. The `memory_only` condition quantifies how much of any gain is explained by storing and reusing solutions.
- **"Correct" means consistent with 10 examples** (5 visible + 5 hidden), not proven equivalent to the hidden program.
- **Small samples.** Three seeds × 40 test tasks for the main experiment; one seed for the others, which are exploratory.
- **Machine.** The v0.1 runs used a Windows 11 laptop with 14 logical CPUs (hybrid cores), one single-threaded job per process, with the `reference-12gb` limits enforced in process — not the Linux reference machine. CPU-seconds are therefore noisier than candidate counts, and no energy was measured (no readable RAPL counter).
- **Effort includes the ambiguity check** — a budget of at least 2,000 extra candidates per searched solution — which dominates the effort of very easy tasks.
- **Teacher signal.** Hidden examples of *training* tasks are used as feedback; test tasks never provide feedback.
- **One code version.** Operators, constants, probes and operator order all change candidate counts, so effort figures are comparable only within one code version.

## What the specification asks for, and what v0.1 covers

| Area (specification §20) | v0.1 |
|---|---|
| Novel problems, continual learning, retention, cross-domain transfer | **evaluated** on procedural domains |
| ARC-AGI | **not evaluated** (the grid operators lack object-level primitives) |
| Mathematics | integer arithmetic programs only |
| Logic | not evaluated as a domain (predicates and boolean operators exist) |
| Programming | synthesis of small programs from examples is the core task |
| Software engineering, scientific reasoning, language understanding | not evaluated |
| Planning, causal reasoning | unit-tested in toy world models, not benchmarked |
| Energy efficiency | not measured on the benchmark machine; candidates and CPU-seconds reported instead |
| Robustness to incorrect information | contradiction detection and resolution unit-tested, not benchmarked |

| Comparison | Status |
|---|---|
| Symbolic systems | the `baseline` condition *is* a typed enumerative synthesiser with observational equivalence — a standard symbolic approach |
| Small and frontier language models, agents, RAG, hybrid architectures | **not run**; a fair comparison needs a harness that counts tokens, CPU and energy on both sides |

No claim of superiority over any other system is made.
