"""Independent synthetic outcomes for a versioned, CPU-only confidence prior.

The learner sees only examples. Assess on three fresh inputs after solving.
Use --fit to inspect training and selection. Neither split includes the old 48 probes.
"""
from __future__ import annotations

import argparse
import json
import random
import time
from dataclasses import replace

from atlas_genesis.core.atlas import AtlasConfig, AtlasGenesis
from atlas_genesis.core.task import Task
from atlas_genesis.metacognition.calibration import SEQUENCE, SEQUENCE_PRIOR, Calibrator, brier, calibration_error
from atlas_genesis.reasoning.engine import generalizes

BASE = (1.2, -1., 1., -1.5, -.4, .2, 0., 0.)
SEEDS = {"train": 18371, "selection": 29411, "test": 33889}
SIZES = {"train": 360, "selection": 120, "test": 240}


def tasks(split):
    rng = random.Random(SEEDS[split])
    offset = (1 + list(SEEDS).index(split)) * 100
    functions = (sorted, lambda v: v[::-1], list, lambda v: v[0], lambda v: v[-1],
                 sum, min, max, len, lambda v: v[:-1], lambda v: v[1:], lambda v: v + v)
    for i in range(SIZES[split]):
        kind = i % len(functions)
        fn = functions[kind]
        n = rng.choice([1, 1, 2, 2, 3, 4])
        # Use disjoint value bands across splits. Cases with two ordered
        # elements are deliberately ambiguous and mixed with longer inputs.
        shape = rng.randrange(4)

        def sample(visible):
            length = (2 if shape == 0 else 1 if shape == 1 else rng.randint(2, 6)) if visible else rng.randint(3, 7)
            data = [offset+rng.randrange(60) for _ in range(length)]
            if visible and shape == 0:
                data.sort(reverse=True)
            if visible and shape == 2:
                data.sort()
            return data, fn(data)

        visible = [sample(True) for _ in range(n)]
        hidden = [sample(False) for _ in range(3)]
        # Normalize both through the same declared representation, never expose
        # held-out types or values to the search.
        task = Task.from_pairs(f"{split}-{i}", visible)
        answers = Task.from_pairs("scoring", hidden).examples
        yield task, answers, kind


def collect(split, counts):
    counts[split] = dict(unsolved=0, duplicates=0)
    outcomes = []
    seen = set()
    with AtlasGenesis(config=AtlasConfig(profile="test")) as atlas:
        for task, answers, kind in tasks(split):
            r = atlas.solve(task, learn=False, use_recall=False, use_reuse=False)
            if not r.solved:
                counts[split]["unsolved"] += 1
                continue
            if r.calibration != SEQUENCE:
                raise RuntimeError("Expected checked integer sequences")
            outcome = bool(generalizes(r.program, replace(task, hidden=answers), atlas.library))
            identity = (task.signature(), kind)
            if identity not in seen:
                outcomes.append((r.features, outcome))
                seen.add(identity)
            else:
                counts[split]["duplicates"] += 1
    return outcomes


def fit(rows):
    # Batch logistic loss with a weak pull to the original prior. Unknown
    # feature directions retain their old coefficient. Retrieval stays neutral.
    w = list(BASE)
    for _ in range(400):
        model = Calibrator(w)
        gradient = [0.] * len(w)
        for x, y in rows:
            diff = model.predict(x) - int(y)
            for i, v in enumerate(x):
                gradient[i] += v * diff
        for i in range(5):
            w[i] -= .35 * (gradient[i]/len(rows) + .012 * (w[i]-BASE[i]))
        w[1] = min(0., w[1])
        w[2] = max(0., w[2])
        w[3] = min(0., w[3])
        w[4] = min(0., w[4])
        # A single ambiguous pair must not justify a majority prediction.
        w[3] = min(w[3], -.02 - w[0] - .2*w[2] - w[4])
    return tuple(round(v, 6) for v in w)


def score(rows, weights):
    model = Calibrator(weights)
    ps = [min(.95, model.predict(x)) if weights != BASE else model.predict(x) for x, _ in rows]
    ys = [y for _, y in rows]
    return dict(n=len(ys), correct=sum(ys), brier=brier(ps, ys), ece=calibration_error(ps, ys))


def run(fit_only=False):
    start = time.process_time()
    counts = {}
    train, selection = collect("train", counts), collect("selection", counts)
    learned = fit(train)
    selected = score(selection, learned)
    baseline = score(selection, BASE)
    use = selected["brier"] < baseline["brier"] and selected["ece"] < baseline["ece"]
    rows = {"train": train, "selection": selection}
    if not fit_only:
        if not use or tuple(learned) != SEQUENCE_PRIOR:
            raise RuntimeError("Prior failed the selection gate or changed. Inspect selection first.")
        rows["test"] = collect("test", counts)
    return dict(seeds=SEEDS, generated=SIZES, exclusions=counts, old=BASE, candidate=learned, selected=use,
                results={k: {"before": score(v, BASE), "after": score(v, learned if use else BASE)}
                         for k, v in rows.items()}, cpu_s=time.process_time()-start)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", action="store_true")
    print(json.dumps(run(ap.parse_args().fit), indent=2))
