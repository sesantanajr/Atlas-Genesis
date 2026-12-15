# Runtime — the Elastic Cognitive Engine on CPU

For the application, see the [local host](lab.md), the optional [native policy](../native/policy.rs), [offline reference storage](offline-library.md) and [web research](research.md). The reference machine below describes a research target.

> **Scope.** This document covers how Atlas Genesis v0.1 spends computation:
> the solve pipeline in `reasoning/engine.py` and `reasoning/enumerator.py`,
> the resource profiles in `compute/profiles.py`, and measurement in
> `compute/meter.py`. All numbers here are defaults or budgets taken from the
> code, or small illustrative runs. Measured experimental results are in
> [`experiments/results/REPORT.md`](../experiments/results/REPORT.md).

Related: [Architecture](architecture.md) · [ACR specification](acr-specification.md) ·
[Metacognition](metacognition.md) · [Benchmarks](benchmarks.md) ·
[ADR 0004 — bottom-up enumeration with OE](adr/0004-bottom-up-enumeration-with-oe.md) ·
[ADR 0010 — CPU-first profiles](adr/0010-cpu-first-profiles.md)

---

## 1. Execution model

- **One process, one thread.** The engine is single-threaded, and the
  package imports no `threading`, `multiprocessing` or `asyncio`. A static
  test enforces this (`tests/test_security.py`).
- **Standard library only.** There are no third-party dependencies, no GPU
  and no native extensions.
- **Nothing runs unless called.** There is no daemon. Reasoning happens in
  `solve`, learning from feedback in `feedback`, and consolidation in
  `consolidate`, each when the host calls it.
- **Local and token-free.** There is no network access and no language
  model (§8).
- **Deterministic effort.** For the same task, library and profile, the
  engine evaluates the same number of candidates and returns the same
  program (`tests/test_reasoning.py`). Only CPU and wall time vary between
  machines.

---

## 2. The solve pipeline

`AtlasGenesis.solve(task, learn=True)` builds an `ElasticEngine` for each
call. The engine gets the current library, the memory, the calibrator, the
strategy monitor, the policy guard, an `EngineConfig` and the abstraction
use counts. `ElasticEngine.solve` wraps the work in a `Meter`, which records
CPU and wall time.

`EngineConfig` defaults:

| Field | Default | Meaning |
|---|---|---|
| `use_recall` | `True` | exact episodic recall before anything else |
| `use_reuse` | `True` | try stored procedures of the same type signature |
| `ambiguity_check` | `True` | search for alternative explanations after a solution |
| `reuse_limit` | 200 | maximum stored procedures tried by reuse |
| `min_escalation_probability` | 0.0 | escalation threshold; 0 disables the rule (§2.5) |
| `chunk` | 100,000 | candidates per resumption between CPU-deadline checks |
| `max_tier` | `None` | cap on escalation (used when revisiting failures) |

### 2.1 Recall

`Memory.recall(task.signature())` looks for the most recent solved episode
of the *identical* task: same types and the same set of examples. Episodes
refuted by feedback are excluded. The stored program is accepted only if it
still fits every example under the current library. The check costs
1 candidate. Strategy: `recall`.

### 2.2 Reuse

`Memory.procedures_for(task.type_signature(), reuse_limit)` returns programs
of solved, non-refuted episodes with the same type signature, most frequent
first. Each program is compiled and run on the examples, at 1 candidate per
program. The first that fits all examples is returned. Strategy: `reuse`.

By default the reused program is **not** checked for competing hypotheses
(`EngineConfig.verify_reuse = False`): a stored procedure that fits a few
examples is accepted as it is, which keeps reuse cheap. The benchmark report
measures the cost of that shortcut (precision of reuse answers, by strategy).
With `verify_reuse=True` — `atlas.solve(task, verify_reuse=True)`, or
`AtlasConfig(verify_reuse=True)` — the engine also searches up to 2,000
candidates for other programs that fit the examples and runs the ambiguity
analysis (§2.5) over all of them, so a thin fit lowers confidence and comes
with a disambiguating query. The world model always does this.

### 2.3 Search: the enumerator

`Enumerator(library, task, max_cost, max_entries, operator_order)` performs
typed, bottom-up enumeration by **program size**, where each node costs 1
and a learned abstraction is one node.

