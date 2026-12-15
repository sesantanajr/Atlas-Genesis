# Benchmarks

This document defines what Atlas Genesis v0.1 is evaluated on, how, and what is
deliberately **not** evaluated yet. Every number lives in
[`experiments/results/REPORT.md`](../experiments/results/REPORT.md), which is
generated from raw JSON by `benchmarks/make_report.py`; nothing in the report is
edited by hand.

The v5.0 Phase 0 experiments (H11–H18) have their own runner,
`benchmarks/phase0_v5.py`, their own report,
[`experiments/phase0-v5/REPORT.md`](../experiments/phase0-v5/REPORT.md), and
their own protocol,
[research/v5-phase0/benchmark-protocol.md](../research/v5-phase0/benchmark-protocol.md).
The same rule applies to them: their report is generated from raw JSON and never
edited by hand.

## 1. Principles

1. **Procedural tasks, hidden programs.** Each task is produced by sampling a
   hidden ACR program, running it on random inputs and keeping only the
   input/output pairs. The solver never sees the program. Answers cannot be
   memorised in advance because programs are drawn freshly from a seed.
2. **Disjoint splits.** Training, validation and test tasks come from disjoint
   sets of hidden programs (disjoint by program text — see *threats to validity*).
3. **Generalisation, not fitting.** A task has 5 visible examples and 5 hidden
   ones. A test task counts as **correct** only if the returned program also
   reproduces the hidden examples it never saw.
4. **Effort is part of the result.** Accuracy is always reported with the effort
   that produced it. The primary effort measure is the number of **candidate
   programs evaluated** — deterministic and hardware-independent. CPU-seconds,
   peak memory and storage are reported too.
