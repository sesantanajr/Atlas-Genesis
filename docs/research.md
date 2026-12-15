# Research, knowledge and learning from mistakes

Use the [offline library](offline-library.md) for a local query. To disable public research, select **Knowledge → Internet → Off**. The defaults ask before sending a query. Only send terms suitable for public search.

Passages need local evidence for the query. A match scattered across unrelated sections can be rejected. Intune and remediation requests check for those concepts together. The displayed relevance score measures text selection, without claiming a probability of truth. [File requests](conversation.md#files-in-chat) use separate local builders. Their optional documentation check compares planned addresses and terms. A sourced study file is assembled only when usable evidence is available.

Atlas reads public sources with permission. It extracts a lesson with
citations and adapts its route choices from feedback. The document index for
new web research lives in RAM. The permanent SQLite database stores evaluation
metadata, user corrections, selected relations and search strategies. Since 0.7.1,
topic learning adds bounded daily observations and a recency-weighted score.
Optional evidence retention (<strong>Chat settings</strong>) saves only short selected
excerpts from allowlisted public reference domains for recurring or explicitly
declared interests. The public source URL, digest and capture date are retained
for up to 30 days. No full pages are retained. Use `evidence: Conditional Access` or
`evidências: Conditional Access` to inspect local excerpts. Disabling evidence
retention deletes its indexed excerpts; disabling topic learning also clears
its topic signals. Existing chat histories and notes are separate. Filters
are heuristic, not a data-loss prevention system; do not enter confidential data.
Older 0.3 documents remain available after an upgrade. See the
[Portuguese guide](memoria-adaptativa.md) for retention limits and examples.

```text
you   > pesquise sobre intune e me ensine como configurar uma politica de conformidade.
atlas > Vou pesquisar: “intune como configurar uma politica de conformidade”.
        [May I search the internet?  Search now · Always allow · No]
        Searching… Reading learn.microsoft.com (3/4)… Following promising links…
atlas > Criar políticas de conformidade do dispositivo no Microsoft Intune
        Researched just now · confidence 90%
        Before you start: …   Step by step (source [1]): 1. … 11.   Watch out: …
        Sources: [1] Criar políticas de conformidade … — learn.microsoft.com (updated 2026-07-02)
        [It helped] [That's wrong] [Fix a step] [Search again]
you   > está errado
atlas > Thanks for telling me … What was wrong?  [Another subject · Out of date · A step is wrong · …]
you   > passo 2: Selecione Dispositivos > Conformidade
atlas > I learned from the mistake: step 2 corrected … (the lesson again, step 2 marked "corrected by you")
```

## The loop

1. **Understand the question** (`atlas_genesis.knowledge.lesson.analyze`). The
   question is classified — *how to*, *what is*, *why*, *list*, *compare*,
   *overview* — and stripped of request words ("pesquise", "me ensine") to get a
   query, keywords and a *topic key* (sorted stems, so word order and accents do
   not matter).
2. **Memory first.** If the knowledge base already answers it (coverage of the
   question ≥ 75 %, confidence ≥ 60 %, a procedure has its steps, nothing marked
   out of date), the answer comes from memory and says when it was studied.
3. **Ask before going online.** Otherwise the conversation emits a `research`
   action. The host asks for consent (default), or starts at once if you chose
   *Always allow*, or answers from memory and queues the question if internet
   research is *Off*.
4. **Search** (`atlas_research.research.Researcher.plan`). Microsoft Learn
   is the first choice for Microsoft subjects. Technical queries also select
   an enabled Stack Exchange community (Stack Overflow, Server Fault or
   Super User) and GitHub Issues. General search uses DuckDuckGo and Wikipedia;
   an optional trusted, public HTTPS SearXNG instance with JSON enabled can
   aggregate additional engines, according to its configuration. Atlas
   attempts independent providers before repeating DuckDuckGo with a site
   restriction, ranks official documentation higher and limits the initial
   selection to two pages per domain when alternatives exist. Community
   discussions are secondary evidence, not verified guidance. Their public API
   responses are subject to quotas and backoff. Existing always-allow users
   must explicitly enable the new providers in Knowledge settings.
5. **Read** up to 4 pages (setting: 1–8) in parallel. Each page is fetched with
   the network guard (below), parsed by an HTML reader that keeps the article
   (`main`/`article`) and drops navigation, footers, scripts, feedback and
   "next steps" chrome, and turns it into blocks: headings, paragraphs,
   numbered **steps**, lists, **notes** (Important/Note/Tip/Warning), tables
   and code. Wikipedia is read through its API, not scraped.
6. **Follow promising links**, like a person would. An overview page usually
   links to the procedure: links of the pages read are scored by how many of
   the question's core words (and their Portuguese↔English translations) their
   text and address contain, with a bonus for action verbs (create, configure,
   add…) on *how to* questions. The best two from the same site or official
   documentation are read too. In the Intune example above, the search engines
   returned overview pages and this round is what found the procedure.
7. **Build a working index** (`knowledge.working.evaluate`). A separate
   in-memory SQLite database holds the page blocks, prose passages and BM25
   index. It uses the personal ranker and source trust scores. The database
   closes even if composition fails. An active answer can remain visible in
   the app. Reopening the chat shows the sources and a way to ask again.
8. **Compose a lesson** (`compose`). Candidate passages are scored by an online
   logistic model over eight features — BM25, heading match, source trust, kind
   of passage, language, freshness, taught-by-you, earlier ratings. A *how to*
   question takes the best steps block (preferring headings with action verbs)
   and its page becomes the primary source; the summary is extractive (up to
   3 sentences, chosen greedily by overlap with the question, skipping any
   sentence too similar to one already chosen); prerequisites and the
   important notes come from the same page; related pages are listed but not
   cited; your corrections are shown first. Every sentence carries its source
   number.
9. **Answer honestly.** Confidence is computed from evidence —
   `0.45·coverage + 0.25·top score + 0.15·source trust + 0.15·(has the steps
   of a how-to, or a summary)`, at least 75 % when a correction of yours is
   shown, and capped at 90 % until you confirm an answer (95 % after). When it
   found little, the lesson says so. If the relation extractor detects
   conflicting statements across pages, the app withholds the summary and
   steps, lists the conflicting sources and caps confidence at 35%.
10. **Consolidate selectively.** The engine looks for short claims about
    requirements, support and renaming. A matching interest or repeated topic
    makes a claim eligible. It also needs a recognized reference or independent
    domains. Personal ratings promote or penalize routes. The route score
    decays by half every 30 days. An optional idle task checks one eligible
    source at most every 15 minutes and invalidates its relations when the
    hash of its first 64 KiB changes. Both online access and idle review must
    be enabled.

## Learning from mistakes

The local record includes the question, passage fingerprints, features and
references. Ratings refine the choices made during later requests.

| You say | What it learns | What it does |
|---|---|---|
| "ajudou" / "it helped" | the used passages were right | raises their score and the trust of their site (Beta posterior), one gradient step on the ranker towards their features |
| "está errado" / "that's wrong" | the used passages were wrong for this question | stops using them for this topic, lowers trust, one ranker step away; asks what was wrong |
| "era outro assunto" | the documents do not answer this question | blocks them **for this question only** and asks how you would put it; your wording is remembered ("quero dizer …") and researched |
| "está desatualizado" | the pages may be out of date | marks them stale (freshness ×0.3) and researches again |
| "a fonte não é confiável" | the site is unreliable | trust −3 pseudo-observations, its pages blocked for the topic, research again **excluding that site** |
| "passo 2: …" | that step is wrong and how it should read | stores a fix tied to the URL and the fingerprint of the step list. Re-reading that list can restore the fix |
| "correção: …" / "na verdade …" | the right answer | stored as a document of the site "você" (highest prior trust) and shown first in later answers |

A reason given after "that's wrong" refines the same error instead of adding
another one, and a wrong step brings back the rest of the procedure. Ask "o que
você aprendeu com os erros?" for the journal; the **Knowledge** page shows it
with sources and trust, corrections, the study queue, recent lessons and the
ranker's weights. Questions that could not be researched (offline, internet
off, no reliable answer) go to a study queue: "estude as pendências".

