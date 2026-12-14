# Literature Review — Scientific Foundations of Atlas Genesis

*Atlas Genesis research programme · document for v0.1 · companion to the [prior-art matrix](prior-art-matrix.md) and the [hypotheses](hypotheses.md)*

> **Where this fits.** The design itself is described in the [whitepaper](../docs/whitepaper.md), the [architecture](../docs/architecture.md) and the [ACR specification](../docs/acr-specification.md). How claims are tested is described in [benchmarks](../docs/benchmarks.md), and what was measured is in the [results report](../experiments/results/REPORT.md).

---

## 0. Purpose, scope and rules

This review places each Atlas Genesis component in the context of published research. For every line of work it records what Atlas Genesis **takes**, what it deliberately **rejects**, and what it **leaves for later**. It also collects the evidence that argues *against* the programme (§14), because a research programme that only cites its supporters is not doing research.

**Scope.** The topics required by the project specification, plus closely related work that bears directly on a design decision. This is a critical, selective review, not a systematic one. Leaving a paper out does not mean we judged it irrelevant.

**Rules followed in this document**

1. **No invented references.** Bibliographic details (authors, title, venue, year, identifiers) were checked in an independent verification pass during the preparation of v0.1, and that pass's corrections are applied here. Examples: DreamCoder's PLDI and journal versions have different titles. So do Hoffmann et al.'s NeurIPS and arXiv versions, and Schmidhuber's Gödel-machine book chapter and its arXiv preprint. All references in this review and in the prior-art matrix, including those added while writing, were checked against publisher, arXiv or DBLP records in December 2026.
2. **Numbers only when verified.** Quantitative results are quoted only if the verification pass confirmed them. Everything else is described qualitatively. "The authors report" means the claim is theirs and we have not reproduced it.
3. **Licences.** Atlas Genesis v0.1 reuses no third-party code, model weights or datasets. Every component is an original, dependency-free Python implementation of published ideas. Before reusing code, weights or data from any work below, check its licence and terms of use.
4. **No claims about consciousness.** Where a theory of consciousness is discussed (Global Workspace Theory), only its functional architecture is used. In Atlas Genesis, "metacognition" means measurable confidence calibration and strategy monitoring, and nothing more.

**Entry format.** Each entry covers: core idea · key results · limitations · hardware and licence · **Atlas Genesis** (*takes* / *rejects* / *later*).

---

## 1. Overview

| Area | Works reviewed | Role in Atlas Genesis v0.1 | § |
|---|---|---|---|
| Program induction and library learning | DreamCoder | Core inspiration for the cumulative loop; neural guidance not adopted | 2.1 |
| Example-driven program synthesis | FlashFill; Escher; TRANSIT; Gulwani et al. survey | Bottom-up enumeration with observational equivalence, used directly | 2.2 |
| Abstraction discovery | Anti-unification (Plotkin; Reynolds); Stitch; babble; egg; LILO | Anti-unification used; compression objective adapted; e-graphs and LLM documentation deferred | 2.3 |
| Inductive principles | MDL; AIXI and MC-AIXI-CTW | Crude MDL scoring; AIXI only as a normative reference | 2.4–2.5 |
| Adaptive and recursive neural computation | ACT; PonderNet; HRM; TRM; Coconut | Adaptive-computation principle adopted in symbolic form; the networks are not used | 3 |
| Memory in sequence models | Titans; Miras; Nested Learning; TTT layers; Mamba and Mamba-2; RWKV and RWKV-7; NTM; DNC | Multi-timescale memory principle adopted; parametric memory rejected for the core | 4 |
| World models and predictive processing | JEPA (I-JEPA, V-JEPA 2); DreamerV3; predictive coding; active inference | Prediction in an abstract state space, planning by simulation, epistemic experiments, all in symbolic form | 5 |
| Distributed symbolic representations | HDC/VSA; SDM; HTM | Deferred: candidate approximate-retrieval layer | 6 |
| Cognitive architectures | Soar; ACT-R; OpenCog Hyperon; NARS; Global Workspace Theory | Chunking and compilation, memory split, AIKR, a shared substrate | 7 |
| Neuro-symbolic AI | Garcez & Lamb; NS-CL; AlphaGeometry and AlphaGeometry2 | Proposer–verifier split; symbolic side only in v0.1 | 8 |
| Continual learning | McCloskey & Cohen; EWC; experience replay; Parisi et al. | Structural isolation plus retention that is measured, not assumed | 9 |
| Meta-learning | MAML; Hospedales et al. | Learning to learn through the library, not through gradients | 10 |
| Self-improvement | Gödel machines | Contrast: empirical gate instead of proofs | 11 |
| Measuring intelligence | Chollet; ARC-AGI-2; ARC Prize reports; Lake et al. | Efficiency-centred evaluation; no ARC evaluation yet | 12 |
| Calibration and causality | Guo et al.; Naeini et al.; Pearl | ECE and Brier reporting; interventional world-model learning | 13 |
| Contesting evidence | Sutton; Kaplan et al.; Hoffmann et al.; Jelassi et al.; Dziri et al.; Lake & Baroni; Berlot-Attwell et al.; Roye-Azar et al.; Li et al.; Akyürek et al.; Sun et al.; Kotseruba & Tsotsos | Shapes the evaluation protocol and the list of risks | 14 |

---

## 2. Program induction and library learning

### 2.1 DreamCoder

**Core idea.** DreamCoder (Ellis et al. 2021; 2023) learns to solve inductive programming tasks by alternating three phases:

- *Wake*: search for programs that solve the current tasks, guided by a neural "recognition model".
- *Abstraction sleep*: refactor the solutions found and grow a library of reusable functions. Additions are accepted under a Bayesian objective that trades the size of the library against how compactly it expresses the solutions.
- *Dream sleep*: train the recognition model on replayed solutions and on "fantasies" sampled from the current library.

Both the library (which concepts are useful) and the guide (how to search) improve as more tasks are solved.

**Key results.** The authors report interpretable, hierarchically built libraries in domains including list processing, text editing, regular expressions, graphics programs and the rediscovery of physical laws. We quote no numbers.

**Citation note.** The two versions have different titles: *DreamCoder: Bootstrapping Inductive Program Synthesis with Wake-Sleep Library Learning* (PLDI 2021), and *DreamCoder: Growing generalizable, interpretable knowledge with wake-sleep Bayesian program learning* (arXiv 2006.08381; Phil. Trans. R. Soc. A, 2023).

**Limitations.**
- Each domain needs a hand-designed initial DSL.
- The cost of enumerative search grows steeply with program size.
- The compression phase is expensive enough to have motivated faster successors (Stitch, §2.3).
- Whether an abstraction is accepted is decided by an internal objective, not by held-out tests.

**Hardware and licence.** Search and compression are CPU-bound and parallelise across cores; the recognition model is a neural network. Check the licence before reuse.

**Atlas Genesis.**
- *Takes* the cumulative loop: solve, compress validated solutions into new primitives, then solve faster. Also takes a typed DSL, an interpretable library and a compression criterion for proposing abstractions.
- *Rejects*, for v0.1, the neural recognition model. Search is unguided, except that abstractions are tried first, ordered by past use. Also rejects acceptance by an internal objective alone: every proposal must also pass an empirical, held-out evolution gate (§11; [prior-art matrix](prior-art-matrix.md), C1).
- *Later*: optional learned search guidance, and "dreaming" on self-generated tasks. The curriculum generator can already produce tasks from hidden programs, but they are not used for self-training.

### 2.2 Programming by example and observational equivalence

**Core idea.** Programming by example (PBE) synthesises programs from input–output examples. FlashFill (Gulwani 2011) does this for string transformations in spreadsheets. Its domain-specific language is designed so that every program consistent with the examples can be represented compactly (a version-space algebra), and a ranking function picks the intended one. FlashFill was deployed in Microsoft Excel. Gulwani, Polozov & Singh (2017) survey the field: specification styles; enumerative, deductive, constraint-based and stochastic search; and ranking.

