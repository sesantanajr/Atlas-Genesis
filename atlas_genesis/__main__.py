"""Command-line interface: ``python -m atlas_genesis <command>``."""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .compute.profiles import DEFAULT_PROFILE, PROFILES
from .core.atlas import AtlasConfig, AtlasGenesis
from .language.controlled import format_value, parse_examples
from .learning.curriculum import build_suite


def _atlas(args) -> AtlasGenesis:
    return AtlasGenesis(args.db, AtlasConfig(profile=args.profile))


def cmd_solve(args) -> int:
    text = args.examples if args.examples != "-" else sys.stdin.read()
    task = parse_examples(text)
    with _atlas(args) as atlas:
        r = atlas.solve(task, learn=not args.no_learn)
        if r.solved:
            print(f"program     : {r.program_text}")
            print(f"meaning     : {atlas.explain(r)}")
            print(f"confidence  : {r.confidence:.2f}")
            print(f"strategy    : {r.strategy}")
            if r.abstractions_used:
                print(f"abstractions: {', '.join(r.abstractions_used)}")
            if r.query is not None:
                shown = ", ".join(format_value(v) for v in r.query)
                print(f"ambiguity   : {r.behaviours} different behaviours fit the examples."
                      f" What is the output for {shown}?")
                if r.query_options:
                    print("candidates  : " + " | ".join(format_value(v) for v in r.query_options))
        else:
            print("not solved  : " + (r.limitation or ""))
            if r.partial:
                print(f"closest     : {r.partial['program']} "
                      f"({r.partial['matched']}/{r.partial['total']} examples)")
        print(f"effort      : {r.candidates} candidates, {r.cpu_s:.3f} CPU-s, "
              f"profile {atlas.profile.name}")
    return 0 if r.solved else 1


def cmd_learn(args) -> int:
    suite = build_suite(seed=args.seed, rounds=args.rounds,
                        train_per_domain=args.per_domain, val_per_domain=4,
                        test_per_domain=1)
    with _atlas(args) as atlas:
        for i, batch in enumerate(suite["train"]):
            ok = cand = 0
            for t in batch:
                r = atlas.solve(t)
                ok += int(r.solved)
                cand += r.candidates
            rep = atlas.consolidate(suite["validation"])
            print(f"round {i + 1}: solved {ok}/{len(batch)} | candidates {cand} | "
                  f"promoted {[p['body'] for p in rep['promoted']]}")
        print(json.dumps(atlas.stats(), indent=2))
    return 0


def cmd_stats(args) -> int:
    with _atlas(args) as atlas:
        print(json.dumps(atlas.stats(), indent=2))
    return 0


def cmd_abstractions(args) -> int:
    with _atlas(args) as atlas:
        for a in atlas.abstractions():
            flag = " (archived)" if a["archived"] else ""
            print(f"{a['name']}{flag}: {a['body']}  ::  {a['signature']}  uses={a['uses']}")
    return 0


def cmd_history(args) -> int:
    with _atlas(args) as atlas:
        for h in atlas.memory.library_history():
            print(f"{h['version']:>12}  parent={h['parent']}  {h['status']:<11} {h['change']}")
    return 0


def cmd_rollback(args) -> int:
    with _atlas(args) as atlas:
        atlas.rollback(args.version)
        print(f"active library version: {atlas.library.version}")
    return 0


def cmd_profiles(args) -> int:
    for p in PROFILES.values():
        print(f"{p.name:15} RAM {p.ram_gb:>4} GB  vCPU {p.vcpus}  tiers {p.tiers}  "
              f"max program size {p.max_cost}  bank entries {p.max_entries}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="atlas_genesis",
                                 description="Atlas Genesis - Universal Adaptive Intelligence")
    ap.add_argument("--version", action="version", version=__version__)
    ap.add_argument("--db", default="atlas.db", help="persistent memory (SQLite file)")
    ap.add_argument("--profile", default=DEFAULT_PROFILE, choices=sorted(PROFILES))
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("solve", help="solve a task given as examples")
    s.add_argument("examples", help="e.g. \"[1,2] -> [2,1]; [3,4,5] -> [5,4,3]\" or - for stdin")
    s.add_argument("--no-learn", action="store_true", help="do not record the episode")
    s.set_defaults(fn=cmd_solve)
    s = sub.add_parser("learn", help="train on a generated curriculum")
    s.add_argument("--rounds", type=int, default=3)
    s.add_argument("--per-domain", type=int, default=6)
    s.add_argument("--seed", type=int, default=1)
    s.set_defaults(fn=cmd_learn)
    sub.add_parser("stats").set_defaults(fn=cmd_stats)
    sub.add_parser("abstractions").set_defaults(fn=cmd_abstractions)
    sub.add_parser("history").set_defaults(fn=cmd_history)
    s = sub.add_parser("rollback")
    s.add_argument("version")
    s.set_defaults(fn=cmd_rollback)
    sub.add_parser("profiles").set_defaults(fn=cmd_profiles)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
