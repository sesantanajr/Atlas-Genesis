# The Atlas Genesis Manifesto

> **One intelligence. Continuous evolution. Minimal computation.**

Atlas Genesis is a research programme. It asks a question that the current
mainstream of artificial intelligence mostly answers by scale: *how much of
general problem-solving competence can come from accumulating, compressing and
reusing knowledge, instead of from ever larger models, datasets and clusters?*

We do not know the answer. This manifesto states the principles under which we
look for it. They bind the code, the experiments and the documentation in this
repository.

## Principles

**1. One intelligence.**
Atlas Genesis is a single cognitive entity: one memory, one representation, one
library of abstractions, one learning mechanism, one confidence model and one
history of experience. A new domain is new data and, perhaps, new primitive
operators — never a new agent. What is learned on lists must be available on
strings, grids and numbers, and the experiments must check whether it helps
there.

**2. Learn once, reuse everywhere.**
Every solved problem should make later problems cheaper. The unit of progress is
not the number of benchmarks passed but the *reduction of effort per correct
solution on problems the system has never seen*, at equal or better accuracy.

**3. Minimal computation, measured.**
Computation is spent in proportion to difficulty: recall before reuse, reuse
before search, small search before large search. Effort is measured — candidate
programs evaluated, CPU-seconds, peak memory, storage, and energy where the
hardware exposes it (not yet in v0.1's results) — and reported next to accuracy. A cost moved somewhere else
(pre-training, a hidden API, an offline cluster) still counts.

**4. Abstraction, not memorisation.**
A concept enters the library only if it compresses the solutions of several
distinct tasks and if its benefit is confirmed on held-out validation tasks.
Remembering an answer is useful, but it is recall, and it is reported as recall.

**5. Evolution under evidence.**
The system proposes changes to its own knowledge. Each change is evaluated in a
sandbox, compared with the current version, versioned, written to an append-only
audit log and reversible. Nothing is promoted because the system "believes" it is
better; it is promoted because a test it does not control says so.

**6. Humans keep the controls.**
The system cannot modify its permissions, its safety mechanisms, its objectives,
its resource limits or its supervision. It cannot replicate itself, acquire
infrastructure or execute unrestricted code. Higher-risk changes wait for a human
decision. These limits are enforced in code and tested.

**7. Honesty over appearance.**
When the system cannot solve a task within its budget, it says so and shows what
it tried. When several programs explain the evidence, it reports the ambiguity and
asks the question that would resolve it. Negative results are published next to
positive ones, and goals are never presented as results.

**8. No anthropomorphism.**
"Metacognition" here means statistical self-assessment: calibrated confidence,
strategy statistics, detection of ambiguity. None of it is evidence of
consciousness, feelings or subjective experience, and we will not describe it as
such.

**9. Open, checkable science.**
Every number in the documentation is produced by a script in this repository,
with the seeds, budgets and environment recorded. Every cited work was checked
before being cited. Hypotheses are written down with their falsification criteria
before they are tested.

**10. Accessible by design.**
A programme about efficiency must run on ordinary hardware. The reference machine
is a 6-vCPU, 12 GB RAM computer without a GPU, and smaller profiles (2, 4 and 8 GB)
are first-class targets. Zero external tokens are consumed by the core.

## What we will not do

- Claim AGI, ASI or human-level ability. They are long-horizon research
  questions, not deliverables.
- Publish a benchmark number we did not produce, or a comparison we did not run.
- Tune success criteria after seeing the results to make a goal look achieved.
- Hide failures, regressions or ablations that went against us.
- Let the system expand its own authority.

## How to hold us to it

- [Whitepaper](whitepaper.md) — the hypotheses, method and results.
- [Experiment report](../experiments/results/REPORT.md) — every number, positive
  and negative, with the command that reproduces it.
- [Security guide](security.md) — the threat model and what is *not* guaranteed.
- [Prior-art matrix](../research/prior-art-matrix.md) — what is borrowed, what is
  adapted and what might be new.
