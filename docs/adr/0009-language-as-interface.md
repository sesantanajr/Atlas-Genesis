# ADR-0009: Language as an interface, not as the substrate of thought

**Status:** Accepted — 2026-12-14

## Context

The specification asks for a single cognitive entity whose core uses no
external tokens, whose internal representation is the ACR, and for which
language is a means of communication rather than the medium in which
reasoning happens. Users still need to pose problems and understand answers.

There is also evidence on both sides of the question "can reasoning live in
language?": sequence models have shown systematic failures of compositional
generalisation (Lake & Baroni 2018; Dziri et al. 2023), meta-learning has
produced human-like systematic generalisation in a neural network (Lake &
Baroni 2023), and even large language models have been trained to reason in
a continuous latent space instead of in tokens (Coconut, Hao et al. 2024).
None of this forces a choice for v0.1, but it supports keeping reasoning in
an explicit, executable representation.

## Decision

`language/controlled.py` implements a **controlled language** and nothing
more:

- **Input.** One example per line or separated by `;`, written
  `input -> output`; several inputs are separated by top-level commas; lines
  starting with `#` are ignored. Values are Python literals — integers,
  booleans, strings (single or double quotes) and nested lists — read with
  `ast.literal_eval`, which parses data and never executes code. Strings
  become lists of characters.
- **Output.** Programs are rendered back into English from each operator's
  gloss (`describe`), and values are formatted back into literals
  (`format_value`).
- **No natural-language understanding, no language model, no tokens.** All
  reasoning happens on ACR structures; language is parsed in and rendered out.

## Alternatives considered

| Alternative | Why it was rejected for v0.1 |
|---|---|
| An LLM front-end that translates free text into tasks | Consumes tokens and, usually, GPUs; non-deterministic; puts an unverifiable component in front of a verifiable core. |
| A hand-written grammar for natural-language task descriptions | Large effort for a narrow benefit while the core is still changing; examples are the unambiguous, checkable specification. |
| Semantic parsing of instructions into ACR | A research project of its own; future work once the core is stable. |
| `eval` of user input | Code execution; forbidden in the package by the static safety tests. |

## Consequences

**Positive**

- Safe: parsing is data-only (`test_parser_does_not_execute_code`).
- Deterministic and zero-token: the CEI profile reports local and external
  tokens as structurally zero.
- Explanations are faithful by construction: they are renderings of the
  program that was actually executed, not post-hoc narratives.

**Negative**

- Users must express tasks as input/output examples.
- Compositional glosses can be awkward; for example `(reverse (sort x0))` is
  rendered "the input sorted reversed".
- English only.

**Risks:** the Python documentation warns that `ast.literal_eval` can exhaust
memory or the interpreter stack on very large or deeply nested input; the CLI
does not limit input size (see [security.md](../security.md)).

## Revisit when

- There is a measured need for task statements in free text (e.g. a user study
  or an external benchmark phrased in language).
- An optional local language component can be evaluated with its tokens
  counted by the CEI profile and switched off for the core experiments.
- Explanations need to be validated with users (readability, not only
  faithfulness).

## References

- Lake, B. M., Baroni, M. (2018). *Generalization without Systematicity: On
  the Compositional Skills of Sequence-to-Sequence Recurrent Networks.*
  ICML 2018. arXiv 1711.00350.
- Lake, B. M., Baroni, M. (2023). *Human-like systematic generalization
  through a meta-learning neural network.* Nature 623, 115–121.
- Dziri, N. et al. (2023). *Faith and Fate: Limits of Transformers on
  Compositionality.* NeurIPS 2023. arXiv 2305.18654.
- Hao, S. et al. (2024). *Training Large Language Models to Reason in a
  Continuous Latent Space.* arXiv 2412.06769 (COLM 2025).
