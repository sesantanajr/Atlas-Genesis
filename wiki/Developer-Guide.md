# Developer Guide

> Repository guides: [`docs/development.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/development.md) and [`docs/experimentation.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/experimentation.md)

## Repository layout

```
atlas_genesis/          the cognitive runtime (standard library only)
  core/                 AtlasGenesis runtime, Task
  representation/       ACR: types, expressions, operators, interpreter
  sandbox/              value limits of the ACR
  reasoning/            Elastic Cognitive Engine, typed enumerator
  compiler/             Adaptive Cognitive Compilation, library
  substrate/            Universal Cognitive Substrate (SQLite)
  memory/               memory dimensions over the substrate
  metacognition/        calibrator, calibration metrics, strategy monitor
  evolution/            evolution gate
  security/             immutable policy and guard
  compute/              resource profiles, meters
  learning/             procedural curriculum
  world_model/          world model
  language/             controlled language
  knowledge/            offline collection, personal notebook and policy
  cir/                  controlled reasoning
  validation/           Cognitive Efficiency Index, experiment harness
  __main__.py           command-line interface
atlas_lab/              local HTTP server and web interface
atlas_desktop/          desktop launch and permitted actions
atlas_research/         web client, extraction and native policy host
native/                 Rust numeric policy
packaging/              offline collection builder and platform packaging
benchmarks/             experiment runners and report generator
experiments/results/    raw JSON results, SUMMARY.json, REPORT.md
examples/               runnable demonstrations
tests/                  unit tests and static safety tests
docs/                   architecture, specifications, guides, ADRs, figures
research/               literature review, prior-art matrix, hypotheses
wiki/                   source of these wiki pages
```

## Rules of the code base

- **Standard library only.** No third-party packages in `atlas_genesis/`.
- **No outside world.** Inside `atlas_genesis/`, never import `socket`, `urllib`, `http`, `requests`, `subprocess`, `multiprocessing`, `pickle`, `marshal`, `shelve`, `importlib`, `ftplib`, `smtplib`, `telnetlib`, `asyncio`, `threading` or `webbrowser`; never use `eval`, `exec`, `compile`, `os.system`, `os.popen` or `__import__`; never create processes indirectly (`os.fork`, `os.exec*`, `os.spawn*`, `os.posix_spawn*`, `os.startfile`, `pty`, or `platform.processor()`, `platform.platform()` and `platform.architecture()`, which can run a command); `ctypes` only in `compute/meter.py`. The static tests in `tests/test_security.py` enforce this.
- **Immutability.** Never mutate a `Library` in place; build a new one (`with_abstraction`, `with_archived`).
- **Close what you open.** `AtlasGenesis` and `Memory` hold SQLite connections; use them as context managers or call `close()`. Tests run with `-W error::ResourceWarning`.
- **Count every candidate.** Any new reasoning path must report its effort in candidates so that comparisons stay honest.
- **Every self-change goes through the gate.** Do not add code paths that alter the production library without an `EvolutionGate` decision.

## Tests

```bash
python -W error::ResourceWarning -m unittest discover -s tests -v
```

| File | Covers |
|---|---|
| `test_representation.py` | types, unification, anti-unification, s-expressions, content ids, interpreter |
| `test_reasoning.py` | multi-domain solving, deterministic effort, resumable search, OE, sandbox limits, honest failure, ambiguity queries, confidence, policy caps |
| `test_compiler.py` | anti-unification, semantics-preserving rewriting, polymorphic abstraction discovery, the multi-task rule, effort reduction, cross-domain transfer, persistence |
| `test_memory.py` | survival across restarts, episode round-trip, contradictions, temporal succession, audit tamper evidence |
| `test_evolution.py` | promotion, rejection, forbidden targets, human approval, policy tampering, end-to-end consolidation |
| `test_world_language_meta.py` | world model, controlled language, calibration, strategy monitor, profiles, bootstrap |
| `test_offline.py`, `test_adaptive.py` | library search, personal retention, route learning and review |
| `test_documentation.py` | release numbers, downloads, local references and Wiki navigation |
| `test_security.py` | static safety guarantees |

