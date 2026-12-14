"""Cumulative learning in ~1 minute: experience -> abstractions -> less effort.

    python examples/cumulative_learning.py

Solves a small curriculum, consolidates (compiles abstractions, validates
them through the evolution gate), then re-solves held-out tasks and compares
the effort with the innate (base) system. Memory persists in a local file, so
running the script twice shows that competence survives a restart.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from atlas_genesis import AtlasConfig, AtlasGenesis  # noqa: E402
from atlas_genesis.compiler.library import Library  # noqa: E402
from atlas_genesis.learning.curriculum import build_suite  # noqa: E402
from atlas_genesis.reasoning.engine import ElasticEngine, EngineConfig, generalizes  # noqa: E402

DB = pathlib.Path(__file__).with_name("cumulative_demo.db")
suite = build_suite(seed=3, rounds=2, train_per_domain=6, val_per_domain=3, test_per_domain=4)

with AtlasGenesis(str(DB), AtlasConfig(profile="small-4gb")) as atlas:
    print("abstractions already known from previous runs:", len(atlas.library.abstractions))
    for i, batch in enumerate(suite["train"]):
        solved = sum(atlas.solve(t).solved for t in batch)
        rep = atlas.consolidate(suite["validation"])
        print(f"round {i + 1}: solved {solved}/{len(batch)}; promoted "
              f"{[p['body'] for p in rep['promoted']]}; rejected {len(rep['rejected'])}")
    learned = atlas.library

    def evaluate(lib):
        eng = ElasticEngine(lib, "small-4gb", config=EngineConfig(use_recall=False, use_reuse=False))
        ok = cand = 0
        for t in suite["test"]:
            r = eng.solve(t)
            ok += int(r.solved and generalizes(r.program, t, lib) is not False)
            cand += r.candidates
        return ok, cand

    b_ok, b_c = evaluate(Library())
    a_ok, a_c = evaluate(learned)
    n = len(suite["test"])
    print(f"\nunseen tasks: innate {b_ok}/{n} correct with {b_c:,} candidates | "
          f"after learning {a_ok}/{n} correct with {a_c:,} candidates")
    for a in atlas.abstractions():
        print(f"  {a['name']} = {a['body']} :: {a['signature']} (uses {a['uses']})")