- **Level 1** contains task inputs, the base constants of every relevant
  type, nullary abstractions, and every unary operator as a function value
  (`&f`). Function values are instantiated at each concrete first-order type
  compatible with the task's *relevant types*: `int`, `bool`, the input and
  output types, and their element types, recursively.
- **Level c** (from 2 to `max_cost`) takes, for every operator of arity k
  and every split of `c − 1` into k positive parts, every combination of
  bank entries of those sizes whose types the operator accepts
  (`Operator.match`, cached per argument-type tuple). Each combination is
  evaluated on all examples at once.
- **Candidates.** Every evaluated combination counts as one *candidate*,
  including those whose evaluation fails. This counter is the
  hardware-independent effort metric reported everywhere.
- **Observational equivalence (OE).** A candidate whose values on the
  examples (with its type) equal those of an earlier, smaller or
  equal-size, candidate is not stored. Replacing a sub-program by an
  equivalent one cannot change any larger program's values on the
  examples, so this pruning loses no solution. Function values are compared
  by a **fingerprint**: their outputs on fixed probe inputs (table below),
  with failures marked `<err>`. This part is an approximation. Two
  functions that agree on every probe but differ elsewhere are merged,
  which can hide some programs from the search. That is the price of a
  finite fingerprint.
- **Solutions.** Any candidate of the target type whose values equal the
  expected outputs is recorded as a solution, even when it is OE-equivalent
  to an earlier one. This is how alternatives are collected (§2.6). By
  default the search pauses at the first solution, so the first solution
  found has minimal size among the programs the search can reach.
- **Partial hypothesis.** Until a solution exists, the engine remembers the
  target-typed entry that matches the most examples. It is reported only on
  failure (§2.8).
- **Bank.** Stored entries are organised by size and type. The number of
  entries is capped by the profile's `max_entries`. Reaching the cap stops
  the search with the reason "memory (bank) limit".
- **Resumable.** The search is a Python generator. `run(n)` advances it by
  up to *n* candidates and returns. Calling `run` again resumes exactly where
  it stopped, so escalating to a larger budget never recomputes anything.
- **Operator order.** `ElasticEngine.operator_order()` puts active
  abstractions first, sorted by recorded uses (descending) and then by name,
  followed by the base operators in their declared order. Within a size
  level, abstraction-based programs are therefore tried first. The order
  mainly affects which equal-size solution is found first and how many
  candidates precede it.

Probe inputs used for function fingerprints and for the ambiguity check
(`probe_values`):

| Type | Probes |
|---|---|
| `int` | −3, −1, 0, 1, 2, 3, 4, 7, 10, 25 |
| `bool` | `#f`, `#t` |
| `char` | `'a'`, `'B'`, `'z'`, `'Q'`, `'0'`, `'7'`, `' '`, `'-'` |
| `[T]`, T not a list | `[]`, `[e0]`, `[e3, e1, e2]`, `[e4, e0, e0, e2]`, `[e0 … e5]`, where `e` are T's probes and indices wrap around |
| `[[T]]` (grids) | four rectangular grids built from T's probes: 2×2, 2×3, 1×1 and 3×2 |

### 2.4 Elastic tiers

The search runs in the profile's **cumulative** budget tiers. It reuses all
state between tiers, so a cheap attempt costs nothing extra if it has to be
extended.

```
en       = Enumerator(library, task, max_cost=profile.max_cost,
                      max_entries=profile.max_entries, operator_order=...)
deadline = cpu_now() + min(profile.cpu_seconds_per_task, policy.max_cpu_seconds_per_task)
for i, budget in enumerate(profile.tiers[: max_tier + 1]):
    budget = min(budget, policy.max_candidates_per_task)          # policy clamp
    while en.candidates < budget and not en.exhausted and not en.memory_limited:
        if en.run(min(budget - en.candidates, chunk)):             # resumes in place
            found = True; break
        if cpu_now() > deadline:
            timed_out = True; break
    monitor.record(task.domain, i, found)                          # per (domain, tier)
    if found or timed_out or en.exhausted or en.memory_limited:
        break
    if monitor.p_success(task.domain, i + 1) < min_escalation_probability:
        stopped = True; break                                      # off by default
```

