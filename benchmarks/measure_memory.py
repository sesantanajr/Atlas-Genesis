"""Measure the memory cost of the enumerator's value bank.

For each domain, the bank of a task with no solution inside the budget is
filled step by step while ``tracemalloc`` records the traced memory. The
slope of traced memory against the number of bank entries (least squares)
gives the cost of one entry, including its share of the observational-
equivalence set and the caches. The script then projects, for every resource
profile, the worst-case bank memory of one solve: the bank never holds more
entries than the candidates evaluated plus the level-1 entries, so a solve is
bounded by ``tiers[-1] + alt_budget_cap`` entries (and, independently, by the
hard cap ``max_entries``).

    python benchmarks/measure_memory.py      # -> experiments/results/raw/memory.json

Numbers depend on the Python version (object layouts differ); the version is
recorded with the results.
"""
from __future__ import annotations

import json
import pathlib
import platform
import sys
import time
import tracemalloc

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from atlas_genesis.compiler.library import Library  # noqa: E402
from atlas_genesis.compute.meter import peak_rss_mb  # noqa: E402
from atlas_genesis.compute.profiles import PROFILES  # noqa: E402
from atlas_genesis.core.task import Task  # noqa: E402
from atlas_genesis.reasoning.enumerator import Enumerator  # noqa: E402

# Tasks whose outputs are arbitrary: no short program is expected to fit them,
# so the search keeps filling the bank. ``stop_at_solution=False`` keeps the
# measurement going even if a coincidental fit is found.
TASKS = {
    "list": [([3, 1, 2], [7, 7, 1]), ([5, 9, 0, 7], [2]), ([4, 4, 1], [9, 4]),
             ([8], [0, 0, 0, 5]), ([2, 6, 1, 0, 3], [1])],
    "string": [("abc", "zq"), ("hello", "e"), ("x y", "rrr"), ("Q9", "mm"),
               ("data", "wxyz")],
    "grid": [([[1, 2], [3, 4]], [[9]]), ([[1, 2, 3], [4, 5, 6]], [[0, 0], [1]]),
             ([[7]], [[2, 2, 2]]), ([[0, 1], [1, 0], [5, 5]], [[3], [8]])],
    "integer": [(3, 17), (4, -2), (5, 40), (1, 7), (0, 3), (9, -11)],
}
CHECKPOINTS = (50_000, 100_000, 200_000, 300_000)


def _slope(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return sxy / sxx if sxx else float("nan")


def measure_domain(name, pairs):
    lib = Library()
    task = Task.from_pairs(f"memory-{name}", pairs)
    tracemalloc.start()
    base = tracemalloc.get_traced_memory()[0]
    en = Enumerator(lib, task, max_cost=16, max_entries=10_000_000)
    points = []
    t0 = time.process_time()
    for cp in CHECKPOINTS:
        en.run(cp - en.candidates, stop_at_solution=False)
        current, peak = tracemalloc.get_traced_memory()
        points.append({"candidates": en.candidates, "entries": en.n_entries,
                       "oe_keys": len(en.seen), "traced_bytes": current - base,
                       "traced_peak_bytes": peak - base})
        if en.exhausted:
            break
    cpu = time.process_time() - t0
    tracemalloc.stop()
    slope = _slope([p["entries"] for p in points], [p["traced_bytes"] for p in points])
    last = points[-1]
    return {
        "domain": name,
        "points": points,
        "bytes_per_entry": round(slope, 1),
        "bytes_per_candidate": round(last["traced_bytes"] / max(1, last["candidates"]), 1),
        "entries_per_candidate": round(last["entries"] / max(1, last["candidates"]), 3),
        "coincidental_solutions": len(en.solutions),
        "cpu_seconds_with_tracemalloc": round(cpu, 2),
    }


def main():
    results = [measure_domain(name, pairs) for name, pairs in TASKS.items()]
    worst = max(r["bytes_per_entry"] for r in results)
    mib = 1024.0 * 1024.0
    profiles = []
    for p in PROFILES.values():
        per_solve_entries = p.tiers[-1] + p.alt_budget_cap
        profiles.append({
            "profile": p.name, "ram_gb": p.ram_gb,
            "max_candidates": p.tiers[-1], "alt_budget_cap": p.alt_budget_cap,
            "max_entries": p.max_entries,
            "worst_case_bank_mib_per_solve": round(per_solve_entries * worst / mib, 1),
            "worst_case_bank_pct_ram": round(100 * per_solve_entries * worst
                                             / (p.ram_gb * 1024 * mib), 2),
            "hard_cap_bank_mib": round(p.max_entries * worst / mib, 1),
            "hard_cap_pct_ram": round(100 * p.max_entries * worst / (p.ram_gb * 1024 * mib), 2),
        })
    out = {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "machine": platform.machine(),
        "system": platform.system(),
        "domains": results,
        "worst_bytes_per_entry": worst,
        "profiles": profiles,
        "process_peak_rss_mib": peak_rss_mb(),
        "note": ("traced memory excludes interpreter start-up; tracemalloc itself "
                 "adds overhead to the process peak RSS"),
    }
    path = ROOT / "experiments" / "results" / "raw" / "memory.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")

    print(f"Python {out['python']} ({out['implementation']}, {out['system']} {out['machine']})")
    print("| domain | bytes/entry | entries/candidate | candidates | entries |")
    print("|---|---:|---:|---:|---:|")
    for r in results:
        last = r["points"][-1]
        print(f"| {r['domain']} | {r['bytes_per_entry']:.0f} | {r['entries_per_candidate']:.3f} "
              f"| {last['candidates']:,} | {last['entries']:,} |")
    print()
    print("| profile | RAM GB | worst-case bank per solve (MiB) | % RAM | hard cap (MiB) | % RAM |")
    print("|---|---:|---:|---:|---:|---:|")
    for p in profiles:
        print(f"| {p['profile']} | {p['ram_gb']} | {p['worst_case_bank_mib_per_solve']} "
              f"| {p['worst_case_bank_pct_ram']} | {p['hard_cap_bank_mib']} "
              f"| {p['hard_cap_pct_ram']} |")
    print(f"\nprocess peak RSS: {out['process_peak_rss_mib']} MiB -> {path}")


if __name__ == "__main__":
    main()
