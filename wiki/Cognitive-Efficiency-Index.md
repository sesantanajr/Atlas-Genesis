# Cognitive Efficiency Index (CEI)

> Source: [`validation/cei.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/validation/cei.py) · Benchmark documentation: [`docs/benchmarks.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/benchmarks.md)

The CEI measures **useful intelligence delivered relative to the resources consumed**. It is deliberately a **profile, not a single number**: correct, generalising solutions are reported next to every resource they cost, plus a few derived ratios. Collapsing everything into one score would hide trade-offs — a system could look "efficient" by being fast and wrong.

## The profile

| Group | Metric | Definition |
|---|---|---|
| Quality | `solve_rate` | tasks for which a program consistent with the visible examples was returned ÷ tasks |
| | `generalization_rate` | tasks whose program is also correct on the **hidden** examples ÷ tasks |
| | `precision` | correct ÷ solved |
| | `brier`, `calibration_error` | honesty of the confidence on solved tasks (see [Metacognition](https://github.com/sesantanajr/Atlas-Genesis/wiki/Metacognition)) |
| Effort | `candidates_total`, `cpu_seconds_total` | over **all** tasks, including unsolved ones — failures are not free |
| | `candidates_per_correct`, `cpu_seconds_per_correct` | effort totals ÷ correct solutions |
| | `median_candidates_correct` | median effort among correctly solved tasks |
| Resources | `peak_memory_mb`, `storage_bytes` | peak resident memory of the run; size of the memory file |
| | `local_tokens`, `external_tokens`, `external_cost_usd` | structurally 0 in v0.1 (no language model, no external service) — reported so that future components that use tokens are measured with the same instrument |
| Ratios | `CEI_cpu` | correct solutions per CPU-second |
| | `CEI_search` | correct solutions per million candidates |
| Anytime | `anytime` | fraction of tasks solved correctly within a candidate budget b, for b ∈ {1k, 3k, 10k, 30k, 100k, 300k, 1M} |
| | `anytime_auc` | trapezoidal area under that curve on a log₁₀(budget) axis, normalised to [0, 1] |

**Why the anytime curve can be computed from a single run.** The search is deterministic and resumable, so a task solved after C candidates would be solved by any budget of at least C (time limits aside). The recorded candidate counts include the bounded post-solution search for alternatives, which makes the curve slightly conservative.

**Why candidates and CPU-seconds both.** Candidates are hardware-independent and deterministic (as long as the per-task CPU deadline does not cut a search short) — the right unit for comparing cognitive configurations. CPU-seconds capture what a user actually pays on a given machine, including the cost of larger libraries (more operators to try per node) that candidate counts alone may understate. Candidate counts are comparable only within one code version: operators, constants, probes and operator order all change them.

## The full cost of learning

The CEI profile describes the **test phase**: the cost of answering after learning. Learning itself is not free, so the benchmark report adds a separate account, in candidates (primary) and CPU-seconds (secondary):

| Quantity | Definition |
|---|---|
| Training | effort spent solving the training tasks |
| Consolidation and gate | candidates evaluated by the gate's sandboxed re-solving of the validation tasks (cache misses only) and by revisiting failed tasks; the CPU figure also includes proposal generation |
| Learning overhead | training + consolidation of a condition, minus the baseline's training effort on the same tasks |
| Test saving per task | (baseline test effort − condition test effort) ÷ number of test tasks |
| Break-even | learning overhead ÷ test saving per task: the number of further tasks from the same distribution after which learning has paid for itself, if the saving persists (0 if there is no overhead; never, if there is no saving) |

## Comparing systems fairly

The specification requires comparisons under equivalent conditions of available knowledge, hardware, budget and quality. In the v0.1 harness, every condition:

- starts from the same innate library;
- sees the same tasks in the same order (same seed);
- runs on the same profile and machine;
- is scored on the same held-out test tasks, which it never learns from.

Differences between conditions are estimated **per task** (paired) with a bootstrap: the mean of the per-task differences and a 95 % percentile interval from 2,000 resamples. A difference whose interval includes zero is not treated as an improvement.

## Coverage of the specification's list

| Dimension (specification §19) | v0.1 |
|---|---|
| Correct solution rate | `generalization_rate` |
| Generalisation | hidden examples |
| Few-shot learning | few-shot experiment (3 visible examples instead of 5) |
| Knowledge retention | retention per round (benchmark output) |
| Transfer between disciplines | transfer experiment (train on lists, test on strings, grids and integers) |
| Processing time, CPU-seconds | `wall_s` per solve; `cpu_seconds_*` |
| Energy | measurable with RAPL where readable, but **not yet included** in solve results or reports |
| Peak RAM, storage | `peak_memory_mb`, `storage_bytes` |
| Local and external tokens, financial cost | reported (0) |
| Reliability | `precision` |
| Robustness | **not measured** (no noisy or adversarial examples yet) |
| Confidence calibration | Brier score, ECE, reliability tables |

## Known limitations

- **The profile itself excludes the cost of learning**; it is accounted for separately (above). Statements about efficiency must say which of the two they refer to.
- The break-even estimate assumes that the measured per-task saving persists on further tasks from the same distribution; it says nothing about other distributions.
- Energy is only available on hardware that exposes a readable counter.
- CPU-seconds measured while several benchmark jobs run in parallel are noisier than candidate counts.
