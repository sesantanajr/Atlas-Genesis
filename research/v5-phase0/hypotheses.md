# Hypotheses — v5.0 Phase 0 (H11–H18)

*Atlas Genesis research programme · v5.0 Phase 0 · pre-registered on 2026-12-15, before the first run of [`benchmarks/phase0_v5.py`](../../benchmarks/phase0_v5.py) · continues the numbering of [research/hypotheses.md](../hypotheses.md) (H1–H10)*

The v5.0 proposal asks Phase 0 to "create small experimental prototypes to validate the riskiest assumptions" (§25) before building the full system. This document fixes what those prototypes must show, how it is measured, and what would count as failure. Status lines are filled in from the generated report, [experiments/phase0-v5/REPORT.md](../../experiments/phase0-v5/REPORT.md), and never from the design.

**About pre-registration. This is not a blind study, and we say so.**

- The text below was written before the runner existed and before any of its numbers were seen.
- Pilots were run during development:
  1. Palindrome and sortedness learned as predicates.
  2. Palindrome formed with query by committee, validated, promoted through the evolution gate and used inside `filter` and `count`.
  3. Three cases chosen for unit tests:
     - "odd length" learned from 1 + 1 examples, then refined to palindrome by one counterexample;
     - "all letters equal" subsumed by palindrome;
     - a random labelling that does not fit a 300-candidate budget.
  4. The semantic compiler checked against the *core* and *dev* sentences only.
- The palindrome concept appears in the pilots and in the suite.
- The paraphrase and out-of-scope sentences were **not** run through the compiler before the final run.
- One person wrote all of the following:
  - the sentence set and the grammar;
  - the concept suite and its reference programs;
  - the word lists for H13 (b).

  The paraphrase set is therefore not a blind test. A blind set written by other people is listed as future work in §5.
- If anything changes after the first run, the first-run numbers stay in the report and the change is appended here with its date.
- **Note added on 2026-12-15, before the full run.** A smoke test of the runner ran first (`--quick`: 3 concepts, seed 7, smaller sizes, results in a separate folder). It ran the compiler on every sentence, including the paraphrase and out-of-scope ones, and its numbers were seen.
  - Nothing in `atlas_genesis/` and nothing in this document's hypotheses changed after it.
  - The compiler is deterministic, so the full run's compiler numbers repeat the smoke test's. They are not a first look.
  - The runner records a SHA-256 of the measured code in the report.
- **Note added on 2026-12-15, after the full run** (code SHA-256 `0c3268f6122aa403`, run started 10:23:52). Four changes were made afterwards. None changed a measured number of H11–H18 or a label. The code fingerprint changes with them, so later runs will not show `0c3268f6122aa403`.
  1. An exploratory section, `refine`, was added and run once. It repeats H17 with the learner's refine-by-counterexample cycle. It was not pre-registered, and its results are reported apart.
  2. The report tables now sort runs by seed. They had listed them in file-name order (11, 23, 7) under a heading that says 7, 11, 23.
  3. The report now spells out how H15 (c) counts the one paraphrase that calls for abstention.
  4. The module docstring of `atlas_genesis/representation/hdc.py` pointed to a file that does not exist. It now points here. No code changed.

---

## 1. Common protocol

- **Runner.** [`benchmarks/phase0_v5.py`](../../benchmarks/phase0_v5.py) writes raw results to `experiments/phase0-v5/raw/` and generates `experiments/phase0-v5/REPORT.md`. One process, one machine; the report records the environment (`compute/meter.py` `environment()`).
- **Profile.** `small-4gb` for every Atlas instance, with an in-memory database:
  - candidate tiers of 2,000, 30,000 and 300,000;
  - maximum program cost 12;
  - 30 CPU-seconds per task.
