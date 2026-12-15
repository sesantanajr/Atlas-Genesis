# Atlas Genesis: cumulative cognitive compilation under CPU constraints

**Technical and scientific whitepaper — v0.1 research prototype**
Atlas Genesis contributors · December 2026

> Status: preliminary. The results below come from small, procedurally generated
> benchmarks designed by the same team that designed the system. They test a
> mechanism; they do not demonstrate general intelligence.

**Abstract.** Atlas Genesis v0.1 is a CPU-only prototype of *cumulative
cognitive compilation*. One system solves small input/output tasks in four domains
(integer lists, strings, integers and grids) by typed program synthesis. It
compresses recurring sub-programs of its own verified solutions into a library of
polymorphic abstractions, using anti-unification ranked by minimum description
length. A change to the library is promoted only after a sandboxed evaluation on
held-out validation tasks shows no regression and a measurable benefit. Effort is
counted as candidate programs evaluated, which is deterministic and
hardware-independent, and the full cost of learning is counted.

On 120 unseen test tasks (3 seeds), the full system answered 92.5 % correctly
against 87.5 % for innate search alone: +5.0 percentage points (paired 95 % CI
[0.8, 9.2]). It needed 2.5× fewer candidates per correct solution. Compared with a
condition that stores and reuses whole solutions but compiles nothing, effort per
task fell 1.7× in geometric mean (Δlog₁₀ = −0.22, CI [−0.31, −0.13]). Retention
stayed at 100 %, and learned calibration reduced the expected calibration error
from 0.145 to 0.059.

Several results were negative or null:

- The savings come from the harder tasks. On the median task, effort did not
  change.
- The evolution gate cost 46.6 M candidates, 58 % of all effort. It showed no
  measurable benefit over an ungated ablation; the only retention drop observed
  happened without it. With learning counted, the system needs about 700 more
  tasks to break even.
- Requiring support from two tasks changed nothing.
- A library learned on lists made search in other domains slightly more
  expensive.
- A control distribution without planted motifs showed gains at least as large as
  the structured one, so the benefit cannot be attributed to latent structure.

The tasks are synthetic and designed by the authors. No external benchmark or
language-model comparison was run. Code, raw per-task data and the report
generator are in the repository.

---

## 1. Introduction

The dominant route to more capable AI systems has been scale: more parameters,
more data, more accelerators. It has worked remarkably well, and the argument
that general methods which exploit computation eventually win is strong (Sutton,
2019). It also has costs that matter for a research programme about efficiency:
training is centralised and expensive, new knowledge usually requires retraining
or ever longer contexts, and the cost of an answer is paid again every time a
similar question is asked.

Atlas Genesis explores a complementary question: **how much problem-solving
competence can a single system obtain by accumulating, compressing and reusing
what it has already worked out, under a fixed CPU budget?** The idea is old —
Soar's chunking (Laird, Rosenbloom & Newell, 1986), ACT-R's knowledge and
production compilation (Anderson, 1982; Taatgen & Anderson, 2002), and, in
program synthesis, library learning systems such as DreamCoder (Ellis et al.,
2021), Stitch (Bowers et al., 2023) and babble (Cao et al., 2023). What we add in
v0.1 is not a new learning principle but an *integrated, measured and governed*
prototype:

1. a single cognitive entity — one typed representation, one memory, one library —
   that solves tasks in four domains by program synthesis;
2. **adaptive cognitive compilation**: recurring sub-programs found by
   anti-unification, ranked by minimum description length, generalised to
   polymorphic operators, and required to be reused across different tasks;
3. an **empirical evolution gate**: no change to the library is promoted unless a
   sandboxed evaluation on held-out validation tasks shows no regression and a
   measurable benefit; every change is versioned, audited in a hash chain and
   reversible, and the system cannot touch its own permissions, limits, objectives
   or supervision;
4. an evaluation protocol that reports accuracy on unseen tasks **with** search
   effort, memory, storage and the *full cost of learning*, including a
   break-even estimate, as a Cognitive Efficiency Index (CEI) profile;
5. reproducible results, negative ones included.

Recent work found that some "library learning" systems do not actually reuse what
they learn (Berlot-Attwell et al., 2024). We take that as a design constraint:
reuse is measured per abstraction, single-task abstractions are ablated, and the
gate demands a benefit on tasks the learner did not train on.

### What this is not

Atlas Genesis v0.1 is not a language model, a chatbot, an agent framework or a
retrieval system, and it is not AGI. Its domains are small and synthetic. Its
"metacognition" is statistical self-assessment and is not evidence of
consciousness, feelings or subjective experience. Long-horizon questions about
AGI or ASI are framed in [research/hypotheses.md](../research/hypotheses.md) as
hypotheses with the evidence they would require.

## 2. Related work in brief

