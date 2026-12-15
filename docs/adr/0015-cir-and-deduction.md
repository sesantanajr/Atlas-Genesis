# ADR-0015: A cognitive intermediate representation with four-valued deduction, read by a controlled compiler that abstains

**Status:** Proposed — 2026-12-15

## Context

Until v0.3, nothing in Atlas Genesis could take rules from a user and derive new facts from them:

- the world model learns the effects of actions from interventions;
- the knowledge base stores cited text and ranks it with BM25;
- the dialogue maps sentences to tasks and commands. It stores the facts a user states, with validity times ([ADR-0012](0012-conversation-and-windows-app.md)), but it draws no inferences from them.

A sentence such as "Todo servidor de produção é crítico" ("Every production server is critical") had nowhere to go.

v5.0 asks for three things:

- a cognitive intermediate representation, the CIR (§5);
- a semantic compiler from Portuguese and English into it (§6);
- a reasoner that is deductive, inductive, abductive, temporal and probabilistic, with budgets (§9).

It also asks for a computational global workspace (§4). [ADR-0009](0009-language-as-interface.md) already fixes language as an interface and not the substrate of thought.

Phase 0 built and measured a minimal version (H15, H16). The formal semantics and the component contracts are in [contracts.md](../../research/v5-phase0/contracts.md).

## Decision

Proposed:

1. **CIR v0.1** ([cir/model.py](../../atlas_genesis/cir/model.py)).
   - Ground and non-ground atoms, with strong negation.
   - Range-restricted Horn rules.
   - Queries and goals.
   - Every statement keeps its source sentence, its language and the names the user used.
2. **A deductive reasoner** ([cir/reasoner.py](../../atlas_genesis/cir/reasoner.py)).
   - It evaluates by semi-naive forward chaining, under the open-world assumption. What is not derivable is *unknown*, not false.
   - Answers take Belnap's four values: true, false, both and unknown. A contradiction is reported, and it stays local (property P2).
   - When the budget runs out, a missing answer is reported as "unknown (incomplete)", never as false.
   - Every literal has a witness: the fact or the rule instance that first derived it.
   - Facts are bitemporal: valid time and record time.
   - A learned concept is attached as a computed predicate. It is labelled as such in explanations.
3. **A controlled compiler that abstains** ([cir/semantic.py](../../atlas_genesis/cir/semantic.py)).
   - Its grammar for pt-BR and English is written by hand.
   - When no rule covers a construction, the compiler abstains and says why. It never guesses.
   - Predicate names come from the user's words. A few relations are canonical across languages (`depends_on`, `requires`).
   - Similar names are flagged and never merged.
4. **A plain session loop instead of a global workspace** ([cir/session.py](../../atlas_genesis/cir/session.py)). Whether a workspace is needed is a later hypothesis, not a requirement.
5. **The knowledge base is held in memory in Phase 0.** Only promoted concepts persist, through the library. Persistence belongs to Phase 1.

## Alternatives considered

| Alternative | Why it was not chosen |
|---|---|
| Closed world, negation as failure | Atlas is told facts by people. That nothing was said does not make a thing false. |
| Default negation, answer-set programming | With defaults, adding one fact can withdraw an earlier answer, and that is harder to explain. Stratified defaults can be added once real use shows a need ("normally"). |
| Two-valued logic that rejects contradictory input | One wrong statement would block every later one. Four values keep the contradiction visible and local, and H16 (c) measured 0 unrelated changes. |
| Probabilistic logic (ProbLog, Markov logic networks) | Deferred. It needs calibrated probabilities that the system does not have, and it costs more inference. |
| A learned semantic parser | There is no training data and no neural component ([ADR-0008](0008-no-neural-component-v0-1.md)). A parser that cannot abstain misreads where this one abstains. |
| An external engine (Soufflé, a SAT or SMT solver) | Adds a dependency against [ADR-0001](0001-python-stdlib-prototype.md), with no measured need at this scale. |
| A global workspace (v5.0 §4) | No measurement supports it yet. One loop is enough for the vertical slice. |

## Consequences

**Positive**

- Every answer can be explained down to the user's own sentences, with their record times.
- Contradictions are reported, not hidden, and do not spread to unrelated answers. H16 (c) found 0 unrelated changes at every size up to 20,000 facts.
- The cost is small: 0.48 CPU-s for the closure at 10,000 facts, with `ask` at 0.004 ms and `explain` at 0.039 ms p95 once warm (H16 a, b).
- The compiler misread none of 87 sentences and abstained on all 20 out-of-scope ones (H15 a, b).

**Negative**

- Paraphrase coverage is low. Of the 19 paraphrases that call for a reading, 3 were read (H15 c).
- Rules cannot express recursion through negation, disjunction, existentials, arithmetic, defaults or degrees of belief.
- The first answer after a new fact recomputes everything: 388 ms at 10,000 facts and 1,565 ms at 20,000 (H16 d). Incremental maintenance is planned.
- Provenance keeps a single witness per literal.
- The knowledge base is not persisted yet.

**Risks**

- **Poisoning through statements.** A rule compiled from untrusted text changes answers. Page text is never compiled into rules; see the [threat model](../security.md).
- **Open-world surprises.** "Which servers are not critical?" lists only the servers stated or derived to be not critical (risk R8).
- **Split vocabulary.** Words that are close ("crítica" and "crítico") or in different languages become different predicates until the user links them.

## Revisit when

- A blind sentence set, written by people who have not seen the system, shows misreadings at 5 % or more.
- With incremental maintenance in place, the first answer after a new fact still exceeds the latency target.
- Real use asks for defaults or exceptions ("normally", "unless").
- The knowledge base must persist and be shared across sessions (Phase 1).

## References

- Abiteboul, S., Hull, R., & Vianu, V. (1995). *Foundations of Databases*. Addison-Wesley.
- Bancilhon, F. (1986). Naive evaluation of recursively defined relations. In *On Knowledge Base Management Systems*, 165–178. Springer.
- Belnap, N. D. (1977). A useful four-valued logic. In *Modern Uses of Multiple-Valued Logic*, 5–37. Reidel.
- Chow, C. K. (1970). On optimum recognition error and reject tradeoff. *IEEE Transactions on Information Theory*, 16(1), 41–46.
- Fuchs, N. E., Kaljurand, K., & Kuhn, T. (2008). Attempto Controlled English for knowledge representation. *Reasoning Web 2008*, LNCS 5224, 104–124.
- Gelfond, M., & Lifschitz, V. (1991). Classical negation in logic programs and disjunctive databases. *New Generation Computing*, 9(3–4), 365–385.
- Kuhn, T. (2014). A survey and classification of controlled natural languages. *Computational Linguistics*, 40(1), 121–170.
- Snodgrass, R. T., & Ahn, I. (1985). A taxonomy of time in databases. *Proceedings of ACM SIGMOD 1985*, 236–246.
- The wider literature is in the [Phase 0 review](../../research/v5-phase0/review.md), §1–§3 and §7.
