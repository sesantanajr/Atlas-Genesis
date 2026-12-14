# ADR-0002: One installable package instead of hyphenated top-level folders

**Status:** Accepted — 2026-12-14

## Context

Section 24 of the specification proposes a repository with twenty-one
top-level folders (`core/`, `cognitive-substrate/`, `representation/`,
`compiler/`, `memory/`, `reasoning/`, `learning/`, `world-model/`,
`metacognition/`, `evolution/`, `runtime/`, `sandbox/`, `neural/`,
`symbolic/`, `language/`, `security/`, `validation/`, `benchmarks/`,
`experiments/`, `docs/`, `examples/`) and explicitly allows a different
organisation if it is shown to be more efficient.

Taken literally, that layout has three problems for a Python implementation:

1. **Hyphens are not importable.** `cognitive-substrate` and `world-model` are
   not valid Python identifiers, so `import cognitive-substrate` is a syntax
   error. Loading them would need `importlib`-based tricks — and `importlib`
   is one of the imports the static safety tests forbid inside the cognitive
   core (`tests/test_security.py`), because dynamic loading is a code-execution
   path.
2. **Library code, scripts, generated data and documentation would sit at the
   same level.** Packaging (`pip install`) would need custom configuration to
   collect twenty-one folders, and the static safety scan could not easily
   distinguish the cognitive core from scripts that legitimately spawn
   processes or write files.
3. **Some folders overlap or would be empty.** `symbolic/` overlaps with
   `representation/` + `compiler/` (in v0.1 the whole core is symbolic);
   `runtime/` overlaps with the reasoning engine and the resource layer;
   `neural/` would have no content (see
   [ADR-0008](0008-no-neural-component-v0-1.md)).

## Decision

All cognitive code lives in **one importable, installable package,
`atlas_genesis/`**, with one subpackage per subsystem. Material that is not
part of the cognitive core stays at the top level. Underscores replace
hyphens.

| Spec folder (Section 24) | Location in this repository | Notes |
|---|---|---|
| `core/` | `atlas_genesis/core/` | `atlas.py` (the integrated runtime `AtlasGenesis`, consolidation, rollback, retention), `task.py` (the `Task` data type). |
| `cognitive-substrate/` | `atlas_genesis/substrate/` | `graph.py`: the Universal Cognitive Substrate over SQLite (nodes, edges, facts, episodes, library versions, proposals, meta, hash-chained audit). |
| `representation/` | `atlas_genesis/representation/` | ACR types, expressions, base operators, closure compiler (`types.py`, `expr.py`, `operators.py`, `interpreter.py`). |
| `compiler/` | `atlas_genesis/compiler/` | Adaptive Cognitive Compilation: `abstraction.py` (anti-unification, MDL, type inference), `library.py` (immutable versioned library). |
| `memory/` | `atlas_genesis/memory/` | `store.py`: episodic, procedural, semantic, temporal and metacognitive memory on top of the substrate. |
| `reasoning/` | `atlas_genesis/reasoning/` | `enumerator.py` (typed bottom-up search with observational equivalence), `engine.py` (Elastic Cognitive Engine). |
| `learning/` | `atlas_genesis/learning/` | `curriculum.py` (procedural task generation). The continual-learning loop itself is `AtlasGenesis.consolidate()` in `core/atlas.py`. |
| `world-model/` | `atlas_genesis/world_model/` | `model.py`: action effects induced as ACR programs; prediction, planning, counterfactuals. |
| `metacognition/` | `atlas_genesis/metacognition/` | `calibration.py`: calibrator, Brier score, calibration error, strategy monitor. |
| `evolution/` | `atlas_genesis/evolution/` | `gate.py`: proposals, sandboxed evaluation, promotion decision ([ADR-0006](0006-empirical-evolution-gate.md)). |
| `runtime/` | `atlas_genesis/compute/` + `atlas_genesis/reasoning/engine.py` + `atlas_genesis/__main__.py` | Resource profiles and meters (`compute/profiles.py`, `compute/meter.py`), the elastic engine that spends them, and the command-line interface. |
| `sandbox/` | `atlas_genesis/sandbox/` | `limits.py`: value limits and `EvalError`. The other half of the sandbox is closure compilation without `eval`/`exec` in `representation/interpreter.py`. |
| `neural/` | *not created* | No neural component in v0.1 ([ADR-0008](0008-no-neural-component-v0-1.md)). A future subpackage would be `atlas_genesis/neural/`. |
| `symbolic/` | `atlas_genesis/representation/` + `atlas_genesis/compiler/` | The symbolic layer *is* the representation plus the compiler; a separate folder would duplicate them. |
| `language/` | `atlas_genesis/language/` | `controlled.py`: controlled-language parsing of examples and English rendering of programs ([ADR-0009](0009-language-as-interface.md)). |
| `security/` | `atlas_genesis/security/` + `tests/test_security.py` | `policy.py`: frozen policy, protected targets, risk levels, guard. The static safety checks live with the tests. |
| `validation/` | `atlas_genesis/validation/` + `tests/` | `benchmark.py` (experiment harness, conditions), `cei.py` (Cognitive Efficiency Index profile). Unit tests are in `tests/`. |
| `benchmarks/` | `benchmarks/` (top level, outside the package) | Scripts: `run_benchmarks.py`, `ablation_oe.py`, `measure_memory.py`, `make_report.py`. They may use `multiprocessing` and write files; the package may not. |
| `experiments/` | `experiments/results/` | Raw JSON per run (`raw/`), `SUMMARY.json` and `REPORT.md`, all regenerated from the raw files. |
| `docs/` | `docs/` (+ `wiki/`, `research/`) | Technical documentation and ADRs; `wiki/` is the source of the GitHub wiki; `research/` holds the literature review, prior-art matrix and hypotheses. |
| `examples/` | `examples/` | Runnable scripts: `quickstart.py`, `cumulative_learning.py`, `world_model_demo.py`, `knowledge_memory.py`. |