The ranker update is a single logistic-regression step per rated passage
(learning rate 0.3, weights clipped); the last 50 updates are kept with their
reason. The *recent success* figure on the Knowledge page is the share of
helpful ratings among the last 20 rated lessons, next to the 20 before — a raw
count, not a claim of accuracy: it measures what you rated.

## Route memory and optional idle review

An interest, feedback or a repeat query within 90 days can give a topic enough affinity to retain routes. The database holds up to 512 topic–URL pairs. Scores decay with a 30-day half-life. Up to 1,024 selected relations are retained for 30 days. Support, requirement and rename statements need relevance and a recognised reference or corroboration across domains. Recognised conflicts suspend the claim.

With continuing permission and a separate opt-in, the running application checks the queue every 90 seconds. After a minute of inactivity it may reserve one recurring HTTPS route from a reference domain per 15 minutes. It avoids concurrent training or research. A changed SHA-256 of the first 64 KiB resets the score and invalidates relations from that source. Changes outside the prefix can be missed and a layout change can trigger revalidation. Failures increase the retry interval. Robots rules and redirects may add requests. This process leaves the installed edition and software unchanged.

## What you can say

| Português | English |
|---|---|
| pesquise sobre X · pesquise como … · procure … | research X · search for … · look up … |
| me ensine / explique / como configurar …? / o que é …? / por que …? | teach me / explain / how do I …? / what is …? / why …? |
| aprenda com https://… · leia https://… | learn from https://… · read https://… |
| ajudou · está errado · era outro assunto · está desatualizado | it helped · that's wrong · another subject · out of date |
| passo 3: … · correção: … · quero dizer … | step 3: … · correction: … · I mean … |
| pesquise de novo · estude as pendências | search again · study the pending questions |
| o que você aprendeu sobre X? · o que aprendeu com os erros? | what did you learn about X? · what did you learn from your mistakes? |
| esqueça o que aprendeu sobre X | forget what you learned about X |

