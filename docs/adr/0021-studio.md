# ADR 0021 · Local Studio, native analysis and scoped controls

## Status

Accepted in Atlas Genesis 0.9.0. The Windows MSI ships pinned cryptography, cffi and pycparser wheels for optional pairing. No remote listener starts at installation. The portable launcher uses a separate data folder.

## Context

A personal assistant needs to compare alternatives, cite evidence, keep edits reversible and work on a CPU. The application already has a single cognitive writer, a controlled dialogue, a research permission gate and a Rust scoring library. The publicly described interfaces for [Canvas](https://openai.com/index/introducing-canvas/) and [Artifacts](https://support.claude.com/en/articles/17153992-what-are-artifacts-and-how-do-i-use-them) informed the editing workflow.

## Decision

Extend the existing library with a versioned C ABI. The Python host owns a bounded UTF-8 buffer and the entire output allocation. Rust returns integers, retains no references and performs no I/O. A portable implementation runs if the library or new symbol is absent. The full symbolic engine, knowledge base, worker and approval boundary remain in Python. The new Windows preview launcher is Rust.

Passage retrieval uses byte triples, coverage, mean pairwise Dice similarity and a penalty for redundancy. Ranking values are internal selection scores. They do not estimate the probability that a claim is true. Decision tables use integer weighted totals and repeat the computation without each criterion. Creative variations sample Unicode scalar continuations from the supplied document. This is a small statistical model with no external weights.

Canvas writes use the existing worker, expected revisions and ten full snapshots per dialogue. Clearing removes the snapshots and advances the counter. Other in-memory editors must reload after a conflict. Only an explicit save keeps a document. Local exports are inert during editing. External research goes through the existing consent path. Direct URLs are web evidence. A transient review is built after history persistence, and no result can invoke a system action.

The standalone companion retains its original permission set. A separate optional configuration binds either an in-memory presentation counter or a subset of goal IDs to a paired session. Navigation exposes page position and count only. The local writer rechecks goal scope, session identity, expiry, revision and action. The remote service cannot read a Canvas document or execute scripts.

## Alternatives considered

A full rewrite would discard the tested symbolic baseline before establishing behavioural parity. A hosted model introduces external inference and accounting. A local pretrained language model still needs weights, compute and usually a tokenizer. A general input relay would expose unrelated desktop operations.

## Consequences

The native engine and portable reference require differential tests. The ABI has one unsafe entry point with a documented caller contract. A failed or older library requires rebuilding before using native Studio operations. The editor has one document per conversation. Comparison assumes commensurate ratings. Similarity and sentence patterns miss semantic disagreements. Generated text can be incoherent. The preview is not a general-purpose conversational model. Automatic migration, network provisioning and publication remain outside the preview.

## Revisit when

Repeat the benchmark before moving other hotspots. Require representative Portuguese citation and abstention evaluations before expanding automated synthesis. Require real-device tests, private TLS verification and an independent review before rolling out remote controls.

## References

- [Implementation and measurements](../atlas-studio.pt-BR.md)
- [Differential tests](../../tests/test_studio.py), [Portuguese development set](../../benchmarks/studio_quality.py) and [browser test](../../benchmarks/studio_browser.py)
- Artidoro Pagnoni et al., [Byte Latent Transformer: Patches Scale Better Than Tokens](https://arxiv.org/abs/2412.09871), 2024. The paper illustrates a separate research direction for byte-level neural modelling. Studio does not implement BLT.
