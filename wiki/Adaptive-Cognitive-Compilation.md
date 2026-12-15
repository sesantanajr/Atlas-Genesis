# Adaptive Cognitive Compilation (ACC)

> Source: [`compiler/abstraction.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/compiler/abstraction.py), [`compiler/library.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/compiler/library.py), consolidation in [`core/atlas.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/core/atlas.py)

ACC is the project's central hypothesis made executable: **accumulated, validated experience can be turned into new operations that reduce the effort needed to solve future — including new kinds of — problems.** It is not a static library of skills: abstractions are discovered from the system's own solutions, scored, type-checked, compiled, validated empirically and then reused. Whether it works is measured on unseen tasks, never assumed.

## The cognitive flow, as implemented

| # | Step (specification §9) | v0.1 implementation |
|---|---|---|
| 1 | Identify the problem | a `Task` built from examples |
| 2 | Build an internal representation | ACR values and inferred types |
| 3 | Retrieve relevant concepts | recall, reuse, abstractions ordered by usage |
| 4 | Propose hypotheses | typed enumeration |
| 5 | Find candidate solutions | programs consistent with every example |
| 6 | Validate the solutions | examples, plus hidden examples / teacher feedback when available |
| 7 | Identify reusable patterns | candidate templates from sub-programs and pairwise anti-unification |
| 8 | Extract abstractions | greedy Minimum Description Length compression with a multi-task requirement |
| 9 | Compile into executable operations | closure compilation into an `Operator` |
| 10 | Test generalisation | evolution gate on held-out validation tasks |
| 11 | Incorporate approved competences | a new, versioned library |
| 12 | Reuse in future problems | abstractions are searched first and cost one node |

## Step by step

### 1. The corpus

The latest validated solution of each task, taken only from `search` episodes (recalled or reused solutions contain no new structure) and excluding anything that received negative feedback — up to `consolidation_corpus` programs (400 on the reference profile).

### 2. Candidate templates

- Every non-leaf sub-program becomes a template by turning task inputs into holes (`x0` → `?0`).
- Sub-programs with the same head operator and arity are **anti-unified** pairwise: the least general generalisation of Plotkin (1970) and Reynolds (1970) keeps what the two terms share and replaces each differing pair of sub-terms with a hole (the same pair always maps to the same hole). For example, `(take 2 (reverse (sort x0)))` and `(take 3 (reverse (sort x0)))` generalise to `(take ?0 (reverse (sort ?1)))`.
- A template is admissible if it has at most 3 holes and at least 2 non-hole nodes.

### 3. MDL scoring

```
gain(T) = Σ over corpus programs p of [ size(p) − size(rewrite(p, T)) ]  −  w · body_size(T)
```

`rewrite` replaces every outermost, non-overlapping instance of `T` with a call to the new operator; `body_size` counts the template's non-hole nodes — the price of storing the new operator; `w` is `mdl_weight` (default 1.0). A template is accepted only if

- `gain ≥ min_gain` (default 1.0), **and**
- it is used by at least `min_tasks` **distinct tasks** (default 2).

The second condition operationalises the difference between **abstraction** (reusable structure) and **memorisation** (a single stored answer). The `atlas_single_task` ablation (`min_tasks = 1`) measures what happens without it.

The search for the best template is greedy: a fast approximate score ranks all candidates, the top 30 are re-scored exactly by rewriting the whole corpus, the best is added, the corpus is rewritten with it, and the loop repeats — at most `max_new_abstractions` (default 4) times per consolidation. Because the corpus is rewritten after each choice, later abstractions can be built on earlier ones, so the library can become hierarchical.

### 4. Polymorphic type inference

For every place where the template occurs, the compiler infers the types of the sub-programs bound to its holes and of its result, under that task's input types — an *occurrence signature*. All occurrence signatures are then **anti-unified as types**, giving the most specific signature that covers every use. The body must type-check under that generalised signature, and parameters of function type are only allowed in explicit function positions. This is why an abstraction learned from integer lists and strings comes out as `[a] -> [a]` and later applies to grids.

### 5. Compilation

`make_abstraction` compiles the template body into a closure (no interpretation overhead per node, no `eval`) and wraps it as an `Operator` of kind `abstraction`, named `abs_` + 6 hexadecimal digits of its content identifier. A parameterless abstraction becomes a cached lazy constant. To the search engine it is indistinguishable from an innate operator, at cost 1.

### 6. Validation, versioning and negative evidence

Proposals are hypotheses. Each one enters the production library only through the [evolution gate](https://github.com/sesantanajr/Atlas-Genesis/wiki/Cognitive-Evolution-and-Safety): no regressions on held-out validation tasks and a measurable benefit (more tasks correct, or at least 5 % fewer candidates). In addition:

- a rejected template is remembered and not re-tested for `retry_after_rounds` (2) consolidation rounds — new experience may change the verdict later;
- a proposal that depends on a rejected abstraction is rejected;
- an abstraction that has gone unused for `archive_after_rounds` (2) rounds is proposed for **archival**, which also goes through the gate; archived abstractions stay resolvable, so programs that use them keep working, but the search no longer tries them;
- after a promotion, up to 12 previously unsolved tasks are **revisited** with the new library at a capped budget (the first two tiers), and new solutions feed the next consolidation.

## Worked example 1 — "sort descending", one abstraction for numbers and text

Corpus (from the unit test `test_discovers_shared_structure_with_polymorphic_type`):

| Task | Program | Input type |
|---|---|---|
| t0 | `(reverse (sort x0))` | `[int]` |
| t1 | `(take 2 (reverse (sort x0)))` | `[int]` |
| t2 | `(reverse (sort (map &upper x0)))` | `[char]` |
| t3 | `(length (reverse (sort x0)))` | `[char]` |

The template `(reverse (sort ?0))` shrinks each of the four programs by one node when it is rewritten (two nodes become one call), saving 4 nodes; its body has 2 non-hole nodes, so **gain = 4 − 2 = 2.0**, and it is used by 4 distinct tasks. Its use-site signatures, `[int] -> [int]` and `[char] -> [char]`, anti-unify to **`[a] -> [a]`**: one operator for numbers and text. A larger template such as `(take 2 (reverse (sort ?0)))` is used by a single task and fails the multi-task requirement.

Effect on search: with this abstraction available, the task "the two largest squares" (`[3, 1, 2] -> [9, 4]`, …) is solved with **less than a third** of the candidates the innate library needs (`test_abstraction_reduces_search_effort`). In [`examples/quickstart.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/examples/quickstart.py), the innate library does not solve that request within the small-4gb budget and reports the limitation instead.

