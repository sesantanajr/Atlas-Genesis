<p align="center">
  <img src="https://github.com/sesantanajr/Atlas-Genesis/raw/main/docs/assets/cover.svg" alt="Atlas Genesis — Universal Adaptive Intelligence. One intelligence. Continuous evolution. Minimal computation." width="100%">
</p>

# Atlas Genesis — Universal Adaptive Intelligence

**One intelligence. Continuous evolution. Minimal computation.**

*Em português: [Página inicial em português](Home-pt-BR)*

<p align="center">
  <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/AtlasGenesis-0.3.0-x64-en-US.msi"><img src="https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/download-msi-en.svg" alt="Download Atlas Genesis 0.3.0 for Windows (MSI x64, English)" width="340"></a>
  <br>
  <sub><a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/AtlasGenesis-0.3.0-x64-pt-BR.msi">Portuguese installer</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/SHA256SUMS.txt">SHA256SUMS</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases">All releases</a></sub>
</p>

> **New: v5.0 Phase 0 (experimental).** The v5.0 proposal was checked against the code before anything else of v5.0 is built: eight pre-registered hypotheses, three small prototypes and real measurements. Two hypotheses were not supported. Read [v5 Phase 0](v5-Phase-0).

Atlas Genesis is a long-term research and engineering program built around one testable question: **can a single, integrated, CPU-only cognitive runtime become measurably more competent — and cheaper per correct answer — as it accumulates experience, without a language model, without a GPU and without retraining?**

The current release is **0.3.0**, a research prototype. Its core, from version 0.1.0, tests this question in a deliberately small, fully controlled world: procedurally generated problems over integer lists, strings, integers and small grids, plus deterministic toy environments for world modelling. Version 0.2 added [conversation](Conversation) and the [Windows app](Windows-App); 0.3 added [research with consent](Research-and-Knowledge). Artificial General Intelligence (AGI) and superintelligence (ASI) are treated as long-term research questions — never as results, and never as guaranteed outcomes.

## What v0.1 is

- **One runtime, one identity.** A single Python package (`atlas_genesis`, standard library only, zero third-party dependencies) with one memory, one representation, one library of operators, one reasoning engine and one evolution gate, shared by every domain. There are no per-domain agents.
- **Reasoning as typed program search.** A problem arrives as input/output examples and is solved by synthesising a program in the [Atlas Cognitive Representation](Atlas-Cognitive-Representation) (ACR). The [Elastic Cognitive Engine](Elastic-Cognitive-Engine) spends computation in escalating, resumable budget tiers and stops honestly when the budget is exhausted.
- **Learning as compilation.** Validated solutions are compressed into new, reusable, polymorphic operators by [Adaptive Cognitive Compilation](Adaptive-Cognitive-Compilation) (anti-unification + Minimum Description Length).
- **Evolution under control.** Every change the system proposes to its own cognition passes an [empirical, sandboxed gate](Cognitive-Evolution-and-Safety) that tolerates no regressions, and is versioned, written to a hash-chained audit log and reversible.
- **Persistent memory.** Episodes, procedures, facts with provenance, epistemic status and validity intervals, and every library version live in one SQLite file ([Memory](Memory), [Universal Cognitive Substrate](Universal-Cognitive-Substrate)).
- **Measured efficiency.** Effort is counted in candidate programs evaluated (hardware-independent) and in CPU-seconds, next to peak memory and storage. An energy counter (Linux RAPL) can be read where the hardware exposes one, but energy is not yet part of the results. Local and external token counts are structurally zero ([Cognitive Efficiency Index](Cognitive-Efficiency-Index)).

## v0.1 in numbers

On 120 unseen test tasks (3 seeds), the full system answered **92.5 %** correctly
against **87.5 %** for innate search alone (+5.0 pp, 95 % CI 0.8 to 9.2). It used
**2.5× fewer candidate programs** per correct answer, with no forgetting.

The negative results carry equal weight:

- **The median task is no cheaper.** The saving is concentrated in hard tasks.
- **The evolution gate** spent 58 % of all effort without a measurable benefit at
  this scale.
- **No transfer.** A library learned on lists did not transfer to other domains.
- **Not tied to latent structure.** Gains on tasks without planted structure were
  just as large.

Every number, positive and negative, is on [Benchmarks and Results](Benchmarks-and-Results).

## v5.0 Phase 0 (experimental)

The v5.0 proposal was checked against the code. Its Phase 0 built three small prototypes, with no language model, no GPU and no external API:

- four-valued deduction over the user's statements;
- a pt-BR/English compiler that abstains instead of guessing;
- concepts learned from a few examples that become skills.

All three were measured against pre-registered hypotheses:

