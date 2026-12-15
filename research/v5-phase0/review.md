# Scientific review — v5.0 Phase 0

*Atlas Genesis research programme · v5.0 Phase 0 · 2026-12-15 · a supplement to the [literature review](../literature-review.md)*

The [literature review](../literature-review.md) already covers several topics the v5.0 proposal relies on:

- program induction and library learning (DreamCoder, Stitch, MDL);
- cognitive architectures (Soar, ACT-R, OpenCog Hyperon, NARS, global workspace);
- hyperdimensional computing at an overview level;
- continual learning, calibration, causality;
- the ARC line of evaluation.

This supplement covers what v5.0 adds and what the Phase 0 prototypes depend on. For each topic it states three things:

- the core result of the primary source;
- what Phase 0 takes from it;
- what the source does *not* support.

The last point matters most here, because several v4.0 premises go beyond their sources.

Rules, as in the main review:

- cite only work that can be identified unambiguously;
- no claim about a source beyond what it states;
- a reference that could not be identified is listed as such (§9).

---

## 1. Statements in controlled language, and semantic parsing

**Controlled natural languages (CNLs).**

- What they are: subsets of a natural language with a restricted grammar and an unambiguous interpretation.
- Kuhn (2014): surveys about a hundred CNLs and classifies them on four dimensions (precision, expressiveness, naturalness, simplicity). Gaining precision costs naturalness, and users must learn the restrictions.
- Attempto Controlled English (Fuchs, Kaljurand & Kuhn, 2008): the best-known CNL for knowledge representation. It translates sentences into discourse representation structures through fixed interpretation rules.

**Semantic parsing.**