*Observational equivalence* (OE) is a pruning rule for bottom-up enumeration. If two candidate expressions produce identical outputs on every example input, they are interchangeable as building blocks for larger programs consistent with those examples, so only one needs to be kept. Albarghouthi, Gulwani & Kincaid (2013, Escher) and Udupa et al. (2013, TRANSIT) use this reduction.

**Limitations.** OE is relative to the inputs evaluated. Programs that agree on the examples but differ elsewhere are merged, and the survivor is whichever was enumerated first (usually the smallest). This implicit Occam bias can hide alternative generalisations. Enumeration remains exponential in program size, and the design of the DSL dominates performance.

**Hardware and licence.** Runs on the CPU alone; memory grows with the number of distinct values retained. Check licences before reusing any implementation.

**Atlas Genesis.**
- *Takes* typed bottom-up enumeration with OE as the core of the Elastic Cognitive Engine ([`reasoning/enumerator.py`](../atlas_genesis/reasoning/enumerator.py)):
  - function-valued terms are fingerprinted on probe inputs;
  - programs are ranked by size;
  - search effort is counted in *candidates evaluated*, a unit that does not depend on hardware.
- *Mitigates* OE's blind spot. Alternative solutions that OE would merge are still recorded and executed on probe inputs. When they disagree, the engine reports the number of distinct behaviours and returns an input that tells them apart.
- *Measures* OE's own contribution with an ablation ([`benchmarks/ablation_oe.py`](../benchmarks/ablation_oe.py); hypothesis H10).
- *Later*: top-down and deductive synthesis, constraint solving, learned guidance.

### 2.3 Abstraction discovery: anti-unification, Stitch, babble, egg, LILO

**Core ideas.**
- *Anti-unification* (Plotkin 1970; Reynolds 1970, independently and in the same volume of *Machine Intelligence*) computes the least general generalisation of two terms: the most specific template of which both are instances. It does so by replacing disagreeing subterms with consistently named variables.
- *Stitch* (Bowers et al. 2023) synthesises abstractions top-down. It searches the space of abstractions directly, guided by the corpus, and prunes candidates that provably cannot beat the best found so far. The authors report large speed and memory gains over DreamCoder's compression step.
- *babble* (Cao et al. 2023) performs library learning *modulo a theory*. The corpus is placed in an e-graph and saturated with domain-specific rewrite rules; anti-unification over e-classes then finds abstractions that are only visible up to equivalence.
- *egg* (Willsey et al. 2021) is an equality-saturation library: e-graphs with amortised "rebuilding" and e-class analyses.
- *LILO* (Grand et al. 2024) combines LLM-guided program search, Stitch compression and an "AutoDoc" step. In that step a language model names and documents the learned abstractions, which in turn helps the model use them.

**Limitations.** Compressing the training corpus is not the same as being useful on new tasks (see Berlot-Attwell et al., §14.6). Equality saturation can explode without careful rule design. LLM-based pipelines depend on large external models.

**Hardware and licence.** Anti-unification, Stitch, babble and egg run on the CPU; LILO requires LLM inference. Check licences before reuse.

**Atlas Genesis.**
- *Takes* pairwise anti-unification of sub-programs that share a head symbol, to generate candidate templates ([`compiler/abstraction.py`](../atlas_genesis/compiler/abstraction.py)). Templates have at most three holes and at least two non-hole nodes, and task inputs always become holes.
- *Takes* anti-unification of the type signatures at each use site, to infer polymorphic signatures.
- *Takes* corpus compression as the criterion for proposing abstractions (§2.4).
- *Rejects* LLM documentation in the core. There are no external models, and v0.1 consumes zero tokens.
- *Later*:
  - Stitch-style top-down search (our candidate generation is heuristic and does not guarantee optimal compression);
  - abstraction modulo equivalence with e-graphs;
  - automatic, human-readable naming (v0.1 abstractions are named `abs_` followed by six hexadecimal digits of their content hash).

### 2.4 Minimum Description Length (MDL)

**Core idea.** Rissanen (1978), and in modern form Grünwald (2007): the best hypothesis minimises the total length of a description of the hypothesis plus the data encoded with its help. MDL ties learning to compression and gives Occam's razor a quantitative form.

**Limitations.** Code lengths depend on the coding scheme, and crude two-part codes can be arbitrary. Optimal codes are intractable for rich hypothesis classes.

**Hardware.** MDL is a principle, not an algorithm; our use of it costs almost nothing on a CPU.

**Atlas Genesis.** *Takes* the two-part trade-off as the rule for scoring abstractions:

```
gain = Σ_p [ size(p) − size(rewrite(p)) ] − w · body_size(template)
```

Here `size` counts nodes, and `body_size` counts the template's non-hole nodes (the cost of storing the new operator). This is only a rough stand-in for MDL:
- node counts stand in for code lengths, which amounts to a uniform code;
- operator frequencies are ignored;
- the signature is not charged for.

*Later*: probabilistic code lengths under a learned grammar, as in DreamCoder's Bayesian objective.

### 2.5 AIXI and computable approximations

**Core idea.** AIXI (Hutter 2005) combines Solomonoff's universal prior over computable environments with sequential decision theory. It is optimal in a precise sense, and it is incomputable. MC-AIXI-CTW (Veness et al. 2011) is a computable approximation that uses Monte-Carlo tree search and context-tree weighting, demonstrated on small, toy-scale environments.

**Limitations.** The ideal is incomputable, and so far the approximations work only in small environments.

**Atlas Genesis.** *Takes* only the normative ideal of preferring the simplest hypothesis consistent with the data. Size-ordered enumeration that returns the smallest consistent program in a typed DSL echoes that ideal in a heavily restricted, resource-bounded form. It inherits none of AIXI's guarantees, and we claim none.

---

## 3. Adaptive and recursive computation in neural networks

### 3.1 Adaptive Computation Time and PonderNet

**Core ideas.** ACT (Graves 2016) lets a recurrent network decide how many internal steps to spend on each input. A halting unit emits probabilities that accumulate until they reach a threshold, and a "ponder cost" penalises computation. PonderNet (Banino et al. 2021) reformulates halting probabilistically, obtains unbiased gradient estimates, and pulls the halting distribution towards a geometric prior.

**Limitations.** The halting policy is learned per architecture and dataset, and results depend on how the computation penalty is set.

**Hardware.** The mechanisms themselves add little cost; the total depends on the base network.

**Atlas Genesis.**
- *Takes* the principle that computation should be allocated per problem. The Elastic Cognitive Engine ([`reasoning/engine.py`](../atlas_genesis/reasoning/engine.py)):
  - tries recall, then reuse, then search tiers with growing budgets;
  - stops at the first solution;
  - consults per-domain success statistics before escalating.
- *Rejects* differentiable halting: there is no gradient-trained component.
- *Later*: a learned escalation policy, compared against the current heuristic under the gate.

### 3.2 Hierarchical Reasoning Model (HRM)

**Core idea.** HRM (Wang et al. 2025) couples two recurrent modules that run at different timescales: a slow high-level module for abstract planning and a fast low-level module for detailed computation. Both run for many steps within one forward pass. The model is trained from scratch for each task family, without pre-training.