The full critical review, with what Atlas Genesis takes, rejects or defers from
each line of work, is in
[research/literature-review.md](../research/literature-review.md); the
separation between existing, adapted and possibly original elements is in
[research/prior-art-matrix.md](../research/prior-art-matrix.md).

- **Program synthesis from examples.** FlashFill showed practical
  programming-by-example (Gulwani, 2011); see Gulwani, Polozov & Singh (2017) for a
  survey. Observational equivalence — keeping one program per distinct behaviour on
  the examples — prunes bottom-up enumeration (Albarghouthi, Gulwani & Kincaid,
  2013; Udupa et al., 2013).
- **Library learning.** DreamCoder alternates solving with compressing solutions
  into a growing library under a Bayesian objective (Ellis et al., 2021). Stitch
  and babble make compression fast and more expressive (Bowers et al., 2023; Cao et
  al., 2023); LILO adds language models (Grand et al., 2024). Anti-unification —
  computing the least general generalisation of terms — goes back to Plotkin (1970)
  and Reynolds (1970); description-length criteria to Rissanen (1978).
- **Cognitive architectures.** Soar and ACT-R compile deliberate problem solving
  into procedural knowledge; Atlas Genesis' compilation step is a program-level
  analogue under an explicit validation gate.
- **Continual learning.** Neural networks trained sequentially forget (McCloskey &
  Cohen, 1989); regularisation such as EWC mitigates this (Kirkpatrick et al.,
  2017). A symbolic library cannot overwrite old skills in weights, but it can make
  search slower or select wrong generalisations — failure modes we measure.
- **Abstraction benchmarks.** ARC frames intelligence as skill-acquisition
  efficiency (Chollet, 2019); v0.1 does not yet evaluate on ARC-AGI.

## 3. Formal model

### 3.1 Tasks, programs and libraries

A **task** is a pair *T = (E, H)* of visible examples
*E = {(x<sub>i</sub>, y<sub>i</sub>)}* and hidden examples *H*. A **library**
*Λ = B ∪ A* contains base operators *B* (61 total functions over integers,
booleans, characters, lists and grids) and learned abstractions *A*. A
**program** *p* is a typed term over *Λ*, constants and the task inputs
([ACR specification](acr-specification.md)); *|p|* is its number of nodes, where an
abstraction counts as one node.

- *p* **solves** *T* if ⟦p⟧(x) = y for every (x, y) ∈ E;
- *p* **generalises** on *T* if, in addition, ⟦p⟧(x) = y for every (x, y) ∈ H.

Only generalisation counts as success in every experiment.

### 3.2 Search and effort

The engine enumerates programs bottom-up by size, keeping one program per
observable behaviour (the tuple of outputs on the visible inputs; for function
values, the outputs on fixed probe inputs). The **effort** *e<sub>Λ</sub>(T)* is
the number of candidate programs evaluated until a solution is found — a
deterministic, hardware-independent quantity. Search is resumable and runs in
cumulative tiers (e.g. 5 K → 60 K → 700 K candidates on the reference profile)
under a CPU deadline; it stops at the first tier that finds a solution.

**Why compression should help, and why it might not.** If the number of
behaviourally distinct programs of size below *s* grows roughly geometrically,
*N(s) ≈ c·b<sup>s</sup>*, an abstraction that shortens a task's solution by
*Δ* nodes saves a factor of about *b<sup>Δ</sup>* for that task, while every added
operator raises the branching factor *b* for **every** task. The net effect
depends on how often the abstraction is relevant. This is a heuristic argument,
not a theorem; it is the reason the gate measures the effect before promotion.

### 3.3 Compression objective

Given a corpus of verified solutions *P = {p<sub>j</sub>}* (one per solved task), a
candidate **template** *t* is a term with holes, obtained by anti-unifying pairs of
sub-terms. Its gain is

*gain(t) = Σ<sub>j</sub> ( |p<sub>j</sub>| − |rewrite<sub>t</sub>(p<sub>j</sub>)| ) − w · |t|<sub>nh</sub>*

where *rewrite<sub>t</sub>* replaces every instance of *t* by a call to a new
operator, *|t|<sub>nh</sub>* is the number of non-hole nodes (the cost of storing
the abstraction) and *w* = 1. A template is eligible only if
*gain(t) ≥ 1*, it has at most 3 holes and at least 2 non-hole nodes, and it is
used by at least *min_tasks* = 2 **different** tasks. Proposals are chosen
greedily (up to 4 per consolidation), rewriting the corpus after each choice.
The abstraction's type is inferred by anti-unifying the type signatures observed
at its use sites, yielding polymorphic operators such as
`(append ?0 (reverse ?0)) :: [a] -> [a]`, which then apply to lists, strings and
grid rows alike.

### 3.4 Evolution gate

