# Metacognition and measurable self-assessment

## Development checkout

The last two feature positions remain for compatibility with stored calibrators. Both are set to zero when scoring. A retrieval strategy cannot raise the estimate by itself. Repeated copies use the persisted committee and distinct visible examples. Explicit judgments are idempotent by event ID. The chat distinguishes intent, fit and confirmation, and omits the raw confidence percentage. [The first measurements](../experiments/evolution-local/REPORT.md) showed substantial calibration error on held-out outcomes.

The `int_sequence_v1` prior applies only after a bounded ambiguity search for a single integer list input with an integer or integer list output and no learned operators. A search that finds only one hypothesis still has a finite budget. The calibrated score is capped at 0.95 for this stratum. Other programs retain the general prior. Feedback follows the stored episode population even across restarts. Legacy episodes default to the general weights. The calibration does not promote programs, change their rank, certify the user's intent or authorize an action.

The [reproduction report](../experiments/continuity-review/REPORT.md) describes the synthetic training, selection and test distributions. On new data, report the hit rate alongside Brier score and ten-bin expected calibration error. Re-evaluate under a new generator before applying this model to other domains.

## Historical v0.1 design

> **What this is, and what it is not.** In Atlas Genesis, "metacognition"
> means a small set of *statistical self-assessment mechanisms*:
>
> - a logistic model that estimates whether a solution will generalise;
> - frequency counts of which budget tiers succeed;
> - a comparison of alternative programs that fit the same evidence;
> - explicit reporting of failure.
>
> These mechanisms are evaluated with standard calibration metrics. They are
> **not** evidence of consciousness, feelings, self-awareness or subjective
> experience, and nothing in this project claims that Atlas Genesis has any
> of these (spec §14).

Implementation: `atlas_genesis/metacognition/calibration.py`, used by
`reasoning/engine.py` and `core/atlas.py`.
Related: [Runtime](runtime.md) · [Architecture](architecture.md) ·
[Benchmarks](benchmarks.md) ·
[Measured results](../experiments/results/REPORT.md)

---

## 1. What is implemented

Spec §14 lists what the system should be able to identify. Each item maps to
a v0.1 mechanism:

| The system should identify… | v0.1 mechanism | Status |
|---|---|---|
| What it knows | a calibrated confidence for every solution; recall of verified, non-refuted episodes | ✓ |
| What it does not know | honest failure: a `limitation` message and a clearly labelled partial hypothesis, never an unverified answer | ✓ |
| Which information is insufficient | ambiguity detection: the number of distinct behaviours among consistent programs, and a disambiguating query | ✓ on fixed probe inputs |
| Which hypotheses need verification | the alternatives found for a solution; abstraction proposals are hypotheses until the evolution gate validates them | ✓ |
| Which strategies worked best | `StrategyMonitor` success statistics per (domain, tier); `episodes.strategy` | partial: kept, but used only by the optional escalation rule |
| Which errors were made before | feedback marks episodes incorrect, excluding them from recall, reuse and consolidation; rejected abstractions are remembered | ✓ |
| When a solution needs revision | refuted solutions are not reused; never-solved tasks are revisited after the library improves | partial (§6) |
| When further processing will not pay off | budgets and deadlines; the escalation rule based on `StrategyMonitor` | partial: the rule is off by default |
| Confidence calibration, uncertainty estimation | logistic calibrator; Brier score, ECE and reliability tables | ✓ |

---

## 2. The confidence model

Every solved result gets `confidence = σ(w · x)`, where σ is the logistic
function and `x` is a vector of eight observable features computed by
`features()` when the engine finishes a solve.

### 2.1 Features and prior weights

| # | Feature | Definition | Prior weight | Rationale |
|---|---|---|---:|---|
| 0 | `bias` | 1 | +1.2 | baseline. For example, a 3-node search solution from 5 unambiguous examples gets σ(1.9) ≈ 0.87. |
| 1 | `size` | program size / 10 | −1.0 | Occam / MDL: a longer program consistent with the same examples is more likely to fit them by accident |
| 2 | `examples` | min(number of examples, 10) / 5 | +1.0 | more examples constrain the function more; the effect saturates at 10 examples |
| 3 | `ambiguous` | 1 if more than one behaviour was found, else 0 | −1.5 | direct evidence that the examples underdetermine the function |
| 4 | `behaviours` | log2(max(1, behaviours)) | −0.4 | the more competing behaviours, the less likely the chosen one is the intended one |
| 5 | `abstraction` | 1 if the program uses a learned abstraction | +0.2 | the abstraction passed the evolution gate on held-out tasks. The weight is small because the gate can also accept an abstraction for effort savings alone. |
| 6 | `recall` | 1 if the strategy was recall | +1.5 | the identical task was solved before, and that program was not refuted |
| 7 | `reuse` | 1 if the strategy was reuse | +0.6 | a procedure that worked on other tasks of the same type also fits every example here; weaker evidence than identity |

