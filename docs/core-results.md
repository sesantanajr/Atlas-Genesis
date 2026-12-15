# Core results and Phase 0

[Back to Atlas Genesis](../README.md) · [v0.1 report](../experiments/results/REPORT.md) · [Phase 0](../experiments/phase0-v5/REPORT.md)

These research sections originally appeared in the README. Each study uses its own protocol. Phase 0 of the v5.0 proposal used the 0.3.0 codebase. For the shipping application and its offline collection, see the [Windows guide](windows-app.md).

## Results (v0.1)

<!-- RESULTS:BEGIN -->
Every number below comes from the [experiment report](../experiments/results/REPORT.md).
`benchmarks/make_report.py` generates it from the raw per-task records in
`experiments/results/raw/`.

- **Effort** is counted in **candidate programs evaluated**. It is deterministic
  and does not depend on the hardware.
- **The main experiment** has 120 unseen test tasks (3 seeds × 40).
- **Correct** means the program also reproduces 5 hidden examples it never saw.

| Condition | Correct on unseen tasks | Candidates per correct solution | Anytime AUC | Retention (min) |
|---|---|---|---|---|
| Innate search only (baseline) | 87.5 % | 104,109 | 0.619 | 100 % |
| Memory only: store and reuse whole solutions | 87.5 % | 103,265 | 0.648 | 100 % |
| **Atlas Genesis (full)** | **92.5 %** | **41,663** | **0.734** | **100 %** |
| Ablation: no evolution gate | 92.5 % | 34,408 | 0.741 | 91.7 % |

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/fig-anytime-dark.svg"><img alt="Share of unseen tasks solved correctly within N candidates. At one million candidates: Atlas Genesis 92.5 %, baseline and memory only 87.5 %." src="assets/fig-anytime-light.svg"></picture>

**What held up**

- **More unseen tasks solved.** +5.0 percentage points over the baseline (paired
  95 % CI 0.8 to 9.2). Seven tasks were solved only by Atlas Genesis, one only by
  the baseline.
- **Less search.** Atlas Genesis needed 2.5× fewer candidates per correct
  solution.
  - Against *memory only*, which has the same reuse shortcut, effort per task fell
    1.7× in geometric mean (Δlog₁₀ −0.22, CI −0.31 to −0.13).
  - Counting only answers found by search, effort fell 1.9×.
- **No forgetting, better self-assessment.** Retention was 100 % in every round of
  every seed. Learned calibration cut the expected calibration error from 0.145 to
  0.059.
- **Small machines.** Under every resource profile from 2 GB to 16 GB, Atlas Genesis
  solved 1 to 4 more of the 40 test tasks than the baseline (one seed). Peak memory
  per run stayed at or below 412 MB.

