# Getting Started

> Repository guide: [`docs/installation.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/installation.md) · CLI source: [`atlas_genesis/__main__.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/__main__.py)

## Windows desktop

[Download 0.8.0](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App) for Windows 10/11 x64. Open Atlas Genesis and try `offline: Sistema Solar`. The MSI includes the Portuguese collection. See [Conversation](https://github.com/sesantanajr/Atlas-Genesis/wiki/Conversation) and [Offline Library](https://github.com/sesantanajr/Atlas-Genesis/wiki/Offline-Library).

Try [the temporary monitoring demo](https://github.com/sesantanajr/Atlas-Genesis/wiki/Monitoring-and-Continuity) from the Windows installation or a source checkout. The demo has its own database and starts with synthetic inventory.

## Run from source

The checkout contains the program, its tests and a [collection builder](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/offline-library.md#build-the-collection). The generated database is distributed with the installer. Start the local interface with `python -m atlas_lab` from the checkout. The examples below use the separate synthesis CLI.

### Requirements

- Python **3.9 or newer** (CPython). Tested on Linux, Windows and macOS.
- Core CLI and local examples use the standard library and CPU. Web research is optional. Building the collection separately requires downloads and DuckDB.

## Install

```bash
git clone https://github.com/sesantanajr/Atlas-Genesis.git
cd Atlas-Genesis
python -m atlas_genesis --version       # runs directly from the checkout
```

Optionally, install it to get the `atlas-genesis` command:

```bash
pip install -e .
atlas-genesis profiles
```

## Your first requests

A request is a set of examples `input -> output`, separated by `;` or by new lines. Values use Python literal syntax: integers, booleans, lists, and strings in single or double quotes (strings are lists of characters; a one-character string is read as a character only when every example has a one-character string in that position). Several inputs are separated by top-level commas.

```bash
# sort descending
python -m atlas_genesis solve "[3, 1, 2] -> [3, 2, 1]; [5, 9, 0] -> [9, 5, 0]"

# text: reverse a string
python -m atlas_genesis solve "'hello' -> 'olleh'; 'abc' -> 'cba'"

# grids: rotate 90 degrees clockwise
python -m atlas_genesis solve "[[1, 2], [3, 4]] -> [[3, 1], [4, 2]]; [[1, 2, 3], [4, 5, 6]] -> [[4, 1], [5, 2], [6, 3]]"

# two inputs: add the first to every element of the second
python -m atlas_genesis solve "3, [1, 2] -> [4, 5]; 1, [7] -> [8]"

# read the examples from standard input
python -m atlas_genesis solve - < examples.txt
```

(In PowerShell, pipe the file instead: `Get-Content examples.txt | python -m atlas_genesis solve -`.)

The output reports the program in ACR, an English gloss, the calibrated confidence, the strategy (`recall`, `reuse` or `search`), any learned abstractions used, a question when the examples are ambiguous, and the effort:

```
program     : (reverse (sort x0))
meaning     : the input sorted reversed
confidence  : …
strategy    : search
effort      : … candidates, … CPU-s, profile reference-12gb
```

When nothing is found within the budget, it says so, together with the closest hypothesis and how many examples it explains (`not solved : …`, `closest : …`). The exit code is 0 when solved and 1 otherwise.

By default every solved request is remembered in `atlas.db` in the current directory, so asking the same question twice is answered by recall. Use `--no-learn` to leave memory untouched, `--db PATH` to choose another memory file, and delete the file (with its `-wal` and `-shm` companions) to start from scratch.

## Command reference

| Command | Purpose |
|---|---|
| `solve EXAMPLES [--no-learn]` | solve a task given as examples (`-` reads standard input) |
| `learn [--rounds 3] [--per-domain 6] [--seed 1]` | train on a generated curriculum, consolidating after each round |
| `stats` | memory statistics, library version, policy fingerprint, audit-chain validity |
| `abstractions` | learned abstractions with body, signature, usage and archival flag |
| `history` | library versions with parent, status and change |
| `rollback VERSION` | re-activate a stored library version |
| `profiles` | list resource profiles |

Global options: `--db PATH` (default `atlas.db`), `--profile NAME` (default `reference-12gb`; also `tiny-2gb`, `small-4gb`, `medium-8gb`, `large-16gb`, `test`), `--version`. See [CPU-First Runtime](https://github.com/sesantanajr/Atlas-Genesis/wiki/CPU-First-Runtime) for what each profile allows.

## Python API

```python
from atlas_genesis import AtlasConfig, AtlasGenesis
from atlas_genesis.language.controlled import parse_examples

with AtlasGenesis("atlas.db", AtlasConfig(profile="small-4gb")) as atlas:
    result = atlas.solve(parse_examples("[1, 2, 3] -> [3, 2, 1]; [5, 4] -> [4, 5]"))
    print(result.program_text, result.confidence, result.candidates)
    print(atlas.explain(result))           # English gloss of the program
    atlas.feedback(result, correct=True)   # optional: improves calibration
```

Learning from a curriculum, with consolidation through the evolution gate:

```python
from atlas_genesis import AtlasConfig, AtlasGenesis
from atlas_genesis.learning.curriculum import build_suite

suite = build_suite(seed=7, rounds=2, train_per_domain=6, val_per_domain=3, test_per_domain=4)
with AtlasGenesis("atlas.db", AtlasConfig(profile="small-4gb")) as atlas:
    for batch in suite["train"]:
        for task in batch:
            atlas.solve(task)
        report = atlas.consolidate(suite["validation"])
        print("promoted:", [p["body"] for p in report["promoted"]],
              "rejected:", len(report["rejected"]))
    print(atlas.stats())
```

## Examples

| Script | What it shows |
|---|---|
| [`examples/quickstart.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/examples/quickstart.py) | one runtime across numbers, text, grids and arithmetic; an ambiguous request answered with a question; an honest limitation |
| [`examples/cumulative_learning.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/examples/cumulative_learning.py) | experience → abstractions → less effort on unseen tasks; run it twice to see competence survive a restart |
| [`examples/world_model_demo.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/examples/world_model_demo.py) | learning dynamics by intervention, planning and counterfactuals |
| [`examples/knowledge_memory.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/examples/knowledge_memory.py) | facts with provenance, time, contradictions and their resolution; audit-chain verification |

```bash
python examples/quickstart.py
```

## Atlas Lab: the same system in a local app

```bash
python -m atlas_lab        # then open http://127.0.0.1:8765/
```

Teach tasks, give feedback, train on a curriculum, consolidate and run a
controlled learning test, with charts of what changed. See [Atlas Lab](https://github.com/sesantanajr/Atlas-Genesis/wiki/Atlas-Lab).

## Run the tests

```bash
python -m unittest discover -s tests
```

Next: [Developer Guide](https://github.com/sesantanajr/Atlas-Genesis/wiki/Developer-Guide) · [Architecture Overview](https://github.com/sesantanajr/Atlas-Genesis/wiki/Architecture-Overview)
