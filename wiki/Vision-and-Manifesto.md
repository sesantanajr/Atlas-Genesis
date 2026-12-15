# Vision and Manifesto

> The full texts live in the repository: the [manifesto](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/manifesto.md) and the [technical and scientific whitepaper](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/whitepaper.md). This page summarises them.

## The vision

Atlas Genesis investigates whether general, cumulative intelligence can be pursued along a different route from the one that dominates today. Instead of scaling a single model trained once on enormous data and then frozen, it studies **one cognitive system that starts small, solves problems, compiles what it learns into reusable mechanisms, and spends computation in proportion to need**.

The long-term ambition is to study a possible path toward Artificial General Intelligence, and eventually beyond. We do not know whether this path leads there. The project's job is to turn that ambition into hypotheses that can be tested — and that can fail.

## Principles

1. **One intelligence.** One identity, one memory, one common representation, one learning mechanism, one reasoning system, one confidence model, one continuous history of experience and one shared library of abstractions. Knowledge acquired in one domain must be able to help another. There is no specialised agent per domain, and adding a domain must not require building one.
2. **CPU-first.** The reference machine is ordinary: an x86-64 or ARM64 processor, 6 vCPUs, 12 GB of RAM, an SSD, Linux and no GPU. Profiles for 2, 4, 8 and 16 GB document what is possible on smaller and larger machines. Growth in intelligence should not require proportional growth in hardware.
3. **A native core with zero tokens.** Internal reasoning operates on executable structures, not on sentences. Language is a channel for communication and knowledge acquisition, not the medium of every internal operation. The v0.1 core consumes no tokens at all, local or external.
4. **Learning as compilation, not storage.** Storing an answer is not understanding it. Competence grows when validated experience becomes a new, reusable operation that makes future problems cheaper — measured on problems never seen before.
5. **Elastic effort.** Simple problems take short paths; novel or ambiguous ones receive more computation, in proportion to need. When resources are insufficient, the system states its limitation instead of inventing an answer or silently lowering its reliability.
6. **Controlled evolution.** The system may propose improvements to its own cognition, but every change is tested in isolation, compared with the current version, versioned, logged and reversible. It may never modify its own permissions, safety mechanisms, fundamental objectives, resource limits or supervision controls, and it may not replicate itself, acquire infrastructure without authorisation or execute unrestricted code.
7. **Full-cost honesty.** A visible cost must not be replaced by an equally large hidden one. Learning, inference, storage, search, validation and maintenance all count.
8. **Science before claims.** Verifiable hypotheses, objective metrics, reproducible experiments, separate training, validation and test sets, ablations and documented negative results. No superiority claim without reproducible evidence; no criteria adjusted to look successful; no invented research, benchmarks or references.

## What we deliberately question

- That intelligence requires giant Transformers, billions of parameters or GPU clusters.
- That tokens are the fundamental unit of intelligence.
- That more parameters necessarily mean more intelligence.
- That storing information is the same as understanding it.
- That calling tools is the same as reasoning.
- That learning new answers is the same as acquiring new cognitive capabilities.
- That unrestricted autonomy is necessary for advanced intelligence.

Questioning is not dismissing. Large neural models are remarkable engineering, and the strongest argument against this project — that general methods which scale with computation tend to beat hand-built structure — is taken seriously (see [Research Foundations](https://github.com/sesantanajr/Atlas-Genesis/wiki/Research-Foundations)). v0.1 tests whether *other* mechanisms can deliver cumulative, measurable efficiency on modest hardware, and reports where they cannot.

## What v0.1 shows — and what it does not

v0.1 is the smallest system in which the central hypothesis can be tested end to end: a representation, a reasoning engine, a persistent memory, a compiler of abstractions, an evolution gate, a confidence model and an evaluation harness, all in one process on one CPU. Its world is tiny — four procedural task domains and toy environments — so it demonstrates *mechanisms*, not general intelligence. What the measurements support, and what they do not, is reported on [Benchmarks and Results](https://github.com/sesantanajr/Atlas-Genesis/wiki/Benchmarks-and-Results); the hypotheses and their failure criteria are on [Scientific Hypotheses](https://github.com/sesantanajr/Atlas-Genesis/wiki/Scientific-Hypotheses).

## Identity

**Atlas Genesis — Universal Adaptive Intelligence.** *One intelligence. Continuous evolution. Minimal computation.*

- *One intelligence*: a single integrated cognitive system rather than a collection of agents.
- *Continuous evolution*: competence accumulates over time through validated, reversible changes.
- *Minimal computation*: as much computation as a problem needs and no more — measured, not asserted.