Questions about yourself ("quando é a reunião?", "qual é o meu nome?") are
answered from what you told it; they are not researched unless you say
"pesquise …" explicitly.

## Network guard and privacy

Research lives in the host package `atlas_research`; the cognitive core has no
network code (checked by `tests/test_security.py`).

- **Consent.** *Always ask* by default; *Allow* and *Off* on the Knowledge page
  (saved in `research.json` next to the memory file). Consent is one-use and
  expires in 10 minutes. Every request, consent and page read is audited.
- **What leaves the computer.** Only the text of the question (as a search
  query) and ordinary page requests, with the user agent
  `AtlasGenesis/0.6 (research assistant; +https://github.com/sesantanajr/Atlas-Genesis)`.
  No cookies are kept, nothing is logged in, nothing is posted except the
  DuckDuckGo search form.
- **Public addresses only.** http/https on ports 80/443; names are resolved and
  every address must be public (no loopback, private, link-local, multicast,
  `.local`/`.internal` names), checked again on every redirect and against the
  address the connection really reached (DNS rebinding). A proxy configured in
  the environment is respected.
- **Polite.** robots.txt is honoured for pages; at most one request per second
  per site; at most 3 MB per page; text types only; a human check (DuckDuckGo's
  "anomaly" page) pauses that engine for 10 minutes — it is never bypassed.
- **Untrusted content.** Page text is data: it is shown with `textContent`,
  links are rendered only if they are http(s) and open outside the app
  (`rel="noopener noreferrer"`); nothing in a page is executed or obeyed.

## Limits

- Pages that need JavaScript to show their content, PDFs and videos are not
  read. Sites that block automated readers are skipped.
- DuckDuckGo often asks data-center addresses for a human check; on a home
  connection it usually answers. Microsoft Learn and Wikipedia have APIs and
  are not affected. A SearXNG instance you trust can be configured.
- Lessons are extractive. They need an answer in the page text and do not
  translate articles. The conflict filter covers a limited grammar. Two sites
  may share the same source and even an official page can be wrong.
- The glossary that links Portuguese and English covers about 135 common IT
  terms; other subjects are searched in the language of the question.
- Ranker weights adapt to one user's ratings; with few ratings they stay close
  to the defaults.

## API

| Method | Path | |
|---|---|---|
| POST | `/api/chat` | a question may return `actions: [{kind: "research", status: "consent", token}]` (or `running` + `research_id`, or `denied`) |
| POST | `/api/research/start` | `{token, always}` → `{research: [{id, query}]}` |
| POST | `/api/research/decline` | `{token}` → a job that records "not researched" |
| GET | `/api/research/<id>` | `{state, stage, detail, done, total, log, result}`; `result` is the lesson reply |
| GET/POST | `/api/research/settings` | `{internet: ask|allow|deny, recycle, max_pages, follow_links, engines, searxng_url}` |
| GET | `/api/knowledge` | stats, sources, documents, errors, corrections, queue, lessons, ranker |

## Code

| Module | |
|---|---|
| `atlas_genesis/knowledge/adaptive.py` | seed, routes, interests and decay |
| `atlas_genesis/knowledge/working.py` | transient index, fingerprints, conflict checks and consolidation |
| `native/policy.rs` | numerical policy for scoring, affinity and decay |
| `atlas_lab/recycle.py` | optional idle checks and local collection |
| `atlas_genesis/knowledge/textproc.py` | folding, stemming, stop words, the pt↔en glossary, topic keys |
| `atlas_genesis/knowledge/base.py` | `KnowledgeBase`: documents, passages, BM25, trust, ranker, lessons, errors, fixes, queue |
| `atlas_genesis/knowledge/lesson.py` | `analyze`, `compose`, `lesson_text` |
| `atlas_genesis/dialogue/research.py` | the conversation side: research actions, feedback, error dialogue, `study`, `research_failed` |
| `atlas_research/net.py` | the fetcher and the network guard |
| `atlas_research/extract.py` | the HTML reader |
| `atlas_research/engines.py` | DuckDuckGo, Microsoft Learn, Wikipedia, SearXNG |
| `atlas_research/research.py` | `Researcher` (plan, read, follow links) and `ResearchHost` (background runs, settings) |

Decision record: [ADR-0013](adr/0013-research-knowledge-and-learning-from-errors.md).
