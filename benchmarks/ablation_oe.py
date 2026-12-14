"""Component ablation: observational equivalence (OE) in the search.

Same tasks, same candidate budget, OE on vs off. Writes
experiments/results/raw/ablation_oe.json.
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from atlas_genesis.compiler.library import Library  # noqa: E402
from atlas_genesis.core.task import Task  # noqa: E402
from atlas_genesis.reasoning.enumerator import Enumerator  # noqa: E402
from atlas_genesis.representation.expr import to_sexpr  # noqa: E402

TASKS = [
    ("double", [([1, 2, 3], [2, 4, 6]), ([5], [10]), ([0, -1], [0, -2])]),
    ("desc", [([3, 1, 2], [3, 2, 1]), ([5, 9, 0, 7], [9, 7, 5, 0])]),
    ("top2", [([3, 1, 2, 8], [8, 3]), ([5, 9, 0, 7], [9, 7]), ([4, 4, 1], [4, 4])]),
    ("evens-doubled", [([1, 2, 3, 4], [4, 8]), ([6, 7, 8], [12, 16]), ([1, 3], [])]),
    ("sum-sq-pos", [([1, -2, 3], 10), ([4, 0, -1, 2], 20), ([-5], 0), ([2, 2], 8)]),
    ("count-neg", [([1, -2, -3], 2), ([4, 0], 0), ([-1], 1)]),
    ("rev-str", [("abc", "cba"), ("hello", "olleh")]),
    ("upper-letters", [("a1b2", "AB"), ("x y", "XY"), ("Q", "Q")]),
    ("palindrome", [("ab", "abba"), ("xyz", "xyzzyx")]),
    ("rot90", [([[1, 2], [3, 4]], [[3, 1], [4, 2]]),
               ([[1, 2, 3], [4, 5, 6]], [[4, 1], [5, 2], [6, 3]])]),
    ("hflip", [([[1, 2], [3, 4]], [[2, 1], [4, 3]]), ([[1, 2, 3]], [[3, 2, 1]])]),
    ("sq-plus-1", [(2, 5), (3, 10), (0, 1), (5, 26)]),
    ("triangular", [(3, 3), (4, 6), (5, 10), (1, 0)]),
]
BUDGET = 300_000


def main():
    lib = Library()
    rows = []
    for name, pairs in TASKS:
        task = Task.from_pairs(name, pairs)
        row = {"task": name}
        for oe in (True, False):
            en = Enumerator(lib, task, observational_equivalence=oe)
            t0 = time.process_time()
            ok = en.run(BUDGET)
            row["oe" if oe else "no_oe"] = {
                "solved": ok, "candidates": en.candidates, "bank_entries": en.n_entries,
                "cpu_s": round(time.process_time() - t0, 3),
                "program": to_sexpr(en.solutions[0][0]) if ok else None}
        rows.append(row)
        print(name, row["oe"]["solved"], row["oe"]["candidates"], "|",
              row["no_oe"]["solved"], row["no_oe"]["candidates"], flush=True)
    out = ROOT / "experiments" / "results" / "raw" / "ablation_oe.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"budget": BUDGET, "rows": rows}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
