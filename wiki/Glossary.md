# Glossary

**Offline collection** — Read-only Portuguese article introductions with an index, date and source. See [Offline Library](https://github.com/sesantanajr/Atlas-Genesis/wiki/Offline-Library).

**Personal note** — A shared answer that can be provisional, consolidated, pinned or awaiting a choice between values. See [Memory](https://github.com/sesantanajr/Atlas-Genesis/wiki/Memory).

**Route** — An association between a topic and a URL whose score changes with feedback and time. See [Web research](https://github.com/sesantanajr/Atlas-Genesis/wiki/Research-and-Knowledge).

**Logic notebook** — The statements supplied to the deduction engine in a single [conversation](https://github.com/sesantanajr/Atlas-Genesis/wiki/Conversation).

## Research terminology

**Abstraction** — A learned operator: an ACR template with holes, a polymorphic signature and a compiled closure, promoted to the library by the evolution gate. Named `abs_` + 6 hexadecimal digits of its content identifier. See [Adaptive Cognitive Compilation](https://github.com/sesantanajr/Atlas-Genesis/wiki/Adaptive-Cognitive-Compilation).

**ACC — Adaptive Cognitive Compilation** — The process that turns validated solutions into abstractions: candidate templates, anti-unification, MDL scoring, type inference, compilation, gated promotion.

**ACR — Atlas Cognitive Representation** — The typed, executable internal language of Atlas Genesis. See [Atlas Cognitive Representation](https://github.com/sesantanajr/Atlas-Genesis/wiki/Atlas-Cognitive-Representation).

**Ambiguity analysis** — After a solution is found, a bounded search for alternative programs consistent with the examples; if they behave differently on probe inputs, confidence drops and a query is proposed.

**Anti-unification** — Computing the least general generalisation of two terms (Plotkin 1970; Reynolds 1970): shared structure is kept and differences become holes. Applied to programs (to find templates) and to types (to find polymorphic signatures).

**Anytime curve / anytime AUC** — The fraction of tasks solved correctly within each candidate budget, and the normalised area under that curve on a logarithmic budget axis.

**Archival** — Removing an unused abstraction from the search while keeping its definition resolvable; a gated change.

**Audit chain** — The append-only log in which each entry's SHA-256 hash covers the previous entry's hash; tamper-evident.

**Base (innate) operators** — The 61 operators every instance is born with.

**Behaviours** — The number of distinct output patterns among alternative consistent programs on probe inputs; 1 means no observed ambiguity.

**Break-even** — Learning overhead divided by the per-task test saving: the number of further tasks from the same distribution after which learning has paid for itself, if the saving persists. See [Cognitive Efficiency Index](https://github.com/sesantanajr/Atlas-Genesis/wiki/Cognitive-Efficiency-Index).

**Candidate** — A program whose output values were computed during search (plus one per recall or reuse attempt). The hardware-independent unit of effort.

**CEI — Cognitive Efficiency Index** — A profile of quality, effort, resources, ratios and anytime performance. See [Cognitive Efficiency Index](https://github.com/sesantanajr/Atlas-Genesis/wiki/Cognitive-Efficiency-Index).

**CEI_cpu / CEI_search** — Correct solutions per CPU-second; correct solutions per million candidates.

**Concept id** — The first 16 hexadecimal digits of SHA-1 over `"<kind>:<s-expression>"`; a content-addressed, persistent identifier.

**Consolidation** — The offline phase that compiles recent experience into proposals, gates them, archives unused abstractions, revisits failures and deduplicates episodes.

**Contested fact** — A fact flagged because it contradicts another current fact on a functional predicate; kept until resolved by evidence.

**Controlled language** — The request syntax: examples `input -> output` written as Python literals, separated by `;` or new lines. Not natural-language understanding.

**Corpus** — The latest validated search solution of each task, used for consolidation.

**ECE — Elastic Cognitive Engine** — The reasoning engine: recall, reuse and tiered search. See [Elastic Cognitive Engine](https://github.com/sesantanajr/Atlas-Genesis/wiki/Elastic-Cognitive-Engine). (Not to be confused with *ECE, expected calibration error*.)

**Effort ratio** — In the gate: candidates spent by the candidate library divided by those of the current library, over validation tasks both solve.

**Epistemic status** — `verified`, `reported`, `hypothesis`, `inferred` or `obsolete`.

**Evolution gate** — The empirical, sandboxed validation every self-change must pass: zero regressions, a measurable benefit, authorisation by risk. See [Cognitive Evolution and Safety](https://github.com/sesantanajr/Atlas-Genesis/wiki/Cognitive-Evolution-and-Safety).

**Expected calibration error (ECE)** — Weighted mean gap between confidence and accuracy over confidence bins (Naeini et al., 2015).

**Functional predicate** — A predicate with at most one value at a time; conflicting values are either a succession (later validity) or a contradiction.

**Generalisation rate** — The fraction of tasks whose program is also correct on the hidden examples.

**Hidden examples** — Input/output pairs of a task never shown to the solver; used to score generalisation, as teacher feedback, and by the gate.

**Hole** — A parameter of a template, written `?0`, `?1`, …

**Learning overhead** — Effort spent on training and consolidation (including the gate) by a condition, minus the baseline's effort on the same training tasks.

**Library** — The immutable set of innate operators plus learned abstractions; its version is a hash of the abstractions.

**MDL gain** — Size saved by rewriting the corpus with a template minus the size of the template's body. See [Adaptive Cognitive Compilation](https://github.com/sesantanajr/Atlas-Genesis/wiki/Adaptive-Cognitive-Compilation).

**`min_tasks`** — The number of distinct tasks that must use a template before it can become an abstraction (default 2): abstraction rather than memorisation.

**Motif** — A latent multi-step idiom used by the structured curriculum (for example, sort descending or mirror).

**Observational equivalence (OE)** — Treating programs with identical outputs on all examples as one, and keeping only the smallest.

**Probe inputs** — Fixed inputs used to fingerprint function values and to compare alternative programs.

**Profile** — A named resource configuration (tiers, maximum program size, bank cap, deadlines). See [CPU-First Runtime](https://github.com/sesantanajr/Atlas-Genesis/wiki/CPU-First-Runtime).

**Proposal** — A described self-change (kind, target, risk, payload) submitted to the gate.

**Protected target** — Something the system may never change: `policy`, `resource_limits`, `permissions`, `objectives`, `audit`, `supervision`.

**Query** — The probe input on which alternative hypotheses disagree the most; asking for its output would disambiguate the task.

**Recall** — Exact retrieval of a verified solution for an identical task (same signature).

**Retention** — The fraction of earlier learned tasks still solved, and still generalising, by reasoning alone (recall and reuse disabled).

**Reuse** — Trying known procedures from tasks with the same type signature.

**Revisiting failures** — Retrying previously unsolved tasks with an improved library at a capped budget.

**Risk level** — `low`, `medium`, `high` or `critical`; determines whether a change is auto-approved, waits for a human, or is forbidden.

**Signature (task)** — A content hash of a task's types and examples, used for exact recall. **Type signature** — the task's types written as `(inputs) -> output`.

**Teacher feedback** — Correctness of a training solution on its hidden examples, passed to `feedback()` in the benchmarks.

**Template** — An ACR expression with holes; a candidate body for an abstraction.

**Tier** — One level of the cumulative candidate budgets of the engine.

**UCS — Universal Cognitive Substrate** — The persistent typed graph and tables in SQLite. See [Universal Cognitive Substrate](https://github.com/sesantanajr/Atlas-Genesis/wiki/Universal-Cognitive-Substrate).

**Value bank** — The enumerator's store of distinct programs and their outputs, indexed by size and type, capped by the profile.

**World model** — Learned action effects (as programs) used for prediction, simulation, planning and counterfactuals. See [World Model](https://github.com/sesantanajr/Atlas-Genesis/wiki/World-Model).