Let *V* be the validation tasks, *L* the current library and *L′ = L ∪ {a}* the
candidate. For every *v ∈ V*, both libraries are evaluated in a sandbox with
recall and reuse disabled: *ok<sub>L</sub>(v)* is true if the found program
generalises, *n<sub>L</sub>(v)* is its effort. With
*R = {v : ok<sub>L</sub>(v) ∧ ¬ok<sub>L′</sub>(v)}* (regressions) and
*ρ = Σ<sub>v∈C</sub> n<sub>L′</sub>(v) / Σ<sub>v∈C</sub> n<sub>L</sub>(v)* over the
tasks *C* that both solve correctly, the proposal is **promoted** iff

*|R| = 0* and ( *Σ ok<sub>L′</sub> > Σ ok<sub>L</sub>* or *ρ ≤ 0.95* ),

and the authorisation policy allows it: low-risk library changes may be
automatic, medium and high risk wait for a human, and changes to protected
targets (policy, resource limits, permissions, objectives, audit, supervision)
are forbidden. Rejected templates are not re-proposed for two rounds; unused
abstractions are archived only through the same gate.

### 3.5 Calibrated confidence

The probability that a returned program generalises is modelled as
*P(correct) = σ(w · φ)* with features *φ* = (bias, size/10, examples/5,
ambiguous, log<sub>2</sub> behaviours, uses abstraction, recalled, reused). The
weights start from a documented prior and are updated online by stochastic
gradient descent on the log-loss (learning rate 0.05, L2 10<sup>−3</sup>) when
feedback arrives. Calibration is measured with the Brier score and the expected
calibration error with 10 equal-width bins (Naeini, Cooper & Hauskrecht, 2015).
If several behaviourally different programs fit the examples, the system reports
the ambiguity and proposes an input on which they disagree.

### 3.6 Cognitive Efficiency Index and full-cost accounting

The CEI is a **profile**, not a single number: generalisation rate, solve rate,
precision, calibration, candidates and CPU-seconds per correct solution,
*CEI<sub>cpu</sub>* (correct solutions per CPU-second), *CEI<sub>search</sub>*
(correct solutions per million candidates), the anytime curve (share correct
within *N* candidates, *N* from 10<sup>3</sup> to 10<sup>6</sup>) with its
normalised area, peak memory, storage, tokens (zero by construction) and cost.

Learning has a price, and it is counted. For a condition *c* compared with the
baseline *b* on the same tasks:

- learning overhead: *O = C<sub>train</sub>(c) + C<sub>consolidation</sub>(c) − C<sub>train</sub>(b)*;
- saving per test task: *S = (C<sub>test</sub>(b) − C<sub>test</sub>(c)) / n<sub>test</sub>*;
- break-even: *O / S* further tasks from the same distribution (if *S > 0*).

*C* is measured in candidates (primary) and CPU-seconds (secondary).
*C<sub>consolidation</sub>* includes every sandboxed evaluation run by the gate
and the revisiting of failed tasks.

## 4. Architecture

```mermaid
flowchart TB
    subgraph Interface
        CL[Controlled language<br/>examples in, glosses out]
        CLI[CLI / Python API]
    end
    subgraph Core[Cognitive core — one entity]
        ECE[Elastic Cognitive Engine<br/>recall → reuse → tiered search]
        ACC[Adaptive Cognitive Compilation<br/>anti-unification · MDL · types]
        META[Metacognition<br/>calibration · ambiguity · strategy stats]
        WM[World model<br/>induced actions · planning · counterfactuals]
        GATE[Evolution gate<br/>sandbox · no regressions · benefit]
    end
    subgraph Substrate[Universal Cognitive Substrate — SQLite]
        MEM[(episodes · facts · concepts<br/>library versions · audit chain)]
    end
    POL[Frozen policy + sandbox limits]
    CLI --> CL --> ECE
    ECE <--> MEM
    ECE --> META
    WM --> ECE
    MEM --> ACC --> GATE --> MEM
    POL -. bounds .-> ECE
    POL -. bounds .-> GATE
```

The programme's components map to the code as follows; the detailed design,
including the twelve-step compilation cycle mapped to functions, is in
[architecture.md](architecture.md).

| Programme component | v0.1 implementation |
|---|---|
| Universal Cognitive Substrate (UCS) | `substrate/graph.py`, `memory/store.py`: typed nodes and edges, facts with provenance, confidence, epistemic status and validity time; contradictions kept and resolved by evidence; episodes; versioned library; hash-chained audit |
| Atlas Cognitive Representation (ACR) | `representation/`: polymorphic types, typed combinator terms, content-addressed concept identities, s-expression syntax |
| Elastic Cognitive Engine (ECE) | `reasoning/`: recall → reuse → resumable tiered search with observational equivalence, CPU deadline and policy caps |
| Adaptive Cognitive Compilation (ACC) | `compiler/`: anti-unification, MDL ranking, polymorphic signature inference, closure compilation |
| Universal memory | episodic (episodes), semantic (facts), procedural (programs, library), temporal (validity intervals), metacognitive (calibrator, strategy statistics), operational (audit, versions) |
| Continual learning | `core/atlas.py`: learning from every episode, consolidation, revisiting failures, retention checks |
| World model | `world_model/model.py`: deterministic toy environments |
| Metacognition | `metacognition/calibration.py` |
| Controlled evolution | `evolution/gate.py`, `security/policy.py` |
| CPU-first runtime | `compute/`: resource profiles 2–16 GB, meters |
| CEI | `validation/cei.py` |
| Own neural components | not in v0.1 ([ADR-0008](adr/0008-no-neural-component-v0-1.md)) |

