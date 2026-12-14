# ADR-0001: Python standard-library prototype

**Status:** Accepted — 2026-12-14

## Context

The specification asks for a *real* prototype: executable, testable and
documented, running on CPU-only machines (reference: x86-64/ARM64, 6 vCPU,
12 GB RAM, SSD, no GPU; smaller profiles down to 2 GB) with zero external
tokens in the cognitive core. The research questions of v0.1 are about
*algorithms* — does compiled experience reduce the effort of future
reasoning, does an empirical gate prevent regressions, does an abstraction
learned in one domain help in another — and they need fast iteration on the
search, compiler and gate more than raw speed.

Every third-party dependency is also attack surface, a supply-chain risk and
a reproducibility risk (version drift between machines and years).

## Decision

- Implement v0.1 in **Python, version ≥ 3.9** (`requires-python = ">=3.9"` in
  `pyproject.toml`), using **only the standard library**:
  `sqlite3` (persistence), `hashlib` (content addressing, audit chain, policy
  fingerprint), `tracemalloc` / `resource` / `ctypes` (measurement only;
  `ctypes` is used solely for a read-only Windows memory query in
  `compute/meter.py`), `ast.literal_eval` (data-only parsing of user values).
- `dependencies = []` in `pyproject.toml`. `setuptools` is needed only as the
  build backend for an optional `pip install -e .`.
- Write the hot loop (bottom-up enumeration, `reasoning/enumerator.py`) for
  CPython specifically: values are tuples, programs are compiled to nested
  closures rather than interpreted node by node, operator type matches are
  cached per argument-type tuple, and observational-equivalence keys are plain
  hashable tuples.
- Continuous integration runs the unit tests on Linux (Python 3.9, 3.11,
  3.13), Windows and macOS (Python 3.13).

## Alternatives considered

| Alternative | Why it was not chosen for v0.1 |
|---|---|
| Native core (Rust or C++) from day one | Slower iteration while the search, compiler and gate are still changing; requires a native toolchain on every contributor machine. The boundary between a native core and Python orchestration is better drawn once the algorithms stabilise. |
| Python + NumPy / Numba | Runtime values are heterogeneous nested tuples (integers, characters, lists, grids, function values) that do not vectorise naturally; adds compiled dependencies. |
| Alternative Python runtimes (e.g. PyPy) | Not evaluated. Because the code uses only the standard library, trying one requires no code change, but all reported measurements are for CPython. |
| Languages traditionally used for program synthesis (OCaml, Haskell, Julia) | Smaller contributor base for this project; Python matches the audience of the specification and keeps the barrier to reproducing results low. |

## Consequences

**Positive**

- Runs wherever CPython runs; cloning the repository is the whole install.
- The trusted computing base is small (interpreter + standard library +
  repository code), which makes the static safety checks in
  `tests/test_security.py` meaningful (no network, process-spawning or
  code-loading imports; no `eval`/`exec`).
- The primary effort metric — candidate programs evaluated — is deterministic
  and independent of the implementation language, so conclusions about
  *effort* will survive a later native port.

**Negative**

- CPython's per-candidate interpretive overhead bounds how many candidates are
  evaluated per CPU-second, and therefore which program sizes are reachable
  inside a profile's budgets.
- Each entry of the enumerator's value bank is a set of Python objects with
  high memory overhead; the cost per entry is measured, not assumed, by
  `benchmarks/measure_memory.py`.
- In the default CPython build the global interpreter lock prevents
  thread-level parallel search, and the package deliberately imports neither
  `threading` nor `multiprocessing` (enforced by the static tests).
  Parallelism exists only *across* benchmark jobs, in
  `benchmarks/run_benchmarks.py`, outside the package.

**Risks**

- Absolute CPU-time figures are specific to CPython and to the measuring
  machine; they must always be reported with the environment (recorded
  automatically by `compute/meter.environment()`).
- A later native port may change relative costs (for example, of the gate's
  evaluations versus search) and therefore some design trade-offs.

## Revisit when

- Profiling of the experiment suite shows that the enumerator's inner loop
  dominates CPU time **and** the research questions require programs larger
  than the current profiles' `max_cost` reaches within budget. Then port
  `reasoning/enumerator.py` and the value representation to a native module
  (Rust is the default candidate) behind the same Python interface, with a new
  ADR covering the build dependency it introduces.
- Measured memory per bank entry becomes the binding constraint for the
  2 GB and 4 GB profiles.
- Parallel search becomes a research question (for example, on a free-threaded
  CPython build).