### 2.5 Escalation rule

`StrategyMonitor` keeps per-(domain, tier) success counts with a Beta(1, 1)
prior (see [Metacognition](metacognition.md)). If the estimated probability
that the next tier succeeds is below `min_escalation_probability`, the
engine stops and says so. The default threshold is 0.0, so the rule is
**disabled by default**: v0.1 always escalates to the last tier. The rule
exists so that the cost-benefit trade-off can be studied explicitly instead
of being hidden in a heuristic.

### 2.6 Alternatives and ambiguity

When the search finds a solution and `ambiguity_check` is on, the engine
continues the same enumerator, without stopping at solutions, for an extra
budget of

```
extra = min(profile.alt_budget_cap, max(2_000, candidates_so_far // 4))
```

and collects every additional solution. `_ambiguity` then runs up to 12
solutions on probe inputs: the first 40 tuples of the Cartesian product of
the probe lists of the input types. It counts the **distinct behaviours**.

- If there is one behaviour, the examples determine the function, as far as
  the probes can tell.
- If there are several, the task is **ambiguous**. The behaviour count
  enters the confidence features, and the engine proposes a **query**: the
  probe input on which the alternatives disagree most (the most distinct
  outputs). The CLI prints it as a question. `WorldModel.explore` runs it
  as an experiment.

### 2.7 Finishing

For a solved task, `_finish` records the library version and the
abstractions used, builds the feature vector (program size, number of
examples, behaviours, abstraction use, strategy) and sets `confidence`
from the calibrator. See [Metacognition](metacognition.md).

### 2.8 Honest failure

An unsolved result has `solved = False` and `program = None`, and always
carries a `limitation` message:

```
No program consistent with all N examples was found (C candidates, programs up to size S,
profile P); stopped by <reason>.
```

| Reason | Condition |
|---|---|
| `CPU-time limit` | CPU time passed the deadline (checked between chunks) |
| `memory (bank) limit` | the bank reached `max_entries` |
| `search space exhausted` | every program up to `max_cost` was enumerated |
| `low expected benefit of escalation` | the escalation rule stopped the search (§2.5) |
| `candidate budget` | the last tier's budget was spent |

`S` is the largest program size that was *completely* enumerated. If a
partial hypothesis exists, it is attached as
`partial = {"matched": m, "total": N, "program": …}` and clearly labelled
as such. It is never returned as a solution.

### 2.9 Budget accounting

| Stage | Candidates charged |
|---|---|
| Recall | 1, when memory is attached and recall is on |
| Reuse | 1 per stored procedure tried, at most `reuse_limit` (200) |
| Search | every combination evaluated, including level 1 and failed evaluations |
| Alternatives | at most `min(alt_budget_cap, max(2000, candidates // 4))` |

The worst case per solve is therefore
`1 + 200 + min(tiers[-1], policy cap) + alt_budget_cap`. For
`reference-12gb` that is 730,201 candidates. Two details:

- Level 1 is generated in one step before the first pause, so a very small
  budget can be exceeded by the size of level 1.
- The policy clamp (`Policy.max_candidates_per_task`, 5,000,000 by default)
  applies to the **tier budgets**. The alternatives run is bounded only by
  its own budget, which is capped by the profile's `alt_budget_cap`, and not
  by the policy clamp or the CPU deadline. With the shipped profiles the
  worst case is far below the policy cap. A custom policy whose cap is
  below a profile's tiers plus `alt_budget_cap` could be exceeded by up to
  `alt_budget_cap` candidates.

### 2.10 `SolveResult` fields

| Field | Meaning |
|---|---|
| `task`, `domain` | identification |
| `solved`, `program` (`program_text`, `size`) | the solution, or `None` |
| `strategy` | `recall`, `reuse`, `search` or `none` |
| `candidates`, `cpu_s`, `wall_s` | effort and measured time |
| `tier`, `max_cost_reached` | last tier used; largest completely enumerated size |
| `confidence`, `features` | calibrated probability of correct generalisation and its inputs |
| `alternatives`, `behaviours`, `query` | ambiguity analysis |
| `partial`, `limitation` | honest-failure information |
| `abstractions_used`, `library_version` | provenance of the solution |

---