- **Seeds.** 7, 11 and 23, unless stated otherwise.
- **Statistics.**
  - Paired differences use the bootstrap already used for H1–H10 (`validation/cei.py` `bootstrap_diff`: 2,000 resamples, 95 % percentile interval), over (concept, seed) pairs.
  - Decision labels are those of [research/hypotheses.md §1.3](../hypotheses.md#13-statistics-and-decision-rules): **Supported**, **Not supported**, **Contradicted**, **Inconclusive**, plus **exploratory** for results that carry no label.
- **Measurements.**
  - Latency: wall-clock `time.perf_counter()` per operation, reported as p50 and p95 over at least 200 operations.
  - CPU: `time.process_time()`.
  - Memory: resident set from `compute/meter.py` (`current_rss_mb`, `peak_rss_mb`). On Windows this is the working set.
- **No simulated success.**
  - Oracles that answer the learner's questions are reference functions written in Python. They stand in for a user and are reported as such.
  - Reference ACR programs are used only to check that a concept is expressible. They are never shown to the learner.

---

## 2. Hypotheses

### H11 — Concepts learned as executable predicates generalise from a few examples

- **Statement.** With 4 positive and 4 negative examples, the concept learner ([`concepts/formation.py`](../../atlas_genesis/concepts/formation.py)) reaches a mean held-out accuracy of **≥ 0.90** on the concepts the ACR can express. On the same examples it beats both baselines:
  - an HDC prototype classifier: character trigrams of the value's text, D = 10,000, one bundled prototype per class;
  - a 1-nearest-neighbour classifier using `difflib`'s similarity ratio.
- **Rationale.**
  - An executable definition generalises by construction when the concept is expressible and small.
  - Similarity baselines only interpolate between surface forms.
  - The risk is the inductive bias: the smallest consistent program can be a *different* concept when examples are few (the pilot learned "odd length" from one palindrome).
- **Suite.** The 20 concepts in §3, over strings, integer lists and integers.
  - A concept counts as *expressible* when its hand-written reference ACR program agrees with the Python reference function on every test value. The runner checks this.
  - Three concepts have no known ACR program.
- **Data.**
  - Training: k ∈ {2, 4, 8} positives and k negatives.
  - Test: up to 100 positives and 100 negatives, disjoint from training (balanced to the smaller class when positives are rare).
  - Seeds 7, 11 and 23.
  - A definition that raises an error on a test value counts as wrong there.
- **Operational metric.**
  - Primary: mean accuracy over (expressible concept × seed) at k = 4, and the paired difference against each baseline.
  - Secondary:
    - accuracy by k;
    - the number of concepts learned exactly (accuracy 1.0);
    - CPU-seconds and candidates per concept;
    - the three concepts without a reference program, reported apart.
- **Falsification.**
  - *Not supported* if the mean is below 0.90, or if the CI of the difference against either baseline includes 0.
  - *Contradicted* if a baseline is better and its CI excludes 0.
- **Prediction for concepts without a reference program (exploratory).** No definition, or one that validation marks *contradicted*; accuracy below 0.90.
- **Status (first run): Supported.** Mean held-out accuracy at k = 4 was 0.921 over 17 expressible concepts × 3 seeds. Against the HDC prototype the difference was +36.8 pp [+31.3, +42.0]; against 1-NN, +32.9 pp [+27.4, +38.1]. At k = 2 the mean was 0.672, at k = 8 1.000.
  - *perfect_square* was not expressible: its reference program fails on values above 64 because `range` is capped by the sandbox.
  - The three non-expressible concepts never reached 0.90.
  - Details: [REPORT.md](../../experiments/phase0-v5/REPORT.md) §1.

### H12 — Query by committee needs fewer labels than random queries

- **Statement.** The learner starts from 2 positive and 2 negative examples, with a pool of 300 unlabelled values. Two strategies choose which pool value to ask the oracle about:
  - **QBC:** the value on which the consistent programs disagree most (query by committee);
  - **random:** a random pool value.

  After 4 queries, QBC gives a higher held-out accuracy than random, by **≥ 5 points** on average over expressible concepts.
- **Rationale.**
  - A question is informative when the current hypotheses disagree about its answer.
  - The risk: the committee is only the set of consistent programs that the observationally-equivalent (OE) search keeps. That is a small subset of the version space, so the committee can agree on the whole pool while still being wrong. QBC then stops asking.
- **Operational metric.**
  - Primary: mean accuracy at q = 4, QBC against random (random choices seeded), with the paired bootstrap CI.
  - Secondary: accuracy at q = 2; the number of labels actually used.
- **Falsification.**
  - *Not supported* if the mean difference is below 5 points or its CI includes 0.
  - *Contradicted* if random is better and the CI excludes 0.
- **Status (first run): Supported.** After 4 queries, QBC − random = +6.6 pp [+1.5, +11.8]; after 2 queries, +12.8 pp.
  - QBC asked only 2.04 labels on average, because it stops when the committee agrees on every pool value.
  - The difference therefore comes with *fewer* labels, not the same number.
  - Details: REPORT.md §2.

### H13 — Hypervector similarity is not a guarantee and not meaning (v4.0 premises 1 and 2)

The v5.0 proposal corrects two premises of the v4.0 specification:

- "hypervectors represent semantic understanding automatically";
- "misspellings keep more than 82 % similarity".

These tests measure both premises with the project's own HDC module ([`representation/hdc.py`](../../atlas_genesis/representation/hdc.py)).

- **(a) "A typo keeps more than 82 % similarity".**
  - Setup:
    - Words: distinct words of 4–14 letters from `README.md` and `README.pt-BR.md`.
    - Typo: one random edit (substitution, insertion, deletion or transposition).
    - Encoding: character trigrams with boundary marks, D = 10,000.
  - *Prediction:*
    - Under normalised Hamming similarity (unrelated vectors ≈ 0.5), the mean similarity after one edit is ≥ 0.82 for words of ≥ 10 letters and < 0.82 for words of ≤ 5 letters.
    - Under cosine similarity (unrelated vectors ≈ 0), the mean is < 0.82 in every length bucket.
  - *Falsified* if every length bucket stays at or above 0.82 under both metrics. Bigram and 4-gram encodings, and bytes instead of characters, are reported as sensitivity analyses.
- **(b) "Similarity is understanding".** Two groups of word pairs, 15 per language and group, written before measuring:
  - pairs that differ by one letter and mean different things: *avó/avô*, *desert/dessert*, …;
  - pairs that mean the same and are spelt differently: *carro/automóvel*, *car/automobile*, ….
  - *Prediction:* the different-meaning pairs are, on average, *more* similar than the same-meaning pairs. The area under the ROC curve of "similarity predicts same meaning" is **≤ 0.2**.
  - *Falsified* if the AUC is above 0.5.
- **Status (first run): (a) Not supported.** Mean Hamming similarity after one typo was 0.667 for 4–5 letters and 0.781 for 10–14 letters. Cosine ranged from 0.334 to 0.562.
  - With the pre-registered encoding (character trigrams), no bucket's mean reached 0.82 under either metric. Even long words fall short of the v4.0 premise; 5.4 % of individual 10–14-letter words reached it.
  - The falsification condition (every bucket ≥ 0.82) did not occur either.
  - Of the sensitivity encodings, bigrams (char2) come closest: a Hamming mean of 0.83 for 10–14 letters.
  - **(b) Supported.** AUC was 0.012 (char3, pooled; byte3 0.029; difflib 0.000). Pairs one letter apart with different meanings are *more* similar than pairs with the same meaning.
  - Details: REPORT.md §3.

### H14 — Byte-level processing has a cost; HDC lookup is a trade-off (v4.0 premise 3)

- **(a) "No tokenisation means little processing".** Compare byte-level HDC encoding of `README.md` with whitespace tokenisation of the same text (`str.split`).
  - *Prediction:* HDC encoding costs **at least 10×** more CPU per byte in this implementation.
  - *Falsified* if the ratio is below 10.
- **(b) Typo-tolerant lookup (exploratory).** HDC nearest neighbour against `difflib.get_close_matches`.
  - Vocabulary: the README words. Queries: words with one random edit.
  - Measures: top-1 accuracy and latency (p50 and p95).
  - *Prediction:* HDC top-1 accuracy within 5 points of `difflib`, and a lower p95 latency. This result carries no label.
- **Status (first run): (a) Supported.** Encoding cost 1,140 × `str.split` (11.7 µs per byte).
  - **(b) exploratory:** HDC lookup was right on 85.6 % of queries at p95 4.55 ms; difflib was right on 94.3 % at p95 41.73 ms.
  - Details: REPORT.md §3.

### H15 — A controlled compiler that abstains keeps misreadings rare

- **Statement.** Measured over the 87 scored sentences of [benchmarks/data/phase0_v5_sentences.json](../../benchmarks/data/phase0_v5_sentences.json): 47 core, 20 paraphrase (one of which expects abstention) and 20 out-of-scope. The one dev sentence is excluded.
  - **(a)** Fewer than **5 %** are *misread*: a reading is produced and differs from the expected one, or a reading is produced where abstention was expected.
  - **(b)** At least **90 %** of the out-of-scope sentences are abstained.
  - **(c)** *Exploratory prediction of a limitation:* fewer than half of the paraphrases are read correctly. The grammar does not generalise to constructions it was not written for.
  - **(d)** The language is detected correctly for ≥ 95 % of the sentences read.
- **Caveat.** Core accuracy is *not* evidence of understanding: the grammar was written for those constructions.
- **Falsification.**
  - (a) is *not supported* if misreadings reach 5 %.
  - (b) is *not supported* if abstention on out-of-scope sentences is below 90 %.
  - (d) is *not supported* if detection is below 95 %.
  - (c) is reported without a label.
- **Status (first run): (a) Supported**, 0 misreadings in 87. **(b) Supported**, 20 of 20 out-of-scope sentences abstained. **(d) Supported**, 100 % of 50 sentences read.
  - **(c) exploratory:** 3 of the 19 paraphrases that call for a reading were read correctly, and the one that calls for abstention abstained. The prediction of a limitation held.
  - These numbers repeat the smoke test's, as noted above.
  - Details: REPORT.md §4.

### H16 — Deduction with provenance meets the v5.0 latency target at 10,000 facts, and contradictions stay local

- **Statement.** The test inventory is a synthetic IT inventory with about 10,000 stated facts:
  - servers in production or test, applications depending on servers, servers depending on storage;
  - rules: production → critical, production → requires daily backup, test → not critical, and transitive dependency.

  The claims:
  - **(a)** The closure takes **≤ 2 CPU-seconds**.
  - **(b)** With a warm closure, `ask` p95 is **≤ 20 ms** and `explain` p95 is **≤ 20 ms**. This is the v5.0 target for hot memory retrieval.
  - **(c)** Adding conflicting facts (1 % of the servers stated both production and not critical) changes **no** answer about atoms that do not depend on those servers.
  - **(d)** *Known limitation, measured rather than targeted:* the first answer after a new fact recomputes the whole closure (there is no incremental maintenance). It is predicted to exceed 20 ms at 10,000 facts.
- **Scaling series.** 1,000; 5,000; 10,000; 20,000 facts.
- **Falsification.**
  - (a) and (b) are *not supported* if a threshold is missed at 10,000 facts.
  - (c) is *contradicted* if any unrelated answer changes.
- **Status (first run): (a) Supported**, 0.48 CPU-s at 10,000 facts (0.75 at 20,000). **(b) Supported**, ask p95 0.004 ms and explain p95 0.039 ms. **(c) Supported**, 0 unrelated answers changed at any size.
  - **(d) measured:** the first answer after a new fact, a full recomputation, took p50 388 ms at 10,000 facts and 1,565 ms at 20,000.
  - Details: REPORT.md §5.

### H17 — A validated concept becomes a new skill

- **Statement.** Three concepts are used: palindrome, sorted characters, no repeated characters. Each is formed from 4 + 4 examples, validated on 200 held-out values, and promoted through the evolution gate.
  - After promotion, **≥ 80 %** of 20 new usage tasks per concept are solved: 10 *filter* and 10 *count* tasks with fresh values.
  - With the innate library and the same budget (`small-4gb`), **≤ 20 %** are solved.
- **Rationale.** Filtering or counting by these predicates needs the input twice (*x* = reverse *x*). The ACR's combinators cannot express that without a lambda: there is no S or W combinator. The promoted abstraction supplies it.
- **Falsification.** *Not supported* if fewer than 80 % are solved after promotion, or more than 20 % before.
- **Status (first run): Not supported.** *palindrome* and *no_repeats* reached 98 % after promotion, and 0 % before.
  - *sorted_chars* reached 65 %. With seed 7, its 4 + 4 examples yielded `(is_alpha (last x0))`. Validation contradicted that definition (0.59), so the gate refused it and all 20 of that seed's tasks failed.
  - The innate library solved 0 % of the tasks, as predicted.
  - An exploratory follow-up, not pre-registered, refined with one counterexample. *sorted_chars* then reached 98 %. Details: REPORT.md §6.

### H18 — The Phase 0 core fits the v5.0 resource targets

- **Statement.**
  - **(a)** Idle resident memory is **≤ 150 MB**, measured after importing the core and creating an Atlas (`small-4gb`, in-memory DB), a knowledge base, the compiler and the concept learner.
  - **(b)** Peak resident memory during the light vertical slice (the H17 steps for one concept, plus a 1,000-fact knowledge base) is **≤ 500 MB**.
  - **(c)** Dispatching a known skill is **≤ 100 ms** at p95. "Known skill" means recall of a solved task with the same examples.
- **Falsification.** Any threshold missed. Windows reports the working set and Linux the resident set size (RSS); the platform is recorded.
- **Status (first run): Supported.** Idle 25.4 MB; peak 132.1 MB; dispatch p95 0.68 ms (0.28 ms without recording the episode). Details: REPORT.md §7.

---

## 3. Concept suite (fixed before the run)

Strings use the alphabet `abcAB12`, with lengths 2–7. Length 1 is excluded because a column of one-character strings is read as characters, not strings (`core/task.py`).

| # | Concept | Type | Reference ACR program |
|---|---|---|---|
| 1 | palindrome | string | `(eq x0 (reverse x0))` |
| 2 | starts_upper | string | `(is_upper (head x0))` |
| 3 | ends_digit | string | `(is_digit (last x0))` |
| 4 | all_letters | string | `(eq (count &is_alpha x0) (length x0))` |
| 5 | has_digit | string | `(is_pos (count &is_digit x0))` |
| 6 | no_repeats | string | `(eq (length (unique x0)) (length x0))` |
| 7 | even_length | string | `(is_even (length x0))` |
| 8 | longer_than_3 | string | `(gt (length x0) 3)` |
| 9 | same_ends | string | `(eq (head x0) (last x0))` |
| 10 | sorted_chars | string | `(eq x0 (sort x0))` |
| 11 | sorted_list | list of 0–9, length 1–6 | `(eq x0 (sort x0))` |
| 12 | even_sum | list | `(is_even (sum x0))` |
| 13 | all_even | list | `(eq (count &is_even x0) (length x0))` |
| 14 | has_zero | list | `(is_pos (count &is_zero x0))` |
| 15 | max_above_3 | list | `(gt (maximum x0) 3)` |
| 16 | even | integer 2–2000 | `(is_even x0)` |
| 17 | multiple_of_3 | integer | `(is_zero (mod x0 3))` |
| 18 | perfect_square | integer | `(is_pos (count (eq_k x0) (map &square (range x0))))`: expressible but large |
| 19 | prime | integer | none known: the ACR has no partial application of `mod` |
| 20 | digit_sum_even | integer | none known: there are no digit operations |

Concept 18 is a deliberately hard expressible case. Its reference program has 8 nodes, which is near the edge of the search budget.

---

## 4. Scientific risks

| ID | Risk | What it would do | Where it is measured or mitigated |
|---|---|---|---|
| R1 | **Inductive bias.** The smallest consistent program is a different concept when examples are few. | A wrong definition passes validation if validation does not cover where the two differ. Pilot example: "all letters equal" was learned as `is_even(halve(length(unique x)))`, which is correct only for three or fewer distinct letters. | Held-out validation (H11), counterexample refinement, broader test distributions. |
| R2 | **The committee is a small subset of the version space.** | QBC stops early, or asks uninformative questions. | H12, which also reports the labels actually used. |
| R3 | **A hand-written grammar does not scale.** | Coverage grows only by writing rules; paraphrases fail. | H15 (c). A learned or adaptive parser is future work. |
| R4 | **No incremental maintenance.** | Every new fact recomputes the closure. | H16 (d). |
| R5 | **The same author wrote the system and its tests.** | Evaluation contamination, especially for sentences. | Disclosed. Blind sets are needed (§5). |
| R6 | **Python performance ceiling** (ADR-0001). | Numbers hold for CPython on one laptop and may not transfer. | Effort counts (candidates) are reported next to CPU-seconds. |
| R7 | **Noisy timing** (laptop, frequency scaling, a single run). | Latency percentiles move between runs. | The machine is recorded. Thresholds are an order of magnitude apart where possible. |
| R8 | **Strong negation is not everyday negation.** | "Which servers are not critical?" lists only servers *stated or derived* to be not critical. Everyday language often means "not known to be". | Documented in the session replies and in [contracts.md](contracts.md). |
| R9 | **Similarity read as meaning.** | Near-duplicate strings are treated as the same concept. | H13 (b). v5.0 §5 forbids it. |
| R10 | **A concept's domain is not checked.** | An attached concept decides its predicate for *every* constant, including names outside its domain (`palindromo(srv-db1)` = false). | Documented. Domain conditions are part of the concept contract in [contracts.md](contracts.md). |

---

## 5. What Phase 0 does not test

- ARC-AGI and other external benchmarks.
- Open-domain language understanding.
- Abduction, probabilistic and temporal reasoning beyond bitemporal facts.
- Multimodal perception.
- Memory growth over long runs.
- Adversarial security testing.

The feasibility of the v5.0 subsystems that were not prototyped is assessed in [feasibility.md](feasibility.md).

The sentence set needs a **blind** extension:

- sentences written by people who have not seen the grammar;
- real operator sentences from an IT setting.

That extension must be written before the compiler is changed again.