## Worked example 2 — a mirror that crosses domains

The template `(append ?0 (reverse ?0))` — "x followed by its reverse", a mirror or palindrome — recurs in list and string experience; its signature is `[a] -> [a]`. Because a unary abstraction is an operator, it can also be passed as a function value. The grid task "mirror every row":

```
[[1, 2], [3, 4]]  ->  [[1, 2, 2, 1], [3, 4, 4, 3]]
```

becomes the 3-node program `(map &abs_… x0)`. With the innate library alone, the shortest route is a 7-node detour through transposition:

```
(transpose (append (transpose x0) (reverse (transpose x0))))
```

In `test_abstraction_transfers_to_another_domain`, the enumerator with the abstraction solves the task within 20,000 candidates, while the innate library needs more than ten times as many. This is the mechanism the cross-domain transfer experiment measures at scale.

### What the gate actually decided in practice

The v0.1 benchmark run used the reference profile and 3 seeds. For `atlas_full`,
the gate evaluated 31 proposals: it promoted 16 and rejected 15. Every rejection
was for lack of a measurable benefit; no proposal caused a regression.

Its decisions vary between seeds, because 24 validation tasks are a small sample:

- `(reverse (sort ?0))` was promoted in seeds 11 and 23 and rejected in seed 7
  (effort ratio 1.008).
- `(transpose (reverse ?0))` was promoted in seed 11 and rejected twice in seed
  23.

Without the gate, every proposal was promoted (31 in total, along a different
trajectory). On unseen tasks the two conditions could not be told apart, and the
gate's sandboxed evaluations cost 46.6 M candidates, 58 % of all effort.

An earlier tuning run (small-4gb profile, seed 7) had shown the same pattern:
proposals that look useful in isolation, such as `(reverse (sort ?0))` and
`(take 2 ?0)`, were rejected for lack of a measurable benefit on held-out tasks.

The lists for every seed are in the
[results report](https://github.com/sesantanajr/Atlas-Genesis/blob/main/experiments/results/REPORT.md).

## What ACC does not do yet

- **No equality saturation (e-graphs).** Candidates are syntactic; two solutions that are equal in meaning but different in form are not unified.
- **No algebraic simplification or invariant discovery.**
- **No learned search guidance.** Abstractions change the search *space*; beyond usage counts, they do not change the search *order*.
- **No library refactoring.** Existing abstractions are never rewritten in terms of newer ones.
- **Greedy MDL.** The chosen set depends on the composition of the corpus and is not globally optimal.

Closest prior art: DreamCoder, Stitch and babble for library learning; ACT-R knowledge compilation and Soar chunking for "compiling" experience into faster procedures. See [Research Foundations](https://github.com/sesantanajr/Atlas-Genesis/wiki/Research-Foundations).
