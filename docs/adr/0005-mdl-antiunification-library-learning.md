# ADR-0005: Library learning by anti-unification and MDL

**Status:** Accepted — 2026-12-14

## Context

Cumulative learning in Atlas Genesis means: validated solutions are compiled
into new operators (abstractions) that make future search shorter. For that
to be a scientific claim rather than a slogan, an abstraction must be

- **reusable structure**, not a memorised answer to one task;
- **typed**, so it can enter the typed search and, ideally, apply across
  domains;
- **executable** without an interpreter in the loop and without `eval`;
- **measured** — its reuse and its effect on effort must be observable.

Recent work is a warning that the last point cannot be assumed:
Berlot-Attwell et al. (2024) examined two LLM-based library-learning systems
and found that the functions in their learned libraries were very rarely
reused, attributing the observed gains mainly to other mechanisms. A library
learner therefore has to *measure* reuse, and the system must not credit
improvements to abstractions without evidence.

## Decision

Adaptive Cognitive Compilation (`compiler/abstraction.py`, orchestrated by
`AtlasGenesis.consolidate()` in `core/atlas.py`):

1. **Corpus.** The latest solution per task among episodes solved by search
   (not by recall or reuse) whose feedback is not negative, up to the
   profile's `consolidation_corpus` size (`Memory.corpus`).
2. **Candidate templates.** Every non-leaf sub-program becomes a template
   (task inputs are generalised into holes, so templates are closed), and so
   does the **anti-unification** — least general generalisation (Plotkin 1970;
   Reynolds 1970) — of every pair of sub-programs with the same head operator.
   Holes are renumbered canonically. A template is valid if it is not a leaf,
   has at most 3 holes and at least 2 non-hole nodes.
3. **MDL scoring** (Rissanen 1978). A shortlist (30) chosen by an
   approximate score is evaluated exactly by rewriting the whole corpus:

   `gain = Σ (size(p) − size(rewrite(p))) − weight × body_size(template)`

   where `body_size` counts the template's non-hole nodes and `weight` is
   `AtlasConfig.mdl_weight` (default 1.0). A template qualifies only if
   `gain ≥ min_gain` (default 1.0) **and** it is used by at least
   `min_tasks` **different tasks** (default 2).
4. **Greedy selection.** The best template is added, the corpus is rewritten
   with it, and the process repeats, up to `max_new_abstractions` (default 4)
   per consolidation.
5. **Polymorphic signatures.** The type of a template is the anti-unification
   of its type signatures at every use site, so a template used on `[int]` and
   on `[char]` gets the signature `[a] -> [a]`. Templates whose types cannot be
   inferred are dropped.
6. **Compilation.** `make_abstraction` compiles the template into a closure
   over the current library; the operator is named `abs_` + 6 hex digits of
   the body's content id; zero-arity templates become cached thunks.
7. **Hypotheses, not knowledge.** Proposals only enter the production library
   through the evolution gate ([ADR-0006](0006-empirical-evolution-gate.md)).
   Rejected templates are not re-tested for `retry_after_rounds` (default 2)
   consolidation rounds; abstractions with zero recorded uses are proposed for
   archival after `archive_after_rounds` (default 2) rounds, again through the
   gate. Uses are counted per abstraction node in the substrate and reported by
   `python -m atlas_genesis abstractions` and by the benchmark harness.

**Why `min_tasks ≥ 2`.** MDL alone happily compresses one long program into
one "abstraction" — that is memorisation with extra steps. Requiring reuse by
at least two distinct tasks operationalises the difference between
abstraction and memorisation. The ablation condition `atlas_single_task`
(`min_tasks = 1`) in `validation/benchmark.py` measures what the rule is
worth instead of assuming it.

## Alternatives considered