Technology choices are recorded as architecture decision records in
[docs/adr](adr/README.md). In short: Python standard library only (no
dependencies) for the prototype, SQLite for persistence, no neural component yet,
and a Rust core only if profiling justifies it.

## 5. Experimental protocol

Summarised from [benchmarks.md](benchmarks.md):

- **Domains:** integer lists, strings, integers, small grids; tasks generated from
  hidden programs; 5 visible and 5 hidden examples per task.
- **Splits:** three training rounds of increasing difficulty (10 tasks per domain
  per round), 6 validation tasks per domain (used only by the gate), 10 unseen test
  tasks per domain; splits disjoint by program; seeds 7, 11, 23.
- **Conditions:** `baseline` (innate search only), `memory_only` (store and reuse
  whole solutions), `atlas_full`, and two ablations: `atlas_ungated` (no gate) and
  `atlas_single_task` (*min_tasks* = 1).
- **Secondary experiments:** cross-domain transfer (train on lists only), a control
  distribution without latent motifs, few-shot (3 visible examples), resource
  profiles from 2 to 16 GB, observational-equivalence ablation, memory
  measurement.
- **Statistics:** paired comparisons on identical tasks with bootstrap 95 %
  intervals; effort compared on a log scale.
- **Environment:** a 14-thread hybrid-core laptop CPU under Windows 11, Python
  3.13, no GPU; six single-threaded jobs in parallel. Candidates evaluated are
  deterministic; CPU-seconds are noisy on this machine.

## 6. Results

Every number in this section comes from
[REPORT.md](../experiments/results/REPORT.md), which `benchmarks/make_report.py`
generates from the raw per-task records. Intervals are paired bootstrap 95 %
intervals (2,000 resamples).

*Δlog₁₀* is the mean per-task difference in log₁₀(candidates) over the tasks
that both conditions answered correctly. A negative value favours the second
condition.

The secondary experiments (§6.4) use one seed, seed 7, which was also used during
development. They are exploratory.

### 6.1 Cumulative learning

| Condition | Correct (unseen) | Precision | Candidates per correct | Anytime AUC | Retention (min) | Promoted / rejected |
|---|---|---|---|---|---|---|
| `baseline` | 87.5 % | 95.5 % | 104,109 | 0.619 | 1.00 | — |
| `memory_only` | 87.5 % | 95.5 % | 103,265 | 0.648 | 1.00 | — |
| `atlas_full` | **92.5 %** | 94.9 % | **41,663** | **0.734** | 1.00 | 16 / 15 |
| `atlas_ungated` | 92.5 % | 94.1 % | 34,408 | 0.741 | 0.92 | 31 / 0 |
| `atlas_single_task` | 92.5 % | 94.9 % | 41,663 | 0.734 | 1.00 | 16 / 15 |

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/fig-anytime-dark.svg"><img alt="Share of unseen tasks solved correctly within N candidates, by condition" src="assets/fig-anytime-light.svg"></picture>

**Accuracy (H2).** The full system solved 5.0 pp more unseen tasks than the
baseline (CI [0.8, 9.2]). Seven tasks were solved only by `atlas_full` and one only
by `baseline`.

- **Per seed** (7, 11, 23): 92.5 / 90.0 / 95.0 % against 85.0 / 82.5 / 95.0 %.
- **Over the budget.** The anytime curves separate from 3,000 candidates upwards.
  At 10,000 candidates the full system has solved 75.8 % of the tasks and the
  baseline 57.5 %. At 1,000,000 the figures are 92.5 % and 87.5 %.
- **By domain.** Integer lists gained most (63.3 → 80.0 %), then strings
  (90.0 → 93.3 %). Grids (96.7 %) and integers (100 %) were at or near their
  ceiling.

**Effort (H1).** Candidates per correct solution fell from 104,109 to 41,663
(2.5×). Over the 104 tasks that both answered correctly, Δlog₁₀ = −0.806
[−1.030, −0.583] against the baseline and −0.218 [−0.312, −0.127] against
`memory_only`. Four qualifications matter:

1. **Reuse inflates the comparison with the baseline.** Reuse answers skip the
   ambiguity check that costs every search answer at least 2,000 candidates. Reuse
   answered 23 test tasks in both learning conditions, 22 of them correctly. This is
   why `memory_only` alone shows Δlog₁₀ = −0.582 against the baseline while its
   total test effort barely moves (10.84 M against 10.93 M candidates).
2. **The search saving comes from the library.** Restricted to tasks that both
   conditions solved correctly *by search*, `atlas_full` against `baseline` gives
   −0.276 [−0.404, −0.165] (82 tasks), and `memory_only` against `baseline` gives
   +0.002.
3. **The median task is unchanged.** The median effort factor is 0.99× (0.98× for
   search answers only), so on the median task the larger library costs slightly
   *more*. The saving lies in the tail of hard tasks, which dominate the totals.
   Integers became 10 % more expensive (434 K → 478 K candidates); no learned
   abstraction is relevant to them.
4. **One task was lost to the wider search.** The baseline found a 6-node grid
   program after 441,930 candidates. With the larger library, `atlas_full` ran out
   of its 700,000-candidate budget first. This is the utility cost of a library in
   its purest form.

**Training dynamics.** Training rounds get harder, with 2–3 composed stages.

| Round | `baseline` effort | `baseline` training accuracy | `atlas_full` effort | `atlas_full` training accuracy |
|---|---|---|---|---|
| 1 | 8.9 M | 85.8 % | 8.9 M | 85.8 % |
| 2 | 14.0 M | 80.8 % | 10.9 M | 85.8 % |
| 3 | 16.5 M | 80.0 % | 9.7 M | 85.0 % |

Revisiting failed tasks after a promotion solved 11 of them.

**Abstractions.** `atlas_full` promoted 5, 7 and 4 abstractions in the three seeds,
and 34.2 % of its correct test solutions call at least one.

- **Polymorphic use.** The most used are polymorphic and serve every list-like
  domain. `(append ?0 (reverse ?0)) :: [a] -> [a]` appears in correct test solutions
  for integer lists (4), strings (4) and grids (8), and `(reverse (sort ?0))`
  likewise (5, 6, 1).
- **Higher-order and nested.** Higher-order abstractions such as
  `(map ?0 (filter ?1 ?2))` appeared, and so did abstractions defined in terms of
  other abstractions. The report lists all of them per seed.

**Retention (H8).** `atlas_full` re-solved every sampled earlier task, by
reasoning with recall disabled, in every round of every seed.

### 6.2 The cost of learning, the gate and the support threshold

| Condition | Training | Consolidation & gate | Test | Total | Break-even (tasks) |
|---|---|---|---|---|---|
| `baseline` | 39.4 M | 0 | 10.9 M | 50.3 M | — |
| `memory_only` | 39.0 M | 0 | 10.8 M | 49.8 M | 0 |
| `atlas_full` | 29.4 M | 46.6 M | 4.6 M | 80.6 M | ≈ 700 |
| `atlas_ungated` | 25.7 M | 1.9 M | 3.8 M | 31.4 M | 0 |

Effort is in candidates, summed over the 3 seeds. Break-even counts further tasks
from the same distribution (§3.6). Measured in CPU-seconds instead, break-even is
about 6,000 tasks for `atlas_full` and about 840 for `atlas_ungated`.

- **Learning made training cheaper.** It cut the effort of solving the training
  tasks by 25 % (39.4 M → 29.4 M).
- **The gate costs more than everything else combined.** It re-solves the 24
  validation tasks in a sandbox for every proposal. That cost 46.6 M candidates,
  58 % of everything `atlas_full` spent. Without the gate, learning repays itself
  within the training phase.
- **The gate's value is not demonstrated at this scale (H3).** On test tasks,
  `atlas_full` and `atlas_ungated` cannot be told apart: Δ correct 0.0 pp
  [−2.5, 2.5] and Δlog₁₀ +0.015 [−0.018, +0.056]. The gate kept 98 % of the ungated
  effort reduction while promoting half as many abstractions (16 against 31).
- **One point in the gate's favour.** The only retention drop in the experiment
  happened without it: `atlas_ungated`, seed 7, round 3, 11 of 12 tasks, right
  after its library grew to 11 abstractions.
- **The gate's decisions are noisy.** Its validation set has only 24 tasks.
  `(reverse (sort ?0))` was promoted in seeds 11 and 23 but rejected in seed 7
  (effort ratio 1.008). `(transpose (reverse ?0))` was promoted in seed 11 and
  rejected in seed 23.
- **The support threshold had no effect (H4).** `atlas_single_task`
  (*min_tasks* = 1) produced libraries identical to `atlas_full` in every round of
  every seed. With *w* = 1, the condition *gain* ≥ 1 already requires at least two
  occurrences of a template. In these corpora, repeated occurrences within one task
  never decided a selection.

### 6.3 Calibration (H7)

