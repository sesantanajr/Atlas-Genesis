# Research Foundations

> Full texts in the repository: [literature review](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/literature-review.md) (with complete references) and [prior-art matrix](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/prior-art-matrix.md). This page summarises them; full bibliographic entries are there. No reference is invented: the entries were checked against publisher, arXiv or DBLP records (December 2026), and a work whose details could not be confirmed is described only as far as it was verified.

Atlas Genesis copies no architecture wholesale. Its mechanisms are, almost without exception, **existing ideas**, adapted and integrated. The prior-art matrix classifies every component as **A** (existing, used as-is), **B** (adaptation: the modification is ours, the idea is not) or **C** (candidate contribution: not found in the literature reviewed — which was not exhaustive — and therefore *not* a claim of novelty).

## Where each v0.1 mechanism comes from

| Mechanism in Atlas Genesis | Closest prior art | Relationship |
|---|---|---|
| Library learning by compressing solutions into reusable functions | DreamCoder (Ellis et al., PLDI 2021); Stitch (Bowers et al., POPL 2023); babble (Cao et al., POPL 2023); LILO (Grand et al., ICLR 2024) | adapted: same goal; Atlas uses greedy MDL over anti-unified templates, no neural recognition model, and adds an empirical zero-regression gate |
| Anti-unification (least general generalisation) | Plotkin (1970); Reynolds (1970), both in *Machine Intelligence 5* | adopted |
| Minimum Description Length | Rissanen (1978); Grünwald, *The Minimum Description Length Principle* (2007) | adopted in a simple two-part form (corpus size + operator size) |
| Enumerative synthesis from examples with observational-equivalence pruning | FlashFill (Gulwani, POPL 2011); Escher (Albarghouthi, Gulwani & Kincaid, CAV 2013); TRANSIT (Udupa et al., PLDI 2013); survey by Gulwani, Polozov & Singh (2017) | adopted |
| "Cognitive compilation" of experience into faster procedures | ACT-R knowledge and production compilation (Anderson, 1982; Taatgen & Anderson, 2002); Soar chunking (Laird, Rosenbloom & Newell, 1986) | existing concept; Atlas compiles program fragments into typed, polymorphic operators and validates them empirically |
| Adaptive amount of computation per problem | Adaptive Computation Time (Graves, 2016); PonderNet (Banino et al., 2021) | analogous principle in a symbolic setting (budget tiers), not the same mechanism |
| Confidence calibration and its metrics | Guo et al. (ICML 2017); Naeini, Cooper & Hauskrecht (AAAI 2015) — ECE | metrics adopted |
| Learning dynamics from interventions | Pearl, *Causality* (2000; 2nd ed. 2009) | principle adopted (interventions, not co-occurrence); no causal discovery from observational data |
| Catastrophic forgetting and its remedies | McCloskey & Cohen (1989); Kirkpatrick et al. (PNAS 2017); Rolnick et al. (NeurIPS 2019); Parisi et al. (2019) | different setting: additive symbolic knowledge avoids weight interference by construction; retention is still measured |
| Empirical validation of learned knowledge before use | the utility problem of learned control knowledge (Minton, 1990); Soar chunking; regression testing and CI gates in software engineering | Minton's empirical utility estimates are the nearest conceptual ancestor of the gate's effort criterion; the gate as a whole is candidate contribution C1 (below) |
| Abstraction-and-reasoning benchmarks | Chollet, "On the Measure of Intelligence" (2019); ARC-AGI-2 (2025) | grid domain is ARC-inspired; no ARC evaluation yet |

**Candidate contributions (provisional).** The most defensible candidate is **C1, gated library learning with governance**: every change to the library is authorised against a fingerprinted policy, evaluated in a sandbox on held-out tasks, promoted only with zero regressions and a measured benefit, then versioned, audited and reversible. Weaker candidates are the `min_tasks` support threshold as an operational line between abstraction and memorisation (C2), polymorphic signatures from anti-unified use-site signatures (C3), ambiguity detection that yields a disambiguating query inside observationally-equivalent search (C4), world-model induction with the shared synthesiser and library (C5) and the CEI as a reporting profile (C6). The integration of all components (C7) is an old goal — Soar, ACT-R, OpenCog Hyperon, NARS and DreamCoder all pursue unified substrates or learners — so its value in v0.1 is as an inspectable, tested and measured reference implementation, not as a new idea. Any C entry can be overturned by a single counter-example; please report missed prior art in an issue.

