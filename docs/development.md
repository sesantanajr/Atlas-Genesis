# Development guide

This guide is for people changing Atlas Genesis: fixing bugs, adding
operators, domains or experimental conditions, or running the experiment
suite. Read [installation.md](installation.md) first, and the
[architecture](architecture.md) and [ACR specification](acr-specification.md)
for the concepts.

- [Principles](#principles)
- [Repository layout](#repository-layout)
- [Tests](#tests)
- [Coding rules](#coding-rules)
- [Adding an operator](#adding-an-operator)
- [Adding a domain generator](#adding-a-domain-generator)
- [Adding a benchmark condition](#adding-a-benchmark-condition)
- [Running the experiment suite](#running-the-experiment-suite)
- [Continuous integration](#continuous-integration)
- [Contribution workflow](#contribution-workflow)
- [Debugging tips](#debugging-tips)

## Principles

1. **Real, measurable mechanisms only.** Every capability is backed by code
   that runs and a test that exercises it. No placeholders that merely look
   intelligent.
2. **Measure, don't assume.** A change that is meant to reduce effort or
   improve generalisation ships with the experiment that measures it. A
   quantity that cannot be measured is reported as `None`, never estimated.
3. **Negative results are results.** Report regressions, rejected ideas and
   failed hypotheses as carefully as successes.
4. **Safety properties are executable.** The cognitive core stays inside the
   boundaries checked by `tests/test_security.py` (see
   [security.md](security.md)).
5. **Decisions are recorded.** Architectural choices go into an ADR
   ([adr/README.md](adr/README.md)).

## Repository layout

```text
atlas_genesis/              the cognitive core (one installable package, ADR-0002)
  core/                     AtlasGenesis runtime (atlas.py), Task (task.py)
  representation/           ACR: types, expressions, base operators, closure compiler
  sandbox/                  value limits and EvalError
  reasoning/                bottom-up enumerator, Elastic Cognitive Engine
  compiler/                 anti-unification + MDL proposals, immutable Library
  evolution/                evolution gate (proposals, sandboxed evaluation, decision)
  security/                 frozen Policy, PolicyGuard, protected targets, risk levels
  substrate/                SQLite Universal Cognitive Substrate, hash-chained audit
  memory/                   episodic / procedural / semantic / temporal memory
  metacognition/            calibrator, Brier score, calibration error, strategy monitor
  world_model/              action effects induced as programs; planning, counterfactuals
  language/                 controlled-language parsing and English rendering
  learning/                 procedural curriculum (task generators)
  knowledge/                offline collection, notes, retention and web evidence
  dialogue/                 bilingual conversation and commands
  cir/                      controlled reasoning and proof
  validation/               experiment harness (conditions) and CEI profile
  compute/                  resource profiles and meters
  __main__.py               command-line interface
atlas_lab/                  local HTTP server and interface
atlas_research/             web access, extraction and native policy loading
atlas_desktop/              desktop window and action handling
native/                     Rust policy
packaging/                  collection builder, user service and Windows installer
benchmarks/                 experiment scripts (outside the package)
experiments/results/        raw JSON results, SUMMARY.json, REPORT.md
examples/                   runnable demonstrations
tests/                      unit tests and static safety tests
docs/                       documentation, ADRs, figures (docs/assets/)
research/                   literature review, prior-art matrix, hypotheses
wiki/                       source of the GitHub wiki
.github/workflows/tests.yml continuous integration
```

## Tests

```bash
python -m unittest discover -s tests -v                              # everything
python -W error::ResourceWarning -m unittest discover -s tests -v    # as in CI
python -m unittest tests.test_compiler -v                            # one module
python -m unittest tests.test_reasoning.EngineTests.test_policy_caps_budget
```

| Module | Covers |
|---|---|
| `test_representation.py` | Types, unification, s-expressions, concept ids, interpreter |
| `test_reasoning.py` | Enumerator (multi-domain, determinism, resumability, OE, sandbox) and engine (honest failure, ambiguity query, confidence, policy cap) |
| `test_compiler.py` | Anti-unification, rewriting, polymorphic abstraction discovery, min-tasks rule, effort reduction, cross-domain transfer, persistence |
| `test_evolution.py` | Gate decisions (promote, reject, forbidden, pending approval), policy tampering, consolidation end to end |
| `test_memory.py` | Persistence across restarts, episodes, contradictions, temporal succession, audit tamper evidence |
| `test_world_language_meta.py` | World model, controlled language, calibrator, CEI |
| `test_offline.py`, `test_adaptive.py` | Reference search, retention, ratings and idle review |
| `test_documentation.py` | Versions, installers, Wiki navigation, repository links and optional Wiki comparison |
| `test_security.py` | Static safety checks on the package source |
| `test_lab.py` | Atlas Lab: the real server on a free loopback port (learning loop, jobs, training, learning test, rollback, automatic consolidation), its request guards, and static checks of the app and its web pages |

Tests must be fast: use the `test` profile or explicit small budgets, and
close databases (CI fails on `ResourceWarning`).

## Coding rules

- **Standard library only.** No runtime dependency without an ADR.
- **Inside `atlas_genesis/`**: no network, process, threading, serialization
  or dynamic-import modules (`socket`, `urllib`, `http`, `requests`,
  `subprocess`, `multiprocessing`, `pickle`, `marshal`, `shelve`,
  `importlib`, `ftplib`, `smtplib`, `telnetlib`, `asyncio`, `threading`,
  `webbrowser`); no `eval(`, `exec(`, `compile(`, `os.system`, `os.popen`,
  `__import__`; no indirect process creation (`os.fork`, `os.exec*`,
  `os.spawn*`, `os.posix_spawn*`, `os.startfile`, `pty`, and
  `platform.processor()`, `platform.platform()` or `platform.architecture()`,
  which can run a command); `ctypes` only in `compute/meter.py`. These rules are enforced
  by `tests/test_security.py`. Scripts in `benchmarks/` may use
  `multiprocessing` and write files.
- **Totality.** Every operator and every evaluation path terminates; partial
  operations raise `EvalError` (from `atlas_genesis/sandbox/limits.py`).
- **Immutability.** Expressions are tuples, `Library` is immutable (changes
  return a new library), `Policy` is frozen.
- **Determinism.** No randomness in the cognitive path; the curriculum
  generators and the bootstrap statistics in `validation/cei.py` use
  explicitly seeded `random.Random` instances. The candidate count of a solve
  must not depend on timing, iteration order of unordered containers or the
  machine.
- **Honesty in code paths.** Never return an unverified program as a solution;
  never fill a measurement that could not be taken.
- **Style.** PEP 8, `from __future__ import annotations`, type hints on public
  functions, docstrings that state scope and limits.
- **Atlas Lab (`atlas_lab/`)** may use `http.server` and `threading`, which
  the core may not, but no process creation and no dynamic code
  (`tests/test_lab.py`). Only the worker thread touches `AtlasGenesis`;
  request threads read through `Memory(path, readonly=True)`.

## Working on Atlas Lab

Run it on a scratch memory, so experiments do not mix with your own:

```bash
python -m atlas_lab --db /tmp/lab-dev.db --profile test --idle-seconds 5
```

Python changes need a restart; changes to `atlas_lab/static/` need only a
reload of the page (static files are served with `Cache-Control: no-cache`).

The web app has no build step, so these rules are checked by tests instead
of a compiler:

- **No inline code or style.** The Content-Security-Policy forbids inline
  scripts, styles and event handlers. Build elements with `h()` and `s()` from
  `static/ui.js`, which refuse a `style` attribute. Set dynamic geometry
  through `element.style.<property>`.
- **Text, never HTML.** Text is set with `textContent` (what `h()` does).
  `innerHTML`, `insertAdjacentHTML`, `document.write` and `eval` are rejected
  by `LabFrontendTests`.
- **Every visible string goes through `t('key')`**, with the key in both
  dictionaries of `static/i18n.js` (`pt-BR` and `en`). A test fails on a key
  that is missing from either language.
- **Charts.** Strategy colours follow one fixed order: recall, reuse, search,
  then grey for unsolved. Light and dark values are defined in `app.css`.
  Every chart has a legend, a tooltip and a table view.
- **Imports.** Every imported name must be exported by its module; a test
  checks this too. `node --check` on a copy of each file renamed to `.mjs` is
  a quick optional syntax check.

## Adding an operator

Base operators live in `BASE_OPERATORS` in
`atlas_genesis/representation/operators.py`. An `Operator` has:

| Field | Meaning |
|---|---|
| `name` | Unique identifier. Must not contain whitespace or parentheses, must not start with `$`, `&`, `?`, `#` or `'`, must not look like an input (`x0`, `x1`, …) or an integer (the s-expression parser would read it as one), and must not start with `abs_` (reserved for learned abstractions). |
| `params`, `ret` | Types from `representation/types.py`: `INT`, `BOOL`, `CHAR`, `tlist(T)`, `tfn(A, B)` (unary function slot), `tvar("a")`. |
| `fn` | The Python implementation. |
| `gloss` | English template with `{0}`, `{1}` … placeholders, used by `describe`. |
| `kind`, `body`, `meta` | `"primitive"` for base operators; abstractions set `kind="abstraction"` and a `body`. |

Use the helper: `_op(name, params, ret, fn, gloss)`.

Checklist:

1. **Pure and total.** No I/O, no global state, no randomness, no unbounded
   loops or recursion. Raise `EvalError` for invalid arguments (empty list,
   division by zero, out-of-range values).
2. **Bounded.** Wrap any result that can grow in magnitude with `check_int`
   and any list that can grow in length with `check_list`; bound iteration
   counts (see `MAX_RANGE`).
3. **Values.** Use only runtime value types: `int`, `bool`, one-character
   `str`, and tuples of these (lists are tuples; grids are tuples of tuples).
4. **First-order discipline.** Function-typed parameters must be explicit
   `tfn(...)` slots; function values may neither take nor return functions.
5. **Tests.** Add semantic tests (including the `EvalError` cases) to
   `tests/test_representation.py` or `tests/test_reasoning.py`, and a search
   test showing the operator is found when it is needed. Keep
   `tests/test_security.py` passing (it rejects I/O-like operator names).
6. **Measure the cost.** Every operator widens the search for *every* task.
   Re-run at least the `baseline` condition of the experiment suite and report
   the change in candidates per correct solution.

**Compatibility of stored memories.** Changing the base operator set changes
behaviour in ways the version hashes do not show:

- The library version hash covers only the abstractions' names, bodies and
  archived flags. Changing the *implementation* of a base operator silently
  changes the meaning of every stored program and abstraction that uses it,
  while the version stays the same. Recall and reuse re-verify stored programs
  against the examples, so they fail safe (a miss, not a wrong answer), but
  abstractions in the active library carry the new semantics without having
  passed the gate again.
- Removing or renaming an operator makes any stored abstraction that uses it
  fail to load (unknown operator at start-up) and makes stored programs that
  use it unusable.
- Adding an operator, changing the operator order, the base constants or the
  probe values used for observational equivalence changes candidate counts,
  so effort numbers are only comparable within one code version.

Migration: start from a fresh database, or re-validate the stored library on
validation tasks before using it; record the change in `CHANGELOG.md`. There
is no automatic schema or library migration in v0.1.

Adding a new **base type** (for example rationals) is a larger change: it
touches `representation/types.py`, `type_of_value`, the enumerator's
`probe_values`, `core/task.normalize_value`, and the controlled language's
parsing and formatting.

## Adding a domain generator

Domains are procedural task generators in
`atlas_genesis/learning/curriculum.py`:

1. Write `gen_<domain>(rng, n_stages, structured=True)` returning an ACR
   expression over the input `X` (`inp(0)`) built **only from base
   operators**. Provide two kinds of stages: primitive stages, and — for the
   structured distribution — latent multi-step *motifs*. With
   `structured=False` only primitive stages may be used; that is the control
   distribution.
2. Add an input sampler branch to `sample_input(domain, rng)`. Inputs must be
   valid runtime values within the sandbox limits.
3. Register the generator in `GENERATORS`.
4. Check that `make_task` keeps enough tasks: it discards programs that
   raise errors, outputs longer than 24 elements or integers above 10,000 in
   magnitude, near-constant outputs (≤ 2 distinct), the identity, and mostly
   empty outputs.
5. Add the domain to the `domains` you pass to `build_suite` (default
   `("list", "string", "integer", "grid")`).

Seeds are derived from the base seed and the domain's **index** in
`domains` (`seed * 1000 + r * 37 + i` for training round `r`,
`seed * 7919 + i` for validation, `seed * 104729 + i` for test). Appending a
domain at the end leaves the existing domains' tasks unchanged; inserting one
in the middle changes them. Train, validation and test are disjoint at the
level of programs (a shared `seen` set). The hidden program is stored in
`task.meta` for analysis only and must never be given to the solver.

## Adding a benchmark condition

Conditions are entries of `CONDITIONS` in
`atlas_genesis/validation/benchmark.py`: a name mapped to overrides of
`AtlasConfig` (`core/atlas.py`), for example:

```python
CONDITIONS["atlas_no_revisit"] = {"revisit_failures": False}
```

Available fields: `use_recall`, `use_reuse`, `use_compiler`, `gate_enabled`,
`ambiguity_check`, `min_tasks`, `max_new_abstractions`, `mdl_weight`,
`min_gain`, `min_effort_gain`, `archive_after_rounds`, `retry_after_rounds`,
`revisit_failures`, `revisit_limit`, `revisit_max_tier`,
`consolidate_min_new`, `learn_calibration` (the profile is set by the runner).

- The `cumulative` experiment in `benchmarks/run_benchmarks.py` runs every
  entry of `CONDITIONS` for every seed automatically.
- To show the condition in the report, add it to `ORDER` and `LABEL` in
  `benchmarks/make_report.py`. The effort figure shows every condition in
  `ORDER`; the anytime figure shows only `baseline`, `memory_only` and
  `atlas_full` (a three-slot categorical palette — do not cycle colours).
- Every condition sees the same tasks in the same order and starts from the
  same innate library; test tasks are solved with `learn=False`, and their
  hidden examples are used only for scoring.

## Running the experiment suite

All commands run from the repository root and write under
`experiments/results/`.

```bash
# Main suite: cumulative (5 conditions x seeds), transfer, control, few-shot
python benchmarks/run_benchmarks.py --experiment all --seeds 7 11 23 --workers 6

# One experiment, or a different profile
python benchmarks/run_benchmarks.py --experiment cumulative --seeds 7 --profile small-4gb

# Component ablation: observational equivalence on/off at a fixed budget
python benchmarks/ablation_oe.py

# Memory cost of a bank entry and projected bank memory per profile
python benchmarks/measure_memory.py

# Tables, statistics and figures from the raw files
python benchmarks/make_report.py
```

| Script | Writes |
|---|---|
| `run_benchmarks.py` | `raw/<experiment>__<condition>__seed<seed>.json` (one file per job) |
| `ablation_oe.py` | `raw/ablation_oe.json` |
| `measure_memory.py` | `raw/memory.json` |
| `make_report.py` | `SUMMARY.json`, `REPORT.md`, `docs/assets/fig-anytime-{light,dark}.svg`, `docs/assets/fig-effort-{light,dark}.svg` |

Notes:

- `--experiment` is one of `all`, `cumulative`, `transfer`, `control`,
  `fewshot`. The `transfer`, `control` and `fewshot` experiments use only the
  first seed and the `baseline` and `atlas_full` conditions.
- Each job runs in a fresh process (`maxtasksperchild=1`), so peak-memory
  figures are per job. Finished jobs are skipped on re-runs unless `--force`
  is given — delete or force when the code changes.
- The suite is CPU-heavy and can take a long time; choose `--workers` no larger
  than the number of physical cores you can spare, because parallel jobs
  compete for CPU and memory bandwidth (candidate counts are unaffected; CPU
  seconds may be).
- `make_report.py` never hand-edits numbers: every table and figure is
  regenerated from the raw JSON. Commit the raw files together with the report
  and note the commit that produced them.
- Results are interpreted in [benchmarks.md](benchmarks.md) and
  [experimentation.md](experimentation.md); the current numbers are in
  [REPORT.md](../experiments/results/REPORT.md).

## Continuous integration

`.github/workflows/tests.yml` runs on every push and pull request with
read-only repository permissions:

- matrix: Ubuntu with Python 3.9, 3.11 and 3.13; Windows and macOS with
  Python 3.13. Python 3.9 runs on Ubuntu 24.04, because it has been
  end-of-life since October 2025 and the newest Ubuntu image has no builds
  for it;
- unit and static safety tests:
  `python -W error::ResourceWarning -m unittest discover -s tests -v`;
- a CLI smoke test on the `test` profile;
- an Atlas Lab smoke test (`python -m atlas_lab --version`), and a check
  that the installed package ships the app's web files.

The experiment suite is **not** run in CI (too long); its results are
produced deliberately and committed with the report.

## Publishing the Wiki

GitHub renders the root README from the default branch, `main`. The [Wiki](https://github.com/sesantanajr/Atlas-Genesis/wiki) has a [separate Git repository](https://docs.github.com/en/communities/documenting-your-project-with-wikis/adding-or-editing-wiki-pages#cloning-wikis-to-your-computer). Its default branch here is `master`. Committing to `wiki/`, tagging a release and uploading an installer leave the public Wiki unchanged.

1. Use the release files and their actual sizes to update the two READMEs, the two download SVGs, the Windows and offline guides, and `wiki/`. Retain the measured versions in research reports. Use absolute GitHub Wiki URLs so the same links work in both repositories.
2. Run `python -m unittest discover -s tests -p test_documentation.py`. The standard CI matrix includes these checks. Publish the reviewed source changes to `main`.
3. From a clean checkout of that revision, clone the Wiki next to it. For an existing clean Wiki checkout, use `git -C ../atlas-wiki pull --ff-only`. Review the comparison **before copying**. Reconcile independent web edits back into the source first.

```bash
git clone https://github.com/sesantanajr/Atlas-Genesis.wiki.git ../atlas-wiki
ATLAS_WIKI_DIR=../atlas-wiki python -m unittest discover -s tests -p test_documentation.py
```

4. After reconciling differences, copy the Markdown files, including the sidebar and footer. Review each rename or retirement individually. The comparison reports unexpected pages. In PowerShell use `Copy-Item wiki/*.md ../atlas-wiki/` and set `$env:ATLAS_WIKI_DIR = '../atlas-wiki'` before running the same Python command.

```bash
cp wiki/*.md ../atlas-wiki/
git -C ../atlas-wiki add -- '*.md'
git -C ../atlas-wiki diff --cached --check
git -C ../atlas-wiki diff --cached
ATLAS_WIKI_DIR=../atlas-wiki python -m unittest discover -s tests -p test_documentation.py
git -C ../atlas-wiki commit -m "Sync published pages with the reviewed main revision"
git -C ../atlas-wiki push origin HEAD:master
```

5. Verify [Home](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home), [Português](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR), [Windows](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App) and the release links on GitHub. For a publication audit, repeat the comparison against a fresh clone. The comparison reads local files and ignores newline conventions. CI does not write to the Wiki.

## Contribution workflow

1. Open an issue describing the problem or the hypothesis you want to test
   (security problems: see [security.md](security.md#reporting-a-vulnerability)
   instead).
2. Work on a branch; keep pull requests small and focused.
3. Include tests. For changes to the engine, compiler, gate, memory or
   curriculum, include before/after results from the experiment suite with
   the same seeds and profile, and show that there is no regression (the gate
   tests and the relevant conditions).
4. Add or update an ADR for architectural decisions, and update the
   documentation and `CHANGELOG.md`.
5. Negative results are welcome: a well-documented failed idea is a
   contribution.
6. Reviews check: correctness, safety rules, determinism, measurement
   honesty, documentation. CI must pass.
7. Maintainers create tags deliberately. The `windows-msi` workflow publishes release assets on `v*` tags. Wiki publication is separate.

## Debugging tips

- `--db :memory:` gives a throw-away session; `--profile test` keeps budgets
  small.
- Inspect a database with any SQLite client, for example:

  ```sql
  SELECT version, parent, status, change FROM library_versions ORDER BY created_at;
  SELECT seq, actor, action, detail FROM audit ORDER BY seq;
  SELECT kind, target, risk, status FROM proposals ORDER BY id;
  SELECT task, solved, program, strategy, candidates FROM episodes ORDER BY id DESC LIMIT 20;
  ```

- `SolveResult.to_dict()` contains everything the engine knows about a
  solve: strategy, tier, candidates, CPU time, confidence, alternatives,
  behaviours, query, partial hypothesis and limitation message.
- `Enumerator(lib, task, observational_equivalence=False)` and the
  `EngineConfig` switches (`use_recall`, `use_reuse`, `ambiguity_check`,
  `verify_reuse`, `max_tier`) help isolate a behaviour; `atlas.solve(task,
  **overrides)` passes them to a single solve.