**Key results.**
- 27M parameters, trained with about 1,000 examples per benchmark. The authors report strong results on Sudoku, maze and ARC-AGI tasks.
- The ARC Prize team published an independent analysis (*The Hidden Drivers of HRM's Performance on ARC-AGI*, 15 Aug 2025). On the semi-private sets it obtained 32% on ARC-AGI-1 and 2% on ARC-AGI-2, against roughly 41% reported by the authors on ARC-AGI-1.
- Its ablations found that the hierarchical architecture had minimal impact on performance. The outer-loop iterative refinement process was a major driver.

**Limitations.** According to that analysis, the headline architectural claim is not supported by ablation. Models are trained per benchmark, and transfer across domains has not been established.

**Hardware and licence.** The small parameter count makes inference cheap; we have not assessed CPU-only training. Check the licence before reuse.

**Atlas Genesis.**
- *Takes* two methodological lessons: iterative refinement can matter more than architecture, and every architectural claim needs an ablation. This is why the v0.1 benchmark includes memory-only, ungated, single-task and observational-equivalence ablations ([benchmarks](../docs/benchmarks.md)).
- *Rejects* an opaque, per-benchmark network as the reasoning core.
- *Later*: a small recursive network as an optional proposer of candidate programs, admitted only through the evolution gate.

### 3.3 Tiny Recursive Models (TRM)

**Core idea.** TRM (Jolicoeur-Martineau 2025) simplifies HRM. A single tiny network recursively updates a latent reasoning state and its current answer over many steps, without HRM's two-module hierarchy.

**Key results.** 7M parameters; the author reports 45% on ARC-AGI-1 and 8% on ARC-AGI-2. A later independent analysis (Roye-Azar et al. 2025, arXiv 2512.11847) critically re-examines TRM. We have verified only its existence and subject, not its details, so we do not summarise its conclusions. Read it before treating the TRM figures as settled.

**Limitations.** Trained per benchmark on narrow puzzle distributions; not a cumulative learner across domains.

**Hardware and licence.** A very small model with cheap inference. Check the licence before reuse.

**Atlas Genesis.** Same position as for HRM. TRM is evidence that small networks with recursion can be competitive on narrow benchmarks, which makes it a candidate optional proposer, not a core component.

### 3.4 Coconut: reasoning in a continuous latent space

**Core idea.** Coconut (Hao et al. 2025) feeds a language model's last hidden state back in as the next input embedding (a "continuous thought") instead of decoding a word. A training curriculum progressively replaces written reasoning steps with these continuous thoughts. The authors argue that one continuous thought can encode several alternative next steps, which allows breadth-first-like search. They report benefits on logical reasoning tasks that require planning, with fewer generated tokens.

**Limitations.** Humans cannot inspect the latent reasoning. The method requires a pre-trained LLM and multi-stage training.

**Hardware.** LLM-scale.

**Atlas Genesis.**
- *Takes* the observation that reasoning need not be put into words: Atlas Genesis reasons in ACR programs, not in natural-language tokens.
- *Rejects* opaque latent reasoning as the core medium. ACR programs are explicit, executable and auditable.

---

## 4. Memory in neural sequence models

### 4.1 Titans, Miras, Nested Learning and test-time-training layers

**Core ideas.**
- *Titans* (Behrouz, Zhong & Mirrokni 2025) add a neural long-term memory module that is updated *at test time*. What gets stored is decided by a "surprise" signal (the gradient of an associative-memory loss), together with momentum and an adaptive forgetting mechanism. Attention acts as short-term memory. Three variants integrate the memory as context, as a gate or as a layer.
- *Miras* (Behrouz, Razaviyayn, Zhong & Mirrokni 2025) is a general framework that treats sequence models as associative memories. Each model is defined by four choices: memory architecture, attentional bias (the internal objective), retention gate, and memory learning algorithm. The framework is used to derive new models (Moneta, Yaad, Memora).
- *Nested Learning* (Behrouz et al., NeurIPS 2025) represents a model as a set of nested optimisation problems, each with its own context flow and update frequency. It interprets optimisers as associative memories, and proposes a "continuum memory system" and a self-modifying architecture (Hope).
- *TTT layers* (Sun et al. 2025) are recurrent layers whose hidden state is itself a model, linear or MLP. That model is updated by a self-supervised gradient step on each token, which is "learning at test time".

**Limitations.** Memory content is spread across parameters, which makes it hard to inspect, attribute to evidence or roll back. Training requires accelerator-scale compute. Evaluation focuses on language modelling and long contexts.

**Hardware and licence.** Training is accelerator-bound. Inference memory is bounded by design. Check licences before reuse.

**Atlas Genesis.**
- *Takes* two principles:
  1. memory at several timescales, each updated at a different frequency: episodic writes on every solve, library updates only at consolidation time, and archival across rounds;
  2. learning during use, not only in an offline training phase.
- *Rejects* parametric memory as the store of skills and facts. Atlas Genesis stores knowledge as discrete, versioned, inspectable records (SQLite), which can be audited, attributed to evidence and rolled back.
- *Later*: a learned associative memory as an approximate index over the substrate, gated like any other change.

### 4.2 Mamba and Mamba-2

**Core ideas.** Mamba (Gu & Dao 2024) is a *selective* state-space model. Its parameters depend on the input, so the model can choose, based on content, what to propagate or forget along a sequence. A hardware-aware parallel scan makes it linear-time in sequence length, and its recurrent state has a constant size during generation. Mamba-2 (Dao & Gu 2024) introduces *structured state space duality*, a theoretical connection between state-space models and variants of attention through structured semiseparable matrices, which yields a faster core layer.

**Limitations.** A fixed-size state limits exact retrieval and copying from long contexts (Jelassi et al., §14.3).

**Hardware and licence.** Constant memory per generated token makes CPU inference of small models plausible, but efficient training relies on GPU kernels. Check licences before reuse.

**Atlas Genesis.** *Later*: a candidate architecture for an optional sequence component on the CPU side, such as a language front end. Not used in v0.1.

### 4.3 RWKV and RWKV-7

**Core ideas.** RWKV (Peng et al. 2023) is a recurrent network with a time-mixing mechanism similar to linear attention. It trains in parallel like a Transformer and runs as an RNN at inference. RWKV-7 "Goose" (Peng et al. 2025) updates its state with a generalised delta rule, vector-valued gating and in-context learning rates. The authors argue that it can perform state tracking and recognise all regular languages, which they state goes beyond what Transformers can do under standard complexity conjectures.

**Limitations.** The same fixed-state caveats as other recurrent models (§14.3).

**Hardware and licence.** Constant memory per token at inference. Check the licence before reuse.

**Atlas Genesis.** *Later*, in the same role as Mamba. Not used in v0.1.

### 4.4 Neural Turing Machines and Differentiable Neural Computers

**Core ideas.** The NTM (Graves, Wayne & Danihelka 2014) couples a neural controller to an external memory matrix through differentiable read and write heads with content-based and location-based addressing. It learned simple algorithms, such as copying, sorting and associative recall, from examples. The DNC (Graves et al. 2016) adds dynamic memory allocation and tracks the temporal order of writes. It was demonstrated on graph tasks (for example, route finding in a transport network) and on question answering.

**Limitations.** Training is difficult and unstable, and scaling beyond small memories was limited. In practice, attention has largely superseded these models.

**Hardware.** Small models; training sensitivity, not hardware, was the bottleneck.

**Atlas Genesis.**
- *Takes* the separation between computation and an addressable memory, and content-based addressing. Atlas Genesis recalls solutions by an exact content hash of a task's examples, retrieves reusable procedures by type signature, and names concepts by content hash.
- *Rejects* differentiable memory: Atlas Genesis memory is explicit and exact.

---

## 5. World models and predictive processing

### 5.1 Joint-Embedding Predictive Architectures (JEPA)

**Core ideas.**
- LeCun (2022) proposes an architecture for autonomous machine intelligence with a world model, cost modules and hierarchical planning. It is built around *joint-embedding predictive architectures*: predict the *representation* of one part of the input from another part, in an abstract embedding space, rather than reconstructing pixels or tokens.
- I-JEPA (Assran et al. 2023) applies this to images, predicting the representations of target blocks from a context block.
- V-JEPA 2 (Assran et al. 2025) applies it to video at scale and adds an action-conditioned variant that is used to plan robot manipulation.

**Limitations.** Requires large-scale self-supervised pre-training, and collapse of the representation must be prevented by design. The planning results are for specific settings.

**Hardware.** Pre-training needs accelerators.

**Atlas Genesis.**
- *Takes* prediction in an abstract state space. The Atlas Genesis world model predicts structured ACR states, not raw observations ([`world_model/model.py`](../atlas_genesis/world_model/model.py)).
- *Rejects*, for v0.1, learned perception from raw signals.
- *Later*: an optional perception front end that maps sensory input to ACR states, admitted through the gate.

### 5.2 DreamerV3

**Core idea.** DreamerV3 (Hafner et al. 2025) learns a world model from experience and trains an actor-critic on rollouts imagined inside that model. It uses a single, fixed hyperparameter configuration across diverse domains. The authors report that it is the first algorithm to collect diamonds in Minecraft from scratch, without human data or curricula.

**Limitations.** The neural world model cannot be inspected, and training is compute-heavy.

**Hardware.** Accelerator-scale training.

**Atlas Genesis.**
- *Takes* planning by simulation inside a learned model (`WorldModel.simulate`, `WorldModel.plan`).
- *Rejects* a neural world model for v0.1. The Atlas Genesis world model is a set of induced, deterministic ACR programs, one per action.
- *Later*: stochastic dynamics and partial observability, which are open problems listed in the roadmap.

### 5.3 Predictive coding

**Core idea.** In Rao & Ballard's (1999) hierarchical model of the visual cortex, feedback connections carry predictions and feedforward connections carry the residual prediction errors. The model explains extra-classical receptive-field effects.

**Atlas Genesis.**
- *Takes* prediction error as a learning signal: in the world model, observations that contradict a learned action program trigger re-induction.
- *Rejects* any biological claim.

### 5.4 Active inference

**Core idea.** Active inference (Friston 2010; Parr, Pezzulo & Friston 2022) treats perception, learning and action as the minimisation of variational free energy. Actions are selected by *expected* free energy, which includes an epistemic, information-seeking term.

**Limitations.** Requires an explicit probabilistic generative model. Scaling it to rich domains is an active research question.

**Atlas Genesis.**
- *Takes* epistemic action. When competing hypotheses explain all observations, the world model runs the experiment on which they disagree most (`WorldModel.explore`). This is a crude, non-probabilistic stand-in for information gain.
- *Later*: expected information gain under a probability distribution over hypotheses.

---

## 6. Distributed symbolic representations

### 6.1 Hyperdimensional computing and vector symbolic architectures

**Core idea.** Symbols and structures are represented as very high-dimensional, often random, vectors (Kanerva 2009; Kleyko et al. 2022). Structure is composed by:
- *binding*, for example XOR, or circular convolution in holographic reduced representations (Plate 1995);
- *bundling*, i.e. superposition;
- *permutation*.

Similarity is measured as distance, and the representations are robust to noise. Gayler (2003) argued that VSAs answer Jackendoff's challenges for cognitive neuroscience, such as binding and representing variables.

**Limitations.** Superposition has limited capacity. Decoding needs a clean-up memory. Combining these representations with exact symbolic search is not straightforward.

**Hardware.** Very CPU-friendly: bitwise or element-wise operations, massively parallel.

**Atlas Genesis.** *Later*: HDC encodings of ACR programs and signatures, as an approximate similarity index for analogical retrieval ("which known procedure is structurally similar to this new task?"). v0.1 uses exact content hashes and exact signature matches only.

### 6.2 Sparse distributed memory

**Core idea.** Kanerva's (1988) associative memory lives in a huge binary address space. Writes and reads are spread over the many "hard locations" within a Hamming radius of the address, so reading can recover a stored pattern from a noisy cue.

**Atlas Genesis.** *Later*: a candidate for approximate recall. Recall in v0.1 is exact.

### 6.3 Hierarchical temporal memory

**Core idea.** HTM (Hawkins & Ahmad 2016) combines a neuron model with active dendrites, a sequence memory built on sparse distributed representations, and continuous online learning.

**Limitations.** We know of no evidence that it helps symbolic program induction.

**Atlas Genesis.**
- *Takes* continuous online learning as a design principle.
- *Rejects* the neurobiological specifics.

---

## 7. Cognitive architectures

### 7.1 Soar and chunking

**Core idea.** Soar (Laird, Newell & Rosenbloom 1987) solves problems by search in problem spaces. When its knowledge is insufficient (an *impasse*), it creates a subgoal. *Chunking* (Laird, Rosenbloom & Newell 1986) compiles the result of that subgoal's processing into a new production rule, so that the same impasse does not recur. It is presented as a general learning mechanism.

**Limitations.** Learned rules can make a system *slower*. This is the problem of expensive chunks and, more broadly, the "utility problem" of learned control knowledge in explanation-based learning (Minton 1990).

**Hardware and licence.** Symbolic; runs on ordinary CPUs. Check the licence before reuse.

**Atlas Genesis.**
- *Takes* the idea of compiling the results of deliberate problem-solving into reusable knowledge. This is what Adaptive Cognitive Compilation (ACC) does.
- *Differs* in three ways:
  - a chunk is built from one problem-solving episode, whereas ACC only proposes an abstraction if it is shared by at least `min_tasks` different tasks;
  - ACC promotes an abstraction only after a held-out test for regressions and search effort, which is a direct response to the utility problem;
  - ACC can archive abstractions that go unused.
- *Rejects* production rules as the only form of representation.

### 7.2 ACT-R: knowledge and production compilation

**Core idea.** ACT-R (Anderson et al. 2004) separates declarative memory (chunks with activations) from procedural memory (productions with utilities). Learning happens in several ways:
- *knowledge compilation* (Anderson 1982), through proceduralisation and composition;
- *production compilation* (Taatgen & Anderson 2002), in which two productions that fire in sequence are combined into one. In that work, the past tense was learned without feedback;
- utility learning, which selects among competing productions.

**Hardware and licence.** Symbolic; runs on ordinary CPUs. Check the licence before reuse.

**Atlas Genesis.**
- *Takes*:
  - the split between declarative and procedural memory: facts versus procedures and abstractions in [`memory/store.py`](../atlas_genesis/memory/store.py);
  - compilation of multi-step procedures into single operators, since an ACC abstraction is a composite operator callable in one step;
  - per-domain success statistics, which play a role similar to utility learning (`StrategyMonitor`).
- *Later*: activation-based decay for retrieval. Instead, v0.1 archives abstractions that go unused for a set number of consolidation rounds.

### 7.3 OpenCog Hyperon

**Core idea.** Hyperon (Goertzel et al. 2023) combines a metagraph knowledge store (Atomspace) with MeTTa, a language for programs and knowledge that can modify itself. It aims to integrate multiple AI paradigms in one framework.

**Hardware and licence.** Runs on CPUs. Check the licence before reuse.

**Atlas Genesis.**
- *Takes* the idea of one shared substrate for heterogeneous knowledge: the Universal Cognitive Substrate ([`substrate/graph.py`](../atlas_genesis/substrate/graph.py)).
- *Differs* in scope and governance:
  - Atlas Genesis is much narrower;
  - automatic self-modification is limited to the abstraction library and runs through the gate;
  - each component is benchmarked.
- We make no comparative claim about Hyperon's own mechanisms or evaluations.

### 7.4 NARS

**Core idea.** The Non-Axiomatic Reasoning System and its logic, NAL (Wang 2013), are designed under the *Assumption of Insufficient Knowledge and Resources* (AIKR). Truth values are grounded in evidence (frequency and confidence), and attention and resources are allocated by priority.

**Hardware and licence.** Runs on CPUs. Check the licence before reuse.

**Atlas Genesis.**
- *Takes* AIKR as a design principle:
  - every operation has a budget;
  - facts carry an epistemic status (verified, reported, hypothesis, inferred or obsolete) and an evidence weight;
  - contradictions are recorded and resolved by evidence, not silently overwritten.
- *Rejects*, for v0.1, NAL's inference rules and truth-value calculus. A simpler evidence-weighting scheme is used.

### 7.5 Global Workspace Theory

**Core idea.** In GWT (Baars 1988), a limited-capacity workspace broadcasts its contents to many specialised processors. Dehaene, Kerszberg & Changeux (1998) give a neuronal model of such a workspace for effortful tasks. GWT is a theory of consciousness.

**Atlas Genesis.** *Takes* only the architectural pattern of a shared workspace through which components communicate, which is the role of the Universal Cognitive Substrate. No claim about consciousness is made or implied.

### 7.6 Four decades of cognitive architectures

Kotseruba & Tsotsos (2020) survey forty years of cognitive architectures: their core cognitive abilities (perception, attention, memory, learning, reasoning and others) and their practical applications. Section 14.10 draws the base-rate lesson.

---

## 8. Neuro-symbolic AI

**Core ideas.**
- Garcez & Lamb (2023) argue for integrating neural learning and symbolic reasoning, which they call the "third wave" of AI.
- NS-CL (Mao et al. 2019) learns visual concepts, words and semantic parsing jointly from images and question–answer pairs, without explicit annotation of concepts. It executes symbolic programs over an object-based representation of the scene.
- AlphaGeometry (Trinh et al. 2024) pairs a language model with a symbolic deduction engine. The language model is trained on synthetic data and proposes auxiliary constructions; the symbolic engine derives the proof.
- AlphaGeometry2 (Chervonyi et al. 2025) extends the formal language, the symbolic engine and the model; its title claims gold-medallist-level performance on olympiad geometry.

**Limitations.** These systems are tailored to their domains (visual question answering, geometry). The neural proposer needs large amounts of synthetic data and accelerator training.

**Hardware and licence.** Mixed: the symbolic components run on CPUs, while training the neural components needs accelerators. Check licences before reuse.

**Atlas Genesis.**
- *Takes* the split between a proposer and a verifier. Enumeration proposes; execution on the examples verifies; the evolution gate verifies at the library level.
- *Takes* synthetic data from a symbolic generator ([`learning/curriculum.py`](../atlas_genesis/learning/curriculum.py)).
- *Limitation*: v0.1 is purely symbolic. Everything AlphaGeometry's neural proposer does is done here by blind enumeration, which will not scale to large search spaces. This is a known limitation.
- *Later*: neural perception in the style of NS-CL and a learned proposer in the style of AlphaGeometry. Both would be optional and would enter through the gate.

---

## 9. Continual learning

**Core ideas.**
- McCloskey & Cohen (1989) identified *catastrophic interference*: training a network on new material can overwrite what it learned before.
- EWC (Kirkpatrick et al. 2017) protects old tasks with a quadratic penalty on changes to parameters, weighted by their Fisher information.
- Rolnick et al. (2019) show that replaying past experience counters forgetting (CLEAR).
- Parisi et al. (2019) review the field.

**Atlas Genesis.**
- *Isolates skills structurally* so that parameter interference does not arise:
  - skills are discrete, versioned operators, and existing ones are never overwritten;
  - base operators are immutable;
  - promotion requires zero regressions on held-out validation tasks;
  - every library version can be rolled back.
- *Faces its own form of interference.* Each new operator enlarges the branching factor and changes the search order (abstractions are tried first). That can push a task that used to be solvable beyond its budget. This is the symbolic face of the utility problem (§7.1).
- *Measures* retention after every round instead of assuming it: previously learned tasks are re-solved with recall and reuse disabled (hypothesis H8). The gate's validation set plays a role similar to replay.
- *Later*: retention tests that are larger and run over longer horizons.

---

## 10. Meta-learning

**Core ideas.** MAML (Finn, Abbeel & Levine 2017) learns initial parameters from which a few gradient steps adapt the model to a new task. Hospedales et al. (2022) organise meta-learning by its meta-representation, meta-optimiser and meta-objective. For meta-learning applied to compositional generalisation (Lake & Baroni 2023), see §14.5.

**Atlas Genesis.** Learning to learn happens at the level of the inductive bias:
- the library, which determines what can be expressed cheaply;
- the ordering of operators by past use;
- per-domain statistics on when escalation pays off;
- the confidence calibrator.

In Hospedales et al.'s terms, the meta-representation is a symbolic program library and the meta-objective is search effort on held-out tasks. MAML-style gradient meta-learning does not apply, because there is no gradient-trained model.

---

## 11. Self-improvement: Gödel machines

**Core idea.** A Gödel machine (Schmidhuber 2007) is a self-referential system that may rewrite any part of its own code, including its proof searcher. It does so only after it has proven that the rewrite increases its expected utility, which makes it globally optimal in that sense.

**Citation note.** The book chapter is titled *Gödel Machines: Fully Self-Referential Optimal Universal Self-Improvers* (Springer, 2007, pp. 199–226). The earlier arXiv preprint (cs/0309048) has a different title.

**Limitations.** The cost of proof search makes the design impractical.

**Atlas Genesis.** A deliberate contrast. The evolution gate ([`evolution/gate.py`](../atlas_genesis/evolution/gate.py)) and the security policy ([`security/policy.py`](../atlas_genesis/security/policy.py)) differ from a Gödel machine in five ways:
- *Empirical tests instead of proofs.* A change must cause no regressions on held-out validation tasks, and must either solve more of them or cut measured search effort by at least 5%.
- *A narrow scope of change.* In v0.1, the only automatic self-modifications are adding or archiving abstractions in the library.
- *Protected targets.* Policy, resource limits, permissions, objectives, audit and supervision can never be touched by self-modification.
- *Human approval for higher risk.* Changes rated medium or high risk require a human decision.
- *Auditability.* Every decision is written to a hash-chained audit log and can be rolled back.

Empirical tests give no guarantees: a change can pass validation and still hurt unseen tasks. This is measured on the test set (hypothesis H3).

---

## 12. Measuring intelligence: ARC and skill-acquisition efficiency

**Core ideas.**
- Chollet (2019) defines intelligence as *skill-acquisition efficiency* over a scope of tasks, with respect to priors, experience and generalisation difficulty. He introduces ARC, a benchmark built on "core knowledge" priors.
- ARC-AGI-2 (Chollet et al. 2025) is a harder successor.
- The ARC Prize 2024 technical report (Chollet et al. 2024) reviews the competition's leading approaches, among them deep-learning-guided program synthesis and test-time training. An ARC Prize 2025 technical report also exists (arXiv 2601.10904); we have not drawn on its content.
- Lake, Ullman, Tenenbaum & Gershman (2017) argue that human-like learning requires causal models, compositionality and learning to learn.

**Atlas Genesis.**
- *Takes* the emphasis on efficiency. The Cognitive Efficiency Index ([`validation/cei.py`](../atlas_genesis/validation/cei.py)) reports correct, generalising solutions next to every resource consumed. It is a reporting profile, *not* Chollet's formal measure: we do not compute priors or generalisation difficulty.
- *Takes* compositionality and learning to learn as design principles.
- *Not done yet*: v0.1 has **not** been evaluated on ARC. Its grid domain is synthetic and only ARC-like. External evaluation is future work, and until it is done no ARC-related claim is made.

---

## 13. Calibration and causality

**Core ideas.**
- Guo et al. (2017) show that modern neural networks are often poorly calibrated, and that simple post-hoc temperature scaling is effective.
- Naeini, Cooper & Hauskrecht (2015) define the expected calibration error (ECE) and propose Bayesian binning.
- Pearl (2000/2009) distinguishes associational, interventional and counterfactual queries and gives them a formal causal semantics.

**Atlas Genesis.**
- *Calibration* ([`metacognition/calibration.py`](../atlas_genesis/metacognition/calibration.py)):
  - a logistic calibrator over eight features of a solution (a bias term plus seven observable properties, such as program size, number of examples and number of distinct behaviours);
  - it starts from documented prior weights and is updated online from feedback;
  - quality is reported as ECE (ten equal-width bins), Brier score and reliability tables.
- *Causality*: the world model learns from *interventions*, by choosing a state, acting and observing. Counterfactuals are computed by re-simulating the learned deterministic programs. This is a degenerate case of structural counterfactuals, with no exogenous noise and a trivial abduction step, and we describe it as such.
- *Later*: stochastic structural models, and causal discovery from observational data.

---

## 14. Contesting evidence and negative results

The works below are read as *challenges* to the programme. Each has shaped either the evaluation protocol or the list of open risks.

### 14.1 The Bitter Lesson

Sutton (2019) argues that, over the history of AI, general methods that leverage computation, namely search and learning, have beaten methods that build in human knowledge.
- **Against us:** Atlas Genesis's base operator set and its curriculum's latent motifs were designed by hand, which is exactly what the essay warns against.
- **In partial agreement:** the library is learned and the search is general.
- **Unresolved:** the CPU-first constraint deliberately limits how much computation can be leveraged.

### 14.2 Scaling laws

Kaplan et al. (2020) find that the loss of neural language models falls as a power law in model size, dataset size and compute. Hoffmann et al. (2022) find that, for compute-optimal training, model size and training tokens should be scaled in roughly equal proportion. Note the title difference: the NeurIPS paper is *An empirical analysis of compute-optimal large language model training*, and the arXiv version is *Training Compute-Optimal Large Language Models*.

Atlas Genesis does not dispute these results. It asks a different question: how efficiently skills can be acquired under a fixed, small budget. **No evidence yet** shows that its approach scales to open-ended domains.

### 14.3 Limits of fixed-state recurrence

Jelassi et al. (2024) show, theoretically and empirically, that Transformers beat state-space models at copying and retrieving from context, because a fixed-size latent state fundamentally limits copying.

**Consequence:** any future recurrent component (Mamba, RWKV) must be evaluated on exact retrieval. Explicit memory in Atlas Genesis (SQLite) avoids this limit for stored items.

### 14.4 Limits of Transformers on compositional tasks

Dziri et al. (2023) find that Transformers solve compositional tasks such as multi-digit multiplication, logic grid puzzles and dynamic programming largely by reducing multi-step reasoning to linearised subgraph matching, and that performance decays as complexity grows.

- **For us:** this supports explicit compositional representations.
- **Against us:** our own compositional search also degrades, exponentially in program size. That is why effort is reported per solution and as an anytime curve.

### 14.5 Systematicity: failure, then recovery

Lake & Baroni (2018) showed that sequence-to-sequence RNNs fail at systematic compositional generalisation (the SCAN benchmark). Lake & Baroni (2023) then showed that a standard network trained by *meta-learning for compositionality* reaches human-like systematic generalisation in a behavioural comparison with people.

**Contest:** neural networks can acquire systematicity with the right training regime, so symbolic structure is not *necessary* for it. Atlas Genesis's choice of explicit programs is therefore a bet on auditability and computational efficiency, not a claim that neural networks cannot be systematic.

### 14.6 Library learning that is not reused

Berlot-Attwell et al. (2024) studied LLM-based library-learning systems for mathematical reasoning. They found that the functions these systems "learn" are rarely reused (the "library" is largely single-use), and that the reported gains are better explained by other mechanisms; the authors point to self-correction and self-consistency.

**Direct consequence for Atlas Genesis**, which must show that its abstractions are actually reused on *unseen* tasks:
- a proposal must be supported by at least `min_tasks = 2` distinct tasks;
- the gate requires a measured benefit on held-out validation tasks;
- every promoted abstraction carries a `uses` count;
- every test solution lists the abstractions it used;
- the `atlas_single_task` ablation (`min_tasks = 1`) measures what happens without the support threshold (hypothesis H4).

### 14.7 Fragile headline results on ARC

The ARC Prize analysis of HRM (§3.2) found a lower reproduced score and showed that the claimed architectural driver was not the actual one. A later independent analysis re-examines TRM (Roye-Azar et al. 2025; §3.3).

**Lesson:** headline numbers on small, heavily augmented benchmarks need independent reproduction and ablation. Atlas Genesis therefore:
- publishes raw per-task records;
- caches every run;
- reports the negative results alongside the positive ones ([results report](../experiments/results/REPORT.md)).

### 14.8 Induction is not enough

Li et al. (2025) compare *induction* (synthesising a program, then running it) with *transduction* (predicting the output directly) on ARC. They find the two solve different problems and are strongly complementary, so combining them works better than either alone.

**Consequence:** Atlas Genesis v0.1 is induction-only and will miss tasks that are easier to solve by perceptual, transductive means. This is a structural limitation, not a tuning issue.

### 14.9 Learning at test time is a strong competitor

Akyürek et al. (2025) show that test-time training of a language model on a task's demonstrations raises accuracy substantially. They report 53.0% on the ARC public validation set, and 61.9% when combined with program-synthesis approaches. Sun et al. (2025) build recurrent layers whose hidden state learns at test time.

**Consequence:** "learning during use" is not unique to symbolic systems. Neural test-time learning is a strong baseline that Atlas Genesis has not been compared against.

### 14.10 The base rate of cognitive architectures

Kotseruba & Tsotsos (2020) document the breadth of cognitive architectures built over four decades. To our knowledge, none of them has produced general intelligence, which is a sobering base rate for any new architecture, including this one.

Atlas Genesis tries to avoid the familiar failure modes:
- toy demonstrations without baselines;
- hand-built knowledge presented as learned;
- no ablations;
- no external benchmark.

It has addressed the first three in v0.1. The last remains open.

### 14.11 What this evidence changes

| Evidence | Design or protocol response in v0.1 | Tested by |
|---|---|---|
| Library learning without reuse (Berlot-Attwell et al.) | `min_tasks` support threshold; held-out gate; reuse counts; single-task ablation | H1, H4 |
| Utility problem (Minton; Soar chunking) | Effort criterion in the gate; archival of unused abstractions | H3 |
| Architecture claims that fail under ablation (HRM analysis) | Five-condition ablation plus OE ablation | H1–H4, H10 |
| Catastrophic interference (McCloskey & Cohen) | Additive, versioned library; retention measured every round | H8 |
| Structure-dependence of learned abstractions | Unstructured control distribution | H6 |
| Induction alone is limited (Li et al.) | Declared as a limitation; transduction deferred | — |
| Hand-designed priors (Sutton) | Declared as a limitation; DSL and curriculum documented and versioned | — |
| Scale-based progress (Kaplan; Hoffmann) | CEI reports resources explicitly; no claims outside the measured regime | — |

---

## 15. Synthesis

**Design principles derived from the literature**

1. **Measure, don't assume.** Every component claim has an ablation, and every abstraction has a reuse count (§3.2, §14.6).
2. **Keep knowledge explicit and versioned.** Auditability and rollback outweigh the convenience of parametric memory (§4.1, §11).
3. **Treat accepting an abstraction as an empirical question.** Learned knowledge can slow a system down (§7.1).
4. **Allocate computation adaptively and report anytime behaviour** (§3.1).
5. **Prefer the simplest consistent hypothesis, and say how crude the simplicity measure is** (§2.4–2.5).
6. **Keep neural components optional and gated.** They may propose; they do not bypass verification (§3, §8).

**Open risks, in rough order of severity**

1. **Search does not scale without learned guidance.** Every strong program-synthesis system reviewed here (DreamCoder, AlphaGeometry, LILO) relies on a learned proposer.
2. **Evaluation is in-distribution and synthetic.** The task generator and DSL were designed by the same team that designed the learner (§14.1).
3. **Induction-only coverage** (§14.8).
4. **No comparison with neural test-time learning** (§14.9) **and no external benchmark** (§12, §14.10).
5. **The MDL proxy is crude** and may favour abstractions that compress but do not transfer (§2.4, §14.6).

---

## 16. Bibliography

Entries are listed alphabetically by first author. All entries were checked against publisher, arXiv or DBLP records in December 2026. Identifiers (DOI or arXiv) are given only where they were checked.

1. Akyürek, E., et al. (2025). *The Surprising Effectiveness of Test-Time Training for Few-Shot Learning.* ICML 2025. arXiv:2411.07279. (The first arXiv version was titled "… for Abstract Reasoning".)
2. Albarghouthi, A., Gulwani, S., & Kincaid, Z. (2013). *Recursive Program Synthesis.* Computer Aided Verification (CAV 2013).
3. Anderson, J. R. (1982). *Acquisition of cognitive skill.* Psychological Review, 89(4), 369–406.
4. Anderson, J. R., Bothell, D., Byrne, M. D., Douglass, S., Lebiere, C., & Qin, Y. (2004). *An integrated theory of the mind.* Psychological Review, 111(4), 1036–1060.
5. ARC Prize (2025). *The Hidden Drivers of HRM's Performance on ARC-AGI.* Blog post, 15 August 2025. https://arcprize.org/blog/hrm-analysis
6. ARC Prize 2025 technical report (2026). arXiv:2601.10904.
7. Assran, M., et al. (2023). *Self-Supervised Learning from Images with a Joint-Embedding Predictive Architecture.* CVPR 2023. arXiv:2301.08243.
8. Assran, M., et al. (2025). *V-JEPA 2: Self-Supervised Video Models Enable Understanding, Prediction and Planning.* arXiv:2506.09985.
9. Baars, B. J. (1988). *A Cognitive Theory of Consciousness.* Cambridge University Press.
10. Banino, A., Balaguer, J., & Blundell, C. (2021). *PonderNet: Learning to Ponder.* arXiv:2107.05407.
11. Behrouz, A., Zhong, P., & Mirrokni, V. (2025). *Titans: Learning to Memorize at Test Time.* arXiv:2501.00663. NeurIPS 2025.
12. Behrouz, A., Razaviyayn, M., Zhong, P., & Mirrokni, V. (2025). *It's All Connected: A Journey Through Test-Time Memorization, Attentional Bias, Retention, and Online Optimization* (Miras). arXiv:2504.13173. ICLR 2026.
13. Behrouz, A., Razaviyayn, M., Zhong, P., & Mirrokni, V. (2025). *Nested Learning: The Illusion of Deep Learning Architectures.* NeurIPS 2025. arXiv:2512.24695.
14. Berlot-Attwell, I., et al. (2024). *Library Learning Doesn't: The Curious Case of the Single-Use "Library".* NeurIPS 2024 Workshop on Mathematical Reasoning and AI (MATH-AI). arXiv:2410.20274.
15. Bowers, M., Olausson, T. X., Wong, L., Grand, G., Tenenbaum, J. B., Ellis, K., & Solar-Lezama, A. (2023). *Top-Down Synthesis for Library Learning* (Stitch). Proceedings of the ACM on Programming Languages, 7(POPL), 1182–1213.
16. Cao, D., Kunkel, R., Nandi, C., Willsey, M., Tatlock, Z., & Polikarpova, N. (2023). *babble: Learning Better Abstractions with E-Graphs and Anti-Unification.* Proceedings of the ACM on Programming Languages, 7(POPL), 396–424.
17. Chervonyi, Y., et al. (2025). *Gold-medalist Performance in Solving Olympiad Geometry with AlphaGeometry2.* Journal of Machine Learning Research, 26(241).
18. Chollet, F. (2019). *On the Measure of Intelligence.* arXiv:1911.01547.
19. Chollet, F., et al. (2024). *ARC Prize 2024: Technical Report.* arXiv:2412.04604.
20. Chollet, F., et al. (2025). *ARC-AGI-2: A New Challenge for Frontier AI Reasoning Systems.* arXiv:2505.11831.
21. Dao, T., & Gu, A. (2024). *Transformers are SSMs: Generalized Models and Efficient Algorithms Through Structured State Space Duality* (Mamba-2). ICML 2024. arXiv:2405.21060.
22. Dehaene, S., Kerszberg, M., & Changeux, J.-P. (1998). *A neuronal model of a global workspace in effortful cognitive tasks.* PNAS, 95(24), 14529–14534.
23. Dziri, N., et al. (2023). *Faith and Fate: Limits of Transformers on Compositionality.* NeurIPS 2023. arXiv:2305.18654.
24. Ellis, K., et al. (2021). *DreamCoder: Bootstrapping Inductive Program Synthesis with Wake-Sleep Library Learning.* PLDI 2021, 835–850. doi:10.1145/3453483.3454080.
25. Ellis, K., et al. (2023). *DreamCoder: Growing generalizable, interpretable knowledge with wake-sleep Bayesian program learning.* Philosophical Transactions of the Royal Society A, 381(2251). doi:10.1098/rsta.2022.0050. arXiv:2006.08381.
26. Finn, C., Abbeel, P., & Levine, S. (2017). *Model-Agnostic Meta-Learning for Fast Adaptation of Deep Networks.* ICML 2017.
27. Friston, K. (2010). *The free-energy principle: a unified brain theory?* Nature Reviews Neuroscience, 11(2), 127–138.
28. Garcez, A. d'Avila, & Lamb, L. C. (2023). *Neurosymbolic AI: The 3rd Wave.* Artificial Intelligence Review, 56.
29. Gayler, R. W. (2003). *Vector Symbolic Architectures answer Jackendoff's challenges for cognitive neuroscience.* Joint International Conference on Cognitive Science (ICCS/ASCS 2003). arXiv:cs/0412059.
30. Goertzel, B., et al. (2023). *OpenCog Hyperon: A Framework for AGI at the Human Level and Beyond.* arXiv:2310.18318.
31. Grand, G., et al. (2024). *LILO: Learning Interpretable Libraries by Compressing and Documenting Code.* ICLR 2024. arXiv:2310.19791.
32. Graves, A. (2016). *Adaptive Computation Time for Recurrent Neural Networks.* arXiv:1603.08983.
33. Graves, A., Wayne, G., & Danihelka, I. (2014). *Neural Turing Machines.* arXiv:1410.5401.
34. Graves, A., et al. (2016). *Hybrid computing using a neural network with dynamic external memory.* Nature, 538, 471–476.
35. Grünwald, P. D. (2007). *The Minimum Description Length Principle.* MIT Press.
36. Gu, A., & Dao, T. (2024). *Mamba: Linear-Time Sequence Modeling with Selective State Spaces.* COLM 2024. arXiv:2312.00752.
37. Gulwani, S. (2011). *Automating string processing in spreadsheets using input-output examples.* POPL 2011.
38. Gulwani, S., Polozov, O., & Singh, R. (2017). *Program Synthesis.* Foundations and Trends in Programming Languages, 4(1–2).
39. Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017). *On Calibration of Modern Neural Networks.* ICML 2017. arXiv:1706.04599.
40. Hafner, D., Pasukonis, J., Ba, J., & Lillicrap, T. (2025). *Mastering diverse control tasks through world models* (DreamerV3). Nature, 640, 647–653. doi:10.1038/s41586-025-08744-2.
41. Hao, S., et al. (2025). *Training Large Language Models to Reason in a Continuous Latent Space* (Coconut). COLM 2025. arXiv:2412.06769.
42. Hawkins, J., & Ahmad, S. (2016). *Why Neurons Have Thousands of Synapses, a Theory of Sequence Memory in Neocortex.* Frontiers in Neural Circuits, 10:23.
43. Hoffmann, J., et al. (2022). *An empirical analysis of compute-optimal large language model training.* NeurIPS 2022. (arXiv version: *Training Compute-Optimal Large Language Models*, arXiv:2203.15556.)
44. Hospedales, T., Antoniou, A., Micaelli, P., & Storkey, A. (2022). *Meta-Learning in Neural Networks: A Survey.* IEEE Transactions on Pattern Analysis and Machine Intelligence, 44(9).
45. Hutter, M. (2005). *Universal Artificial Intelligence: Sequential Decisions Based on Algorithmic Probability.* Springer.
46. Jelassi, S., Brandfonbrener, D., Kakade, S. M., & Malach, E. (2024). *Repeat After Me: Transformers are Better than State Space Models at Copying.* ICML 2024. arXiv:2402.01032.
47. Jolicoeur-Martineau, A. (2025). *Less is More: Recursive Reasoning with Tiny Networks* (TRM). arXiv:2510.04871.
48. Kanerva, P. (1988). *Sparse Distributed Memory.* MIT Press.
49. Kanerva, P. (2009). *Hyperdimensional Computing: An Introduction to Computing in Distributed Representation with High-Dimensional Random Vectors.* Cognitive Computation, 1(2), 139–159.
50. Kaplan, J., et al. (2020). *Scaling Laws for Neural Language Models.* arXiv:2001.08361.
51. Kirkpatrick, J., et al. (2017). *Overcoming catastrophic forgetting in neural networks* (EWC). PNAS, 114(13), 3521–3526.
52. Kleyko, D., Rachkovskij, D. A., Osipov, E., & Rahimi, A. (2022). *A Survey on Hyperdimensional Computing aka Vector Symbolic Architectures, Part I: Models and Data Transformations.* ACM Computing Surveys, 55(6).
53. Kotseruba, I., & Tsotsos, J. K. (2020). *40 years of cognitive architectures: core cognitive abilities and practical applications.* Artificial Intelligence Review, 53(1).
54. Laird, J. E., Newell, A., & Rosenbloom, P. S. (1987). *SOAR: An architecture for general intelligence.* Artificial Intelligence, 33(1), 1–64.
55. Laird, J. E., Rosenbloom, P. S., & Newell, A. (1986). *Chunking in Soar: The anatomy of a general learning mechanism.* Machine Learning, 1(1), 11–46.
56. Lake, B. M., & Baroni, M. (2018). *Generalization without Systematicity: On the Compositional Skills of Sequence-to-Sequence Recurrent Networks.* ICML 2018. arXiv:1711.00350.
57. Lake, B. M., & Baroni, M. (2023). *Human-like systematic generalization through a meta-learning neural network.* Nature, 623, 115–121.
58. Lake, B. M., Ullman, T. D., Tenenbaum, J. B., & Gershman, S. J. (2017). *Building machines that learn and think like people.* Behavioral and Brain Sciences, 40, e253.
59. LeCun, Y. (2022). *A Path Towards Autonomous Machine Intelligence.* OpenReview (version 0.9.2).
60. Li, W.-D., et al. (2025). *Combining Induction and Transduction for Abstract Reasoning.* ICLR 2025. arXiv:2411.02272.
61. Mao, J., Gan, C., Kohli, P., Tenenbaum, J. B., & Wu, J. (2019). *The Neuro-Symbolic Concept Learner: Interpreting Scenes, Words, and Sentences From Natural Supervision.* ICLR 2019.
62. McCloskey, M., & Cohen, N. J. (1989). *Catastrophic interference in connectionist networks: The sequential learning problem.* Psychology of Learning and Motivation, 24, 109–165.
63. Minton, S. (1990). *Quantitative results concerning the utility of explanation-based learning.* Artificial Intelligence, 42(2–3), 363–391.
64. Naeini, M. P., Cooper, G. F., & Hauskrecht, M. (2015). *Obtaining Well Calibrated Probabilities Using Bayesian Binning.* AAAI 2015.
65. Parisi, G. I., Kemker, R., Part, J. L., Kanan, C., & Wermter, S. (2019). *Continual lifelong learning with neural networks: A review.* Neural Networks, 113, 54–71.
66. Parr, T., Pezzulo, G., & Friston, K. J. (2022). *Active Inference: The Free Energy Principle in Mind, Brain, and Behavior.* MIT Press.
67. Pearl, J. (2000; 2nd ed. 2009). *Causality: Models, Reasoning, and Inference.* Cambridge University Press.
68. Peng, B., et al. (2023). *RWKV: Reinventing RNNs for the Transformer Era.* Findings of EMNLP 2023.
69. Peng, B., et al. (2025). *RWKV-7 "Goose" with Expressive Dynamic State Evolution.* COLM 2025. arXiv:2503.14456.
70. Plate, T. A. (1995). *Holographic reduced representations.* IEEE Transactions on Neural Networks, 6(3), 623–641.
71. Plotkin, G. D. (1970). *A note on inductive generalization.* Machine Intelligence 5.
72. Rao, R. P. N., & Ballard, D. H. (1999). *Predictive coding in the visual cortex: a functional interpretation of some extra-classical receptive-field effects.* Nature Neuroscience, 2(1), 79–87.
73. Reynolds, J. C. (1970). *Transformational systems and the algebraic structure of atomic formulas.* Machine Intelligence 5.
74. Rissanen, J. (1978). *Modeling by shortest data description.* Automatica, 14(5), 465–471.
75. Rolnick, D., Ahuja, A., Schwarz, J., Lillicrap, T., & Wayne, G. (2019). *Experience Replay for Continual Learning.* NeurIPS 2019.
76. Roye-Azar, et al. (2025). Critical analysis of Tiny Recursive Models. arXiv:2512.11847. (Existence and subject verified; title and findings not reproduced here; consult the paper.)
77. Schmidhuber, J. (2007). *Gödel Machines: Fully Self-Referential Optimal Universal Self-Improvers.* In B. Goertzel & C. Pennachin (Eds.), *Artificial General Intelligence* (pp. 199–226). Springer. doi:10.1007/978-3-540-68677-4_7. (Earlier preprint with a different title: *Goedel Machines: Self-Referential Universal Problem Solvers Making Provably Optimal Self-Improvements*, arXiv:cs/0309048.)
78. Sun, Y., et al. (2025). *Learning to (Learn at Test Time): RNNs with Expressive Hidden States.* ICML 2025. arXiv:2407.04620.
79. Sutton, R. S. (2019). *The Bitter Lesson.* Essay, 13 March 2019. http://www.incompleteideas.net/IncIdeas/BitterLesson.html
80. Taatgen, N. A., & Anderson, J. R. (2002). *Why do children learn to say "Broke"? A model of learning the past tense without feedback.* Cognition, 86(2), 123–155.
81. Trinh, T. H., Wu, Y., Le, Q. V., He, H., & Luong, T. (2024). *Solving olympiad geometry without human demonstrations* (AlphaGeometry). Nature, 625, 476–482. doi:10.1038/s41586-023-06747-5.
82. Udupa, A., Raghavan, A., Deshmukh, J. V., Mador-Haim, S., Martin, M. M. K., & Alur, R. (2013). *TRANSIT: Specifying Protocols with Concolic Snippets.* PLDI 2013.
83. Veness, J., Ng, K. S., Hutter, M., Uther, W., & Silver, D. (2011). *A Monte-Carlo AIXI Approximation.* Journal of Artificial Intelligence Research, 40, 95–142.
84. Wang, G., et al. (2025). *Hierarchical Reasoning Model.* arXiv:2506.21734.
85. Wang, P. (2013). *Non-Axiomatic Logic: A Model of Intelligent Reasoning.* World Scientific.
86. Willsey, M., Nandi, C., Wang, Y. R., Flatt, O., Tatlock, Z., & Panchekha, P. (2021). *egg: Fast and Extensible Equality Saturation.* Proceedings of the ACM on Programming Languages, 5(POPL).

*Found an error in a reference? Please open an issue: a wrong citation is a bug.*
