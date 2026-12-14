"""Run the Atlas Genesis experiment suite and write raw results.

    python benchmarks/run_benchmarks.py --experiment all --workers 6
    python benchmarks/run_benchmarks.py --experiment cumulative --seeds 7 11 23
    python benchmarks/run_benchmarks.py --experiment profiles   # 2/4/8/16 GB profiles
    python benchmarks/make_report.py            # tables + figures from the JSON

Every (experiment, condition, seed) job runs in a fresh process
(``maxtasksperchild=1``) so peak-memory numbers are per job. Finished jobs
are cached in ``experiments/results/raw/`` and skipped on re-runs unless
``--force`` is given.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time
from multiprocessing import Pool

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from atlas_genesis.compute.profiles import get_profile  # noqa: E402
from atlas_genesis.validation.benchmark import CONDITIONS, run_condition  # noqa: E402

RAW = ROOT / "experiments" / "results" / "raw"

MAIN_SUITE = dict(rounds=3, train_per_domain=10, val_per_domain=6, test_per_domain=10)
PROFILE_SWEEP = ("tiny-2gb", "small-4gb", "medium-8gb", "large-16gb")


def jobs_for(experiment: str, seeds, profile: str):
    jobs = []
    if experiment in ("cumulative", "all"):
        for seed in seeds:
            for cond in CONDITIONS:
                jobs.append(("cumulative", cond, seed,
                             dict(suite_args=dict(seed=seed, **MAIN_SUITE))))
    if experiment in ("transfer", "all"):
        for cond in ("baseline", "atlas_full"):
            jobs.append(("transfer", cond, seeds[0], dict(
                suite_args=dict(seed=seeds[0], rounds=3, train_per_domain=20,
                                val_per_domain=8, test_per_domain=10),
                train_domains=["list"], test_domains=["string", "grid", "integer"])))
    if experiment in ("control", "all"):
        for cond in ("baseline", "atlas_full"):
            jobs.append(("control", cond, seeds[0], dict(
                suite_args=dict(seed=seeds[0], structured=False, **MAIN_SUITE))))
    if experiment in ("fewshot", "all"):
        for cond in ("baseline", "atlas_full"):
            jobs.append(("fewshot", cond, seeds[0], dict(
                suite_args=dict(seed=seeds[0], n_visible=3, **MAIN_SUITE))))
    out = [(e, c, s, kw, profile) for e, c, s, kw in jobs]
    if experiment in ("profiles", "all"):
        # Same main suite under every smaller/larger resource profile; the
        # reference profile is covered by the cumulative experiment.
        for prof in PROFILE_SWEEP:
            for cond in ("baseline", "atlas_full"):
                out.append((f"profile-{prof}", cond, seeds[0],
                            dict(suite_args=dict(seed=seeds[0], **MAIN_SUITE)), prof))
    return out


def _path(exp, cond, seed) -> pathlib.Path:
    return RAW / f"{exp}__{cond}__seed{seed}.json"


def run_job(job):
    exp, cond, seed, kw, profile = job
    t0 = time.time()
    out = run_condition(cond, CONDITIONS[cond], profile=profile, **kw)
    out["experiment"] = exp
    out["seed"] = seed
    out["profile"] = profile
    _path(exp, cond, seed).write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    t = out["test"]
    return (f"{exp:20s} {cond:18s} seed={seed:<3d} gen={t['generalization_rate']:.3f} "
            f"cand/correct={t['candidates_per_correct']} cpu={t['cpu_seconds_total']:.1f}s "
            f"wall={time.time() - t0:.0f}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--experiment", default="all",
                    choices=["all", "cumulative", "transfer", "control", "fewshot",
                             "profiles"])
    ap.add_argument("--seeds", type=int, nargs="+", default=[7, 11, 23])
    ap.add_argument("--profile", default="reference-12gb")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    jobs = [j for j in jobs_for(args.experiment, args.seeds, args.profile)
            if args.force or not _path(j[0], j[1], j[2]).exists()]
    # Longest jobs first (compilation conditions, larger profiles) to shorten
    # the total wall time; the order does not affect any result.
    jobs.sort(key=lambda j: (j[1] in ("baseline", "memory_only"),
                             -get_profile(j[4]).tiers[-1]))
    print(f"{len(jobs)} job(s), {args.workers} worker(s), profile {args.profile}", flush=True)
    t0 = time.time()
    with Pool(args.workers, maxtasksperchild=1) as pool:
        for line in pool.imap_unordered(run_job, jobs):
            print(f"[{time.time() - t0:6.0f}s] {line}", flush=True)
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
