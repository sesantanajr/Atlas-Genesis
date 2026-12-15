# Continual Learning

The application can learn a procedure, remember a personal observation, re-rank results from a vote and change the weight of a route. See [Conversation](https://github.com/sesantanajr/Atlas-Genesis/wiki/Conversation), [personal memory](https://github.com/sesantanajr/Atlas-Genesis/wiki/Offline-Library) and [web research](https://github.com/sesantanajr/Atlas-Genesis/wiki/Research-and-Knowledge). This page describes the controlled procedural experiments behind the first of those abilities.

> Source: [`learning/curriculum.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/learning/curriculum.py), consolidation in [`core/atlas.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/core/atlas.py), harness in [`validation/benchmark.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/validation/benchmark.py) · Demo: [`examples/cumulative_learning.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/examples/cumulative_learning.py)

Atlas Genesis starts with a minimal set of innate operators and develops competence through experience. Learning never retrains anything: knowledge is **added** — as episodes, as reusable procedures and as compiled abstractions — and every addition to the library must pass the [evolution gate](https://github.com/sesantanajr/Atlas-Genesis/wiki/Cognitive-Evolution-and-Safety).

## The procedural curriculum

Tasks are generated from **hidden programs**: a random ACR program is sampled, run on random inputs, and only the input/output pairs are kept. The solver never sees the program (it is stored in the task's metadata for analysis only). Because programs are sampled fresh from a seed, answers cannot be memorised in advance.

| Domain | Inputs | Typical hidden programs |
|---|---|---|
| `list` | 4–7 integers in [−9, 9] | maps, filters, sorting, top-k, reductions |
| `string` | 5–9 characters from letters, digits and space | case changes, character filters, reversal, counting |
| `integer` | an integer from 1 to 12 | arithmetic chains; sums or maxima over `range` |
| `grid` | 2–4 × 2–4 cells with values 0–9 | flips, rotations, transposition, recolouring, mirroring |

Each task has 5 visible examples (3 in the few-shot experiment) and 5 hidden ones. Degenerate tasks are discarded: (near-)constant outputs, the identity function, mostly empty outputs, lists longer than 24 elements or integers beyond ±10,000.

**Structured vs. unstructured.** In the *structured* distribution, a fraction of stages (about one half, depending on the domain) are drawn from a fixed set of latent multi-step **motifs** — sort descending, top-k, select-and-transform, distinct-sorted, mirror; sum of f(x); rotations of grids. This models the hypothesis that the world has reusable structure. The *unstructured* control draws only primitive stages uniformly; abstraction learning was expected to help less there, and that expectation was measured rather than assumed. In v0.1 it did **not** help less: recurring short compositions of the primitive stages are structure too (H6, [Benchmarks and Results](https://github.com/sesantanajr/Atlas-Genesis/wiki/Benchmarks-and-Results)).

**Splits.** Training is organised in rounds of increasing difficulty (round 1: 1–2 stages; later rounds: 1–3 stages); validation and test tasks have 2–3 stages. Train, validation and test are generated from different seeds and are **disjoint at the level of hidden programs**: a program text used in one split is never reused in another.

## The learning loop

```mermaid
flowchart LR
    R["Training round"] --> S["Solve each task and record the episode"]
    S --> F["Feedback: correct on hidden examples?"]
    F --> C["Consolidate: propose, gate, promote or reject"]
    C --> A["Archive unused abstractions, gated"]
    A --> V["Revisit unsolved tasks with the new library"]
    V --> D["Deduplicate episodes"]
    D --> T["Retention test"]
    T --> N["Next round"]
```

1. **Solve.** Each training task is solved and stored as an episode.
2. **Feedback.** In the benchmarks, the correctness of each training solution on its hidden examples acts as an external teacher. It trains the confidence model, and solutions marked wrong are excluded from recall, reuse and compilation — an error is not allowed to become a habit.
3. **Consolidate.** Recurring structure in the validated solutions is compiled into candidate abstractions ([ACC](https://github.com/sesantanajr/Atlas-Genesis/wiki/Adaptive-Cognitive-Compilation)) and each candidate is validated by the gate on held-out validation tasks.
4. **Archive.** Abstractions unused for two rounds are proposed for archival, also through the gate.
5. **Revisit.** If anything was promoted, up to 12 never-solved tasks are retried with the new library at a capped budget; successes feed the next consolidation.
6. **Deduplicate** exact duplicate episodes.
7. **Test retention.** Earlier learned tasks are re-solved by reasoning alone (see below).

Outside the benchmarks, consolidation is an explicit phase that the host triggers — for example during idle time. `should_consolidate()` returns true only when at least 8 new solved episodes have accumulated since the last consolidation, so the system does no busy work just because it is idle.

## Learning channels

| Channel (specification §11) | v0.1 |
|---|---|
| Demonstration (examples) | yes — every task |
| Problem solving | yes |
| Feedback | yes — teacher, user (`feedback()`) or tests |
| Pattern discovery | yes — ACC |
| Error correction | yes — feedback flags; revisiting failures |
| Knowledge transfer | yes — polymorphic abstractions across domains |
| Hypothesis comparison | yes — ambiguity analysis |
| Observation, controlled experimentation | yes, in toy worlds — [World Model](https://github.com/sesantanajr/Atlas-Genesis/wiki/World-Model) |
| Reading, open-ended interaction, learning from simulation | no |

The specification's developmental curriculum (identity, relations, sequences, quantities, transformations, logic, causality, constraints, abstraction, composition, planning, language, complex problems) is covered in v0.1 for sequences, quantities, transformations, simple logic (predicates), abstraction and composition; causality and planning only in toy worlds; the rest not yet.

## Forgetting

The specification asks for mechanisms against catastrophic forgetting, including selective replay, consolidation, isolation of changes and retention tests. In v0.1:

- **By construction.** Knowledge is symbolic and additive. Innate operators are never removed; abstractions are added as new operators; archived abstractions remain resolvable, so every stored program keeps running. There are no shared weights whose update could interfere with old competences.
- **Isolation of changes.** Libraries are immutable objects; a candidate library is evaluated in a sandbox and replaces production only if promoted, as a new version that can be rolled back.
- **Selective replay.** The gate re-solves validation tasks for every change; revisiting replays past failures.
- **Retention tests — measured, not assumed.** After every round, `retention()` re-solves a sample of tasks learned earlier (the first 12 learned, by default) with recall and reuse **disabled**, and counts them only if the solution still generalises to their hidden examples.

"No interference by construction" does not mean "no forgetting in practice". Two effects can still degrade old competences, and both are monitored: archiving removes an abstraction from the search, and every new abstraction widens the search, which can make a task that does not use it more expensive and push it past its budget. The gate measures effort on the validation tasks, but not on every past task — which is exactly why retention is measured separately and reported per round.

## Limitations

- Training tasks come from a generator that shares the solver's operator set, so every hidden program is expressible — real problems give no such guarantee.
- Curricula are short (three rounds in the benchmarks); long-horizon behaviour (library saturation, bloat) is not yet characterised.
- There is no self-generated practice: the system does not yet create its own synthetic problems during consolidation.
