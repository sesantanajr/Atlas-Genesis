# Experimentation guide

How to run, reproduce, extend and report experiments with Atlas Genesis. The
benchmark definitions themselves are in [benchmarks.md](benchmarks.md); the
hypotheses they test are in
[research/hypotheses.md](../research/hypotheses.md).

## 1. Rules of the game

1. **State the hypothesis first.** Add or update an entry in
   `research/hypotheses.md` — statement, metric, falsification criterion — before
   looking at results.
2. **Never tune on test.** Training and validation tasks may be used to choose
   parameters; test tasks may not. If you change a parameter after seeing test
   results, say so in the report and treat the next run as exploratory.
3. **One change per condition.** A new condition differs from an existing one in
   exactly one configuration field, so that the comparison isolates it.
4. **Same tasks, same order.** Conditions are compared on identical task streams
   (same seeds); comparisons are paired.
5. **Report effort with accuracy,** and the cost of learning with its savings.
6. **Report what went wrong.** Ablations without effect, conditions that lost and
   failures of the system are part of the result.
7. **No hand-edited numbers.** Every number in the documentation comes from a
   generated file in `experiments/results/`.

## 2. Reproducing the published results

```bash
# all experiments (29 jobs; about 25 minutes with 6 workers on a laptop CPU)
python benchmarks/run_benchmarks.py --experiment all --seeds 7 11 23 --workers 6

# component ablation and memory measurement (single process each)
python benchmarks/ablation_oe.py
python benchmarks/measure_memory.py

# tables, statistics and figures
python benchmarks/make_report.py
```

Outputs:

| Path | Content |
|---|---|
| `experiments/results/raw/<experiment>__<condition>__seed<seed>.json` | one file per job: configuration, suite, per-round training summary, gate decisions, full test records, abstractions, memory statistics, environment |
| `experiments/results/raw/ablation_oe.json` | OE ablation |
| `experiments/results/raw/memory.json` | memory measurement |
| `experiments/results/SUMMARY.json` | aggregated numbers used by the report |
| `experiments/results/REPORT.md` | the report |
| `docs/assets/fig-*.svg` | figures, light and dark |

Finished jobs are cached: re-running `run_benchmarks.py` skips jobs whose JSON
exists unless `--force` is given. Each job runs in a fresh process, so peak-memory
numbers are per job.

### Determinism

Task generation, search order and consolidation are deterministic for a given
seed, code version and resource profile, so *candidates evaluated*, solutions and
promoted abstractions reproduce exactly. CPU-seconds do not: they depend on the
machine and, on hybrid CPUs, on the core a process is scheduled on. The per-task
CPU deadline can, in principle, make a slow machine stop a search earlier; the
reference budgets are set so that this rarely binds.

## 3. Running a subset

```bash
python benchmarks/run_benchmarks.py --experiment cumulative --seeds 7
python benchmarks/run_benchmarks.py --experiment transfer
python benchmarks/run_benchmarks.py --experiment profiles --workers 4
python benchmarks/run_benchmarks.py --experiment control --profile small-4gb
```

For quick iteration from Python:

```python
from atlas_genesis.validation.benchmark import CONDITIONS, run_condition

out = run_condition("atlas_full", CONDITIONS["atlas_full"],
                    suite_args=dict(seed=7, rounds=2, train_per_domain=4,
                                    val_per_domain=2, test_per_domain=4),
                    profile="small-4gb")
print(out["test"]["generalization_rate"], out["test"]["candidates_per_correct"])
```

## 4. Adding an experiment

1. **Condition.** Add an entry to `CONDITIONS` in
   `atlas_genesis/validation/benchmark.py`: a dictionary of `AtlasConfig`
   overrides. Keep it to one change relative to an existing condition.
2. **Job list.** Add the experiment name and its jobs in `jobs_for()` in
   `benchmarks/run_benchmarks.py` (suite arguments, train/test domains, profile).
3. **Report.** Teach `benchmarks/make_report.py` to aggregate and render it. Use
   `pooled()` for per-condition summaries and `paired()` for comparisons.
4. **Hypothesis.** Register it in `research/hypotheses.md` with its falsification
   criterion, and update its status after the run — whatever the outcome.

## 5. Adding a domain

Write a generator `gen_<domain>(rng, n_stages, structured)` that returns an ACR
program over input `x0`, a `sample_input` branch for the domain, and register the
generator in `GENERATORS` (`atlas_genesis/learning/curriculum.py`). If the domain
needs new primitive operators, see [development.md](development.md). Provide both
a structured (with latent motifs) and an unstructured version so the control
experiment remains possible.

## 6. Reading the results

- **Correct on unseen tasks** is the headline accuracy. *Solve rate* without
  generalisation is not success.
- **Candidates per correct** is the headline effort. Medians and the anytime
  curve show whether a mean is driven by a few hard tasks.
- **Paired intervals** that include zero mean "no detectable difference at this
  sample size" — not "equal".
- **Full cost** tells whether learning paid for itself on the tasks measured, and
  how many further tasks it would need to.
- **Retention below 100 %** after a consolidation is a regression and must be
  explained.

## 7. Statistics

`atlas_genesis/validation/cei.py::bootstrap_diff` computes a paired percentile
bootstrap (2 000 resamples, fixed seed) of the mean per-task difference. Effort is
compared on the log scale (`log10(candidates)`) over tasks solved correctly by both
conditions, because effort distributions are heavy-tailed. With three seeds the
intervals reflect task-level variation within these seeds, not variation across
seeds; more seeds are on the roadmap.