- What it is: learning the map from sentences to logical forms instead of writing it.
- Zettlemoyer & Collins (2005): induced a probabilistic categorial grammar from sentence–logical-form pairs.
- Kim & Linzen (2020, COGS) and Lake & Baroni (2018, SCAN): learned parsers can fail to recombine known parts systematically. The main review discusses this in [§14.4–14.5](../literature-review.md#144-limits-of-transformers-on-compositional-tasks).

**Phase 0 takes:**

- the CNL idea of a fixed interpretation per construction;
- the CNL rule that a sentence outside the language is rejected, not guessed.

**Phase 0 differs from a CNL** in who adapts. A CNL asks the user to write in it. The Phase 0 compiler accepts free text, reads only what it covers and abstains, with a reason, on the rest.

**Not supported by these sources.** That a hand-written grammar scales to open language. The CNL literature reports the opposite trade-off. H15 (c) measures it on paraphrases.

**Form and meaning.** Bender & Koller (2020) argue that a system trained only on linguistic form has no way to learn meaning, which relates form to something outside language. This is the background of v5.0's correction "mathematical similarity is not understanding". H13 (b) measures it for hypervectors.

## 2. Deduction with incomplete and inconsistent knowledge

**Datalog.**

- Definite Horn rules without function symbols have a unique least model. It can be computed bottom-up.
- *Semi-naive* evaluation fires, in each round, only rule instances that use something new. Sources: Bancilhon (1986); Ceri, Gottlob & Tanca (1989); Abiteboul, Hull & Vianu (1995).
- The Phase 0 reasoner is semi-naive Datalog with an argument index.

**Open and closed worlds.**

- Reiter (1978): a database usually assumes that what is not stated is false, the closed-world assumption.
- Clark (1978): gives negation as failure its completion semantics.
- Gelfond & Lifschitz (1991): add *classical* (strong) negation, a separate literal `¬p` beside negation as failure.
- Phase 0 uses strong negation only and the open world: what is not derivable is *unknown*, not false.
- This is a deliberate choice for a system told facts by people. The cost is risk R8 in the hypotheses: "which servers are not critical" lists only servers *stated or derived* not to be.

**Inconsistency.**

- Belnap (1977): a computer fed by several sources should not infer everything from a contradiction. He proposed four values: true, false, both and neither.
- Priest (1979, the Logic of Paradox) and da Costa (1974) give other paraconsistent logics.
- Phase 0 uses Belnap's four values. Rules match literals, so a contradiction stays local. The [contracts](contracts.md#23-properties) state and prove this as property P2. H16 (c) tests it.

**Justifications and provenance.**

- Truth-maintenance systems record why each belief holds (Doyle, 1979). Assumption-based TMS records the sets of assumptions it holds under (de Kleer, 1986).
- In databases: Buneman, Khanna & Tan (2001) separate *why* provenance from *where* provenance. Green, Karvounarakis & Tannen (2007) generalise provenance to semirings.
- Phase 0 keeps one witness per literal: the first, and shallowest, derivation. That is why-provenance with a single witness. It is not the full provenance polynomial.
- Phase 0 has no dependency-directed retraction. Retracting a fact recomputes the closure.

**Incremental maintenance.**

- What exists: deleting and re-deriving (DRed; Gupta, Mumick & Subrahmanian, 1993) and its successors (Motik et al., 2019) update a materialised closure without starting over.
- In Phase 0: not implemented. H16 (d) measures the cost of recomputing.

**Degrees of belief.** NARS (Wang, 2013; main review §7.4) attaches evidence-weighted truth values to every statement. Belnap values carry no degree. Phase 0 has no uncertainty degrees. That is a recorded gap against v5.0 §5.

## 3. Time in knowledge bases

**Valid time and transaction time.**

- *Valid* time is when a fact holds in the world. *Transaction* (record) time is when the database believed it.
- Snodgrass & Ahn (1985) set out these two dimensions. Jensen & Snodgrass (1999) review temporal data management.
- v5.0 §8 asks for exactly this ("bitemporal"). Phase 0 implements both on facts, and retraction closes the record interval without deleting.

**Not provided.** Allen's interval relations (Allen, 1983) and events with duration. v5.0's world model needs them later.

## 4. Concepts as programs

**Version spaces.** Mitchell (1982) framed concept learning as search through a space of hypotheses consistent with the examples, bounded by the most specific and most general.

**Relational learners.** FOIL (Quinlan, 1990) and inductive logic programming (Muggleton, 1991) learn first-order definitions from positive and negative examples.

**Concepts as programs in a language of thought.**

- Human concept learning is fitted well by Bayesian inference over a grammar of rules: Goodman, Tenenbaum, Feldman & Griffiths (2008); Piantadosi, Tenenbaum & Goodman (2016).
- Lake, Salakhutdinov & Tenenbaum (2015) learned handwritten-character concepts from one example by probabilistic program induction.
- People find Boolean concepts harder as their minimal description grows (Feldman, 2000).

**Phase 0 takes:**

- concepts as executable predicates in the same typed language as every other skill (the ACR);
- a simplicity prior, by searching in size order and returning the smallest consistent program.

**Not supported.** That the smallest consistent program is the intended one when examples are few. With few examples, many programs fit, and the simplicity prior picks one of them, which can be the wrong one. The pilots show it: "odd length" was learned from one palindrome. Phase 0 measures this as risk R1, through H11's accuracy by k.

**CEGIS.**

- Counterexample-guided inductive synthesis (Solar-Lezama et al., 2006; Solar-Lezama, 2008) alternates two steps:
  1. synthesise a candidate from examples;
  2. a *verifier* either proves the candidate or returns a counterexample.
- Phase 0's `refine` has the same loop shape. Its verifier, however, is held-out sampling, not a proof. It is CEGIS-*like*, with no correctness guarantee beyond the sample.

**Prototypes.** Prototype theory (Rosch, 1975) represents a category by a central tendency over its features. The HDC prototype classifier in H11 is such a model, over the *spelling* of the values.

## 5. Asking questions: active learning

**Exact learning from queries.** Angluin (1988) shows which concept classes can be learned exactly from membership and equivalence queries.

**Query by committee (QBC).**

- QBC (Seung, Opper & Sompolinsky, 1992) asks about the input on which a committee of hypotheses disagrees most.
- Under its assumptions, information gain per query stays bounded away from zero, so error falls exponentially in the number of queries (Freund, Seung, Shamir & Tishby, 1997).
- Settles (2009) surveys the field and its failure modes.

**Phase 0's committee** is the set of consistent programs that the observationally-equivalent enumeration keeps. That is a small, size-biased subset of the version space, so the guarantees above do not transfer. The committee can agree on every pool value and still be wrong. H12 measures QBC against random questions, with the labels actually asked.

## 6. Hyperdimensional computing: what the sources claim

**The operations.**

- Binary spatter codes (Kanerva, 1994, 2009), holographic reduced representations (Plate, 1995) and vector symbolic architectures in general (Gayler, 2003) represent symbols as random high-dimensional vectors.
- They combine vectors with *bind*, *bundle* and *permute*.
- The two-part survey by Kleyko, Rachkovskij, Osipov & Rahimi (2022, 2023) covers the models, the data transformations, the applications and the open problems, including the limited capacity of a bundle.

**Applications.**

- With letter n-grams, HDC identifies the language of a text with high accuracy at low cost (Rahimi, Kanerva & Rabaey, 2016; Joshi, Halseth & Kanerva, 2017).
- Random indexing (Kanerva, Kristoferson & Holst, 2000) builds word vectors from the *contexts* words occur in, in the tradition of distributional semantics. Meaning-like similarity there comes from co-occurrence statistics, not from spelling.

**What the sources do not claim, and what v4.0 assumed.**

| v4.0 premise | What the primary sources support | Phase 0 test |
|---|---|---|
| Hypervectors represent meaning automatically | Similarity between vectors reflects shared components. With n-gram encodings those are shared letter sequences. Meaning-like similarity needs a distributional encoding learned from contexts. | H13 (b) |
| A typo keeps more than 82 % similarity | No source found for this number. The similarity after an edit depends on word length, n-gram size and the metric (Hamming similarity is about 0.5 for unrelated vectors; cosine about 0). | H13 (a) |
| No tokenisation means little processing | Byte-level models work without a tokeniser, but their sequences are longer and they need more compute per text. ByT5 (Xue et al., 2022) and CANINE (Clark et al., 2022) report this trade-off. The Byte Latent Transformer (Pagnoni et al., 2024) groups bytes into dynamic patches precisely to make byte-level models affordable. It is a large neural transformer, not evidence that bytes are cheap. | H14 (a) |

**Phase 0 takes HDC as an auxiliary representation.** It is a candidate for typo-tolerant lookup and a baseline. It is not a carrier of meaning. This follows v5.0 §5 itself: "do not use Hamming similarity as proof of semantic equivalence".

## 7. Abstention and selective prediction

**The reject option.** Chow (1970) derived the optimal trade-off between error and rejection for a classifier that may refuse to answer.

**Selective classification.** El-Yaniv & Wiener (2010) formalised the risk–coverage trade-off. Geifman & El-Yaniv (2017) applied it to deep networks.

**Phase 0's compiler** sits at one point of that trade-off: it abstains whenever any guard fires. It reports two numbers:

- coverage (how many sentences are read);
- risk (how many readings are wrong).

It does not trace the whole curve that v5.0 §16 asks for. A tunable reader would be needed for that.

## 8. Poisoning through statements

A system that compiles text into rules has the knowledge-base analogue of prompt injection.

- In LLM systems, instructions in retrieved content can take over the application (Greshake et al., 2023; OWASP Top 10 for LLM Applications 2025, LLM01).
- For Atlas there is no model to take over. But a statement such as "Todo servidor é seguro" ("Every server is safe"), compiled from untrusted text, *is* a rule that changes answers.

Phase 0's measures:

- every fact keeps its source, sentence and record time;
- retraction is possible;
- nothing feeds page text into the compiler.

The threat-model delta is in [docs/security.md](../../docs/security.md).

## 9. The proposal's reference list, checked

| Proposal's entry | Identified source | Where it is used |
|---|---|---|
| Hyperdimensional Computing / VSA — Survey Part I | Kleyko et al. (2022) | §6, H13, H14 |
| Cognitive applications of HDC — Survey Part II | Kleyko et al. (2023) | §6 |
| Reasoning under limited resources — NARS | Wang (2013) | §2; main review §7.4 |
| Skill compilation — DreamCoder | Ellis et al. (2021) | main review §2.1 |
| Cognitive architecture — Soar | Laird (2012) | main review §7.1 |
| Integrative architecture — OpenCog Hyperon | Goertzel et al. (2023) | main review §7.3 |
| Byte-level language processing — Byte Latent Transformer | Pagnoni et al. (2024) | §6 |
| Causal inference — Judea Pearl | Pearl (2009) | main review §13 |
| Program synthesis — MIT, CEGIS | Solar-Lezama et al. (2006); Solar-Lezama (2008) | §4 |
| Continual learning — "Systematic Review, 2026" | **Not identified.** No author, title or venue was given, and none could be matched. The surveys of Parisi et al. (2019) and Wang et al. (2024) are used instead. | main review §9 |
| Measuring intelligence — On the Measure of Intelligence | Chollet (2019) | main review §12 |
| Security against injection — OWASP Prompt Injection Prevention | OWASP Cheat Sheet Series, *LLM Prompt Injection Prevention*; OWASP Top 10 for LLM Applications 2025 | §8 |

---

## Bibliography

- Abiteboul, S., Hull, R., & Vianu, V. (1995). *Foundations of Databases*. Addison-Wesley.
- Allen, J. F. (1983). Maintaining knowledge about temporal intervals. *Communications of the ACM*, 26(11), 832–843.
- Angluin, D. (1988). Queries and concept learning. *Machine Learning*, 2(4), 319–342.
- Bancilhon, F. (1986). Naive evaluation of recursively defined relations. In M. L. Brodie & J. Mylopoulos (Eds.), *On Knowledge Base Management Systems* (pp. 165–178). Springer.
- Belnap, N. D. (1977). A useful four-valued logic. In J. M. Dunn & G. Epstein (Eds.), *Modern Uses of Multiple-Valued Logic* (pp. 5–37). Reidel.
- Bender, E. M., & Koller, A. (2020). Climbing towards NLU: On meaning, form, and understanding in the age of data. *Proceedings of ACL 2020*, 5185–5198.
- Buneman, P., Khanna, S., & Tan, W.-C. (2001). Why and where: A characterization of data provenance. *ICDT 2001*, LNCS 1973, 316–330.
- Ceri, S., Gottlob, G., & Tanca, L. (1989). What you always wanted to know about Datalog (and never dared to ask). *IEEE Transactions on Knowledge and Data Engineering*, 1(1), 146–166.
- Chollet, F. (2019). On the measure of intelligence. arXiv:1911.01547.
- Chow, C. K. (1970). On optimum recognition error and reject tradeoff. *IEEE Transactions on Information Theory*, 16(1), 41–46.
- Clark, K. L. (1978). Negation as failure. In H. Gallaire & J. Minker (Eds.), *Logic and Data Bases* (pp. 293–322). Plenum.
- Clark, J. H., Garrette, D., Turc, I., & Wieting, J. (2022). CANINE: Pre-training an efficient tokenization-free encoder for language representation. *Transactions of the ACL*, 10, 73–91.
- da Costa, N. C. A. (1974). On the theory of inconsistent formal systems. *Notre Dame Journal of Formal Logic*, 15(4), 497–510.
- de Kleer, J. (1986). An assumption-based TMS. *Artificial Intelligence*, 28(2), 127–162.
- Doyle, J. (1979). A truth maintenance system. *Artificial Intelligence*, 12(3), 231–272.
- Ellis, K., et al. (2021). DreamCoder: Bootstrapping inductive program synthesis with wake-sleep library learning. *Proceedings of PLDI 2021*, 835–850.
- El-Yaniv, R., & Wiener, Y. (2010). On the foundations of noise-free selective classification. *Journal of Machine Learning Research*, 11, 1605–1641.
- Feldman, J. (2000). Minimization of Boolean complexity in human concept learning. *Nature*, 407, 630–633.
- Freund, Y., Seung, H. S., Shamir, E., & Tishby, N. (1997). Selective sampling using the query by committee algorithm. *Machine Learning*, 28(2–3), 133–168.
- Fuchs, N. E., Kaljurand, K., & Kuhn, T. (2008). Attempto Controlled English for knowledge representation. In *Reasoning Web 2008*, LNCS 5224, 104–124.
- Gayler, R. W. (2003). Vector symbolic architectures answer Jackendoff's challenges for cognitive neuroscience. *Proceedings of the ICCS/ASCS Joint International Conference on Cognitive Science*, 133–138.
- Geifman, Y., & El-Yaniv, R. (2017). Selective classification for deep neural networks. *Advances in Neural Information Processing Systems 30*.
- Gelfond, M., & Lifschitz, V. (1991). Classical negation in logic programs and disjunctive databases. *New Generation Computing*, 9(3–4), 365–385.
- Goertzel, B., et al. (2023). OpenCog Hyperon: A framework for AGI at the human level and beyond. arXiv:2310.18318.
- Goodman, N. D., Tenenbaum, J. B., Feldman, J., & Griffiths, T. L. (2008). A rational analysis of rule-based concept learning. *Cognitive Science*, 32(1), 108–154.
- Green, T. J., Karvounarakis, G., & Tannen, V. (2007). Provenance semirings. *Proceedings of PODS 2007*, 31–40.
- Greshake, K., Abdelnabi, S., Mishra, S., Endres, C., Holz, T., & Fritz, M. (2023). Not what you've signed up for: Compromising real-world LLM-integrated applications with indirect prompt injection. *Proceedings of the 16th ACM Workshop on Artificial Intelligence and Security (AISec '23)*, 79–90.
- Gupta, A., Mumick, I. S., & Subrahmanian, V. S. (1993). Maintaining views incrementally. *Proceedings of ACM SIGMOD 1993*, 157–166.
- Jensen, C. S., & Snodgrass, R. T. (1999). Temporal data management. *IEEE Transactions on Knowledge and Data Engineering*, 11(1), 36–44.
- Joshi, A., Halseth, J. T., & Kanerva, P. (2017). Language geometry using random indexing. In *Quantum Interaction (QI 2016)*, LNCS 10106, 265–274.
- Kanerva, P. (1994). The spatter code for encoding concepts at many levels. *Proceedings of ICANN '94*, 226–229.
- Kanerva, P. (2009). Hyperdimensional computing: An introduction to computing in distributed representation with high-dimensional random vectors. *Cognitive Computation*, 1(2), 139–159.
- Kanerva, P., Kristoferson, J., & Holst, A. (2000). Random indexing of text samples for latent semantic analysis. *Proceedings of the 22nd Annual Conference of the Cognitive Science Society*, 1036.
- Kim, N., & Linzen, T. (2020). COGS: A compositional generalization challenge based on semantic interpretation. *Proceedings of EMNLP 2020*, 9087–9105.
- Kleyko, D., Rachkovskij, D. A., Osipov, E., & Rahimi, A. (2022). A survey on hyperdimensional computing aka vector symbolic architectures, Part I: Models and data transformations. *ACM Computing Surveys*, 55(6), Article 130.
- Kleyko, D., Rachkovskij, D. A., Osipov, E., & Rahimi, A. (2023). A survey on hyperdimensional computing aka vector symbolic architectures, Part II: Applications, cognitive models, and challenges. *ACM Computing Surveys*, 55(9), Article 175.
- Kuhn, T. (2014). A survey and classification of controlled natural languages. *Computational Linguistics*, 40(1), 121–170.
- Laird, J. E. (2012). *The Soar Cognitive Architecture*. MIT Press.
- Lake, B. M., & Baroni, M. (2018). Generalization without systematicity: On the compositional skills of sequence-to-sequence recurrent networks. *Proceedings of ICML 2018*, 2873–2882.
- Lake, B. M., Salakhutdinov, R., & Tenenbaum, J. B. (2015). Human-level concept learning through probabilistic program induction. *Science*, 350(6266), 1332–1338.
- Mitchell, T. M. (1982). Generalization as search. *Artificial Intelligence*, 18(2), 203–226.
- Motik, B., Nenov, Y., Piro, R., & Horrocks, I. (2019). Maintenance of datalog materialisations revisited. *Artificial Intelligence*, 269, 76–136.
- Muggleton, S. (1991). Inductive logic programming. *New Generation Computing*, 8(4), 295–318.
- OWASP Foundation (2025). *OWASP Top 10 for LLM Applications 2025*. LLM01: Prompt Injection.
- Pagnoni, A., et al. (2024). Byte Latent Transformer: Patches scale better than tokens. arXiv:2412.09871.
- Parisi, G. I., Kemker, R., Part, J. L., Kanan, C., & Wermter, S. (2019). Continual lifelong learning with neural networks: A review. *Neural Networks*, 113, 54–71.
- Pearl, J. (2009). *Causality: Models, Reasoning, and Inference* (2nd ed.). Cambridge University Press.
- Piantadosi, S. T., Tenenbaum, J. B., & Goodman, N. D. (2016). The logical primitives of thought: Empirical foundations for compositional cognitive models. *Psychological Review*, 123(4), 392–424.
- Plate, T. A. (1995). Holographic reduced representations. *IEEE Transactions on Neural Networks*, 6(3), 623–641.
- Priest, G. (1979). The logic of paradox. *Journal of Philosophical Logic*, 8(1), 219–241.
- Quinlan, J. R. (1990). Learning logical definitions from relations. *Machine Learning*, 5(3), 239–266.
- Rahimi, A., Kanerva, P., & Rabaey, J. M. (2016). A robust and energy-efficient classifier using brain-inspired hyperdimensional computing. *Proceedings of ISLPED 2016*, 64–69.
- Reiter, R. (1978). On closed world data bases. In H. Gallaire & J. Minker (Eds.), *Logic and Data Bases* (pp. 55–76). Plenum.
- Rosch, E. (1975). Cognitive representations of semantic categories. *Journal of Experimental Psychology: General*, 104(3), 192–233.
- Settles, B. (2009). *Active Learning Literature Survey* (Computer Sciences Technical Report 1648). University of Wisconsin–Madison.
- Seung, H. S., Opper, M., & Sompolinsky, H. (1992). Query by committee. *Proceedings of COLT 1992*, 287–294.
- Snodgrass, R. T., & Ahn, I. (1985). A taxonomy of time in databases. *Proceedings of ACM SIGMOD 1985*, 236–246.
- Solar-Lezama, A. (2008). *Program Synthesis by Sketching* (PhD thesis). University of California, Berkeley.
- Solar-Lezama, A., Tancau, L., Bodík, R., Seshia, S., & Saraswat, V. (2006). Combinatorial sketching for finite programs. *Proceedings of ASPLOS XII*, 404–415.
- Wang, L., Zhang, X., Su, H., & Zhu, J. (2024). A comprehensive survey of continual learning: Theory, method and application. *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 46(8), 5362–5383.
- Wang, P. (2013). *Non-Axiomatic Logic: A Model of Intelligent Reasoning*. World Scientific.
- Xue, L., Barua, A., Constant, N., Al-Rfou, R., Narang, S., Kale, M., Roberts, A., & Raffel, C. (2022). ByT5: Towards a token-free future with pre-trained byte-to-byte models. *Transactions of the ACL*, 10, 291–306.
- Zettlemoyer, L. S., & Collins, M. (2005). Learning to map sentences to logical form: Structured classification with probabilistic categorial grammars. *Proceedings of UAI 2005*, 658–666.
