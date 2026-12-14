"""Quickstart: one intelligence, several domains, no GPU, no tokens.

    python examples/quickstart.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from atlas_genesis import AtlasConfig, AtlasGenesis  # noqa: E402
from atlas_genesis.language.controlled import format_value, parse_examples  # noqa: E402

REQUESTS = {
    "numbers": "[3, 1, 2] -> [9, 4]; [5, -9, 0, 7] -> [81, 49]; [1, 4, 2, 2] -> [16, 4]",
    "text": '"Hello World" -> "HELLOWORLD"; "a1 b2" -> "AB"',
    "grid": "[[1, 2], [3, 4]] -> [[3, 1], [4, 2]]; [[1, 2, 3], [4, 5, 6]] -> [[4, 1], [5, 2], [6, 3]]",
    "arithmetic": "2 -> 5; 3 -> 10; 0 -> 1; 5 -> 26",
    "ambiguous": "[1, 2] -> [2, 1]",
}

with AtlasGenesis(":memory:", AtlasConfig(profile="small-4gb")) as atlas:
    for name, text in REQUESTS.items():
        r = atlas.solve(parse_examples(text, name=name))
        print(f"\n[{name}] {text}")
        if not r.solved:
            print("  not solved:", r.limitation)
            continue
        print(f"  program    {r.program_text}")
        print(f"  meaning    {atlas.explain(r)}")
        print(f"  confidence {r.confidence:.2f}   effort {r.candidates:,} candidates, "
              f"{r.cpu_s * 1000:.0f} ms CPU")
        if r.query is not None:
            print(f"  ambiguous: {r.behaviours} behaviours fit. Ask: what is the output for "
                  f"{', '.join(format_value(v) for v in r.query)}?")
