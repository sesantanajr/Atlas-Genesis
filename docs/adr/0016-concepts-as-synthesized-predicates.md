# ADR-0016: Concepts as synthesised predicates promoted through the gate; hypervectors as an auxiliary representation

**Status:** Proposed — 2026-12-15

## Context

**What v5.0 asks for.** v5.0 §7 asks for a *concept genesis* engine:

- concepts formed from examples, refined, split, merged and related;
- each concept with evidence, a confidence and a history.

The v4.0 specification, and the parts of v5.0 that inherit from it, rest on hyperdimensional computing for meaning. Three of its premises were open:

- hypervectors represent meaning;
- a typo keeps more than 82 % similarity;
- processing bytes without tokenisation is cheap.

**What v0.3 already had.** Procedural abstractions, learned by anti-unification and MDL, that enter the library only through the empirical gate ([ADR-0005](0005-mdl-antiunification-library-learning.md), [ADR-0006](0006-empirical-evolution-gate.md)). It had no concepts as categories.

**What Phase 0 measured.** H11–H14 and H17 ([report](../../experiments/phase0-v5/REPORT.md)).

## Decision

Proposed:

1. **A concept is a typed ACR predicate synthesised from labelled examples** ([concepts/formation.py](../../atlas_genesis/concepts/formation.py)).
   - The existing enumerator returns the smallest program consistent with the positives and the negatives.
   - A concept moves between three states: *hypothesis*, *validated* and *contradicted*.
   - It becomes *validated* only on at least 10 held-out labelled values, with no error and no undefined result.
   - Every concept keeps its revisions and its evidence.
2. **Questions by committee.**
   - The committee is the set of consistent programs the search keeps.
   - Atlas asks about the value on which they disagree most.
   - It stops asking when they agree on every candidate value.
3. **Refinement by counterexample.** A wrong prediction is added as a new example, and the concept is synthesised again.
4. **Promotion through the gate.**
   - Only a validated concept is offered to the library, as an `add_abstraction` proposal with usage tasks.
   - The evolution gate decides, as for any other abstraction.
   - A promoted concept is an operator that new tasks can use.
5. **A concept is a computed predicate in the knowledge base.** Explanations name it, with its revision and its status. Answers that come from a learned concept are never shown as stated facts.
6. **Hypervectors are auxiliary** ([representation/hdc.py](../../atlas_genesis/representation/hdc.py)).
   - They serve as a baseline, and as a candidate for typo-tolerant lookup.
   - Their similarity is never taken as evidence of meaning.
   - The reasoner and the solve path do not use them.

## Evidence (Phase 0, first run)

- **H11, supported.**
  - From 4 + 4 examples, held-out accuracy was 0.921 over 17 expressible concepts and 3 seeds.
  - The HDC prototype scored 0.553 and 1-NN scored 0.592, with paired 95 % intervals that exclude 0.
  - Accuracy was 0.672 from 2 + 2 examples and 1.000 from 8 + 8.
- **H12, supported.** After 4 queries, QBC beat random questions by +6.6 pp [+1.5, +11.8], and it asked only 2.04 labels on average.
- **H17, not supported.**
  - *palindrome* and *no_repeats* reached 98 % of new tasks after promotion, against 0 % before.
  - *sorted_chars* reached 65 %. In one of three runs, its 4 + 4 examples gave a wrong rule. Validation contradicted it and the gate refused it, so that run solved nothing.
  - An exploratory follow-up, not pre-registered, refined that run with one counterexample; it then reached 98 %.
- **H13, premises tested.**
  - (a), not supported. One typo leaves a Hamming similarity of 0.667–0.781 under trigrams, below 0.82 at every word length.
  - (b), supported. Similarity is *inversely* related to sameness of meaning on the word pairs tested (AUC 0.012).
- **H14.**
  - (a) Byte-level encoding costs 1,140 × whitespace splitting.
  - (b), exploratory. HDC lookup found the right word 85.6 % of the time, against 94.3 % for difflib, and was about 9× faster at p95 (4.55 ms against 41.73 ms).

