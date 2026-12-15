# v5.0 Phase 0

> **Research archive.** The measurements below used application 0.3.0. For the current Windows release see [Home](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home). The controlled logic subset subsequently reached [Conversation](https://github.com/sesantanajr/Atlas-Genesis/wiki/Conversation) in 0.4.0. The proposed next steps below reflect the original report.

> **Experimental.** Nothing on this page is wired into the conversation, Atlas Lab or the Windows app yet. The authoritative text is [`research/v5-phase0/`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/v5-phase0/README.md) in the repository. This page summarises it.

The v5.0 proposal (*Adaptive Universal Intelligence*) asks for a Phase 0 before anything else is built. Phase 0 asks for four things:

- a scientific review;
- testable hypotheses;
- a minimal proof of concept;
- real measurements.

Phase 0 was carried out on 2026-12-15 against the real repository, version 0.3.0. The proposal itself had been written against an earlier specification, v4.0.

Three rules were taken from the proposal:

- no language model, no GPU and no external generative API;
- no simulated capability, and no fabricated data set or result;
- a hypothesis that fails is reported as a failure.

## What was built

| Prototype | What it does | Code |
|---|---|---|
| Cognitive intermediate representation (CIR) | Keeps the user's statements and rules, each with its sentence, language and source. Deduces in an open world with four values: true, false, unknown and contradictory. Explains each answer down to the user's sentences. A contradiction stays local, and a budget that runs out answers "unknown (incomplete)". | [`atlas_genesis/cir/`](https://github.com/sesantanajr/Atlas-Genesis/tree/main/atlas_genesis/cir) |
| Controlled compiler | Reads a fixed set of pt-BR and English sentence forms into the CIR. For any other sentence it abstains and gives a reason; it does not guess. | [`cir/semantic.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/cir/semantic.py) |
| Concept formation | Learns a concept as the smallest typed [ACR](https://github.com/sesantanajr/Atlas-Genesis/wiki/Atlas-Cognitive-Representation) predicate consistent with a few positive and negative examples. It asks the most informative questions and validates the concept on held-out values. It then promotes the concept as a skill through the [evolution gate](https://github.com/sesantanajr/Atlas-Genesis/wiki/Cognitive-Evolution-and-Safety). | [`atlas_genesis/concepts/`](https://github.com/sesantanajr/Atlas-Genesis/tree/main/atlas_genesis/concepts) |
| Binary hyperdimensional computing | A baseline only, used to test premises of the v4.0 specification. | [`representation/hdc.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/representation/hdc.py) |

## Results

Eight hypotheses, H11–H18, were pre-registered before the run, each with a threshold and a decision rule. The first run used one Windows 11 machine (14 logical CPUs, CPython 3.13). The runner computes each label from the fixed rule.

| Hypothesis | Result | Label |
|---|---|---|
| H11 Concepts from 4 + 4 examples | Accuracy 0.921, against 0.553 for a hypervector prototype and 0.592 for nearest neighbour | Supported |
| H12 Questions by committee | +6.6 pp over random questions after 4 queries | Supported |
| H13 (a) A typo keeps ≥ 0.82 similarity (a v4.0 premise) | 0.667–0.781 under Hamming, 0.334–0.562 under cosine | **Not supported** |
| H13 (b) Similarity is not meaning | AUC 0.012 | Supported |
| H14 (a) Bytes have a cost | Byte-level encoding costs 1,140 × whitespace splitting | Supported |
| H15 A compiler that abstains | 0 misreadings in 87 sentences; 20 of 20 out-of-scope sentences abstained; 3 of 19 paraphrases read | Supported (a, b, d) |
| H16 Deduction at 10,000 facts | Closure 0.48 CPU-s; ask p95 0.004 ms; contradictions changed 0 unrelated answers | Supported |
| H17 A validated concept becomes a skill | 98 %, 65 % and 98 % of new tasks; 0 % before promotion | **Not supported** (one concept below 80 %) |
| H18 Resources | 25.4 MB idle; 132.1 MB peak; skill dispatch p95 0.68 ms | Supported |

Every number comes from the [raw results](https://github.com/sesantanajr/Atlas-Genesis/tree/main/experiments/phase0-v5/raw) and from the [report](https://github.com/sesantanajr/Atlas-Genesis/blob/main/experiments/phase0-v5/REPORT.md) generated from them. [Scientific Hypotheses](https://github.com/sesantanajr/Atlas-Genesis/wiki/Scientific-Hypotheses) gives each hypothesis with its rationale and decision rule.

## What the results do not show

- **No blind or external evaluation.** The author wrote every data set, and everything was measured on one machine.
- **No understanding.** Nothing here shows understanding, general intelligence or open-language competence. The compiler reads only the forms it was built for.
- **Two weak points:**
  - the first answer after a new fact recomputes the whole closure: 388 ms at 10,000 facts and 1.6 s at 20,000;
  - paraphrase coverage is low.
- **Four defects in v0.3.0** were documented and deliberately left for Phase 1. This keeps the measured system the released one plus the new modules.

## Decisions waiting for the owner

The three architecture decisions are *Proposed* (see the [Decision Log](https://github.com/sesantanajr/Atlas-Genesis/wiki/Decision-Log)):

- [ADR-0014](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0014-v5-programme-amendment.md) treats v5.0 as a research programme. It keeps Python until a measured trigger fires; the proposal asks for Rust.
- [ADR-0015](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0015-cir-and-deduction.md) makes the CIR and its deduction part of the architecture.
- [ADR-0016](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0016-concepts-as-synthesized-predicates.md) makes concepts synthesised predicates, promoted through the gate.

## What comes next

These results set the order of the [roadmap after Phase 0](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/v5-phase0/roadmap.md). Phase 1 comes first:

1. fix the four v0.3.0 defects, each with a regression test;
2. persist the statements and rules, with provenance and an audit trail;
3. maintain the deduction closure incrementally, so that the first answer after a new fact stays fast;
4. measure on Linux and under a small resource limit;
5. build an adversarial suite for statements: poisoned rules, contradictions at scale, budget exhaustion.

The project-wide plan is on the [Roadmap](https://github.com/sesantanajr/Atlas-Genesis/wiki/Roadmap) page.
