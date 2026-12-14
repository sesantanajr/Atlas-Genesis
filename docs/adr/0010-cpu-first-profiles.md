# ADR-0010: CPU-first resource profiles

**Status:** Accepted — 2026-12-14

## Context

The specification fixes a reference machine — x86-64 or ARM64, 6 vCPU,
12 GB RAM, SSD, Linux, **no GPU** — and asks for operating profiles for
machines with 2, 4, 8 and 16 GB of RAM. It also asks that computational
effort be measured honestly (CEI) and that the system spend computation in
proportion to need.

Two things must therefore be explicit and reproducible: **how much** the
engine may spend on one task on a given class of machine, and **how** spending
is measured.

The dominant view in machine learning is that general methods which exploit
more computation win in the long run (Sutton 2019), with performance
following smooth scaling laws in compute, data and parameters (Kaplan et al.
2020; Hoffmann et al. 2022). A CPU-first design does not contest that; it
studies a different regime: how much competence can be obtained per unit of
computation on commodity hardware, and whether accumulated knowledge lowers
the cost of future problems (in the spirit of measuring intelligence as
skill-acquisition efficiency, Chollet 2019).

## Decision

- Budgets are **named, frozen `ResourceProfile` objects** in
  `compute/profiles.py`. A profile is chosen explicitly (`--profile`, or
  `AtlasConfig.profile`); the default is `reference-12gb`. Hardware is not
  auto-detected.

| Profile | RAM class | vCPU | Cumulative candidate tiers | `max_cost` (nodes) | `max_entries` (bank) | `alt_budget_cap` | `consolidation_corpus` | CPU-s per task |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| `tiny-2gb` | 2 GB | 1 | 2,000 / 20,000 / 150,000 | 12 | 300,000 | 5,000 | 120 | 20 |
| `small-4gb` | 4 GB | 2 | 2,000 / 30,000 / 300,000 | 12 | 700,000 | 10,000 | 200 | 30 |
| `medium-8gb` | 8 GB | 4 | 3,000 / 50,000 / 500,000 | 14 | 1,500,000 | 20,000 | 300 | 45 |
| `reference-12gb` | 12 GB | 6 | 5,000 / 60,000 / 700,000 | 14 | 2,500,000 | 30,000 | 400 | 60 |
| `large-16gb` | 16 GB | 8 | 5,000 / 80,000 / 1,000,000 | 16 | 3,500,000 | 40,000 | 600 | 90 |
| `test` (CI) | 1 GB | 1 | 1,000 / 10,000 / 60,000 | 10 | 200,000 | 2,000 | 80 | 10 |

- **Tiers are cumulative and resumable.** The Elastic Cognitive Engine tries
  recall, then reuse, then search with the first tier's budget, and escalates
  to the next tier only if no solution was found, reusing the search state.
- **The policy caps every profile** ([ADR-0006](0006-empirical-evolution-gate.md)):
  tier budgets are clamped to `Policy.max_candidates_per_task` (5,000,000) and
  the CPU deadline per task is the smaller of the profile's value and
  `Policy.max_cpu_seconds_per_task` (300 s).
- **RAM is bounded through the candidate budget.** The enumerator's value
  bank is the dominant memory consumer. It never holds more entries than
  candidates evaluated, so the tiers bound the memory of a solve;
  `max_entries` is an additional hard cap that the shipped tiers do not reach.
  The memory cost of one entry is *measured*, not assumed, by
  `benchmarks/measure_memory.py` (results in
  `experiments/results/raw/memory.json` and in section 7 of the
  [experiment report](../../experiments/results/REPORT.md); discussed in
  [runtime.md](../runtime.md)). Design target: the worst case of one solve
  stays well below a quarter of the profile's RAM.
- **Measurement** (`compute/meter.py`): the primary effort metric is the
  number of **candidate programs evaluated** (deterministic, hardware
  independent); also recorded are CPU seconds (`time.process_time`), wall
  seconds, peak resident memory (POSIX `getrusage`; Windows
  `GetProcessMemoryInfo` via `ctypes`), optional traced memory
  (`tracemalloc`), storage bytes, and package energy where an Intel RAPL
  counter is readable. **A quantity that cannot be measured on the current
  platform is reported as `None`, never estimated.**
- `vcpus` and `workers` are descriptive in v0.1: the cognitive core is
  single-threaded, and only benchmark jobs run in parallel processes.

## Alternatives considered

| Alternative | Why it was rejected for v0.1 |
|---|---|
| Auto-detect hardware and scale budgets dynamically | Results would depend on the machine they ran on and become hard to reproduce or compare. A helper that *recommends* a profile could be added later. |
| Wall-clock budgets only | Non-deterministic; contention from other processes changes results. CPU seconds are kept as a safety deadline, candidates as the budget. |
| GPU acceleration | Outside the CPU-first requirement. |
| A single fixed budget for all machines | Either wastes large machines or fails on small ones; the specification asks for profiles. |

## Consequences

**Positive**

- Every experiment states its budget by name, and effort numbers are
  comparable across machines (candidates) and honest about the machine
  (CPU seconds and environment recorded with every run).
- Graceful degradation: smaller profiles solve fewer or smaller problems and
  say why ("stopped by candidate budget", "CPU-time limit", "memory (bank)
  limit", "search space exhausted").

**Negative**

- Profile values are hand-set engineering choices, not optimised.
- RAM is not enforced by the operating system; it is bounded indirectly
  (bank cap and sandbox value limits), and the cost per bank entry depends on
  the Python version.
- The CPU deadline is checked between chunks of 100,000 candidates, so it can
  be overrun by one chunk; the post-solution search for alternatives (at most
  `alt_budget_cap` candidates) and the recall/reuse checks come on top of the
  tier budgets.
- Energy is available only on Linux machines with a readable RAPL counter.

**Risks:** comparisons across profiles conflate budget and capability; reports
must always name the profile.

## Revisit when

- `benchmarks/measure_memory.py` shows the worst-case bank of a solve
  exceeding a quarter of RAM on any profile, or a native core changes the cost
  per entry.
- Parallel search is implemented (then `vcpus` becomes a binding parameter).
- Experiments on real deployments show that the tiers are systematically too
  small or too large for typical tasks (e.g. most solutions found in tier 0, or
  most CPU spent in failing last tiers).

## References

- Sutton, R. (2019). *The Bitter Lesson.* Essay, 13 March 2019.
- Kaplan, J. et al. (2020). *Scaling Laws for Neural Language Models.*
  arXiv 2001.08361.
- Hoffmann, J. et al. (2022). *Training Compute-Optimal Large Language
  Models.* arXiv 2203.15556 (published at NeurIPS 2022 as *An empirical
  analysis of compute-optimal large language model training*).
- Chollet, F. (2019). *On the Measure of Intelligence.* arXiv 1911.01547.
