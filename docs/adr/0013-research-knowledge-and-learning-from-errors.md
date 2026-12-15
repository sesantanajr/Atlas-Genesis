# ADR-0013: Research with consent, a cited knowledge base, and learning from errors

**Status:** Accepted — 2026-12-14

> **Implementation update.** This record describes the 0.3 design. Starting in 0.4, new web pages are indexed in RAM. [Current research and retention](../research.md) explains what persists. The [offline edition](../offline-library.md) is a separate read-only file.

## Context

Version 0.2 could compute, learn small programs from examples, remember facts
and open things on the computer, but any question about the world — "pesquise
sobre Intune e me ensine como configurar uma política de conformidade" — got
"I did not understand". The owner's requirement for 0.3: the system must
**research, learn, improve, and learn from its mistakes**.

The programme rules still apply: no mandatory language model or paid API, no
tokens for native operations, CPU first, honest metrics, every change audited
and reversible, the core free of network code ([ADR-0008](0008-no-neural-component-v0-1.md),
[ADR-0009](0009-language-as-interface.md), [ADR-0011](0011-local-lab-app.md)).

## Decision

1. **Research is a host capability, asked for by the core.** The conversation
   emits a `research` action descriptor; the network code lives in a new host
   package, `atlas_research` (fetcher, HTML reader, search engines, research
   runner), loaded by Atlas Lab and the Windows app. The core keeps no network
   code — the static security test still enforces it.
2. **Consent first.** Internet research is *Always ask* by default (one-use
   consent tokens), with *Allow* and *Off* as explicit settings. *Off* answers
   from memory and queues the question.
3. **Free, public sources only.** DuckDuckGo's HTML endpoint, the Microsoft
   Learn search API, the Wikipedia API, and optionally a SearXNG instance the
   user chooses. No account, key or token. Pages are read under a network
   guard: public addresses only (re-checked on redirects and against the
   connected peer), robots.txt, one request per second per site, size limits,
   text types only, a generic user agent, no cookies.
4. **Knowledge is stored, not generated.** Pages become typed passages (steps,
   notes, tables, prose under its heading path) in the same SQLite memory,
   indexed with BM25 ([Robertson & Zaragoza, 2009]) and a small pt↔en
   glossary. Answers are **extractive lessons**: every sentence is a sentence
   of a source (or of a correction the user taught) and carries its source
   number.
5. **Learning from feedback is explicit and inspectable.** Each lesson records
   the passages used and their features. "It helped" / "that's wrong" update
   (a) the passages' counts, (b) a Beta trust per site, (c) an online logistic
   ranker over eight named features. The reason for an error selects a
   specific repair: block passages for the topic, block documents for this
   question and ask for a rephrasing, mark pages stale and research again,
   distrust a site and research without it, store a step fix or a correction
   that later lessons show first.
6. **Honest confidence.** Lesson confidence is a fixed formula of coverage,
   score, trust and completeness, capped at 90 % until the user confirms an
   answer. Recent success on the Knowledge page is a raw ratio of the user's
   ratings, not an accuracy claim.
7. **Personal questions are not researched.** A question that matches the
   user's stored facts or reads as personal is answered from memory; only an
   explicit "pesquise …" sends it to a search engine.
8. **Implicit research is not offered for gibberish.** A message the system
   does not understand gets a suggestion chip ("pesquise sobre …"), not a
   search.

## Alternatives considered

- **A language model (local or cloud) to read pages and write answers.**
  Rejected as the default — contradicts the no-mandatory-model rule, invents
  text that no source says, and hides what was learned. The optional local
  bridge of ADR-0012 stays advisory and separate.
- **A commercial search API (Bing, Google, Brave).** Rejected — needs keys and
  payment. The engine interface allows adding one later as an opt-in.
- **Embeddings for retrieval.** Deferred — needs a model and a runtime; BM25
  plus a glossary and feature ranker is enough for one user's documents and is
  explainable. Revisit with evidence of retrieval failures.
- **A headless browser to read JavaScript pages.** Rejected — a large
  dependency and a much larger attack surface; such pages are skipped.
- **Automatic background research of unanswered questions.** Rejected —
  network use without a fresh decision of the user. Questions are queued and
  studied only on request ("estude as pendências").
- **Ignoring DuckDuckGo's human check.** Rejected — the engine is paused for
  ten minutes instead; it is never bypassed.

## Consequences

- Positive: the example that failed in 0.2 now returns an 11-step procedure
  from the official documentation, with sources (9.3 s for six pages in the
  test recorded in the 0.3.0 changelog); feedback visibly changes later answers; the user can see
  and undo everything that was learned (Knowledge page, "esqueça o que
  aprendeu sobre X", the audit log).
- Negative: answers are only as good as the pages found; pages that need
  JavaScript, PDFs and paywalled content are not read; lessons cannot
  reconcile conflicting sources or synthesise new text.
- Risks: search engines may block automated queries (mitigated by several
  engines and the optional SearXNG); malicious pages (mitigated by treating
  text as data, rendering with `textContent`, http(s)-only links, size limits
  and the address guard); privacy of queries (only the question text leaves
  the computer, and only after consent).
- No scientific claim is attached to the research layer; it is a capability of
  the assistant, not a result of the programme.

## Revisit when

- Over 20 % of rated lessons in normal use are "that's wrong" because the
  right passage was retrieved but ranked low → consider embeddings or a
  learned-to-rank model with more features.
- A free engine used by default changes its terms or blocks automated access
  → remove it from the defaults.
- Users ask for subjects outside IT often enough that the glossary limits
  recall → consider a general bilingual dictionary.

## References

- Robertson, S., & Zaragoza, H. (2009). *The Probabilistic Relevance
  Framework: BM25 and Beyond.* Foundations and Trends in Information
  Retrieval, 3(4). doi:10.1561/1500000019