## 3. Strategy coverage (spec §8)

Spec §8 lists strategies the engine should select among, as operations of
one intelligence. Their v0.1 status:

| Strategy | v0.1 | Where |
|---|---|---|
| Direct retrieval | ✓ | recall |
| Induction, program synthesis | ✓ | enumerative synthesis from examples |
| Composition | ✓ | operators, abstractions and function builders compose |
| Analogy | partial | reuse of procedures with the same type signature |
| Heuristic search | partial | ordering by size and by abstraction usage; no learned heuristic |
| Planning, simulation | ✓ in the world model | `WorldModel.plan` (breadth-first over predicted states), `simulate`, `counterfactual` |
| Experimentation | ✓ in the world model | `WorldModel.explore` performs disambiguating interventions |
| Hypothesis revision | partial | refuted programs are excluded; failures are revisited after promotions; rejected abstractions are retried later |
| Deduction, abduction, probabilistic inference | ✗ | no logic or probabilistic inference engine; only calibrated confidence |

Monitored quantities:

| Quantity (spec §8) | v0.1 |
|---|---|
| Confidence in the solution | ✓ calibrated probability |
| Residual uncertainty | partial: distinct behaviours among alternatives, and the query |
| Computational progress | ✓ candidates, completed size, tier |
| Marginal cost and expected benefit of continuing | partial: tier budgets are explicit; per-tier success estimates exist; the rule is off by default |
| Time limits, memory limits | ✓ CPU deadline; bank cap |
| Risk of error | partial: `1 − confidence` |

Spec §8 also asks for early stopping, progressive refinement and state
reuse. v0.1 has all three: the search stops at the first solution plus a
bounded alternatives budget, escalates through tiers, and resumes its
enumerator instead of restarting.

---

## 4. Resource profiles

From `compute/profiles.py` (`DEFAULT_PROFILE = "reference-12gb"`):

| Profile | RAM GB | vCPUs | Tiers (cumulative candidates) | `max_cost` | `max_entries` | `alt_budget_cap` | `consolidation_corpus` | `workers` | `cpu_seconds_per_task` |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| `tiny-2gb` | 2 | 1 | 2,000 / 20,000 / 150,000 | 12 | 300,000 | 5,000 | 120 | 1 | 20 |
| `small-4gb` | 4 | 2 | 2,000 / 30,000 / 300,000 | 12 | 700,000 | 10,000 | 200 | 2 | 30 |
| `medium-8gb` | 8 | 4 | 3,000 / 50,000 / 500,000 | 14 | 1,500,000 | 20,000 | 300 | 4 | 45 |
| **`reference-12gb`** | 12 | 6 | 5,000 / 60,000 / 700,000 | 14 | 2,500,000 | 30,000 | 400 | 6 | 60 |
| `large-16gb` | 16 | 8 | 5,000 / 80,000 / 1,000,000 | 16 | 3,500,000 | 40,000 | 600 | 8 | 90 |
| `test` | 1 | 1 | 1,000 / 10,000 / 60,000 | 10 | 200,000 | 2,000 | 80 | 1 | 10 |

| Field | Meaning |
|---|---|
| `ram_gb`, `vcpus` | the machine class the profile is meant for. Used for reporting and for the memory projections of `benchmarks/measure_memory.py`. |
| `tiers` | cumulative candidate budgets of the elastic search; `max_candidates` is the last one |
| `max_cost` | largest program size (nodes) the enumerator will build |
| `max_entries` | hard cap on value-bank entries; a safety bound, since with the shipped tiers the candidate budget binds first |
| `alt_budget_cap` | cap on the extra candidates spent looking for alternatives |
| `consolidation_corpus` | how many latest validated solutions (one per task) consolidation reads |
| `workers` | descriptive in v0.1, since the engine is single-threaded |
| `cpu_seconds_per_task` | CPU deadline of the search, further capped by `Policy.max_cpu_seconds_per_task` (300 s) |

The bank never holds more entries than candidates evaluated, so the memory
of one solve is bounded by `min(max_entries, tiers[-1] + alt_budget_cap)`
entries. `benchmarks/measure_memory.py` measures the cost of one entry with
`tracemalloc`, per domain, and projects the worst-case bank size of every
profile as MiB and as a percentage of the profile's RAM. Its output goes to
`experiments/results/raw/memory.json` and to section 7 of the
[experiment report](../experiments/results/REPORT.md).