## Alternatives considered

| Alternative | Why it was not chosen |
|---|---|
| Hypervector prototypes as the concept representation | 0.553 accuracy from 4 + 4 examples on these concepts, barely above chance. Similarity follows spelling, not the concept. |
| Nearest-neighbour exemplar models | 0.592 accuracy, and no definition to explain or reuse. |
| A neural classifier | Excluded by [ADR-0008](0008-no-neural-component-v0-1.md). It would also need far more than 8 examples. |
| Inductive logic programming (FOIL, Progol, Popper) for relational concepts | Deferred. Relational concepts over knowledge-base facts come next. `ConceptLearner.relation` exists but was not measured. |
| A posterior over programs (Bayesian program induction) | Deferred. It would give a calibrated confidence, which v5.0 §16 asks for, at a higher cost. Today a concept's confidence is not calibrated. |

## Consequences

**Positive**

- A concept is executable, explainable and reusable. The same object answers "is *x* a palindrome?" in the knowledge base and solves "keep the palindromes" as a skill.
- Failure is visible. A wrong rule is contradicted by validation and refused by the gate, as in H17's one failed run. It does not quietly enter the library.

**Negative**

- **Expressibility.** A concept must be expressible in the ACR. 3 of the 20 concepts were not:
  - primality and digit-sum parity have no ACR definition;
  - perfect squares fail above 64, where `range` is capped by the sandbox.
- **Few examples.** With them, the simplicity prior can pick a wrong rule: 0.672 accuracy from 2 + 2 examples.
- **Uncalibrated confidence.** A concept's confidence is not calibrated.
- **Ambiguous tasks.** The visible examples of a task can underdetermine it. In 3 of the 160 tasks solved after a successful promotion, `(halve (length x0))` matched the visible examples but not the hidden ones.
- **No splitting or merging** of concepts.

**Risks**

- **Concept poisoning.** Mislabelled examples produce a wrong concept. Validation needs labels that are independent of the ones it was trained on, and the gate's usage tasks reuse the validation values.
- **A promoted concept is a library operator.** A wrong one that passes validation, for example on an unrepresentative sample, changes every later search that uses it. Rollback through library versions is the remedy ([ADR-0006](0006-empirical-evolution-gate.md)).

## Revisit when

- A blind concept suite, with concepts chosen by other people, scores below 0.80 from 4 + 4 examples.
- Calibrated confidence becomes a requirement (Phase 11).
- Relational concepts over knowledge-base facts are needed.
- The sandbox limits (`MAX_RANGE`) block concepts users ask for.

## References

- Goodman, N. D., Tenenbaum, J. B., Feldman, J., & Griffiths, T. L. (2008). A rational analysis of rule-based concept learning. *Cognitive Science*, 32(1), 108–154.
- Kanerva, P. (2009). Hyperdimensional computing: An introduction to computing in distributed representation with high-dimensional random vectors. *Cognitive Computation*, 1(2), 139–159.
- Kleyko, D., Rachkovskij, D. A., Osipov, E., & Rahimi, A. (2022). A survey on hyperdimensional computing aka vector symbolic architectures, Part I: Models and data transformations. *ACM Computing Surveys*, 55(6), Article 130.
- Lake, B. M., Salakhutdinov, R., & Tenenbaum, J. B. (2015). Human-level concept learning through probabilistic program induction. *Science*, 350(6266), 1332–1338.
- Mitchell, T. M. (1982). Generalization as search. *Artificial Intelligence*, 18(2), 203–226.
- Piantadosi, S. T., Tenenbaum, J. B., & Goodman, N. D. (2016). The logical primitives of thought: Empirical foundations for compositional cognitive models. *Psychological Review*, 123(4), 392–424.
- Settles, B. (2009). *Active Learning Literature Survey* (Technical Report 1648). University of Wisconsin–Madison.
- Seung, H. S., Opper, M., & Sompolinsky, H. (1992). Query by committee. *Proceedings of COLT 1992*, 287–294.
- The wider literature is in the [Phase 0 review](../../research/v5-phase0/review.md), §4–§6.
