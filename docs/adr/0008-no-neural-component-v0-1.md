# ADR-0008: No neural component in v0.1

**Status:** Accepted — 2026-12-14

## Context

The specification lists the system's own neural components as optional and
part of the roadmap, while requiring a CPU-first runtime, zero external tokens
in the core, and *measurable* evidence of cumulative learning, abstraction and
reduced effort.

Neural methods are an obvious candidate for several parts of the
architecture, and recent results are relevant:

- DreamCoder (PLDI 2021) pairs symbolic library learning with a neural
  *recognition model* that guides search towards likely library components.
- Small recursive reasoning networks have reported strong results on ARC-AGI
  with few parameters: the Tiny Recursive Model reports 7M parameters and 45 %
  on ARC-AGI-1 / 8 % on ARC-AGI-2 (as reported by its author); the
  Hierarchical Reasoning Model reports 27M parameters trained on about 1,000
  examples per benchmark. An independent analysis by the ARC Prize team found
  that HRM's hierarchical architecture had little impact and that its outer
  refinement loop drove most of the performance.
- Combining induction (program synthesis) and transduction (direct prediction
  by a neural network) has been shown to be complementary on ARC (Li et al.,
  ICLR 2025).

The question for v0.1 is not whether neural components are useful — they
clearly can be — but whether including one now would help answer the
prototype's research questions.

## Decision

v0.1 contains **no neural network**: no embeddings, no language model, no
learned search policy, nothing that needs a GPU or a training set. The only
learned numeric model is the 8-feature logistic **calibrator** in
`metacognition/calibration.py`, which estimates the probability that a
solution generalises and is updated online by SGD from feedback.

Reasons:

1. **Attribution.** The experiments ask whether symbolic library learning
   (compilation + gate) reduces effort. A learned guide would mix two sources
   of improvement and make the ablations ambiguous.
2. **Determinism.** The effort metric (candidates) is exact and reproducible
   only if the search is deterministic.
3. **Zero dependencies and CPU-first** ([ADR-0001](0001-python-stdlib-prototype.md),
   [ADR-0010](0010-cpu-first-profiles.md)).
4. **Interpretability.** Every answer is a readable program and every learned
   item a readable abstraction.

## Alternatives considered

| Alternative | Why it was deferred or rejected |
|---|---|
| Learned prior over operators conditioned on the task (DreamCoder-style recognition model) | The most promising first neural component; deferred so that the effect of library learning can first be measured on its own. |
| Small recursive reasoners (TRM/HRM-style) as a transductive solver | Trained per benchmark, answers are not programs, and training is not trivial on CPU; complementary rather than a replacement — a candidate for the "transduction" half of an induction + transduction system. |
| LLM-based program generation or test-time training | Requires GPUs and/or external tokens; incompatible with the zero-token core. Could become an optional, separately measured component, with its tokens counted by the CEI profile. |
| Neural embeddings for memory retrieval | Recall and reuse in v0.1 use exact signatures and type signatures; similarity-based retrieval is future work. |

## Consequences

**Positive:** clean ablations, exact effort accounting, zero dependencies,
fully inspectable behaviour.

**Negative**

- The search is uninformed apart from operator order (abstractions first, by
  usage). Programs with more than the profile's `max_cost` nodes (12–16 on
  the named profiles; an abstraction counts as one node) are unreachable, so
  longer base-library programs are reached only through learned
  abstractions — and in practice candidate budgets run out well before the
  size bound for most large programs.
- No perception of raw data (images, audio, free text); inputs must be ACR
  values.
- No fuzzy similarity between tasks.

**Risks:** results may understate what the architecture could do with
learned guidance; conversely, they establish a symbolic baseline against
which any future neural component must show its added value.

## Revisit when

- Search-effort profiles show that most candidates are spent choosing among
  operators that a learned prior could rank.
- A CPU-trainable guide model can be added behind a switch, so that every
  experiment can be run with and without it.
- The project starts evaluating on external benchmarks (ARC-AGI), where
  transduction is known to be complementary.
- A `neural/` subpackage is created ([ADR-0002](0002-single-package-layout.md)):
  heavy optional dependencies must stay out of the core import path.

## References

- Ellis, K. et al. (2021). *DreamCoder: Bootstrapping Inductive Program
  Synthesis with Wake-Sleep Library Learning.* PLDI 2021.
  DOI 10.1145/3453483.3454080.
- Jolicoeur-Martineau, A. (2025). *Less is More: Recursive Reasoning with
  Tiny Networks.* arXiv 2510.04871.
- Wang, G. et al. (2025). *Hierarchical Reasoning Model.* arXiv 2506.21734.
- ARC Prize (2025). *The Hidden Drivers of HRM's Performance on ARC-AGI.*
  ARC Prize blog, 15 August 2025.
- Li, W.-D. et al. (2025). *Combining Induction and Transduction for Abstract
  Reasoning.* ICLR 2025. arXiv 2411.02272.
- Chollet, F. (2019). *On the Measure of Intelligence.* arXiv 1911.01547.
