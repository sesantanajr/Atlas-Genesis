# Elastic Cognitive Engine (ECE)

> Source: [`reasoning/engine.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/reasoning/engine.py), [`reasoning/enumerator.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/reasoning/enumerator.py) · Budgets: [CPU-First Runtime](https://github.com/sesantanajr/Atlas-Genesis/wiki/CPU-First-Runtime)

The ECE decides how much computation a problem deserves and spends it. Simple or familiar problems take short paths; novel or ambiguous ones receive more search, in escalating tiers. Its strategies are operations of one intelligence — they share the same library, memory, representation and confidence model — not separate agents.

```mermaid
flowchart TD
    T["Task: input and output examples"] --> R{"1. Recall: identical task solved before?"}
    R -->|stored program still fits| OK["Solved"]
    R -->|no| U{"2. Reuse: a known procedure of the same type fits?"}
    U -->|yes| OK
    U -->|no| S["3. Search: typed enumeration within the current tier"]
    S -->|found| A["Ambiguity check: bounded search for alternatives"]
    S -->|not found| E{"Escalate? next tier, time and memory left"}
    E -->|yes, resume without recomputing| S
    E -->|no| L["Explicit limitation and closest hypothesis"]
    A --> OK
    OK --> C["Calibrated confidence, plus a query if ambiguous"]
```

## 1. Recall

Exact episodic recall. A task's *signature* is a SHA-1 hash over its input and output types and its sorted examples. If memory holds a solved episode with the same signature and no negative feedback, the stored program is **re-verified** on the examples and returned. Cost: 1 candidate.

## 2. Reuse

Analogy by application: programs that solved earlier tasks with the same *type signature* (for example `([int]) -> [int]`) are tried, most frequently used first, up to 200, at 1 candidate each. This is a structural, not semantic, form of analogy — it finds procedures that happen to fit, without understanding why.

A procedure that fits a few examples may fit them by accident. By default (`verify_reuse=False`) the engine accepts it without looking for competing hypotheses, which keeps reuse cheap; the benchmark report measures how often that shortcut is wrong. With `verify_reuse=True` the engine also searches up to 2,000 candidates for other programs that fit and runs the ambiguity analysis below over all of them. The [World Model](https://github.com/sesantanajr/Atlas-Genesis/wiki/World-Model) always verifies reuse, because a wrong action model silently corrupts every plan built on it.

## 3. Search: typed bottom-up enumeration

The enumerator builds programs in order of increasing size, from leaves (inputs, constants, function values) upwards, up to the profile's maximum program size. For each size it combines smaller programs with every operator whose signature unifies with their types. Learned abstractions are tried first (most used first), then the innate operators. Each candidate is evaluated on all examples at once; its vector of outputs is its observable identity.

- **Observational equivalence (OE).** Two programs that produce identical outputs on every example are interchangeable for the rest of the search, so only the first — the smallest — is kept. Function values are compared by their outputs on fixed probe inputs (for integers: −3, −1, 0, 1, 2, 3, 4, 7, 10, 25). OE is a classic pruning technique of enumerative synthesis (see [Research Foundations](https://github.com/sesantanajr/Atlas-Genesis/wiki/Research-Foundations)); its effect is measured by an ablation.
- **Hardware-independent effort.** `candidates` counts every program whose values were computed, plus one per recall or reuse attempt. It is deterministic — as long as the CPU deadline does not cut a search short — so effort can be compared across machines; CPU time is measured separately.
- **Elastic tiers.** The profile's `tiers` are cumulative candidate budgets — on the reference profile 5,000, then 60,000, then 700,000.
- **Resumable state.** The enumerator is a generator. Escalating to the next tier resumes exactly where the previous one stopped; nothing is recomputed.
- **Best partial hypothesis.** While no solution exists, the enumerator tracks the output-typed program that matches the most examples.

### When does escalation stop?

| Stop reason | Rule |
|---|---|
| Solution found | first program consistent with every example |
| CPU deadline | `min(profile.cpu_seconds_per_task, policy.max_cpu_seconds_per_task)` — 60 s on the reference profile, never more than the policy's 300 s; checked between chunks of 100,000 candidates |
| Space exhausted | every program up to the maximum size has been enumerated |
| Memory limit | the value bank reached the profile's `max_entries` |
| Low expected benefit | the strategy monitor's estimated success probability for the next tier is below `min_escalation_probability` (default 0: always escalate) |
| Candidate budget | the last tier is spent; every tier is also clamped by the policy cap of 5,000,000 candidates per task |

## Ambiguity and the disambiguating query

Few examples rarely determine a unique function. After the first solution, the engine spends a small extra budget — `min(alt_budget_cap, max(2,000, candidates ÷ 4))` — continuing the search past solutions. Up to 12 programs consistent with the examples are then run on up to 40 probe inputs. If they disagree, the task is ambiguous: the number of distinct **behaviours** lowers the calibrated confidence, and the engine proposes a **query** — the probe input on which the hypotheses disagree the most — whose answer would discriminate between them.

Observed with [`examples/quickstart.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/examples/quickstart.py) (small-4gb profile): from the single example `[1, 2] -> [2, 1]`, the first answer was `(reverse x0)`, but the alternatives examined — among them `(take 2 (reverse x0))`, `(init (cons 2 x0))`, `(filter &is_pos (reverse x0))` and the constant `(init (reverse (range 3)))` — showed ten distinct behaviours. The engine reported confidence 0.16 and asked for the output on `[2, -3, -3, 0]`.

## Honest failure

When no program is found, the result is `solved = False` with:

- a `limitation` message — *"No program consistent with all N examples was found (C candidates, programs up to size S, profile P); stopped by <reason>."*;
- a `partial` hypothesis: the closest program and how many examples it explains.

An unverified program is never returned as a solution, and confidence is never silently lowered to paper over a failure.

## The result

| Field | Meaning |
|---|---|
| `solved`, `program`, `program_text` | outcome and ACR program |
| `strategy` | `recall`, `reuse`, `search` or `none` |
| `candidates`, `cpu_s`, `wall_s` | effort |
| `tier`, `max_cost_reached` | how far the search escalated |
| `confidence`, `features` | calibrated probability of being correct on unseen inputs, and its inputs |
| `alternatives`, `behaviours`, `query` | ambiguity analysis |
| `partial`, `limitation` | closest hypothesis and the reason for failure |
| `abstractions_used`, `library_version` | which learned knowledge was involved |

## Specification strategies and what v0.1 implements

| Strategy (specification §8) | v0.1 realisation |
|---|---|
| Direct retrieval | recall |
| Analogy | reuse by type signature (structural only) |
| Induction, composition, program synthesis | typed enumerative search |
| Hypothesis revision | ambiguity analysis and query; revisiting failures after learning |
| Experimentation | active experiments in the [world model](https://github.com/sesantanajr/Atlas-Genesis/wiki/World-Model) |
| Planning, simulation | breadth-first search over predicted states in the world model |
| Deduction, abduction, probabilistic inference, learned heuristic search | not implemented as distinct operations in v0.1 |

| Monitored quantity (§8) | v0.1 signal |
|---|---|
| Confidence | calibrated probability ([Metacognition](https://github.com/sesantanajr/Atlas-Genesis/wiki/Metacognition)) |
| Residual uncertainty | number of behaviours; query |
| Computational progress | candidates, maximum size reached, tier |
| Marginal cost of continuing | tier budgets |
| Expected benefit of more computation | per-domain, per-tier success statistics |
| Time and memory limits | CPU deadline; value-bank cap |
| Risk of error | confidence; partial-match report |

## Known limitations

- The search is blind enumeration with pruning: there is no learned guidance about *which* operators to try first beyond usage counts.
- Cost grows exponentially with program size; profiles cap the size at 10–16 nodes.
- The examples are the only specification, and they must all be right: a single wrong example makes the intended program inconsistent (no noise tolerance).
- The CPU deadline is checked between chunks, so a task may overshoot it by the time of one chunk.
- Recall solutions skip the ambiguity analysis, and so do reuse solutions unless `verify_reuse` is on. Found while writing the world-model tests: an instance with prior experience reused a stored procedure that fitted a single observation and learned a wrong action model with confidence 0.85, without running an experiment. The world model now verifies reuse; the general default is unchanged and its cost is measured in the benchmark report.