## Topics studied for future versions

| Topic | Why it matters here | Status in v0.1 |
|---|---|---|
| Tiny Recursive Models (TRM, arXiv 2510.04871) and the Hierarchical Reasoning Model (HRM) | small recursive networks reporting strong results on ARC-style puzzles with few parameters (TRM: 7M); an independent ARC Prize analysis (2025) attributed most of HRM's performance to its outer refinement loop rather than its hierarchy | candidates for "own neural components"; not used |
| Nested Learning, Titans, Miras (Behrouz et al., 2025) | memory-centric sequence architectures | relevant to a future learned memory; not used |
| JEPA, I-JEPA, V-JEPA 2 | prediction in representation space | relevant to learned world models; not used |
| Mamba / Mamba-2, RWKV / RWKV-7 | linear-time sequence models | candidates for a small CPU language interface |
| Coconut (Hao et al., 2024) | reasoning in a continuous latent space | supports the premise that reasoning need not happen in tokens; not used |
| AlphaGeometry (Trinh et al., Nature 2024), AlphaGeometry2 | neural guidance of a symbolic engine | model for future neural guidance of ACR search |
| Neural Turing Machines, Differentiable Neural Computers | differentiable external memory | contrast: Atlas's memory is explicit and symbolic |
| Hyperdimensional computing / vector-symbolic architectures; sparse distributed memory; hierarchical temporal memory | distributed, noise-tolerant representations | candidates for similarity-based retrieval (v0.1 recall is exact) |
| Global Workspace Theory, predictive coding, active inference | theories of cognition and perception | studied; not implemented; no claim of consciousness |
| Soar, ACT-R | integrated cognitive architectures | closest architectural prior art |
| OpenCog Hyperon, NARS | integrated AGI architectures; NARS assumes insufficient knowledge and resources | NARS's stance is the closest to "CPU-first" |
| AIXI and computable approximations (MC-AIXI) | a formal ideal of general intelligence, incomputable | frames intelligence under resource bounds |
| Meta-learning (MAML; Hospedales et al. survey, 2022) | learning to learn | library learning is a form of learning to learn at the program level |
| Neuro-symbolic AI (e.g. the Neuro-Symbolic Concept Learner; Garcez & Lamb, 2023) | integrating learning and symbols | direction for future versions |
| Test-time training and induction + transduction for ARC (Akyürek et al., ICML 2025; Li et al., ICLR 2025) | current strong approaches to ARC | reference points for a future ARC evaluation |

## Results that contest the approach

The specification asks for negative results and contrary evidence to be studied, not only supporting work:

- **"The Bitter Lesson"** (Sutton, 2019) — general methods that scale with computation have historically beaten hand-built structure. This is the strongest argument against the project, and it is why Atlas Genesis measures how its gains *scale* rather than assuming structure is enough.
- **"Library Learning Doesn't: The Curious Case of the Single-Use 'Library'"** (Berlot-Attwell et al., 2024) — reports that learned functions in the LLM-based library-learning systems it examined were rarely reused. This motivated the multi-task requirement, usage counting and archival in ACC, and the explicit measurement of reuse.
- **The utility problem** (Minton, 1990) — learned knowledge can make a problem solver *slower*, here by widening the search with every new operator. This is why the gate demands a measured benefit, unused abstractions are archived, and the full cost of learning is reported.
- **Independent re-evaluation of HRM** by the ARC Prize team (2025) — reported results lower than originally claimed and located the gains elsewhere than the headline mechanism: a reminder to ablate every component.
- **Limits of compositional generalisation in neural models** (Lake & Baroni, ICML 2018; Dziri et al., NeurIPS 2023) — motivation for program-level composition; Lake & Baroni (Nature 2023) also show that meta-learning can close much of that gap, so the argument cuts both ways.
