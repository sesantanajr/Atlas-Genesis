# v5.0 Phase 0 — scientific validation

*Atlas Genesis research programme · 2026-12-15 · developed on branch `feature/v5-fase0`, merged into `main` in [pull request #5](https://github.com/sesantanajr/Atlas-Genesis/pull/5)*

The v5.0 proposal (*Adaptive Universal Intelligence*) asks for a Phase 0 before anything else is built (its §26). This folder contains that Phase 0, carried out against the real repository, which is v0.3.0. The proposal itself was written against the v4.0 specification.

The rules of the proposal were followed:

- the proof of concept runs without a language model, without a GPU and without any external generative API;
- no capability is simulated, and no data set or result is fabricated;
- failed hypotheses are reported as failures.

## The ten deliverables

| # | Deliverable (v5.0 §26) | Where |
|---|---|---|
| 1 | Scientific review based on primary sources | [review.md](review.md), a supplement to the main [literature review](../literature-review.md) |
| 2 | Matrix of testable hypotheses and scientific risks | [hypotheses.md](hypotheses.md): H11–H18, pre-registered, with first-run outcomes; risks R1–R10 |
| 3 | Feasibility of each subsystem | [feasibility.md](feasibility.md); what already existed is in [reconciliation.md](reconciliation.md) |
| 4 | Formal architecture and cognitive contracts | [contracts.md](contracts.md) |
| 5 | Threat model | [docs/security.md](../../docs/security.md): trust boundary for statements, threats T10–T12, control C14, non-guarantee N11 |
| 6 | Architecture decision records | [ADR-0014](../../docs/adr/0014-v5-programme-amendment.md), [ADR-0015](../../docs/adr/0015-cir-and-deduction.md), [ADR-0016](../../docs/adr/0016-concepts-as-synthesized-predicates.md), all *Proposed* |
| 7 | Benchmark protocol | [benchmark-protocol.md](benchmark-protocol.md) |
| 8 | Minimal proof of concept: structured understanding, inference, concept formation, acquiring a new skill | Code: [cir/](../../atlas_genesis/cir/), [concepts/](../../atlas_genesis/concepts/), [representation/hdc.py](../../atlas_genesis/representation/hdc.py). The vertical slice, recorded: [REPORT.md §8](../../experiments/phase0-v5/REPORT.md#8-the-vertical-slice-as-a-transcript) |
| 9 | Real measurements of RAM, CPU, latency and quality | [experiments/phase0-v5/REPORT.md](../../experiments/phase0-v5/REPORT.md), generated from [raw/](../../experiments/phase0-v5/raw/) by [benchmarks/phase0_v5.py](../../benchmarks/phase0_v5.py) |
| 10 | Roadmap prioritised by the results | [roadmap.md](roadmap.md) |

## Results in one table

First run, 2026-12-15, on one Windows 11 machine (14 logical CPUs, CPython 3.13). Labels are computed by the runner from rules fixed before the run.

| Hypothesis | Result | Label |
|---|---|---|
| H11 Concepts from 4 + 4 examples | Accuracy 0.921, against 0.553 for the HDC prototype and 0.592 for 1-NN | Supported |
| H12 Questions by committee | +6.6 pp over random questions after 4 queries, with fewer labels asked | Supported |
| H13 (a) A typo keeps ≥ 0.82 similarity (a v4.0 premise) | 0.667–0.781 under Hamming, 0.334–0.562 under cosine | **Not supported** |
| H13 (b) Similarity is not meaning | AUC 0.012 | Supported |
| H14 (a) Bytes have a cost | Byte-level encoding costs 1,140 × whitespace splitting | Supported |
| H15 Compiler that abstains | 0 misreadings in 87 sentences; 20 of 20 out-of-scope abstained; 3 of 19 paraphrases read | Supported (a, b, d); (c) exploratory |
| H16 Deduction at 10,000 facts | Closure 0.48 CPU-s; ask p95 0.004 ms; 0 unrelated answers changed by contradictions | Supported |
| H17 A concept becomes a skill | 98 %, 65 % and 98 % of new tasks; 0 % before promotion | **Not supported** (one concept below 80 %) |
| H18 Resources | 25.4 MB idle; 132.1 MB peak; skill dispatch p95 0.68 ms | Supported |

What the results mean, and what they do not:

- The prototypes are small and the data sets were written by the author. Nothing here is a blind or external evaluation.
- Nothing here shows understanding, general intelligence or open-language competence.
- The report lists every caveat next to its number.

## Reproducing

```powershell
python benchmarks/phase0_v5.py --workers 6 --force
```

The full run takes about 5 minutes on the measurement machine. It writes `experiments/phase0-v5/raw/` and regenerates `REPORT.md`. A quick smoke test (`--quick`) writes to `experiments/phase0-v5/quick/` instead.

The new modules are covered by the unit tests:

```powershell
python -m unittest discover -s tests
```

## Order of reading

1. [reconciliation.md](reconciliation.md): what the proposal assumed, and what the repository actually is.
2. [hypotheses.md](hypotheses.md), then [REPORT.md](../../experiments/phase0-v5/REPORT.md): what was predicted, and what happened.
3. [feasibility.md](feasibility.md) and [roadmap.md](roadmap.md): what follows from it.
4. [contracts.md](contracts.md), the ADRs, and [review.md](review.md) for the details.
