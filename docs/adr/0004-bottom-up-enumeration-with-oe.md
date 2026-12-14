# ADR-0004: Bottom-up enumeration with observational equivalence

**Status:** Accepted — 2026-12-14

## Context

The deliberate-reasoning operator of the Elastic Cognitive Engine must turn
a handful of input/output examples into a program that reproduces them. For
the research questions of v0.1 it must also be:

- **complete within a bound** — if a consistent program of size ≤ *n* exists,
  the search finds one (so "not found" means something);
- **biased towards short programs** — an Occam prior that helps
  generalisation from few examples;
- **deterministic and measurable** — effort must be comparable across runs,
  machines and conditions;
- **anytime and resumable** — the engine escalates budgets in tiers and must
  not recompute work when it does;
- **library-aware** — a learned abstraction must make deep solutions shallow,
  which is the mechanism by which experience reduces future effort;
- **CPU-only and dependency-free** ([ADR-0001](0001-python-stdlib-prototype.md),
  [ADR-0010](0010-cpu-first-profiles.md)).

## Decision

Use **typed bottom-up enumeration by program size with observational
equivalence (OE)**, implemented in `reasoning/enumerator.py`:

1. **Cost** is the number of nodes; inputs, constants, function values and
   *learned abstractions* each cost 1.
2. **Level 1** holds task inputs, constants of the relevant types, nullary
   operators, and every unary operator as a function value, instantiated at
   the types relevant to the task.
3. **Level c** applies each operator of arity *k* to every split of `c − 1`
   into *k* argument sizes, every combination of argument types accepted by
   the operator's (cached) type match, and every combination of bank entries.
   A candidate is evaluated on **all examples at once**, producing a value
   vector; evaluation errors (`EvalError` or any exception) mean "this
   candidate does not exist".
4. **Observational equivalence.** For each key `(type, value vector)` only
   the first — hence smallest — program is kept in the bank. Function values
   are keyed by their outputs on fixed **probe inputs** per type
   (`probe_values`).
5. **Solutions** are programs whose type is the task's output type and whose
   value vector equals the target outputs. Alternative solutions are recorded
   even when observationally equivalent on the examples, which is what lets
   the engine detect ambiguity and ask a disambiguating question.
6. **Resumable generator.** `Enumerator.run(extra_candidates,
   stop_at_solution=True)` advances the search by a budget and can be called
   again; tiers of the Elastic Cognitive Engine reuse the same state.
7. **Effort metric.** `candidates` counts every program whose values were
   computed. It is deterministic for a given code version and task.
8. **Memory bound.** The bank holds at most `max_entries` entries (from the
   resource profile); reaching it stops the search with an explicit
   "memory (bank) limit" reason.
9. **Operator order.** The engine lists active abstractions first, most used
   first, then the base operators. Order affects which equivalent program is
   kept and the discovery order within a size level, not completeness with
   respect to the examples.

## Alternatives considered

| Alternative | Why it was not chosen for v0.1 |
|---|---|
| Top-down (grammar-directed) enumeration, best-first by a prior, as in DreamCoder | Most effective with a learned prior over operators, which v0.1 does not have ([ADR-0008](0008-no-neural-component-v0-1.md)); without concrete values for sub-terms it cannot prune observationally equivalent sub-programs. A natural direction once learned guidance exists. |
| Constraint- or SMT-based synthesis | Needs a solver dependency; list, character and grid semantics with higher-order operators are awkward to encode. |
| Version-space algebras (FlashFill, POPL 2011) | Extremely efficient for DSLs designed around them (string transformations), but DSL-specific; the ACR must cover several domains with one vocabulary. |
| Stochastic search (genetic programming, MCMC) | No completeness bound; effort is non-deterministic and hard to compare between conditions. |
| Neural or LLM program generation | Requires GPUs and/or external tokens; incompatible with the zero-token core ([ADR-0008](0008-no-neural-component-v0-1.md), [ADR-0009](0009-language-as-interface.md)). |

## Consequences

**Positive**

- Finds a smallest consistent program (in nodes) up to the size bound.
- Deterministic effort (`test_deterministic_effort`), resumable search
  (`test_resumable_search_reuses_state`).
- OE removes redundant candidates; a fixed-budget comparison with OE switched
  off is in `tests/test_reasoning.py` (`test_observational_equivalence_matters`)
  and in the ablation script `benchmarks/ablation_oe.py` (results in
  [REPORT.md](../../experiments/results/REPORT.md)).
- A learned abstraction directly shortens the programs that use it, which is
  measurable as fewer candidates.

**Negative**

- Effort grows exponentially with program size and with the number of
  operators: every new operator or abstraction widens the branching for all
  tasks.
- The bank keeps every retained value vector, so memory, not only CPU, bounds
  the reachable size ([ADR-0010](0010-cpu-first-profiles.md)).
- **OE on function values is approximate.** Two different functions that
  agree on the probe inputs are merged, so the search can miss a program whose
  correctness depends on where the merged functions differ. OE on first-order
  values is exact with respect to the examples.
- Banks depend on the examples and are not reused across tasks.
- The shortest consistent program can still be the wrong generalisation when
  examples underdetermine the task; the engine mitigates this with an
  alternatives budget, ambiguity detection and a disambiguating query, and the
  calibrator lowers confidence.

**Risks**

- Adding an operator to help one domain silently raises effort in all others;
  any such change must be followed by a re-run of the baseline condition.
- Abstraction-first ordering can in principle push a solution out of budget;
  the evolution gate measures this as a regression
  ([ADR-0006](0006-empirical-evolution-gate.md)).

## Revisit when

- Bank memory, not CPU, is the binding limit on the reference profile
  (consider storing values with back-pointers, or a native implementation).
- A learned prior over operators exists: evaluate a best-first or hybrid
  top-down/bottom-up search against this one at equal budgets.
- Misses caused by probe-based merging are observed: derive probes from the
  task's own values, or check merged functions on the task's actual elements.

## References

- Albarghouthi, A., Gulwani, S., Kincaid, Z. (2013). *Recursive Program
  Synthesis.* CAV 2013 (Escher; the observational-equivalence reduction of
  bottom-up search).
- Udupa, A. et al. (2013). *TRANSIT: Specifying Protocols with Concolic
  Snippets.* PLDI 2013 (enumeration with pruning of equivalent expressions).
- Gulwani, S. (2011). *Automating String Processing in Spreadsheets Using
  Input-Output Examples.* POPL 2011 (FlashFill).
- Gulwani, S., Polozov, O., Singh, R. (2017). *Program Synthesis.*
  Foundations and Trends in Programming Languages 4(1–2).
- Ellis, K. et al. (2021). *DreamCoder: Bootstrapping Inductive Program
  Synthesis with Wake-Sleep Library Learning.* PLDI 2021.
  DOI 10.1145/3453483.3454080.