Learned calibration improved on the prior in every condition. For `atlas_full`,
over its 117 solved test tasks, the expected calibration error fell from 0.145 to
0.059 and the Brier score from 0.102 to 0.064.

### 6.4 Secondary experiments (exploratory, one seed)

| Experiment | Condition | Correct | Precision | Candidates per correct | Paired Δ correct (pp) | Paired Δlog₁₀ | Median effort factor |
|---|---|---|---|---|---|---|---|
| Transfer: train on lists, test on other domains (30 tasks) | `baseline` | 90.0 % | 100 % | 132,026 | | | |
| | `atlas_full` | 86.7 % | 100 % | 143,144 | −3.3 [−10.0, 0.0] | **+0.037** [+0.025, +0.051] | 0.92× |
| Control: no planted motifs (40 tasks) | `baseline` | 90.0 % | 97.3 % | 97,709 | | | |
| | `atlas_full` | 95.0 % | 100 % | 45,000 | +5.0 [0.0, 12.5] | −0.919 [−1.305, −0.555] | 2.11× |
| Few-shot: 3 examples instead of 5 (40 tasks) | `baseline` | 75.0 % | 88.2 % | 167,479 | | | |
| | `atlas_full` | 80.0 % | 84.2 % | 64,373 | +5.0 [0.0, 12.5] | −1.391 [−1.892, −0.876] | 16.7× |
| Reference: structured tasks, 5 examples, same seed (40 tasks) | `baseline` → `atlas_full` | 85.0 → 92.5 % | 97.1 → 97.4 % | 148,664 → 62,544 | +7.5 [0.0, 17.5] | −0.641 [−1.016, −0.288] | 0.98× |

**Transfer (H5): contradicted.** The library learned on integer lists made the other
domains slightly more expensive and lost one grid task. No correct test solution
used a learned abstraction.

- **The predicted ordering failed too.** Grids, where the largest benefit was
  expected, show the largest cost (median factor 0.79×), ahead of strings (0.97×)
  and integers (0.96×).
- **The signatures never generalised.** The four abstractions learned from lists
  kept integer-list signatures. Polymorphism arises only from use sites of
  different types, and a single-domain curriculum provides none.
- **They only widened the search.** This is the utility problem.

**Control (H6): not supported.** Removing the planted multi-step motifs did not
remove the benefit. Control tasks are still compositions of the same primitive
stages, so short compositions recur by chance and the compiler exploits them; for
example, `(take 2 ?0)` was used in 10 stored training solutions. This control
cannot separate latent structure from regularities of the task generator.

**Few-shot (H9): not supported.** The accuracy gain with 3 examples is not
significant.

- **The manipulation worked.** Precision fell for both conditions compared with
  5 examples.
- **More answers, less precise.** The full system answered more often (95 %
  against 85 %) but less precisely (84.2 % against 88.2 %). This fits a library that
  makes familiar programs easier to find, wrong ones included.
- **Effort fell sharply,** 16.7× on the median task.

**Resource profiles.** Under every profile from 2 GB to 16 GB (one seed), the full
system solved 1 to 4 more of the 40 test tasks than the baseline, with fewer
candidates per correct solution.

- **Library against budget.** With the 4 GB profile (300 K candidates per task) it
  solved 92.5 %. That is more than the baseline with the 16 GB profile, which allows
  1 M candidates per task and reached 87.5 %.
- **Total cost.** Its total effort for the suite, learning included, was about
  twice the baseline's under every profile.
- **Memory.** Peak resident memory per job was 111–412 MB. The worst-case value
  bank of one search is 10–13 % of the profile's RAM.

**Observational equivalence (H10): supported.** With observational equivalence, all
13 tasks are solved within 300,000 candidates; without it, 12 are. On the tasks
both settings solve, it needs fewer candidates on 11 and the same number on 1, up
to 10× fewer (`evens-doubled`). It keeps up to 36× fewer bank entries.

### 6.5 Hypotheses

| ID | Hypothesis | Status |
|---|---|---|
| H1 | Compilation reduces effort on unseen tasks | Supported (on average; the median task is unchanged) |
| H2 | More unseen tasks solved within the same budget | Supported |
| H3 | The gate is safe and keeps most of the benefit | (a) and (b) hold; its value is not demonstrated at this scale |
| H4 | Multi-task support beats single-task abstractions | Not supported (identical libraries) |
| H5 | Transfer from lists to other domains | Contradicted (exploratory) |
| H6 | Gains depend on latent structure | Not supported (exploratory) |
| H7 | Learned calibration beats the prior | Supported |
| H8 | No forgetting | Supported |
| H9 | The library helps with few examples | Not supported (exploratory) |
| H10 | Observational equivalence is necessary for efficiency | Supported (exploratory) |

The criteria and the full evidence are in
[research/hypotheses.md](../research/hypotheses.md).

## 7. Discussion

**What the evidence supports.**