Measured on CPython 3.13 (Windows, x86-64): one bank entry costs roughly
0.9–1.9 KB depending on the domain (strings are the most expensive), and
observational equivalence keeps only about one candidate in five as an entry
(0.17–0.21 entries per candidate). The worst case of one solve — every
candidate stored — is therefore about 10–13 % of the profile's RAM, and typical
banks are several times smaller. The hard cap `max_entries` would correspond to
26–38 % of RAM, but it is not reached with the shipped tiers. Re-measure on your
Python version: object layouts differ between versions.

---

## 5. Choosing a profile

- Use the default **`reference-12gb`** on the spec's reference machine
  (6 vCPUs, 12 GB RAM) or larger. Use **`large-16gb`** when you can afford
  more candidates per task and program sizes up to 16.
- On constrained devices use **`small-4gb`** or **`tiny-2gb`**. They cap
  programs at 12 nodes and 300,000 or 150,000 candidates per task, with
  shorter CPU deadlines. Expect fewer solved tasks among those whose
  smallest solution is large. These profiles are where learned abstractions
  matter most, because they shorten programs.
- **`test`** is for unit tests and CI only.
- Compare conditions only under the **same profile**. The budgets define
  the effort axis of every experiment.
- Selecting a profile: CLI `--profile NAME`, or
  `AtlasConfig(profile="small-4gb")` in Python. `get_profile` also accepts a
  custom `ResourceProfile` instance.

---

## 6. Measurement

`compute/meter.py` never estimates silently: a quantity that cannot be
measured on the current platform is reported as `None`.

| Quantity | How | Where it appears |
|---|---|---|
| CPU time | `time.process_time()`: user plus system CPU of the process, all threads | `SolveResult.cpu_s`, CEI profile |
| Wall time | `time.perf_counter()` | `SolveResult.wall_s` |
| Candidates | deterministic counter of evaluated programs (§2.9) | `SolveResult.candidates`, CEI profile |
| Peak RSS | POSIX: `getrusage(RUSAGE_SELF).ru_maxrss` (KiB on Linux, bytes on macOS). Windows: `GetProcessMemoryInfo` → `PeakWorkingSetSize` through `ctypes`, the only `ctypes` use in the package, read-only. Otherwise `None`. | benchmark results (per job process) |
| Traced Python memory | `tracemalloc`, optional (`Meter(trace_memory=True)`) | `benchmarks/measure_memory.py` |
| Energy | Intel RAPL package counter `/sys/class/powercap/intel-rapl:0/energy_uj` on Linux, if readable (often root-only). Otherwise `None`. | `Meter.energy_j`. v0.1 solve results and reports do not include energy; the benchmark `environment` block records whether a counter was readable. |
| Storage | SQLite `page_size × page_count` | `stats()["storage_bytes"]`, CEI profile |
| Environment | Python version and implementation, platform, machine, processor, logical CPUs, energy-counter availability | every benchmark result file |

---

## 7. Consolidation scheduling

Consolidation, which compiles experience into abstractions through the
evolution gate, is **explicit**. The host calls
`AtlasGenesis.consolidate(validation_tasks)`. `AtlasGenesis.should_consolidate()`
is the trigger predicate. It returns `True` when at least
`consolidate_min_new` (default 8) episodes have been solved since the last
consolidation, so that consolidation is not run as busy work. The CLI
`learn` command and the benchmark harness consolidate after every training
round. There is no background thread or idle-time daemon in v0.1. Spec §16
asks for consolidation during idle time "only when beneficial":
`should_consolidate` provides the *when*, and the gate ensures that only
measurably beneficial changes are promoted.

What a consolidation costs:

- **Proposals.** Work proportional to the number of candidate templates
  times the corpus size, with at most `consolidation_corpus` programs.
- **Gate evaluations.** For each proposal, both the current and the
  candidate library solve every validation task, with recall, reuse and the
  ambiguity check disabled. Results are cached per
  (library version, task), so the current library is evaluated once per
  version. With *P* proposals and *V* validation tasks, a round costs at
  most about (P + 1) × V solves, plus the archive checks.