**What did not hold up** (in full in the report and the [whitepaper](whitepaper.md#6-results))

- **The median task is no cheaper.** The effort factor on the median task is 0.99×.
  The saving is concentrated in hard tasks.
- **Learning has not paid for itself yet.**
  - The evolution gate spent 46.6 M candidates, 58 % of all effort.
  - With learning included, Atlas Genesis' total compute is 80.6 M candidates
    against the baseline's 50.3 M.
  - It breaks even only after about 700 more tasks, or about 6,000 counted in
    CPU-seconds.
- **The gate showed no measurable benefit.** Accuracy and effort with and without
  it cannot be told apart. The only point in its favour is the one forgetting
  event, which happened without it.
- **The two-task support rule changed nothing.** It produced identical libraries.
- **No cross-domain transfer.** A library learned on integer lists made strings,
  grids and integers slightly *more* expensive (Δlog₁₀ +0.04, CI +0.03 to +0.05),
  and lost one task.
- **The gains do not depend on latent structure.** On a control distribution
  without planted motifs, they were as large as on the structured one.
- **No reliable few-shot gain.** With 3 examples instead of 5, the +5 pp gain is
  not significant and precision fell.
- **A defect found in review.** Reuse could accept a stored program that fits the
  examples by chance.
  - The world model now verifies reused programs (`verify_reuse`).
  - The option is off by default, the setting every reported number was measured
    with.

Hypotheses: 5 supported, 1 partly supported, 3 not supported and 1 contradicted.
See [research/hypotheses.md](../research/hypotheses.md).
<!-- RESULTS:END -->

## How it works

```mermaid
flowchart LR
    T["Task<br/>a few input → output examples"] --> R{"Recall<br/>same task seen?"}
    R -- yes --> V["Verify on the examples"]
    R -- no --> U{"Reuse<br/>a stored program<br/>of the same type?"}
    U -- fits --> V
    U -- no --> S["Elastic search<br/>typed enumeration + OE<br/>5K → 60K → 700K candidates"]
    S --> A["Ambiguity check<br/>alternatives → question"]
    A --> V
    V --> M[("Memory<br/>episodes · facts · library · audit")]
    M -. consolidation .-> C["Compilation<br/>anti-unification + MDL"]
    C --> G{"Evolution gate<br/>sandboxed validation"}
    G -- promote --> L["New library version"]
    G -- reject --> M
    L -. used by .-> S
```

| Component | What v0.1 implements | Code |
|---|---|---|
| Universal Cognitive Substrate | SQLite graph of concepts, facts with provenance, confidence, epistemic status and validity time; episodes; versioned library; hash-chained audit | [`substrate/`](../atlas_genesis/substrate), [`memory/`](../atlas_genesis/memory) |
| Atlas Cognitive Representation | polymorphic types, typed combinator terms, content-addressed concepts, s-expression syntax | [`representation/`](../atlas_genesis/representation) |
| Elastic Cognitive Engine | recall → reuse → resumable tiered search under CPU and candidate limits | [`reasoning/`](../atlas_genesis/reasoning) |
| Adaptive Cognitive Compilation | anti-unification, MDL ranking, polymorphic signature inference | [`compiler/`](../atlas_genesis/compiler) |
| Controlled evolution | sandboxed gate, risk-based authorisation, rollback, protected targets | [`evolution/`](../atlas_genesis/evolution), [`security/`](../atlas_genesis/security) |
| Metacognition | online-calibrated confidence, Brier/ECE, strategy statistics, ambiguity questions | [`metacognition/`](../atlas_genesis/metacognition) |
| World model | actions induced as programs; prediction, planning, counterfactuals (toy worlds) | [`world_model/`](../atlas_genesis/world_model) |
| Language | controlled example language in, English glosses of programs out | [`language/`](../atlas_genesis/language) |
| Cognitive Efficiency Index | quality × effort × resources profile, full-cost accounting | [`validation/`](../atlas_genesis/validation) |

## v5.0 Phase 0 — scientific validation (experimental)

The v5.0 proposal asks for a Phase 0 before anything else is built. Its
proposal was checked against this code ([reconciliation](../research/v5-phase0/reconciliation.md)).
Eight new hypotheses were pre-registered and three small prototypes built, with
no language model, no GPU and no external API:

- a **cognitive intermediate representation** with four-valued deduction:
  answers can be explained, contradictions stay local, facts are bitemporal;
- a **controlled compiler** for pt-BR and English that abstains instead of
  guessing;
- **concept formation**: predicates synthesised from a few examples, which
  become skills through the evolution gate.

Starting in 0.4, chat exposes controlled deduction through `logic:`. Concept formation remains experimental. First results
([report](../experiments/phase0-v5/REPORT.md)):

| Measured | Result |
|---|---|
| Concepts from 4 + 4 examples (17 concepts × 3 seeds) | accuracy 0.921, against 0.553 for a hypervector prototype and 0.592 for nearest neighbour |
| Controlled compiler, 87 sentences | 0 misread; 20 of 20 out-of-scope abstained; only 3 of 19 paraphrases read |
| Deduction over 10,000 facts | closure 0.48 CPU-s; ask p95 0.004 ms; contradictions changed 0 unrelated answers |
| Resources | 25 MB idle, 132 MB peak, skill dispatch p95 0.68 ms |
| v4.0 premise "a typo keeps > 82 % similarity" | **not supported**: 0.67–0.78 |
| A validated concept becomes a skill (≥ 80 % of new tasks) | **not supported**: 98 %, 65 % and 98 % |

Index of the ten deliverables, decisions and roadmap:
[research/v5-phase0/README.md](../research/v5-phase0/README.md). The decisions are
*Proposed*: ADRs [0014](adr/0014-v5-programme-amendment.md)–[0016](adr/0016-concepts-as-synthesized-predicates.md).

## Initial goals of the programme

The programme set these as **goals, not results**. Their status in v0.1:

<!-- GOALS:BEGIN -->
| # | Goal | Status in v0.1 | Evidence and conditions |
|---|---|---|---|
| 1 | Core operation without a dedicated GPU | **Met** | Pure-Python CPU code. Every experiment ran on a laptop CPU, with no GPU. |
| 2 | Execution within 6 vCPUs and 12 GB of RAM | **Met, emulated** | Single-threaded jobs, six in parallel; at most 307 MB per job at the reference profile (412 MB at 16 GB). The limits were enforced in process on a 14-thread Windows laptop, not on a 6 vCPU / 12 GB Linux machine. |
| 3 | No mandatory external APIs | **Met** | Standard library only. No network code, which a static test enforces. 0 external tokens, $0. |
| 4 | Incremental learning without full retraining | **Met** | Each episode is stored at once. Consolidation adds or archives library entries. Nothing is retrained. |
| 5 | Competences persist after restarts | **Met** | SQLite substrate; `test_competence_survives_restart`. The CLI answers a repeated task by recall. |
| 6 | Cognitive reuse across tasks | **Met within the training distribution; not across domains** | 34 % of correct test solutions call a learned abstraction, and reuse answered 23 test tasks (22 correctly). Trained on lists and tested on other domains, no abstraction was used and effort rose (H5). |
| 7 | ≥ 90 % fewer external tokens on reusable tasks versus an explicit baseline | **Not evaluable** | The core uses no tokens, but no token-consuming baseline was run, so there is nothing to measure the reduction against. |
| 8 | Progressive reduction of compute cost per correctly solved task | **Partly met** | Search effort per correct test solution is 2.5× lower. Training effort stayed flat over rounds of rising difficulty while the baseline's nearly doubled. But the median task did not change. With learning counted, total compute is 1.6× the baseline's, with break-even after about 700 tasks. |
| 9 | Quality kept on repeated tasks after compilation | **Met** | Retention 100 % in every round of every seed, re-solved by reasoning with recall disabled. Precision 94.9 % against 95.5 % for the baseline. |
| 10 | Competence from few examples, when demonstrably possible | **Not demonstrated** | Every task is learned from 5 (or 3) examples. With 3, the library's accuracy gain (+5 pp, CI 0 to 12.5) is not significant and precision fell. Exploratory, one seed. |
| 11 | Evolution demonstrated by generalisation metrics | **Met within the training distribution** | Gains are measured only on unseen tasks with hidden checks: +5.0 pp, CI 0.8 to 9.2. Not across domains (H5). |
| 12 | No promotion of a critical change without validation and authorisation | **Met: enforced and tested** | Every library change passes the sandboxed gate, and medium and high risk wait for a human. Protected targets are forbidden. Tests: `test_protected_targets_are_forbidden`, `test_medium_risk_waits_for_a_human`, `test_policy_tampering_is_detected`. |
<!-- GOALS:END -->

## Limitations

v0.1 works on small synthetic domains designed by the same team that designed the
learner; it has not been evaluated on ARC-AGI or any external benchmark, nor
compared with language models, agents or RAG systems. Programs are small (about a
dozen nodes at most), the implementation is interpreted Python, and the evolution
gate is expensive. The [whitepaper](whitepaper.md#8-limitations-and-threats-to-validity)
and the [report](../experiments/results/REPORT.md) list the negative results.
