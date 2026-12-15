<p align="center">
  <img src="docs/assets/atlas-genesis.png" alt="Atlas Genesis — Universal Adaptive Intelligence. One intelligence. Continuous evolution. Minimal computation." width="100%">
</p>

# Atlas Genesis

**Universal Adaptive Intelligence** — *One intelligence. Continuous evolution. Minimal computation.*

[![tests](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/tests.yml/badge.svg)](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/tests.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab)
![Rust](https://img.shields.io/badge/route%20policy-Rust-b45309)
![SQLite](https://img.shields.io/badge/memory-SQLite-1760d8)
![GPU: not required](https://img.shields.io/badge/GPU-not%20required-555555)
![status: research prototype](https://img.shields.io/badge/status-research%20prototype-e76624)

<p align="center">
  <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.5.0/AtlasGenesis-0.5.0-x64-en-US.msi"><img src="docs/assets/download-msi-en.svg" alt="Download Atlas Genesis 0.5.0 for Windows (MSI x64, English)" width="340"></a>
  <br>
  <sub><a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.5.0/AtlasGenesis-0.5.0-x64-pt-BR.msi">Portuguese installer</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.5.0/SHA256SUMS.txt">SHA256SUMS</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases">All releases</a></sub>
</p>

🇧🇷 [Leia em português](README.pt-BR.md) · 📖 [Wiki](https://github.com/sesantanajr/Atlas-Genesis/wiki) · 📄 [Whitepaper](docs/whitepaper.md) · 📊 [Results](experiments/results/REPORT.md) · 🧪 [v5.0 Phase 0](research/v5-phase0/README.md)

## A personal symbolic assistant

**Atlas Genesis 0.5** ships with **1,111,309 Portuguese article introductions** in both Windows installers. The read-only reference library uses a [November 2023 Wikipedia snapshot](https://huggingface.co/datasets/wikimedia/wikipedia/tree/b04c8d1ceb2f5cd4588862100d08de323dccfbaa/20231101.pt). [Attribution and licensing](packaging/offline/CREDITOS.txt).

Try `offline: fotossíntese`, `teach: project database = SQLite` and `project database?`. Under **Library** you can teach short TXT or Markdown notes, check retention decisions and resolve conflicts. The notebook lives in a separate SQLite database. Atlas uses CPU, explicit rules and local indexes. It requires no generative model, GPU or API subscription. Web research requires permission.

![Offline library](docs/assets/biblioteca.png)

[Portuguese walkthrough](docs/memoria-adaptativa.md) · [Windows setup](docs/windows-app.md) · [Research design](docs/research.md) · [Phase 0 measurements](experiments/phase0-v5/REPORT.md)

![The Atlas Genesis conversation window](docs/assets/conversa.png)

Try these messages in one conversation.

```text
logic: Every production server is critical.
logic: web-02 is a production server.
logic: Is web-02 critical?
Why?
```

**Customize** lets you choose tone, technical level, format and interests. Under **Knowledge** you can inspect route weights, expiry and extracted relations. Network rechecks are optional, require continuous permission and are off by default. Windows includes the Rust scoring library. Running from a source checkout also works with the Python reference implementation.

## Research programme

Atlas Genesis is a research programme and a working prototype that explores an
alternative path to general problem solving: **one cognitive system that
accumulates, compresses and reuses what it learns, so that every solved problem
makes later problems cheaper** — on an ordinary CPU, with no language model, no
GPU and zero external tokens.

The current release is **0.5.0**. Its core, from version 0.1, is deliberately
small and fully measured; 0.2 added conversation and the Windows app, and 0.3
added research with consent. Atlas Genesis is **not** AGI and does not claim to
be. It exists to test, with reproducible numbers, whether *cumulative cognitive
compilation* reduces the effort needed to solve problems the system has never
seen — and what that learning costs.

## At a glance

- **One entity, not a team of agents.** One memory, one typed representation, one
  library of abstractions shared by every domain (integer lists, strings,
  integers, grids).
- **Reasoning as program synthesis.** A task is a few input/output examples; the
  system searches for a small typed program that explains them (bottom-up
  enumeration with observational equivalence), cheapest strategies first:
  recall → reuse → elastic search.
- **Learning as compilation.** Recurring sub-programs are found by
  anti-unification, ranked by minimum description length, generalised to
  polymorphic operators — and promoted only if they help on held-out tasks.
- **Controlled evolution.** Every change to the library is evaluated in a sandbox,
  versioned, recorded in a hash-chained audit log and reversible. The system
  cannot change its own permissions, limits, objectives or supervision.
- **Honest about uncertainty.** Calibrated confidence, detection of ambiguous
  examples with a question that would resolve them, explicit failure reports.
- **CPU-first.** Resource profiles from 2 GB to 16 GB of RAM; Python standard
  library only; SQLite persistence; runs offline.

## Results (v0.1)

<!-- RESULTS:BEGIN -->
Every number below comes from the [experiment report](experiments/results/REPORT.md).
`benchmarks/make_report.py` generates it from the raw per-task records in
`experiments/results/raw/`.

- **Effort** is counted in **candidate programs evaluated**. It is deterministic
  and does not depend on the hardware.
- **The main experiment** has 120 unseen test tasks (3 seeds × 40).
- **Correct** means the program also reproduces 5 hidden examples it never saw.

| Condition | Correct on unseen tasks | Candidates per correct solution | Anytime AUC | Retention (min) |
|---|---|---|---|---|
| Innate search only (baseline) | 87.5 % | 104,109 | 0.619 | 100 % |
| Memory only: store and reuse whole solutions | 87.5 % | 103,265 | 0.648 | 100 % |
| **Atlas Genesis (full)** | **92.5 %** | **41,663** | **0.734** | **100 %** |
| Ablation: no evolution gate | 92.5 % | 34,408 | 0.741 | 91.7 % |

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/fig-anytime-dark.svg"><img alt="Share of unseen tasks solved correctly within N candidates. At one million candidates: Atlas Genesis 92.5 %, baseline and memory only 87.5 %." src="docs/assets/fig-anytime-light.svg"></picture>

**What held up**

- **More unseen tasks solved.** +5.0 percentage points over the baseline (paired
  95 % CI 0.8 to 9.2). Seven tasks were solved only by Atlas Genesis, one only by
  the baseline.
- **Less search.** Atlas Genesis needed 2.5× fewer candidates per correct
  solution.
  - Against *memory only*, which has the same reuse shortcut, effort per task fell
    1.7× in geometric mean (Δlog₁₀ −0.22, CI −0.31 to −0.13).
  - Counting only answers found by search, effort fell 1.9×.
- **No forgetting, better self-assessment.** Retention was 100 % in every round of
  every seed. Learned calibration cut the expected calibration error from 0.145 to
  0.059.
- **Small machines.** Under every resource profile from 2 GB to 16 GB, Atlas Genesis
  solved 1 to 4 more of the 40 test tasks than the baseline (one seed). Peak memory
  per run stayed at or below 412 MB.

**What did not hold up** (in full in the report and the [whitepaper](docs/whitepaper.md#6-results))

- **The median task is no cheaper.** The effort factor on the median task is 0.99×.
  The saving is concentrated in hard tasks.
- **Learning has not paid for itself yet.**
  - The evolution gate spent 46.6 M candidates, 58 % of all effort.
  - With learning included, Atlas Genesis' total compute is 80.6 M candidates
    against the baseline's 50.3 M.
  - It breaks even only after about 700 more tasks, or about 6,000 counted in
    CPU-seconds.
- **The gate showed no measurable benefit.** Accuracy and effort with and without
  it cannot be told apart. The only point in its favour is the one forgetting
  event, which happened without it.
- **The two-task support rule changed nothing.** It produced identical libraries.
- **No cross-domain transfer.** A library learned on integer lists made strings,
  grids and integers slightly *more* expensive (Δlog₁₀ +0.04, CI +0.03 to +0.05),
  and lost one task.
- **The gains do not depend on latent structure.** On a control distribution
  without planted motifs, they were as large as on the structured one.
- **No reliable few-shot gain.** With 3 examples instead of 5, the +5 pp gain is
  not significant and precision fell.
- **A defect found in review.** Reuse could accept a stored program that fits the
  examples by chance.
  - The world model now verifies reused programs (`verify_reuse`).
  - The option is off by default, the setting every reported number was measured
    with.

Hypotheses: 5 supported, 1 partly supported, 3 not supported and 1 contradicted.
See [research/hypotheses.md](research/hypotheses.md).
<!-- RESULTS:END -->

## How it works

```mermaid
flowchart LR
    T["Task<br/>a few input → output examples"] --> R{"Recall<br/>same task seen?"}
    R -- yes --> V["Verify on the examples"]
    R -- no --> U{"Reuse<br/>a stored program<br/>of the same type?"}
    U -- fits --> V
    U -- no --> S["Elastic search<br/>typed enumeration + OE<br/>5K → 60K → 700K candidates"]
    S --> A["Ambiguity check<br/>alternatives → question"]
    A --> V
    V --> M[("Memory<br/>episodes · facts · library · audit")]
    M -. consolidation .-> C["Compilation<br/>anti-unification + MDL"]
    C --> G{"Evolution gate<br/>sandboxed validation"}
    G -- promote --> L["New library version"]
    G -- reject --> M
    L -. used by .-> S
```

| Component | What v0.1 implements | Code |
|---|---|---|
| Universal Cognitive Substrate | SQLite graph of concepts, facts with provenance, confidence, epistemic status and validity time; episodes; versioned library; hash-chained audit | [`substrate/`](atlas_genesis/substrate), [`memory/`](atlas_genesis/memory) |
| Atlas Cognitive Representation | polymorphic types, typed combinator terms, content-addressed concepts, s-expression syntax | [`representation/`](atlas_genesis/representation) |
| Elastic Cognitive Engine | recall → reuse → resumable tiered search under CPU and candidate limits | [`reasoning/`](atlas_genesis/reasoning) |
| Adaptive Cognitive Compilation | anti-unification, MDL ranking, polymorphic signature inference | [`compiler/`](atlas_genesis/compiler) |
| Controlled evolution | sandboxed gate, risk-based authorisation, rollback, protected targets | [`evolution/`](atlas_genesis/evolution), [`security/`](atlas_genesis/security) |
| Metacognition | online-calibrated confidence, Brier/ECE, strategy statistics, ambiguity questions | [`metacognition/`](atlas_genesis/metacognition) |
| World model | actions induced as programs; prediction, planning, counterfactuals (toy worlds) | [`world_model/`](atlas_genesis/world_model) |
| Language | controlled example language in, English glosses of programs out | [`language/`](atlas_genesis/language) |
| Cognitive Efficiency Index | quality × effort × resources profile, full-cost accounting | [`validation/`](atlas_genesis/validation) |

## Quickstart

Requires Python 3.9 or newer. There are no third-party dependencies.

```bash
git clone https://github.com/sesantanajr/Atlas-Genesis.git
cd Atlas-Genesis
python -m unittest discover -s tests        # the full test suite
python -m atlas_genesis --profile small-4gb solve "[3,1,2] -> [3,2,1]; [5,9,0,7] -> [9,7,5,0]"
```

```text
program     : (reverse (sort x0))
meaning     : the input sorted reversed
confidence  : 0.79
strategy    : search
effort      : 2482 candidates, 0.109 CPU-s, profile small-4gb
```

The episode is stored in `atlas.db` (use `--db` to choose another file), so the
same request is answered by recall next time. From Python:

```python
from atlas_genesis import AtlasConfig, AtlasGenesis
from atlas_genesis.language.controlled import parse_examples

with AtlasGenesis("atlas.db", AtlasConfig(profile="small-4gb")) as atlas:
    r = atlas.solve(parse_examples('"Hello World" -> "HELLOWORLD"; "a1 b2" -> "AB"'))
    print(r.program_text)   # (map &upper (filter &is_alpha x0))
    print(r.confidence)     # calibrated probability that it generalises
```

More in [`examples/`](examples): a multi-domain quickstart, cumulative learning on
a curriculum, a world model with planning and counterfactuals, and a knowledge
memory with contradictions and an audit trail. Other commands: `learn`, `stats`,
`abstractions`, `history`, `rollback`, `profiles` — see
[installation](docs/installation.md).

## Research with permission

When it does not know something, Atlas Genesis **researches** public sources
(with your permission), **reads** the pages in RAM, **learns** useful routes and
answers with a **lesson that cites its sources**. Tell it what was wrong and
it **learns from the mistake** — the next answer changes. Still no language
model and no paid API: every sentence of a lesson comes from a page it read
or from you.

```text
you   > research how to create a compliance policy in Intune
atlas > I'll research: "how to create a compliance policy in Intune".   [Search now · Always allow · No]
        Searching… reading learn.microsoft.com (3/4)… following promising links…
atlas > Create device compliance policies in Microsoft Intune      researched now · confidence 90%
        Before you start · Step by step (11 steps, source [1]) · Watch out · Sources [1] [2]
        [It helped] [That's wrong] [Fix a step] [Search again]
you   > step 2: Select Devices > Compliance
atlas > I learned from the mistake: step 2 corrected. I'll show the corrected version every time.
you   > how do I create a compliance policy in Intune?
atlas > I'll research this again. When the same procedure appears, step 2 carries your correction.
```

- **Researches like a person.** Search engines (DuckDuckGo, Microsoft Learn,
  Wikipedia, optionally your own SearXNG), then the pages, then the most
  promising links inside them — an overview page usually links to the
  procedure.
- **Answers with sources.** Steps, prerequisites, warnings and numbered
  sources with date and trust. Confidence is computed from evidence and
  capped at 90 % until you confirm an answer.
- **Learns from mistakes, visibly.** "That's wrong" asks why: another
  subject, out of date, an unreliable source, a wrong step, or your own
  correction — each with its own repair. Ratings adjust per-site trust and the
  weights it uses to choose passages; the **Knowledge** page shows all of it,
  including the error journal.
- **Asks before using the internet** (default), never sends personal
  questions to a search engine on its own, reads only public addresses,
  honours robots.txt, and treats page text as data.

Guide: [docs/research.md](docs/research.md) ·
Decision record: [ADR-0013](docs/adr/0013-research-knowledge-and-learning-from-errors.md).

## Talk to it — and watch its language grow (v0.2)

Atlas Genesis now has a **conversation**: type a message, in Portuguese or
English, and it answers or acts. Nothing in it is a language model.

```text
you   > turn [1, 2, 3] into [3, 2, 1] and [4, 5] into [5, 4]
atlas > I found the rule.  (reverse x0)   confidence 38% · 2,088 candidates · search
you   > call it mirror
atlas > Done! "mirror" is now one of my commands.
you   > mirror [7, 8, 9]
atlas > [7, 8, 9] → [9, 8, 7]
you   > put these in order for me [3, 1, 2]
atlas > I didn't understand that request. … say: I mean <a command I know>
you   > I mean sort [3, 1, 2]
atlas > I learned a new phrase: next time, "put these in order for me …" will just work.
```

What makes it different:

- **A language that grows with you.** Programs it learns from your examples
  become new verbs; phrases it misread become patterns once you correct them
  ("I mean …"); "when I say X, do Y" creates shortcuts. All of it is stored in
  the memory, audited and reversible.
- **It shows how it understood you.** Every answer carries the recognised
  intent, the rule and how sure that reading is — and, for learned programs,
  the program, its controlled-English meaning, the search effort and the
  calibrated confidence.
- **It remembers without overwriting.** "Remember that the meeting is at
  3 pm", then "…at 4 pm": the new fact closes the old one in time; the history
  stays. It refuses to store passwords and other secrets.
- **It acts on the computer, inside a fence.** Known apps and folders open at
  once; web sites only after you confirm; shutting down, deleting, installing
  or opening a terminal are refused and audited.

Guide: [docs/conversation.md](docs/conversation.md) ·
Decision record: [ADR-0012](docs/adr/0012-conversation-and-windows-app.md).

### Windows app (MSI)

<p align="center">
  <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.5.0/AtlasGenesis-0.5.0-x64-en-US.msi"><img src="docs/assets/download-msi-en.svg" alt="Download Atlas Genesis 0.5.0 for Windows (MSI x64, English)" width="340"></a>
  <br>
  <sub><a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.5.0/AtlasGenesis-0.5.0-x64-pt-BR.msi">Portuguese installer</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.5.0/SHA256SUMS.txt">SHA256SUMS</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases">All releases</a></sub>
</p>

Or download `AtlasGenesis-0.5.0-x64-pt-BR.msi` or `…-en-US.msi` from the
[releases](https://github.com/sesantanajr/Atlas-Genesis/releases) (or the
`windows-msi` workflow artifact), check `SHA256SUMS.txt` and install. Python
is bundled; no GPU is needed, and the internet only for research, with your
permission. You get a window of its own, a
Start menu entry and the `atlas` command for terminals:

```powershell
atlas "quanto é 15% de 240?"
atlas                          # a conversation in the terminal
```

Details, silent install and building the MSI: [docs/windows-app.md](docs/windows-app.md).
On any system, from a clone: `python -m atlas_desktop` (app) or
`python -m atlas_desktop.cli` (terminal).

## Atlas Lab — the local test app

Atlas Lab is the app behind the conversation, and the project's own app for teaching and testing Atlas Genesis on
your computer, and for watching its continual learning as it happens. It
needs nothing beyond the repository:

```bash
python -m atlas_lab        # prints http://127.0.0.1:8765/ to open in a browser
```

- **Conversation** — the home page (above).
- **Lab** — teach a task with examples and see:
  - the program;
  - the strategy that found it (recall, reuse or search);
  - its effort and calibrated confidence.

  Then answer its ambiguity questions, mark the answer correct or incorrect,
  and run the program on new inputs.
- **Evolution** — effort per task over time, where solutions come from,
  calibration and the library timeline. Also consolidation, on request or
  automatically when the app is idle, always through the evolution gate.
- **Training** — curriculum training with an automatic teacher. Also a
  learning test that compares the current memory with an empty one on unseen
  tasks, with confidence intervals.
- **Memory** and **Safety** — abstractions, episodes, versions with
  one-click restore, every gate decision, the audit chain, the policy and the
  limits.

It listens on the loopback address only, loads nothing from the internet and
has no dependencies. The interface is in Portuguese and English, with light
and dark themes. Guide, architecture, API and security model:
[docs/lab.md](docs/lab.md).

## v5.0 Phase 0 — scientific validation (experimental)

The v5.0 proposal asks for a Phase 0 before anything else is built. Its
proposal was checked against this code ([reconciliation](research/v5-phase0/reconciliation.md)).
Eight new hypotheses were pre-registered and three small prototypes built, with
no language model, no GPU and no external API:

- a **cognitive intermediate representation** with four-valued deduction:
  answers can be explained, contradictions stay local, facts are bitemporal;
- a **controlled compiler** for pt-BR and English that abstains instead of
  guessing;
- **concept formation**: predicates synthesised from a few examples, which
  become skills through the evolution gate.

The 0.4 chat exposes controlled deduction through `logic:`. Concept formation remains experimental. First results
([report](experiments/phase0-v5/REPORT.md)):

| Measured | Result |
|---|---|
| Concepts from 4 + 4 examples (17 concepts × 3 seeds) | accuracy 0.921, against 0.553 for a hypervector prototype and 0.592 for nearest neighbour |
| Controlled compiler, 87 sentences | 0 misread; 20 of 20 out-of-scope abstained; only 3 of 19 paraphrases read |
| Deduction over 10,000 facts | closure 0.48 CPU-s; ask p95 0.004 ms; contradictions changed 0 unrelated answers |
| Resources | 25 MB idle, 132 MB peak, skill dispatch p95 0.68 ms |
| v4.0 premise "a typo keeps > 82 % similarity" | **not supported**: 0.67–0.78 |
| A validated concept becomes a skill (≥ 80 % of new tasks) | **not supported**: 98 %, 65 % and 98 % |

Index of the ten deliverables, decisions and roadmap:
[research/v5-phase0/README.md](research/v5-phase0/README.md). The decisions are
*Proposed*: ADRs [0014](docs/adr/0014-v5-programme-amendment.md)–[0016](docs/adr/0016-concepts-as-synthesized-predicates.md).

## Initial goals of the programme

The programme set these as **goals, not results**. Their status in v0.1:

<!-- GOALS:BEGIN -->
| # | Goal | Status in v0.1 | Evidence and conditions |
|---|---|---|---|
| 1 | Core operation without a dedicated GPU | **Met** | Pure-Python CPU code. Every experiment ran on a laptop CPU, with no GPU. |
| 2 | Execution within 6 vCPUs and 12 GB of RAM | **Met, emulated** | Single-threaded jobs, six in parallel; at most 307 MB per job at the reference profile (412 MB at 16 GB). The limits were enforced in process on a 14-thread Windows laptop, not on a 6 vCPU / 12 GB Linux machine. |
| 3 | No mandatory external APIs | **Met** | Standard library only. No network code, which a static test enforces. 0 external tokens, $0. |
| 4 | Incremental learning without full retraining | **Met** | Each episode is stored at once. Consolidation adds or archives library entries. Nothing is retrained. |
| 5 | Competences persist after restarts | **Met** | SQLite substrate; `test_competence_survives_restart`. The CLI answers a repeated task by recall. |
| 6 | Cognitive reuse across tasks | **Met within the training distribution; not across domains** | 34 % of correct test solutions call a learned abstraction, and reuse answered 23 test tasks (22 correctly). Trained on lists and tested on other domains, no abstraction was used and effort rose (H5). |
| 7 | ≥ 90 % fewer external tokens on reusable tasks versus an explicit baseline | **Not evaluable** | The core uses no tokens, but no token-consuming baseline was run, so there is nothing to measure the reduction against. |
| 8 | Progressive reduction of compute cost per correctly solved task | **Partly met** | Search effort per correct test solution is 2.5× lower. Training effort stayed flat over rounds of rising difficulty while the baseline's nearly doubled. But the median task did not change. With learning counted, total compute is 1.6× the baseline's, with break-even after about 700 tasks. |
| 9 | Quality kept on repeated tasks after compilation | **Met** | Retention 100 % in every round of every seed, re-solved by reasoning with recall disabled. Precision 94.9 % against 95.5 % for the baseline. |
| 10 | Competence from few examples, when demonstrably possible | **Not demonstrated** | Every task is learned from 5 (or 3) examples. With 3, the library's accuracy gain (+5 pp, CI 0 to 12.5) is not significant and precision fell. Exploratory, one seed. |
| 11 | Evolution demonstrated by generalisation metrics | **Met within the training distribution** | Gains are measured only on unseen tasks with hidden checks: +5.0 pp, CI 0.8 to 9.2. Not across domains (H5). |
| 12 | No promotion of a critical change without validation and authorisation | **Met: enforced and tested** | Every library change passes the sandboxed gate, and medium and high risk wait for a human. Protected targets are forbidden. Tests: `test_protected_targets_are_forbidden`, `test_medium_risk_waits_for_a_human`, `test_policy_tampering_is_detected`. |
<!-- GOALS:END -->

## Documentation

| Read | For |
|---|---|
| [Whitepaper](docs/whitepaper.md) | the scientific case: formal model, method, results, limitations |
| [Manifesto](docs/manifesto.md) | the principles the project holds itself to |
| [Architecture](docs/architecture.md) · [ACR specification](docs/acr-specification.md) · [Runtime](docs/runtime.md) · [Metacognition](docs/metacognition.md) | how it is built |
| [Installation](docs/installation.md) · [Development](docs/development.md) · [Experimentation](docs/experimentation.md) | how to use, extend and evaluate it |
| [Research](docs/research.md) | how it researches, reads, cites, and learns from your corrections |
| [Conversation](docs/conversation.md) · [Windows app](docs/windows-app.md) | talking to Atlas, the language it learns, the MSI and the `atlas` command |
| [Atlas Lab](docs/lab.md) | the local test app: guide, architecture, API and security model |
| [Benchmarks](docs/benchmarks.md) · [Experiment report](experiments/results/REPORT.md) | what is measured and every number, positive and negative |
| [Security](docs/security.md) | threat model, controls and explicit non-guarantees |
| [Literature review](research/literature-review.md) · [Prior-art matrix](research/prior-art-matrix.md) · [Hypotheses](research/hypotheses.md) | scientific foundations |
| [v5.0 Phase 0](research/v5-phase0/README.md) · [Phase 0 report](experiments/phase0-v5/REPORT.md) | the v5.0 proposal checked against the code: hypotheses, prototypes, measurements, decisions |
| [Architecture decision records](docs/adr/README.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) | decisions and plans |
| [Wiki](https://github.com/sesantanajr/Atlas-Genesis/wiki) | a guided tour of all of the above |

## Repository layout

```text
atlas_genesis/          the cognitive system (one installable package, stdlib only)
  core/                 AtlasGenesis: the single cognitive entity, tasks
  representation/       ACR: types, expressions, operators, interpreter
  reasoning/            Elastic Cognitive Engine and the enumerator
  compiler/             Adaptive Cognitive Compilation, library
  memory/  substrate/   universal memory on the SQLite substrate
  evolution/ security/  evolution gate, policy, authorisation
  metacognition/        calibration, strategy statistics
  world_model/          induced action models, planning, counterfactuals
  language/             controlled language and glosses
  learning/             procedural curriculum
  compute/  sandbox/    resource profiles, meters, sandbox limits
  validation/           CEI and the experiment harness
atlas_genesis/dialogue/ the conversation: intents, skills, learned phrases, facts, commands, research dialogue
atlas_genesis/knowledge/ knowledge base: passages, BM25, source trust, ranker, lessons, errors (no network)
atlas_genesis/cir/       v5.0 Phase 0: statements and rules, four-valued deduction, controlled compiler (experimental)
atlas_genesis/concepts/  v5.0 Phase 0: concepts synthesised from examples, promoted through the gate (experimental)
native/policy.rs        Rust route scoring, decay and recheck intervals
atlas_research/         internet research (host side): network guard, HTML reader, search engines
atlas_lab/              Atlas Lab, the local test app: server, worker, web app (static/)
atlas_desktop/          Windows app: window, allowed actions, `atlas` command, self-test
packaging/windows/      MSI (WiX), launchers, icon, build script
benchmarks/             experiment runners and report generator
experiments/results/    raw JSON, summary and the generated report
experiments/phase0-v5/  v5.0 Phase 0: raw JSON and the generated report
docs/                   whitepaper, specifications, guides, ADRs, figures
research/               literature review, prior-art matrix, hypotheses; v5-phase0/
examples/               runnable examples
tests/                  unit, integration and static safety tests
wiki/                   source of the GitHub wiki
```

The programme suggested one top-level folder per subsystem; v0.1 uses one
importable package instead ([ADR-0002](docs/adr/0002-single-package-layout.md)).
The test app is a second package, so that the core keeps no network or
threading code ([ADR-0011](docs/adr/0011-local-lab-app.md)).

## Safety

Self-improvement is limited to the *content* of the library and always passes
through the evolution gate. Resource limits, permissions, objectives, the audit
log and supervision are protected targets that no proposal can change;
medium- and high-risk changes wait for a human; every change is versioned,
audited and reversible. The DSL is total (no recursion, no I/O), programs are
compiled to closures (never `eval`/`exec`), and the package contains no network
or process-spawning code — enforced by static tests. Atlas Lab is a separate
package: it binds to loopback only and checks every request's origin. It has
no authentication, so run it on a single-user computer. Internet research
lives in a third package, `atlas_research`: only after your consent, only to
public addresses (checked again on redirects and after connecting), with
robots.txt and rate limits. Read the
[security guide](docs/security.md), including what is **not** guaranteed.
To report a vulnerability, open a private security advisory on this repository.

## Limitations

v0.1 works on small synthetic domains designed by the same team that designed the
learner; it has not been evaluated on ARC-AGI or any external benchmark, nor
compared with language models, agents or RAG systems. Programs are small (about a
dozen nodes at most), the implementation is interpreted Python, and the evolution
gate is expensive. The [whitepaper](docs/whitepaper.md#8-limitations-and-threats-to-validity)
and the [report](experiments/results/REPORT.md) list the negative results.

## Contributing

Issues and pull requests are welcome — including reproductions that contradict
the reported results. Start with the [development guide](docs/development.md);
experimental changes follow the rules in the
[experimentation guide](docs/experimentation.md).

## License

No license has been chosen yet. Until the repository owner adds one, the default
copyright rules apply and no rights to reuse the code are granted.