- **A budget that goes further.** Within its training distribution, compiling
  recurring sub-programs into a typed library made a fixed search budget go
  further. More unseen tasks were solved, and the hard ones were reached sooner.
- **Not explained by memory.** Storing solutions does not explain the effect. The
  memory-only condition had the same reuse shortcut and gained nothing in accuracy
  or search effort.
- **Polymorphism worked.** One learned operator served lists, strings and grid
  rows.
- **Nothing lost, better confidence.** Nothing learned was lost, and confidence
  became better calibrated with feedback.

**Where the effect lives.** The heuristic argument of §3.2 predicts the observed
shape.

- **Two opposite effects.** An abstraction that shortens a deep solution saves a
  large factor on that task. Every added operator slightly widens the search for
  every other task.
- **Easy tasks pay a little.** Most test tasks are easy and are found in the first
  tier, where the library costs a little.
- **Hard tasks dominate.** A few hard tasks drop from hundreds of thousands of
  candidates to a few thousand, and they dominate the totals.

The gap between mean and median is part of the result, not noise. It is also why
a cheap per-task predictor of *which* operators to try is the next item on the
roadmap.

**Where it failed.**

- **No transfer.** Learning in one domain did not help the others. A library is
  only as general as the types it has seen used, and abstractions irrelevant to a
  domain are pure cost there.
- **Structure is hard to remove.** The control experiment shows that latent
  structure is hard to remove from a compositional generator: recurring short
  compositions are structure too. Only an externally designed benchmark can show
  how much of the benefit survives outside distributions we built.
- **A library is also a bias.** The few-shot result suggests it makes familiar
  programs easier to find, wrong ones included.

**The gate.** As a safety mechanism, the gate did its job. By construction, no
promotion regressed a validation task, and retention stayed at 100 %. Every
decision is audited and reversible.

As an optimiser, the gate has not yet justified itself:

- **Cost.** It cost more than everything else combined.
- **No measurable gain.** It produced no measurable improvement over promoting
  every proposal that met the MDL criteria.
- **Noise.** Its small validation set makes its decisions noisy.

Cheaper designs are an open problem worth solving before scaling, for example:

- evaluating only the validation tasks a proposal can affect;
- sharing per-task results across proposals;
- a sequential statistical test.

The gate stays, because the programme requires that no change be promoted without
validation. Its cost is now measured rather than assumed.

**A defect found in review.** While writing the world-model tests, we found that
reuse accepts a stored procedure that fits the visible examples without checking
whether competing programs also fit. With prior experience, the world model then
learned a wrong action model from a single observation.

The fix, `verify_reuse`, runs a bounded search for alternatives and reports the
ambiguity:

- **In the world model** it is on.
- **In the benchmarks** it stays off. That is the setting all reported numbers were
  measured with, and its effect there has not been measured.
- **Measured precision.** Reuse was right on 22 of 23 test tasks.

