# CPU-First Runtime

> Source: [`compute/profiles.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/compute/profiles.py), [`compute/meter.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/compute/meter.py) · Runtime documentation with measured memory costs: [`docs/runtime.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/runtime.md)

Atlas Genesis is designed for ordinary computers: laptops, inexpensive servers and VPSs. Its local features run on CPU without external services. Web research is optional.

**Reference environment:** x86-64 or ARM64 processor, 6 vCPUs, 12 GB of RAM, SSD storage, Linux, no dedicated GPU, cognitive core running locally.

The desktop application uses a [Rust policy](https://github.com/sesantanajr/Atlas-Genesis/blob/main/native/policy.rs) for numeric decisions including affinity and retention. The Python core (≥ 3.9) works without that shared library. The [offline collection](https://github.com/sesantanajr/Atlas-Genesis/wiki/Offline-Library) is read from disk as needed. Its build tools are separate from the runtime. The resource profiles below cover the synthesis engine. Continuous integration runs the test suite on Ubuntu (Python 3.9, 3.11, 3.13), Windows and macOS (Python 3.13).

## Resource profiles

A profile bounds the reasoning engine for a class of machine. In v0.1 the binding constraint is the number of candidate programs evaluated per task: it bounds CPU time and, because the enumerator's value bank never holds more entries than candidates evaluated, also the memory of a solve. The bank-size cap is an additional safety bound.

| Profile | RAM | vCPUs | Tiers (cumulative candidates) | Max program size | Max bank entries | Alternatives budget cap | Consolidation corpus | Workers | CPU-s per task |
|---|---|---|---|---|---|---|---|---|---|
| `tiny-2gb` | 2 GB | 1 | 2,000 / 20,000 / 150,000 | 12 | 300,000 | 5,000 | 120 | 1 | 20 |
| `small-4gb` | 4 GB | 2 | 2,000 / 30,000 / 300,000 | 12 | 700,000 | 10,000 | 200 | 2 | 30 |
| `medium-8gb` | 8 GB | 4 | 3,000 / 50,000 / 500,000 | 14 | 1,500,000 | 20,000 | 300 | 4 | 45 |
| **`reference-12gb`** (default) | 12 GB | 6 | 5,000 / 60,000 / 700,000 | 14 | 2,500,000 | 30,000 | 400 | 6 | 60 |
| `large-16gb` | 16 GB | 8 | 5,000 / 80,000 / 1,000,000 | 16 | 3,500,000 | 40,000 | 600 | 8 | 90 |
| `test` | 1 GB | 1 | 1,000 / 10,000 / 60,000 | 10 | 200,000 | 2,000 | 80 | 1 | 10 |

- **Tiers** are cumulative candidate budgets: the [Elastic Cognitive Engine](https://github.com/sesantanajr/Atlas-Genesis/wiki/Elastic-Cognitive-Engine) tries the cheap tier first and escalates only when needed, resuming its search state.
- **Max program size** bounds the search depth (in ACR nodes).
- **Max bank entries** is a hard safety cap on the number of distinct programs kept in memory per task. With the shipped tiers the candidate budget binds first, because the bank never holds more entries than the candidates evaluated (plus the level-1 entries). `benchmarks/measure_memory.py` measures the bytes per entry for each domain and projects the worst-case bank memory of every profile; the measurements are in [`docs/runtime.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/runtime.md) and the benchmark report.
- **Alternatives budget cap** limits the post-solution search used for ambiguity detection.
- **Consolidation corpus** is the number of recent solutions compiled at each consolidation.
- **Workers** is descriptive in v0.1: the engine is single-threaded, and batch experiments take their number of parallel processes from the runner's `--workers` option.
- **CPU-s per task** is the deadline, never above the policy's 300 s. It is checked between chunks of 100,000 candidates, so a search can overrun it by up to one chunk.

Every tier budget is additionally clamped by the policy cap of 5,000,000 candidates per task. Hardware is not auto-detected: list the profiles with `python -m atlas_genesis profiles` and choose one with `--profile` (or `AtlasConfig(profile=...)`). Compare configurations only under the same profile — the budgets define the effort axis of every experiment.

**What each profile can do.** For a given library, the search explores programs in the same order on every profile, so a larger profile solves every task a smaller one solves (CPU deadlines permitting), plus tasks that need deeper programs (12, 14 or 16 nodes) or more candidates. Recall and reuse work identically on all profiles, so familiar tasks are answered just as cheaply on the smallest machine; unfamiliar multi-stage tasks are where small profiles report limitations sooner. Learned abstractions are *expected* to matter most on small profiles, because they shorten programs — an expectation, not a result. The main benchmarks use the reference profile; a profile sweep runs the same suite under `tiny-2gb`, `small-4gb`, `medium-8gb` and `large-16gb` (see [Benchmarks and Results](https://github.com/sesantanajr/Atlas-Genesis/wiki/Benchmarks-and-Results)). Those runs enforce each profile's limits inside the process on one machine; sweeps on real 2, 4, 8 and 16 GB machines are on the [Roadmap](https://github.com/sesantanajr/Atlas-Genesis/wiki/Roadmap).

## Measuring real consumption

Nothing is estimated silently: a quantity that cannot be measured on the current platform is reported as missing (`None`).

| Quantity | How it is measured |
|---|---|
| Candidates evaluated | counted by the enumerator — deterministic and hardware-independent, as long as the CPU deadline does not cut a search short |
| CPU time | `time.process_time()` around each solve |
| Wall time | `time.perf_counter()` |
| Peak resident memory | `getrusage` on Linux and macOS; `GetProcessMemoryInfo` (peak working set) on Windows, read-only |
| Python allocations (optional) | `tracemalloc` peak |
| Energy | Intel RAPL package counter (`/sys/class/powercap/intel-rapl:0/energy_uj`) on Linux, **only when readable** (often root-only); otherwise `None`. Not yet included in solve results or reports; each benchmark result records whether a counter was available |
| Storage | SQLite `page_count × page_size` |
| Tokens | local and external tokens are structurally zero — the core contains no language model — and are still reported as 0 |
| Environment | Python version and implementation, platform, machine, processor, logical CPUs, whether an energy counter exists |

## Efficiency techniques in v0.1

| Technique (specification §4) | v0.1 |
|---|---|
| Incremental execution, reuse of intermediate results | resumable enumerator; each program's values are computed once and reused by every larger program built on it |
| Semantic and procedural caches | exact recall; reuse by type signature; per-operator type-matching cache; probe cache; gate results cached per library version and task |
| Load on demand | parameterless abstractions are lazy, cached thunks |
| Optimisation by real cost per solved problem | candidates per correct solution and CPU-s per correct solution are first-class metrics; the gate requires measurable effort reductions |
| Event-driven processing | consolidation only when enough new experience exists (`should_consolidate()`) — no busy work while idle |
| SIMD and vectorisation, quantisation, compact binary structures, memory-mapped files, controlled asynchronous processing, adaptive parallelism, approximate computation with explicit error bounds | not yet — candidates for a native (Rust) hot loop; see the [Roadmap](https://github.com/sesantanajr/Atlas-Genesis/wiki/Roadmap) |

## Why Python, if efficiency matters?

Because the primary effort metric — candidates evaluated — does not depend on the implementation language, the scientific question (does experience reduce effort?) can be answered in a portable, dependency-free prototype. Absolute speed matters for usefulness; it will be addressed by moving the enumerator's hot loop to native code once profiling justifies it (ADR 0001 in the [Decision Log](https://github.com/sesantanajr/Atlas-Genesis/wiki/Decision-Log)).