| Alternative | Why it was not chosen for v0.1 |
|---|---|
| DreamCoder's wake–sleep library learning (PLDI 2021) | The direct inspiration (compress solutions into a library to speed up future search). Its Bayesian objective, refactoring machinery and neural recognition model are more principled and more powerful, but heavier; v0.1 keeps the compression idea and replaces the probabilistic objective with MDL plus an empirical gate. |
| Stitch — top-down synthesis of abstractions (POPL 2023) | Much faster compression for large corpora and supports abstractions with lambda binders. Our corpora (at most a few hundred programs per consolidation) are small enough for pairwise anti-unification, and ACR has no binders ([ADR-0003](0003-acr-typed-combinators.md)). The natural upgrade if corpora grow. |
| babble — anti-unification over e-graphs (POPL 2023), using equality saturation (egg, POPL 2021) | Finds abstractions modulo equational theories, i.e. across syntactically different but equivalent programs. Requires e-graph machinery and rewrite rules; deferred. |
| LLM-assisted library learning (e.g. LILO, ICLR 2024) | Uses language-model calls; violates the zero-external-token core. |
| Store whole solutions only, never abstract | This is the `memory_only` comparison condition, not the architecture. |
| Accept proposals on MDL gain alone | This is the `atlas_ungated` ablation; MDL gain is measured on the training corpus, not on future tasks. |

## Consequences

**Positive**

- Abstractions are interpretable s-expressions with English glosses, typed,
  often polymorphic, and traceable to the tasks they came from
  (`derived_from` edges in the substrate).
- Deterministic: the same corpus yields the same proposals.
- Reuse is a recorded quantity, not an assumption.

**Negative**

- Greedy and pairwise: abstractions that only pay off jointly can be missed;
  pairwise anti-unification is quadratic within each head group (bounded by a
  group cap of 120 and by the corpus size).
- Templates are first-order bodies with at most 3 holes.
- Thresholds (`mdl_weight`, `min_gain`, `min_tasks`, `max_new_abstractions`)
  are hand-set.
- MDL gain is computed on past solutions; whether an abstraction helps future
  tasks is a separate, empirical question answered by the gate.

**Risks**

- Abstractions can overfit the curriculum's latent motifs. The control
  experiment (`structured=False` task distribution) exists to measure how
  much of the benefit depends on that structure.
- A growing library widens the search for tasks that do not need it; archival
  and the gate's regression check are the counter-measures.

## Revisit when

- Consolidation corpora grow to thousands of programs (adopt Stitch-style
  top-down compression).
- ACR gains binders (abstractions over function bodies become possible).
- Measured reuse shows that most promoted abstractions stay unused across
  rounds, or that the `atlas_single_task` ablation performs as well as the
  full system on held-out tasks.
- Equational rewriting is added to the representation (babble-style
  abstraction modulo equivalences).

## References

- Plotkin, G. D. (1970). *A note on inductive generalization.* Machine
  Intelligence 5.
- Reynolds, J. C. (1970). *Transformational systems and the algebraic
  structure of atomic formulas.* Machine Intelligence 5.
- Rissanen, J. (1978). *Modeling by shortest data description.* Automatica
  14(5).
- Grünwald, P. D. (2007). *The Minimum Description Length Principle.* MIT
  Press.
- Ellis, K. et al. (2021). *DreamCoder: Bootstrapping Inductive Program
  Synthesis with Wake-Sleep Library Learning.* PLDI 2021.
  DOI 10.1145/3453483.3454080.
- Bowers, M. et al. (2023). *Top-Down Synthesis for Library Learning.*
  Proc. ACM Program. Lang. 7 (POPL 2023) (Stitch).
- Cao, D. et al. (2023). *babble: Learning Better Abstractions with E-Graphs
  and Anti-unification.* POPL 2023.
- Willsey, M. et al. (2021). *egg: Fast and Extensible Equality Saturation.*
  POPL 2021.
- Grand, G. et al. (2024). *LILO: Learning Interpretable Libraries by
  Compressing and Documenting Code.* ICLR 2024. arXiv 2310.19791.
- Berlot-Attwell, I. et al. (2024). *Library Learning Doesn't: The Curious
  Case of the Single-Use "Library".* arXiv 2410.20274.
