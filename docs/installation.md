# Installation and usage

For Windows 10/11 x64, [install the desktop edition](windows-app.md) with the Portuguese reference collection. The installer includes Python. [Guia em português](memoria-adaptativa.md)

The rest of this guide covers the source checkout. The Python application works locally without API keys or a GPU. Start it with `python -m atlas_lab`. Web research is optional. The [reference database](offline-library.md#build-the-collection) is built separately from the checkout. It needs SQLite FTS5. The native policy is optional when running from source.

- [Requirements](#requirements)
- [Get the code](#get-the-code)
- [Optional: virtual environment and editable install](#optional-virtual-environment-and-editable-install)
- [Run the tests](#run-the-tests)
- [Command-line interface](#command-line-interface)
- [Choosing a resource profile](#choosing-a-resource-profile)
- [Examples](#examples)
- [Troubleshooting](#troubleshooting)

## Requirements

| Requirement | Value |
|---|---|
| Python | **3.9 or newer** (`requires-python = ">=3.9"`); CI tests 3.9, 3.11 and 3.13 on Linux, and 3.13 on Windows and macOS |
| Third-party packages | No runtime Python dependencies. Building the optional collection requires DuckDB and curl. |
| Hardware | Any 64-bit CPU; no GPU. Budgets are selected with a [resource profile](#choosing-a-resource-profile) |
| Operating system | Linux, Windows or macOS |
| Disk | Allow 923 MB for the optional reference edition, several GB during its build and space for personal memory |

## Get the code

```bash
git clone https://github.com/sesantanajr/Atlas-Genesis.git
cd Atlas-Genesis
```

Everything runs directly from the clone: `python -m atlas_genesis …`, the
scripts in `examples/` and `benchmarks/`, and the tests.

## Optional: virtual environment and editable install

Installing is optional. It adds the `atlas-genesis` and `atlas-lab` console
commands and makes `import atlas_genesis` work from any directory.

Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Windows (PowerShell):

```powershell
py -3 -m venv .venv          # or: python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
```

`pip install -e .` uses `setuptools` (≥ 61) as the build backend; pip may
download it into an isolated build environment. After installation,
`atlas-genesis` and `python -m atlas_genesis` are equivalent, and so are
`atlas-lab` and `python -m atlas_lab`.

## Run the tests

```bash
python -m unittest discover -s tests -v
```

The CI configuration additionally turns resource warnings (for example an
unclosed database) into errors:

```bash
python -W error::ResourceWarning -m unittest discover -s tests -v
```

Run one module or one test:

```bash
python -m unittest tests.test_reasoning -v
python -m unittest tests.test_reasoning.EngineTests.test_ambiguity_produces_query
```

The unit tests use small budgets (the `test` profile in many places) and do
not need network access. `tests/test_security.py` contains the static safety
checks described in [security.md](security.md).

## Command-line interface

```text
python -m atlas_genesis [--db PATH] [--profile NAME] <command> [options]
```

Global options must come **before** the command:

| Option | Default | Meaning |
|---|---|---|
| `--db PATH` | `atlas.db` | The persistent memory (an SQLite file). Use `:memory:` for a throw-away session that writes nothing to disk. |
| `--profile NAME` | `reference-12gb` | Resource profile: `tiny-2gb`, `small-4gb`, `medium-8gb`, `reference-12gb`, `large-16gb`, `test`. |
| `--version` | | Print the version and exit. |

| Command | What it does |
|---|---|
| `solve EXAMPLES [--no-learn]` | Solve a task given as examples (or `-` to read them from standard input). Records the episode in memory unless `--no-learn`. Exit code 0 if solved, 1 if not. |
| `learn [--rounds 3] [--per-domain 6] [--seed 1]` | Generate a procedural curriculum, solve it round by round and consolidate after each round (compile abstractions, evaluate them through the evolution gate). Can take minutes on the larger profiles. |
| `stats` | Memory and runtime statistics, including the active library version, the policy fingerprint and whether the audit chain verifies. |
| `abstractions` | Learned abstractions with body, signature, number of uses and archival state. |
| `history` | Versions of the library with parent, status and the change that produced them. |
| `rollback VERSION` | Reactivate a stored library version (`base` is the innate library). Audited. |
| `profiles` | List the resource profiles. |

### Writing examples

- One example per line, or separate examples with `;`. Lines starting with
  `#` are ignored.
- Each example is `input -> output`. Several inputs are separated by
  top-level commas: `3, [1, 2] -> [4, 5]`.
- Values are Python literals: integers, `True`/`False`, strings and nested
  lists (`[[1, 2], [3, 4]]` is a grid). Strings may use single or double
  quotes; a string is treated as a list of characters.
- Values are read with `ast.literal_eval`: data only, never code.

Tip for shells: wrap the whole argument in double quotes and use **single
quotes for strings inside it** — this works the same in bash, zsh, PowerShell
and cmd:

```bash
python -m atlas_genesis --db :memory: --profile test solve "'hello' -> 'olleh'; 'abc' -> 'cba'"
```

### Sample session

The outputs below come from a real run on the `test` profile. Candidate
counts are deterministic for a given code version; CPU seconds depend on the
machine.

```text
$ python -m atlas_genesis --db :memory: --profile test solve "[3, 1, 2] -> [3, 2, 1]; [5, 9, 0] -> [9, 5, 0]"
program     : (reverse (sort x0))
meaning     : the input sorted reversed
confidence  : 0.79
strategy    : search
effort      : 2470 candidates, 0.031 CPU-s, profile test
```

Two inputs — the combinator `plus_k` takes the first input as its argument:

```text
$ python -m atlas_genesis --db :memory: --profile test solve "3, [1, 2] -> [4, 5]; 1, [7] -> [8]; 0, [0, 9] -> [0, 9]"
program     : (map (plus_k x0) x1)
meaning     : add input 1 applied to each element of input 2
confidence  : 0.80
strategy    : search
effort      : 6500 candidates, 0.156 CPU-s, profile test
```

An underdetermined task: several programs fit, so confidence is low and the
engine asks for the output of an input that would tell them apart.

```text
$ python -m atlas_genesis --db :memory: --profile test solve "[1, 2] -> [2, 1]"
program     : (reverse x0)
meaning     : the input reversed
confidence  : 0.16
strategy    : search
ambiguity   : 10 different behaviours fit the examples. What is the output for [2, -3, -3, 0]?
effort      : 2088 candidates, 0.047 CPU-s, profile test
```

A task with no short explanation: the engine says so, explains why it
stopped and shows its closest hypothesis (exit code 1).

```text
$ python -m atlas_genesis --db :memory: --profile test solve "[1, 2] -> 17; [5] -> -3; [0, 0, 0] -> 99; [7, 1] -> 4"
not solved  : No program consistent with all 4 examples was found (60001 candidates, programs up to size 5, profile test); stopped by candidate budget.
closest     : (sub (sum (init x0)) 3) (2/4 examples)
effort      : 60001 candidates, 0.875 CPU-s, profile test
```

Reading examples from standard input:

```bash
printf '[1, 2, 3] -> [2, 4, 6]\n[5] -> [10]\n' | python -m atlas_genesis --db :memory: solve -
```

Persistent memory: without `--db :memory:` the session is stored in
`atlas.db` (or the file you name). A task identical to one solved before is
answered by recall (after re-checking the stored program against the
examples), programs of the same type are tried before searching, and `learn`
builds a library of abstractions that survives restarts:

```bash
python -m atlas_genesis --db my.db --profile small-4gb learn --rounds 2 --per-domain 4
python -m atlas_genesis --db my.db abstractions
python -m atlas_genesis --db my.db history
python -m atlas_genesis --db my.db stats
```

## Atlas Lab (local app)

The same system, in a local web app: teach tasks, test the programs, give
feedback, consolidate, train on a curriculum and run a controlled learning
test.

```bash
python -m atlas_lab                              # memory in the user data folder
python -m atlas_lab --db my-lab.db --port 8766   # another memory file and port
```

Open the address it prints (`http://127.0.0.1:8765/` by default). The app
listens on this computer only. The full guide is [lab.md](lab.md).

## Choosing a resource profile

Profiles bound how much the engine may spend on one task. They are defined
in `atlas_genesis/compute/profiles.py`; the design is explained in
[ADR-0010](adr/0010-cpu-first-profiles.md) and [runtime.md](runtime.md).

| Profile | For machines with | Candidate budget tiers (cumulative) | Max program size (nodes) | Bank entries cap | CPU-s per task |
|---|---|---|---:|---:|---:|
| `tiny-2gb` | 2 GB RAM, 1 vCPU | 2,000 / 20,000 / 150,000 | 12 | 300,000 | 20 |
| `small-4gb` | 4 GB RAM, 2 vCPU | 2,000 / 30,000 / 300,000 | 12 | 700,000 | 30 |
| `medium-8gb` | 8 GB RAM, 4 vCPU | 3,000 / 50,000 / 500,000 | 14 | 1,500,000 | 45 |
| `reference-12gb` (default) | 12 GB RAM, 6 vCPU | 5,000 / 60,000 / 700,000 | 14 | 2,500,000 | 60 |
| `large-16gb` | 16 GB RAM, 8 vCPU | 5,000 / 80,000 / 1,000,000 | 16 | 3,500,000 | 90 |
| `test` | CI and unit tests | 1,000 / 10,000 / 60,000 | 10 | 200,000 | 10 |

Rules of thumb:

- Pick the profile that matches the RAM you can dedicate to one Atlas Genesis
  process, not the machine's total.
- The core is single-threaded; the vCPU column describes the machine class
  the profile was designed for.
- Regardless of the profile, the frozen safety policy caps every task at
  5,000,000 candidates and 300 CPU-seconds.
- A bigger profile solves larger problems; it does not change *what* is
  solved quickly. Results must always be reported with the profile name.

`python -m atlas_genesis profiles` prints the same information.

## Examples

Run from the repository root:

| Script | What it shows |
|---|---|
| `python examples/quickstart.py` | One engine across several domains (numbers, text, grids, arithmetic), plus an ambiguous request. Some requests are intentionally hard for the `small-4gb` profile it uses; an unsolved request prints the reason. |
| `python examples/cumulative_learning.py` | Experience → abstractions → less effort on held-out tasks, compared with the innate system. Stores its memory in `examples/cumulative_demo.db` (git-ignored); run it twice to see competence survive a restart. |
| `python examples/world_model_demo.py` | Learning the effects of actions by intervention, then prediction, planning and a counterfactual question. |
| `python examples/knowledge_memory.py` | Semantic memory with provenance, temporal succession, contradiction detection and evidence-based resolution, and a verified audit chain. |

For the experiment suite (long-running), see [development.md](development.md#running-the-experiment-suite)
and [benchmarks.md](benchmarks.md).

## Troubleshooting

**`ModuleNotFoundError: No module named 'atlas_genesis'`** — run commands
from the repository root, or install with `pip install -e .`. The scripts in
`examples/` and `benchmarks/` add the repository root to `sys.path`
themselves.

**`not solved … stopped by candidate budget` / `CPU-time limit` /
`memory (bank) limit` / `search space exhausted`** — the task needs a longer
program than the profile can reach. Options: add examples that make the
pattern clearer, split the task, use a larger profile, or let the system learn
abstractions first (`learn`, or solve related tasks and consolidate).

**An `ambiguity` line appears** — the examples do not determine the program.
Add an example using the input the engine suggests.

**Strings lose their quotes on Windows** — some shells strip double quotes
inside arguments. Use single-quoted strings inside a double-quoted argument
(see [Writing examples](#writing-examples)) or pass the examples through
standard input with `-`.

**Peak memory is `None` in results** — peak resident memory is read with
`resource.getrusage` on Linux and macOS and with `GetProcessMemoryInfo`
(through `ctypes`, read-only) on Windows. On other platforms, or if the call
fails, it is reported as `None` rather than estimated.

**Energy is `None` in results** — energy is measured only on Linux machines
where the Intel RAPL counter `/sys/class/powercap/intel-rapl:0/energy_uj` is
readable by your user (many distributions restrict it to root). Otherwise it
is reported as `None`; it is never estimated.

**`database is locked`** — another process is using the same database file.
Use one process per database.

**Starting over** — delete the database file together with its `-wal` and
`-shm` side files (for example `atlas.db`, `atlas.db-wal`, `atlas.db-shm`).
This permanently erases everything the instance learned, its library
versions and its audit log. To undo only recent learning, prefer
`python -m atlas_genesis --db atlas.db rollback <version>` (versions are
listed by `history`; `base` is the innate library).
