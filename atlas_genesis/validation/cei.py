"""Cognitive Efficiency Index (CEI).

The CEI is a *profile*, not a single number: useful intelligence delivered
(correct, generalising solutions) is reported next to every resource it
consumed, plus two derived ratios. Components are kept separate on purpose -
collapsing them into one score would hide trade-offs.

    quality      solve rate, generalisation rate, calibration (Brier, ECE)
    effort       candidates evaluated (hardware-independent), CPU-seconds
    resources    peak memory, storage, local tokens, external tokens, cost
    ratios       CEI_cpu    = correct solutions per CPU-second
                 CEI_search = correct solutions per million candidates
    anytime      solve rate as a function of the candidate budget, and its
                 normalised area under the curve (log-budget axis)

Tokens: the v0.1 core contains no language model, so local and external token
counts are structurally zero. They are still reported so that future
components that do use tokens are measured with the same instrument.
"""
from __future__ import annotations

import math
import random
from typing import Dict, List, Optional, Sequence

from ..metacognition.calibration import brier, calibration_error

BUDGET_GRID = (1_000, 3_000, 10_000, 30_000, 100_000, 300_000, 1_000_000)


def anytime_curve(records: Sequence[dict], grid: Sequence[int] = BUDGET_GRID) -> List[dict]:
    n = len(records)
    out = []
    for b in grid:
        k = sum(1 for r in records if r["correct"] and r["candidates"] <= b)
        out.append({"budget": b, "correct_rate": round(k / n, 4) if n else 0.0})
    return out


def anytime_auc(curve: Sequence[dict]) -> float:
    """Normalised area under correct-rate vs log10(budget)."""
    if len(curve) < 2:
        return 0.0
    xs = [math.log10(p["budget"]) for p in curve]
    ys = [p["correct_rate"] for p in curve]
    area = sum((xs[i + 1] - xs[i]) * (ys[i] + ys[i + 1]) / 2 for i in range(len(xs) - 1))
    return round(area / (xs[-1] - xs[0]), 4)


def cei_profile(records: Sequence[dict], peak_memory_mb: Optional[float] = None,
                storage_bytes: Optional[int] = None) -> Dict:
    n = len(records)
    solved = [r for r in records if r["solved"]]
    correct = [r for r in records if r["correct"]]
    cpu = sum(r["cpu_s"] for r in records)
    cand = sum(r["candidates"] for r in records)
    confs = [r["confidence"] for r in solved]
    ys = [r["correct"] for r in solved]
    curve = anytime_curve(records)
    return {
        "tasks": n,
        "solve_rate": round(len(solved) / n, 4) if n else 0.0,
        "generalization_rate": round(len(correct) / n, 4) if n else 0.0,
        "precision": round(len(correct) / len(solved), 4) if solved else None,
        "cpu_seconds_total": round(cpu, 3),
        "candidates_total": cand,
        "cpu_seconds_per_correct": round(cpu / len(correct), 4) if correct else None,
        "candidates_per_correct": round(cand / len(correct), 1) if correct else None,
        "median_candidates_correct": _median([r["candidates"] for r in correct]),
        "CEI_cpu": round(len(correct) / cpu, 4) if cpu else None,
        "CEI_search": round(len(correct) / (cand / 1e6), 4) if cand else None,
        "brier": _r(brier(confs, ys)),
        "calibration_error": _r(calibration_error(confs, ys)),
        "peak_memory_mb": peak_memory_mb,
        "storage_bytes": storage_bytes,
        "local_tokens": 0,
        "external_tokens": 0,
        "external_cost_usd": 0.0,
        "anytime": curve,
        "anytime_auc": anytime_auc(curve),
    }


def bootstrap_diff(a: Sequence[float], b: Sequence[float], n_boot: int = 2000,
                   seed: int = 0) -> Dict:
    """Paired bootstrap of mean(b - a) with a 95 % percentile interval."""
    rng = random.Random(seed)
    d = [y - x for x, y in zip(a, b)]
    if not d:
        return {"mean": None, "ci95": None}
    means = []
    for _ in range(n_boot):
        s = [d[rng.randrange(len(d))] for _ in range(len(d))]
        means.append(sum(s) / len(s))
    means.sort()
    return {"mean": round(sum(d) / len(d), 4),
            "ci95": [round(means[int(0.025 * n_boot)], 4),
                     round(means[int(0.975 * n_boot) - 1], 4)]}


def _median(xs: List[float]):
    if not xs:
        return None
    xs = sorted(xs)
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


def _r(x, k: int = 4):
    return round(x, k) if x is not None else None