Continuous integration ([`.github/workflows/tests.yml`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/.github/workflows/tests.yml)) runs the suite on Ubuntu (Python 3.9, 3.11, 3.13), Windows and macOS (3.13), plus a CLI smoke test.

## Adding an innate operator

Operators live in `BASE_OPERATORS` in [`representation/operators.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/representation/operators.py):

```python
_op("sign", [INT], INT, lambda x: (x > 0) - (x < 0), "the sign of {0}"),
```

1. Choose the most general correct signature (type variables `a`, `b`, `c` for polymorphism; function parameters explicitly as `tfn(...)`).
2. Make the implementation **pure and total inside the sandbox**: raise `EvalError` outside its domain, and wrap any value that can grow with `check_int` / `check_list`.
3. Write a gloss with `{0}`, `{1}` placeholders; it is used by `explain`.
4. Add tests, then re-run the benchmarks.

Every innate operator widens the search at every program size, so it must earn its place with measured evidence — the same standard the gate applies to learned abstractions. Note that the library version hash covers learned abstractions only: results and memory files are comparable only between runs with the same innate operator set, so record the commit hash with any published numbers. The order of `BASE_OPERATORS` determines the enumeration order, so inserting an operator changes candidate counts.

## Adding a task domain

In [`learning/curriculum.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/learning/curriculum.py):

1. Write `gen_<domain>(rng, n_stages, structured)` returning an ACR expression over the input `X`, built only from innate operators, with optional latent motifs for the structured distribution.
2. Register it in `GENERATORS` and add an input sampler branch to `sample_input`.
3. `make_task` already discards degenerate tasks (constant or identity outputs, mostly empty outputs, oversized values).
4. Use it via `build_suite(domains=(...))` and check the generated tasks by hand before benchmarking.

## Adding a condition or an ablation

Add an entry to `CONDITIONS` in [`validation/benchmark.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/validation/benchmark.py) — a dictionary of `AtlasConfig` overrides. The `cumulative` experiment runs every condition in `CONDITIONS`; the secondary experiments list their conditions explicitly in `jobs_for` in `benchmarks/run_benchmarks.py`. Write down the question the condition answers, and the hypothesis it bears on, before running it.

## Running experiments and regenerating the report

```bash
python benchmarks/run_benchmarks.py --experiment cumulative --seeds 7 11 23 --workers 6
python benchmarks/run_benchmarks.py --experiment transfer      # also: control, fewshot, profiles, all
python benchmarks/ablation_oe.py
python benchmarks/measure_memory.py
python benchmarks/make_report.py
```

Raw results are cached per (experiment, condition, seed) in `experiments/results/raw/`; pass `--force` to recompute. The report, the summary and the figures are regenerated from those files and never edited by hand; commit raw results together with the report and record the commit that produced them. Benchmarks are CPU-heavy: each job is single-threaded, so `--workers` should not exceed the number of cores you can spare. If a result is disappointing, it is reported — see the [Benchmarks and Results](https://github.com/sesantanajr/Atlas-Genesis/wiki/Benchmarks-and-Results) caveats.

## Documentation and decisions

- Architectural decisions are recorded as ADRs in `docs/adr/` (see the [Decision Log](https://github.com/sesantanajr/Atlas-Genesis/wiki/Decision-Log) for the template).
- User-visible changes go into `CHANGELOG.md`.
- Wiki pages are edited in `wiki/` in the main repository and published to the GitHub wiki.
- [Publishing the Wiki](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/development.md#publishing-the-wiki) requires a separate Git push. The Windows workflow publishes release assets for version tags.

## Contributing

Contributions are judged by evidence: a pull request that changes behaviour should say which hypothesis or metric it affects and include the measurement. Negative results, reproductions and corrections are as welcome as improvements.