- concepts from 4 + 4 examples reached 0.921 accuracy;
- the compiler misread none of 87 sentences but read only 3 of 19 paraphrases;
- deduction over 10,000 facts took 0.48 CPU-s;
- the core needs 25 MB idle.

Two hypotheses were not supported, including the v4.0 premise that a typo keeps at least 0.82 hypervector similarity. The full summary is on [v5 Phase 0](v5-Phase-0); see also [Scientific Hypotheses](Scientific-Hypotheses) and [`research/v5-phase0/`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/v5-phase0/README.md).

## What it is not

- Not a large language model, chatbot, RAG system, agent framework, tool orchestrator or wrapper around third-party models.
- Not natural-language understanding: the language interface is a controlled example syntax plus English glosses of programs.
- Not AGI. Its competence is limited to small programs over a small set of operators.
- Not evidence of consciousness, feelings or subjective experience. "Metacognition" here means calibrated confidence and strategy statistics, nothing more.
- Not yet compared with language models, agents or RAG systems, and not yet evaluated on ARC-AGI. No superiority claim is made.

## Status at a glance

| Component | v0.1 status | Read more |
|---|---|---|
| Atlas Cognitive Representation | Implemented: typed, first-order polymorphic combinator language; 61 base operators; sandboxed, terminating evaluation | [ACR](Atlas-Cognitive-Representation) |
| Elastic Cognitive Engine | Implemented: recall → reuse → tiered resumable search; ambiguity detection with a disambiguating query; explicit limitation reports | [ECE](Elastic-Cognitive-Engine) |
| Adaptive Cognitive Compilation | Implemented: anti-unification + MDL library learning with polymorphic type inference | [ACC](Adaptive-Cognitive-Compilation) |
| Substrate and memory | Implemented: typed graph, episodes, facts with epistemic status and time, versioned library, audit log | [UCS](Universal-Cognitive-Substrate), [Memory](Memory) |
| Continual learning | Implemented for procedural curricula, with retention tests | [Continual Learning](Continual-Learning) |
| Controlled evolution | Implemented for library changes (add / archive an abstraction) | [Evolution and Safety](Cognitive-Evolution-and-Safety) |
| Metacognition | Implemented: calibrated confidence (Brier score, ECE), per-domain strategy statistics | [Metacognition](Metacognition) |
| World model | Minimal: deterministic, fully observable toy environments | [World Model](World-Model) |
| Language | Minimal: controlled example syntax only | [Getting Started](Getting-Started) |
| Own neural components | Not started, by decision (ADR 0008) | [Decision Log](Decision-Log) |
| Evaluation | Procedural benchmarks with ablations, transfer, control, few-shot and resource-profile experiments, plus the full cost of learning | [Benchmarks and Results](Benchmarks-and-Results) |

## Where to start

- **New here?** Read the [Vision and Manifesto](Vision-and-Manifesto), then the [Architecture Overview](Architecture-Overview).
- **Want to run it?** [Getting Started](Getting-Started) — Python ≥ 3.9, nothing else to install.
- **Want to ask it things?** It [researches, cites its sources and learns from its mistakes](Research-and-Knowledge): ask "research how to create a compliance policy in Intune", then tell it what was wrong.
- **Want to talk to it?** The [Conversation](Conversation) learns from your examples and grows its own language with you; on Windows, install the [MSI](Windows-App).
- **Want to watch it learn?** [Atlas Lab](Atlas-Lab) is the local test app: teach tasks, give feedback, train it and run a controlled learning test (`python -m atlas_lab`).
- **Want the evidence?** [Benchmarks and Results](Benchmarks-and-Results), [Scientific Hypotheses](Scientific-Hypotheses) and the generated [results report](https://github.com/sesantanajr/Atlas-Genesis/blob/main/experiments/results/REPORT.md). For v5.0, see [v5 Phase 0](v5-Phase-0).
- **Want to contribute?** [Developer Guide](Developer-Guide) and [Decision Log](Decision-Log).
- **Where does it come from?** [Research Foundations](Research-Foundations) and the [Roadmap](Roadmap).
- **Unsure about a term?** [Glossary](Glossary) and [FAQ](FAQ).

## Ground rules of the project

1. **Hypotheses, not claims.** Every capability statement is tied to a test or an experiment that can fail.
2. **Negative results are results.** Failures, limitations and rejected ideas are documented next to the successes.
3. **No invented evidence.** No fabricated benchmarks, numbers or references. Benchmark numbers are regenerated from raw result files committed to the repository.
4. **Bounded self-improvement.** The system may only propose changes to its own library of abstractions. Its policy, permissions, objectives, resource limits, audit log and supervision are outside its reach.
5. **Full cost accounting.** Efficiency is judged end to end — search, learning, validation and storage — not only at answer time.