5. **Full-cost accounting.** The cost of learning (solving training tasks,
   consolidation, the evolution gate's sandboxed evaluations) is reported next to
   the savings it buys, with a break-even estimate.
6. **Same tasks, same order, one change.** All conditions see exactly the same
   tasks in the same order; only the cognitive configuration differs.
7. **Paired statistics.** Conditions are compared task by task with paired
   bootstrap 95 % intervals.
8. **Negative results are results.** Ablations that changed nothing, conditions
   that lost, and goals that could not be evaluated are reported as such.

## 2. Domains

Four domains share one representation and one library:

| Domain | Inputs | Primitive stages | Latent motifs (structured distribution only) |
|---|---|---|---|
| `list` | 4–7 integers in [−9, 9] | `map f`, `filter p`, `sort`, `reverse`, `unique`, `take k`, `drop k`; reducers `length`, `count p`, `sum`, `maximum`, `minimum`, `head` | sort descending; top-k; select-and-transform; distinct sorted; mirror; sum of f(x); maximum via sort |
| `string` | 5–9 characters from `abcdefghxyzABCDXYZ0123␣` | the same sequence stages over characters (`upper`, `lower`, character predicates); reducers `length`, `count p` | the same sequence motifs |
| `integer` | an integer in [1, 12] | unary arithmetic (`inc`, `dec`, `double`, `square`, `negate`, `halve`), `add`/`mul`/`sub` with the input or a small constant | range-based motifs shared with lists: reduce (`sum`, `length`, `maximum`) of a mapped/filtered `range` |
| `grid` | 2–4 × 2–4 cells in [0, 9] | vertical flip, horizontal flip, transpose, recolour (`map (mapf f)`), row sort, `take 2`; optional `sum`/`maximum` of the flattened grid | rotate 90°, rotate 180°, vertical mirror |

Source: `atlas_genesis/learning/curriculum.py`. Inputs on which the program
errors or produces oversized outputs (lists longer than 24, integers beyond
±10 000) are skipped; a task is discarded if 10 valid examples cannot be found in
300 tries, if outputs are (nearly) constant, if the program is the identity, or if
outputs are mostly empty.

### Two task distributions

- **Structured** (`structured=True`, default): about half of the stages are drawn
  from the latent motifs above. This models the hypothesis that the world has
  reusable multi-step structure.
- **Control** (`structured=False`): only primitive stages, drawn uniformly. Gains
  from abstraction are expected to shrink here; the experiment measures by how
  much instead of assuming it.

## 3. Splits

`build_suite(seed, rounds=3, train_per_domain, val_per_domain, test_per_domain)`:

| Split | Composition | Use |
|---|---|---|
| Training, round 1 | 1–2 stages per program | solved with learning enabled; hidden examples act as teacher feedback (calibration, veto of wrong generalisations) |
| Training, rounds 2–3 | 1–3 stages | same |
| Validation | 2–3 stages | used **only** by the evolution gate to accept or reject proposed abstractions |
| Test | 2–3 stages | solved with learning disabled; hidden examples used only for scoring |

The main suite uses 10 training tasks per domain per round (120 per seed),
6 validation tasks per domain (24) and 10 test tasks per domain (40), with seeds
7, 11 and 23.

## 4. Conditions

Defined in `atlas_genesis/validation/benchmark.py`:

| Condition | Recall | Reuse | Compilation | Evolution gate | `min_tasks` | Question it answers |
|---|---|---|---|---|---|---|
| `baseline` | — | — | — | — | — | What does the innate search achieve alone? |
| `memory_only` | ✓ | ✓ | — | — | — | Is storing and reusing whole solutions enough? |
| `atlas_full` | ✓ | ✓ | ✓ | ✓ | 2 | The complete architecture. |
| `atlas_ungated` | ✓ | ✓ | ✓ | — | 2 | Does empirical validation of abstractions matter? |
| `atlas_single_task` | ✓ | ✓ | ✓ | ✓ | 1 | Does requiring reuse across tasks matter? |

## 5. Experiments

Run by `benchmarks/run_benchmarks.py`:

| Experiment | Conditions | Seeds | What changes |
|---|---|---|---|
| `cumulative` | all five | 7, 11, 23 | main experiment |
| `transfer` | baseline, atlas_full | 7 | trains on **lists only** (20 per round); tests on strings, grids, integers |
| `control` | baseline, atlas_full | 7 | `structured=False` |
| `fewshot` | baseline, atlas_full | 7 | 3 visible examples instead of 5 |
| `profiles` | baseline, atlas_full | 7 | resource profiles `tiny-2gb`, `small-4gb`, `medium-8gb`, `large-16gb` |

Separate scripts:

| Script | What it measures |
|---|---|
| `benchmarks/ablation_oe.py` | observational equivalence on vs. off: 13 hand-written tasks, same budget (300 K candidates) |
| `benchmarks/measure_memory.py` | bytes per value-bank entry per domain, and worst-case bank memory per profile |

## 6. Metrics

| Metric | Definition |
|---|---|
| Correct on unseen tasks | share of test tasks whose program also fits the 5 hidden examples |
| Solve rate | share of test tasks for which a program fitting the visible examples was found |
| Precision | correct ÷ solved (how often an answer, when given, generalises) |
| Candidates per correct | candidate programs evaluated on test ÷ correct test tasks |
| CPU-s per correct | process CPU time on test ÷ correct test tasks |
| CEI_cpu | correct solutions per CPU-second |
| CEI_search | correct solutions per million candidates |
| Anytime curve, AUC | share correct within N candidates for N ∈ {1K, 3K, 10K, 30K, 100K, 300K, 1M}; normalised area under the curve on a log-budget axis |
| Brier, ECE | calibration of the reported confidence on solved test tasks, for the documented prior and for the learned calibrator |
| Retention | share of a sample of previously learned training tasks (up to 12) still solved correctly, with recall and reuse disabled, after each consolidation |
| Full cost | CPU spent on training, consolidation (incl. the gate) and test; learning overhead vs. baseline; break-even number of tasks |
| Resources | peak RAM per job, size of the memory database, external tokens (0) and cost ($0) |

The Cognitive Efficiency Index is the whole profile, not a single number; see
[the CEI page of the wiki](https://github.com/sesantanajr/Atlas-Genesis/wiki/Cognitive-Efficiency-Index)
and `atlas_genesis/validation/cei.py`.

## 7. Coverage of the programme's benchmark list

The research programme asks for a broad evaluation suite. v0.1 covers a small
part of it; the rest is listed so the gap is visible.

| Area requested | Status in v0.1 | Where |
|---|---|---|
| ARC-AGI and novel abstraction problems | Novel procedural problems: **evaluated**. ARC-AGI: **not evaluated** (the grid DSL lacks object-level primitives). | REPORT §1–4 |
| Mathematics | Integer arithmetic programs only | REPORT (integer domain) |
| Logic | Not evaluated as a domain (predicates and boolean operators exist) | — |
| Programming | Program synthesis from examples is the core task | REPORT |
| Software engineering | Not evaluated | — |
| Scientific reasoning | Not evaluated | — |
| Planning | Unit-tested in a toy world model, not benchmarked | `tests/test_world_language_meta.py` |
| Continual learning | **Evaluated** (rounds, retention) | REPORT §1 |
| Novel problem solving | **Evaluated** (held-out programs) | REPORT §1 |
| Cross-domain transfer | **Evaluated** (lists → strings, grids, integers) | REPORT §2 |
| Language understanding | Not evaluated (controlled language only) | — |
| Causal reasoning | Unit-tested (interventions, counterfactuals in a toy world) | `tests/test_world_language_meta.py` |
| Memory retention | **Evaluated** (after consolidation) and unit-tested (after restart) | REPORT §1, `tests/test_memory.py` |
| Energy efficiency | Not measured on the benchmark machine (no readable RAPL counter); CPU-seconds and candidates are reported instead | REPORT |
| Robustness to incorrect information | Unit-tested (contradiction detection and resolution in the fact store), not benchmarked | `tests/test_memory.py` |

### Comparisons requested by the programme

| Comparison | Status |
|---|---|
| Symbolic systems | The `baseline` condition *is* a typed enumerative synthesizer with observational equivalence — a standard symbolic approach. |
| Small language models | Not run. Requires a harness that counts tokens, CPU and energy for both sides. |
| Frontier language models | Not run (they are also not accessible offline). |
| Traditional agents, RAG, hybrid architectures | Not run. |

No claim of superiority over any of these systems is made.

## 8. Threats to validity

- **Author-designed distributions.** The domains, motifs and DSL were designed by
  the same team that designed the learner. The structured distribution plants
  reusable motifs, which favours abstraction learning by construction; the control
  distribution addresses this only partially. An external benchmark is needed.
- **Syntactic disjointness.** Splits are disjoint by program text; two different
  programs can still be semantically equivalent across splits.
- **Small samples.** Three seeds × 40 test tasks for the main experiment; one seed
  for the secondary experiments. Intervals are wide; treat secondary experiments
  as indicative.
- **CPU-time noise.** Jobs ran in parallel on a hybrid-core laptop CPU under
  Windows. Candidate counts are deterministic; CPU-seconds are not.
- **Reference environment.** The programme's reference machine is Linux with
  6 vCPUs and 12 GB. Experiments ran on Windows 11 with 14 logical CPUs, one
  single-threaded job per process, with the `reference-12gb` limits enforced in
  process. CI runs the tests on Linux, macOS and Windows.
- **Teacher signal.** Hidden examples of *training* tasks are used as feedback
  (calibration, veto of wrong generalisations). Test tasks never provide feedback.
