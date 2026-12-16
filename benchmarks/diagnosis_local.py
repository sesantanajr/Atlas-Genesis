"""Synthetic transfer of two checks with explicit missing-data and fallback costs."""
from __future__ import annotations

import json
import random
import time
from collections import Counter

from atlas_genesis.core.atlas import AtlasConfig, AtlasGenesis
from atlas_genesis.world_model.investigation import Check, simulate_checks
from atlas_genesis.world_model.model import WorldModel
from benchmarks.transfer_local import SYNC

SEED = 2071
LIMIT = 5.
# Device cohorts only. Direct count of late peers and cohort size, no labels in the inputs.
COHORT = (((0, 4), False), ((1, 4), False), ((2, 4), False), ((3, 4), True),
          ((4, 4), True), ((2, 3), True), ((1, 3), False), ((1, 1), True),
          ((5, 10), False), ((6, 10), True), ((4, 9), False), ((5, 9), True),
          ((3, 8), False), ((5, 8), True), ((8, 16), False), ((9, 16), True))
TRAIN = {"elapsed": SYNC, "peers": COHORT}
HYPOTHESES = ("fresh", "isolated_delay", "shared_delay")
CHECKS = (Check("elapsed", ("ok", "late", "late"), 1),
          Check("peers", ("none", "few", "many"), 1),
          Check("fallback", ("none", "few", "many"), 2))


def cases():
    rng = random.Random(SEED)
    for domain, base in (("backup", 240), ("report", 720)):
        for i in range(60):
            limit = base + rng.randrange(180)
            age = limit + (-1, 0, 1, 15, 61, 100)[i % 6]
            count = rng.randrange(20, 101)
            affected = count//2 + rng.choice((-2, -1, 0, 1, 2))
            missing = ("elapsed",) if i % 13 == 0 else (
                ("peers", "fallback") if i % 11 == 0 else ("peers",) if i % 5 == 0 else ())
            if "elapsed" in missing:
                expected = "unknown"
            elif age <= limit:
                expected = "fresh"
            elif "fallback" in missing:
                expected = "unknown"
            else:
                expected = "shared_delay" if affected / count > .5 else "isolated_delay"
            yield domain, (age, limit), (affected, count), missing, expected


def evaluate(method):
    start = time.perf_counter()
    meta = {}
    with AtlasGenesis(config=AtlasConfig(profile="test")) as atlas:
        if method == "procedure":
            model = WorldModel(atlas, "sync")
            for key, records in TRAIN.items():
                for state, label in records:
                    model.observe(state, key, label)
                r = model.induce(key)
                meta[key] = dict(program=r.program_text, candidates=r.candidates, cpu_s=r.cpu_s,
                                 behaviours=r.behaviours)
            def predict(key, state):
                return model.predict(state, key) if key in model.programs else None
        elif method == "nearest":
            def predict(key, state):
                return min(TRAIN[key], key=lambda row: sum(abs(x-y) for x, y in zip(row[0], state)))[1]
        else:
            def predict(key, state):
                return state[0] * (2 if key == "peers" else 1) > state[1]
        counters = {domain: Counter() for domain in ("backup", "report")}
        for domain, elapsed, peers, missing, expected in cases():
            def observe(key):
                if key in missing or time.perf_counter() - start >= LIMIT:
                    return None
                late = key == "elapsed"
                result = predict("elapsed" if late else "peers", elapsed if late else peers)
                if result is None:
                    return None
                return ("late" if result else "ok") if late else ("many" if result else "few")
            report = simulate_checks(HYPOTHESES, CHECKS, dependencies={"peers": ("elapsed",),
                                     "fallback": ("elapsed",)}, budget=4, observe=observe)
            got = report["remaining"][0] if report["status"] == "consistent" else "unknown"
            stats = counters[domain]
            stats["correct"] += got == expected
            stats["correct_unknown"] += got == expected == "unknown"
            stats["unsupported_conclusion"] += got != "unknown" and expected == "unknown"
            stats["abstained"] += got == "unknown"
            stats["check_units"] += report["spent"]
            stats["fallbacks"] += any(t["check"] == "fallback" for t in report["trace"])
        return dict(meta=meta, outcomes=counters, total_wall_s=time.perf_counter() - start)


if __name__ == "__main__":
    print(json.dumps(dict(seed=SEED, per_domain=60, train={k: len(v) for k, v in TRAIN.items()},
                          check_budget=4, wall_budget_s=LIMIT,
                          methods={m: evaluate(m) for m in ("fixed", "nearest", "procedure")}), indent=2))