These `PRIOR_WEIGHTS = (1.2, −1.0, 1.0, −1.5, −0.4, 0.2, 1.5, 0.6)` were
**set by hand** as a weakly informative starting point. They were **not**
fitted to data. Whether the prior is calibrated is an empirical question,
answered by the benchmark, which reports prior and learned calibration side
by side (§7).

### 2.2 Worked examples (prior weights)

| Situation | w · x | Confidence |
|---|---|---:|
| `(reverse (sort x0))` from 2 examples, unambiguous, found by search | 1.2 − 0.3 + 0.4 = 1.3 | 0.786 |
| size 3, 5 examples, unambiguous, search | 1.9 | 0.870 |
| … same, but the program uses an abstraction | 2.1 | 0.891 |
| … same, but found by reuse | 2.5 | 0.924 |
| … same, but found by recall | 3.4 | 0.968 |
| size 8, 5 examples, unambiguous, search | 1.4 | 0.802 |
| size 3, 5 examples, 2 distinct behaviours | 1.9 − 1.5 − 0.4 = 0.0 | 0.500 |
| `(reverse x0)` from 1 example, 10 distinct behaviours | 1.2 − 0.2 + 0.2 − 1.5 − 0.4·log2(10) ≈ −1.63 | 0.164 |

The first and last rows match the CLI outputs shown in
[Runtime §10](runtime.md#10-example-session) (0.79 and 0.16).

### 2.3 Online learning

`Calibrator` is logistic regression with L2 regularisation, trained by
stochastic gradient descent. It uses only the standard library.

```
p   = σ(w · x)
w_i ← w_i − η · ((p − y) · x_i + λ · w_i)       η = 0.05,  λ = 1e-3,  y = 1 if correct else 0
```

- **When it learns.** On `AtlasGenesis.feedback(result, correct)`, if
  `learn_calibration` is on (the default) and the result was solved. One
  SGD step is taken per feedback. Unsolved results have no confidence and
  produce no update.
- **Persistence.** `meta["calibrator"] = {"w": […], "n_updates": n}` is
  saved after every feedback and on `close()`, and restored at start-up.
  `stats()["calibrator_updates"]` reports the count.
- **Batch fitting.** `Calibrator.fit(X, Y, epochs=200)` makes repeated SGD
  passes over a dataset. The tests use it (`test_calibrator_learns`); the
  runtime does not.
- A confidence is computed with the weights current at solve time. Stored
  episodes are not re-scored when the weights change.

---

## 3. Measuring calibration

All three measures are computed over **solved** results, because only they
carry a confidence. `y` is whether the solution is correct on held-out
examples.

- **Brier score.** `(1/n) Σ (p_i − y_i)²`. Lower is better, and it penalises
  both miscalibration and lack of resolution.
- **Expected calibration error (ECE)**, after Naeini, Cooper and
  Hauskrecht (AAAI 2015). Equal-width bins `[b/B, (b+1)/B)` with `B = 10`;
  the last bin also contains `p = 1.0`, and empty bins are skipped.

  ```
  ECE = Σ_b (n_b / n) · | accuracy_b − mean confidence_b |
  ```

  Example from the tests: ten predictions at 0.9, of which five are correct,
  give ECE = 0.4.
- **Reliability table** (`reliability_table`). Five equal-width bins. Each
  non-empty bin reports `n`, its mean confidence and its accuracy. The
  report prints one table for the learned weights and one for the prior.

---

## 4. Strategy statistics

`StrategyMonitor` keeps, for every `(domain, tier)`, the pair
`[successes, attempts]`. Its estimate is the posterior mean under a
Beta(1, 1) prior, which is Laplace's rule of succession:

```
p_success(domain, tier) = (successes + 1) / (attempts + 2)
```

- The engine records one observation for every tier it runs. A success
  means that the solution was found *during that tier*. Tier i + 1 runs only
  when tier i failed, so `p_success(d, i + 1)` estimates the probability that
  the next tier succeeds *given that it is reached*.
- The estimates drive the optional escalation rule
  (`EngineConfig.min_escalation_probability`;
  see [Runtime §2.5](runtime.md#25-escalation-rule)). The default threshold
  is 0, which disables the rule.
- **Persistence.** `meta["strategy_monitor"]`, updated after every learned
  solve and on `close()`.
- Example from the tests: after 8 failures at tier 2 of the `grid` domain,
  `p_success = 1/10`.

---

## 5. Ambiguity and the disambiguating question

When the search finds a solution, the engine spends a bounded extra budget,
`min(alt_budget_cap, max(2000, candidates // 4))`, collecting other
programs that fit all examples. It then runs up to 12 of them on probe
inputs (up to 40 probe tuples) and counts the distinct behaviours.

- **One behaviour.** As far as the probes can tell, the examples determine
  the function.
- **Several behaviours.** The task is ambiguous. `ambiguous` and
  `behaviours` lower the confidence, and the engine proposes a **query**:
  the probe input on which the alternatives disagree most. The CLI asks
  "What is the output for …?". `WorldModel.explore` performs the query as an
  intervention on the environment and re-induces the action model. This is
  active learning in place of guessing.

The behaviour count is a **lower bound**. Alternatives are only those found
within the extra budget, and behaviours are distinguished only on the fixed
probe inputs.

---

## 6. Knowing what it does not know

- **Honest failure.** When no consistent program is found, the result has
  no program. It carries the reason (candidate budget, CPU-time limit, bank
  limit, exhausted space, or escalation rule) and, if one exists, the
  closest hypothesis with the number of examples it explains, labelled as
  partial.
- **Refutations.** `feedback(result, False)` marks the episode incorrect.
  Recall, reuse and the consolidation corpus then ignore that program, and
  the calibrator learns from the error. *Limitation:* the search itself does
  not blacklist a refuted program. Given the same library and the same
  examples, it would find the same program again. The effective correction
  is to add the counter-example as a new example, which changes the task.
- **Negative evidence about abstractions.** Every gate decision is stored
  with its evidence (`proposals` table, audit log). Rejected templates are
  not re-proposed for `retry_after_rounds` consolidation rounds (default 2).

---

## 7. How confidence is reported

- **CLI `solve`.** `confidence : 0.79` (two decimals). When ambiguous:
  `ambiguity : N different behaviours fit the examples. What is the output for …?`.
  On failure: `not solved : <limitation>`, plus `closest : <program> (m/N examples)`.
- **Python API.** The `SolveResult` fields `confidence` (four decimals),
  `features`, `behaviours`, `alternatives`, `query`, `partial` and
  `limitation`.
- **Feedback** is given through the Python API (`atlas.feedback(result, correct)`).
  v0.1 has no CLI command for it.

---

## 8. Evaluation protocol

The benchmark harness (`validation/benchmark.py`, run by
`benchmarks/run_benchmarks.py`) measures calibration as follows:

1. **Training rounds.** Each training task's hidden examples act as an
   external teacher. After each solve, `feedback(result, correct)` updates
   the calibrator online.
2. **Test.** Test tasks are solved with `learn=False`. Their hidden examples
   are used only for scoring.
3. **Learned against prior.** For the solved test tasks, the harness
   computes Brier and ECE for the confidences produced with the **learned**
   weights (`brier`, `calibration_error`). It computes the same for a fresh
   `Calibrator()` with the **prior** weights on the same feature vectors
   (`calibration_prior`). Both reliability tables are stored
   (`reliability_learned`, `reliability_prior`).
4. The figures, across seeds and conditions, are in the calibration section
   of [`experiments/results/REPORT.md`](../experiments/results/REPORT.md).

Caveat: each run has a few dozen solved test tasks, so ECE estimates are
noisy (many bins hold few samples). Compare across seeds, not single runs.

---

## 9. Limitations

- The features are eight hand-chosen quantities. Distribution shift is not
  among them: for example, the calibrator cannot know that test tasks are
  harder than training tasks.
- There is no probability for unsolved tasks: the system does not estimate
  "I could solve this with more budget".
- One set of weights serves all domains.
- Probe inputs are fixed and few, so ambiguity can be missed when
  alternatives differ only on other inputs.
- The escalation rule has not been evaluated in v0.1 (it is disabled by
  default).
- Nothing here models the system's own reasoning process beyond these
  counts and features. The mechanisms are *functional and measurable*, as
  spec §14 requires, and they make no further claim.