**Relation to the programme's goals.** The status of each of the twelve initial
goals, with its conditions, is in the
[original goals](core-results.md#initial-goals-of-the-programme).

## 8. Limitations and threats to validity

- **Synthetic, author-designed tasks.** The structured distribution plants
  reusable motifs; it is designed so that abstraction *can* help. The control
  distribution and the transfer experiment probe this, but only an external
  benchmark can settle it. ARC-AGI has not been attempted.
- **Small DSL, small programs.** Solutions have at most a dozen nodes; the base
  operators were chosen with the domains in mind.
- **Sample size.** Three seeds for the main experiment, one for the secondary
  experiments.
- **No language-model comparison.** The programme asks for comparisons with small
  and frontier language models, agents and RAG systems; none were run. The goal of
  a 90 % reduction of external tokens therefore cannot be evaluated: the core uses
  zero tokens, but there is no token-consuming baseline to compare with.
- **Measurement.** CPU-seconds are noisy on the hybrid laptop CPU used; energy
  could not be measured (no readable RAPL counter). The reference environment
  (Linux, 6 vCPUs, 12 GB) was emulated by in-process limits, not reproduced.
- **Python performance.** Absolute speeds reflect an interpreted prototype.
- **Effort accounting.** Effort includes the ambiguity check, at least 2,000
  candidates per search answer, which reuse answers skip. Comparisons involving
  reuse therefore mix two effects, so search-only comparisons are reported
  alongside them.
- **Means and medians.** The mean of per-task log-ratios and the median tell
  different stories (§6.1), and totals are dominated by a few hard tasks.
- **Reuse is not verified by default.** A stored program that fits the visible
  examples by chance can be accepted (§7). `verify_reuse` closes this, but it is
  off in the benchmarks and its effect on them is unmeasured.
- **Seed 7 is not blind.** It was used in development (the pilot and tuning run)
  and by every secondary experiment.
- **The gate as implemented.** Its validation set is small (24 tasks), so its
  decisions are noisy. Its 58 % share of total effort describes this implementation
  (every proposal is evaluated on the full validation set), not gates in general.

## 9. Safety and governance

Self-improvement is restricted to the content of the library, by design:

- the policy object is frozen and fingerprinted; resource limits, permissions,
  objectives, audit and supervision are protected targets that no proposal may
  change;
- every proposal passes through risk-based authorisation and the empirical gate;
  medium- and high-risk changes require a human decision;
- all changes are versioned, audited in an append-only hash chain and reversible
  by rollback;
- the DSL is total (no recursion, no I/O); programs are compiled to closures, never
  to host code; no `eval`/`exec`, no network, no subprocesses — enforced by static
  tests;
- the system does not replicate itself, acquire infrastructure or execute
  unrestricted code.

The threat model and the explicit non-guarantees (for example, an audit chain
without an external anchor can be recomputed by someone with write access to the
database file) are in [security.md](security.md).

## 10. Research agenda

In order of expected information gain: more seeds and larger suites; an external
benchmark (ARC-AGI) with a grid-DSL extension; a small, CPU-friendly learned model
that predicts which operators a task needs, trained only on the system's own
episodes; higher-order abstractions and library refactoring; a cheaper gate;
profiling and, if justified, a Rust search core; stochastic world models; the
language-model, agent and RAG baselines required by the programme; energy
measurement on Linux; independent replication. See [ROADMAP.md](../ROADMAP.md).

## References

- Albarghouthi, A., Gulwani, S., & Kincaid, Z. (2013). Recursive program synthesis. *CAV 2013*.
- Anderson, J. R. (1982). Acquisition of cognitive skill. *Psychological Review*, 89(4), 369–406.
- Berlot-Attwell, I., Rudzicz, F., & Si, X. (2024). Library learning doesn't: The curious case of the single-use "library". arXiv:2410.20274.
- Bowers, M., Olausson, T. X., Wong, L., Grand, G., Tenenbaum, J. B., Ellis, K., & Solar-Lezama, A. (2023). Top-down synthesis for library learning. *POPL 2023* (PACMPL 7).
- Cao, D., Kunkel, R., Nandi, C., Willsey, M., Tatlock, Z., & Polikarpova, N. (2023). babble: Learning better abstractions with e-graphs and anti-unification. *POPL 2023* (PACMPL 7).
- Chollet, F. (2019). On the measure of intelligence. arXiv:1911.01547.
- Ellis, K., Wong, C., Nye, M., Sablé-Meyer, M., Morales, L., Hewitt, L., Cary, L., Solar-Lezama, A., & Tenenbaum, J. B. (2021). DreamCoder: Bootstrapping inductive program synthesis with wake-sleep library learning. *PLDI 2021*. doi:10.1145/3453483.3454080.
- Grand, G., Wong, L., Bowers, M., Olausson, T. X., Liu, M., Tenenbaum, J. B., & Andreas, J. (2024). LILO: Learning interpretable libraries by compressing and documenting code. *ICLR 2024*. arXiv:2310.19791.
- Gulwani, S. (2011). Automating string processing in spreadsheets using input-output examples. *POPL 2011*.
- Gulwani, S., Polozov, O., & Singh, R. (2017). Program synthesis. *Foundations and Trends in Programming Languages*, 4(1–2).
- Kirkpatrick, J., et al. (2017). Overcoming catastrophic forgetting in neural networks. *PNAS*, 114(13).
- Laird, J. E., Rosenbloom, P. S., & Newell, A. (1986). Chunking in Soar: The anatomy of a general learning mechanism. *Machine Learning*, 1(1), 11–46.
- McCloskey, M., & Cohen, N. J. (1989). Catastrophic interference in connectionist networks: The sequential learning problem. *Psychology of Learning and Motivation*, 24.
- Naeini, M. P., Cooper, G. F., & Hauskrecht, M. (2015). Obtaining well calibrated probabilities using Bayesian binning. *AAAI 2015*.
- Plotkin, G. D. (1970). A note on inductive generalization. *Machine Intelligence 5*.
- Reynolds, J. C. (1970). Transformational systems and the algebraic structure of atomic formulas. *Machine Intelligence 5*.
- Rissanen, J. (1978). Modeling by shortest data description. *Automatica*, 14(5).
- Sutton, R. S. (2019). The bitter lesson. Essay, 13 March 2019.
- Taatgen, N. A., & Anderson, J. R. (2002). Why do children learn to say "broke"? A model of learning the past tense without feedback. *Cognition*, 86(2), 123–155.
- Udupa, A., Raghavan, A., Deshmukh, J. V., Mador-Haim, S., Martin, M. M. K., & Alur, R. (2013). TRANSIT: Specifying protocols with concolic snippets. *PLDI 2013*.

The complete bibliography is in
[research/literature-review.md](../research/literature-review.md).