Additional top-level items not in the Section 24 list: `tests/` (unit and
static safety tests), `.github/workflows/` (CI), `pyproject.toml`.

**Import direction.** `core/atlas.py` composes the subsystems. Besides it,
only the package root, the CLI and `validation/benchmark.py` import
`core.atlas`; the world model receives an `AtlasGenesis` instance as a
parameter instead of importing it. `core/task.py` is a plain data type shared
by several subsystems. At the bottom, `sandbox/` imports nothing from the
package and `representation/` imports only `sandbox/`.

## Why this is more efficient

- **One import root.** `from atlas_genesis import AtlasGenesis` works from a
  clone (`python -m atlas_genesis …`) or after `pip install -e .`; packaging
  collects exactly `atlas_genesis*` (`[tool.setuptools.packages.find]` in
  `pyproject.toml`).
- **A precise safety perimeter.** `tests/test_security.py` scans every
  `*.py` file under `atlas_genesis/` and nothing else, so "the cognitive core
  has no network, process, threading or code-loading imports and no
  `eval`/`exec`" is a checkable statement, while benchmark scripts keep the
  freedom to run jobs in parallel processes and write result files.
- **No duplicated or empty folders.** Each concept of the specification has
  exactly one home, and the table above is the index.

## Alternatives considered

| Alternative | Why it was rejected |
|---|---|
| Literal Section 24 layout with hyphenated folders | Not importable without `importlib`, which the static safety tests forbid in the core; mixes code, data and documentation at one level. |
| Literal layout with underscores at the top level (21 top-level packages) | Twenty-one top-level import names would pollute the global namespace of any environment the project is installed into (`import memory`, `import core` …) and collide with common package names. |
| Several installable distributions (one per subsystem) | Versioning and release overhead with no benefit at this size; subsystems are tightly co-designed and evolve together. |
| `src/` layout (`src/atlas_genesis/`) | A reasonable alternative; rejected only to keep `python -m atlas_genesis` and the examples working from a fresh clone without installation. |

## Consequences

**Positive:** importable, installable, one place per concept, a precise
perimeter for the static safety tests, scripts and results clearly separated
from the core.

**Negative:** readers who know the specification must use the mapping table;
names differ slightly (`substrate` vs `cognitive-substrate`, `world_model` vs
`world-model`, `compute` for most of `runtime`).

**Risks:** as subsystems grow, a single package can accumulate cross-imports.
The import direction above is a convention, not an enforced rule.

## Revisit when

- A native core is introduced ([ADR-0001](0001-python-stdlib-prototype.md)):
  it will likely live in its own crate/folder with a thin Python wrapper inside
  the package.
- A neural component is accepted ([ADR-0008](0008-no-neural-component-v0-1.md)):
  create `atlas_genesis/neural/`, keeping heavy optional dependencies out of
  the core import path.
- Cross-imports between subsystems start to violate the import direction; at
  that point add an automated layering test.