- **Revisits.** After a promotion, up to `revisit_limit` (12) never-solved
  tasks are retried at tier ≤ `revisit_max_tier` (1). That is at most
  `tiers[1]` candidates each (60,000 for `reference-12gb`), plus
  alternatives.

---

## 8. Zero external tokens

The v0.1 core contains no language model and makes no network calls. The
static safety test forbids `socket`, `urllib`, `http`, `requests`,
`subprocess`, `multiprocessing` and similar imports in the package.
Requests are parsed by the controlled-language parser, all reasoning
happens on ACR structures, and answers are rendered from operator glosses.
The CEI profile still reports `local_tokens = 0`, `external_tokens = 0` and
`external_cost_usd = 0.0`. These are structural zeros, reported so that any
future token-using component is measured with the same instrument.

---

## 9. Performance characteristics

This section is qualitative. For measured values (candidates and CPU seconds
per correct solution, anytime curves, peak memory) see
[`REPORT.md`](../experiments/results/REPORT.md).

1. **Throughput.** In CPython on the development machine, the enumerator
   evaluates on the order of 10⁵ candidates per CPU-second. In the failure
   example below, 60,001 candidates took 0.30 CPU-s. Throughput depends on
   the domain (grid values are larger), the operator mix and the machine.
2. **Growth with program size.** The number of distinct behaviours grows
   steeply with program size, and OE keeps it far below the number of
   syntactic programs. Effort is dominated by the size of the smallest
   solution. Abstractions reduce that size, which is the mechanism by which
   experience lowers effort.
3. **Ambiguity-check overhead.** Each searched solution costs at least
   2,000 extra candidates. In the first example below, the solution was
   found after 469 candidates and the total is 2,469 with the check. For
   very easy tasks the check dominates the effort. It buys the ambiguity
   detection and the query.
4. **Recall and reuse are cheap.** Each costs 1 candidate per check, but
   reuse may compile and run up to 200 stored programs.
5. **Memory** grows linearly with bank entries and is capped by
   `max_entries` (§4).
6. **Deadline granularity.** CPU time is checked between chunks of 100,000
   candidates, so a tier can overrun its deadline by up to one chunk.
7. **Consolidation is the expensive part of learning** (§7). Its cost is
   paid offline and is reported separately from test-time effort in the
   benchmarks.

---

## 10. Example session

These are real outputs of `python -m atlas_genesis --db :memory: …` (v0.1.0).
CPU seconds will differ on other machines; candidate counts will not.

```text
$ python -m atlas_genesis --db :memory: solve "[3, 1, 2] -> [3, 2, 1]; [5, 9, 1, 7] -> [9, 7, 5, 1]"
program     : (reverse (sort x0))
meaning     : the input sorted reversed
confidence  : 0.79
strategy    : search
effort      : 2470 candidates, 0.031 CPU-s, profile reference-12gb

$ python -m atlas_genesis --db :memory: solve "[1, 2] -> [2, 1]"
program     : (reverse x0)
meaning     : the input reversed
confidence  : 0.16
strategy    : search
ambiguity   : 10 different behaviours fit the examples. What is the output for [2, -3, -3, 0]?
effort      : 2088 candidates, 0.031 CPU-s, profile reference-12gb

$ python -m atlas_genesis --db :memory: --profile test solve "[3, 1, 2] -> [7, 7, 1]; [5, 9, 0, 7] -> [2]; [4, 4, 1] -> [9, 4]"
not solved  : No program consistent with all 3 examples was found (60001 candidates, programs up to size 5, profile test); stopped by candidate budget.
closest     : (tail (tail (range 3))) (1/3 examples)
effort      : 60001 candidates, 0.297 CPU-s, profile test
```

How to read them:

- The first two counts include 1 recall check and the alternatives budget
  (2,000 candidates).
- The second task has one example, so the engine finds 10 behaviourally
  different programs that fit it. It reports low confidence and asks for
  the output of the input on which they disagree most.
- The third task has no short consistent program. The engine spends the
  `test` profile's last tier (60,000 candidates) and reports that sizes up
  to 5 were enumerated completely. Its closest hypothesis explains 1 of
  3 examples and is labelled as such. The exit status is 1.
