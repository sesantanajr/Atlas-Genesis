"""Aggregate raw experiment JSON into tables, statistics and figures.

    python benchmarks/make_report.py

Writes experiments/results/SUMMARY.json, experiments/results/REPORT.md and
docs/assets/fig-*.svg (light and dark variants). Nothing is hand-edited: the
report is regenerated from the raw files, so every number is traceable.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from atlas_genesis.metacognition.calibration import (Calibrator, brier,  # noqa: E402
                                                     calibration_error)
from atlas_genesis.validation.cei import anytime_auc, anytime_curve, bootstrap_diff  # noqa: E402

RAW = ROOT / "experiments" / "results" / "raw"
OUT = ROOT / "experiments" / "results"
ASSETS = ROOT / "docs" / "assets"
ORDER = ["baseline", "memory_only", "atlas_full", "atlas_ungated", "atlas_single_task"]
LABEL = {"baseline": "Baseline (innate search only)", "memory_only": "Memory only (store & reuse)",
         "atlas_full": "Atlas Genesis (full)", "atlas_ungated": "Ablation: no evolution gate",
         "atlas_single_task": "Ablation: single-task abstractions"}

# Reference palette (validated): first three categorical slots, light & dark.
THEME = {
    "light": {"surface": "#ffffff", "ink": "#191919", "ink2": "#666666", "grid": "#e7e7e7",
              "axis": "#c2c2c2", "series": ["#257de0", "#f47230", "#00b894"]},
    "dark": {"surface": "#191919", "ink": "#efefef", "ink2": "#9c9c9c", "grid": "#303030",
             "axis": "#474747", "series": ["#338ced", "#e76624", "#00a888"]},
}
FONT = 'system-ui, -apple-system, "Segoe UI", sans-serif'


def load():
    runs = defaultdict(list)
    for p in sorted(RAW.glob("*__*__seed*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        runs[(d["experiment"], d["condition"])].append(d)
    for key in runs:                      # seeds in numeric order (7, 11, 23)
        runs[key].sort(key=lambda d: d["seed"])
    oe = RAW / "ablation_oe.json"
    mem = RAW / "memory.json"
    return (runs, json.loads(oe.read_text(encoding="utf-8")) if oe.exists() else None,
            json.loads(mem.read_text(encoding="utf-8")) if mem.exists() else None)


def pooled(runs_for_condition):
    recs = [r for run in runs_for_condition for r in run["test_records"]]
    n = len(recs)
    solved = [r for r in recs if r["solved"]]
    correct = [r for r in recs if r["correct"]]
    cpu = sum(r["cpu_s"] for r in recs)
    cand = sum(r["candidates"] for r in recs)
    ys = [r["correct"] for r in solved]
    prior = Calibrator()
    curve = anytime_curve(recs)
    per_seed = [run["test"]["generalization_rate"] for run in runs_for_condition]
    rounds = [r for run in runs_for_condition for r in run["rounds"]]
    return {
        "seeds": [run["seed"] for run in runs_for_condition],
        "tasks": n,
        "solve_rate": n and round(len(solved) / n, 4),
        "generalization_rate": n and round(len(correct) / n, 4),
        "generalization_by_seed": per_seed,
        "precision": round(len(correct) / len(solved), 4) if solved else None,
        "candidates_total": cand,
        "cpu_seconds_total": round(cpu, 2),
        "candidates_per_correct": round(cand / len(correct)) if correct else None,
        "cpu_seconds_per_correct": round(cpu / len(correct), 3) if correct else None,
        "CEI_cpu": round(len(correct) / cpu, 3) if cpu else None,
        "CEI_search": round(len(correct) / (cand / 1e6), 2) if cand else None,
        "anytime": curve,
        "anytime_auc": anytime_auc(curve),
        "brier": _r(brier([r["confidence"] for r in solved], ys)),
        "calibration_error": _r(calibration_error([r["confidence"] for r in solved], ys)),
        "brier_prior": _r(brier([prior.predict(r["features"]) for r in solved], ys)),
        "calibration_error_prior": _r(calibration_error(
            [prior.predict(r["features"]) for r in solved], ys)),
        "retention_min": min((r["retention"] for r in rounds), default=None),
        "promoted_per_run": [sum(len(r["promoted"]) for r in run["rounds"])
                             for run in runs_for_condition],
        "rejected_per_run": [sum(len(r["rejected"]) for r in run["rounds"])
                             for run in runs_for_condition],
        "revisited_solved": sum(r.get("revisited_solved", 0) for r in rounds),
        "train_candidates_by_round": [
            sum(run["rounds"][i]["train"]["candidates_total"] for run in runs_for_condition)
            for i in range(len(runs_for_condition[0]["rounds"]))],
        "train_generalization_by_round": [
            round(sum(run["rounds"][i]["train"]["generalization_rate"]
                      for run in runs_for_condition) / len(runs_for_condition), 4)
            for i in range(len(runs_for_condition[0]["rounds"]))],
        "peak_memory_mb_max": max((run["test"]["peak_memory_mb"] or 0)
                                  for run in runs_for_condition) or None,
        "storage_bytes_max": max(run["test"]["storage_bytes"] or 0 for run in runs_for_condition),
        "wall_s_total": round(sum(run["wall_s"] for run in runs_for_condition), 1),
        # Full-cost accounting (CPU-seconds, summed over seeds).
        "train_cpu_s": round(sum(r["train"]["cpu_seconds_total"] for r in rounds), 2),
        "consolidation_cpu_s": round(sum(r.get("consolidation_cpu_s", 0.0) for r in rounds), 2),
        "test_cpu_s": round(cpu, 2),
        "train_candidates": sum(r["train"]["candidates_total"] for r in rounds),
        "consolidation_candidates": sum(r.get("consolidation_candidates", 0) for r in rounds),
        "test_candidates": cand,
        "retention_by_round": [min(run["rounds"][i]["retention"] for run in runs_for_condition)
                               for i in range(len(runs_for_condition[0]["rounds"]))],
        "library_versions": [[r["library_version"] for r in run["rounds"]]
                             for run in runs_for_condition],
        "gate_decisions": [{"seed": run["seed"], "round": r["round"],
                            "promoted": [x["body"] for x in r["promoted"]],
                            "rejected": [(x["body"], x.get("reason")) for x in r["rejected"]]}
                           for run in runs_for_condition for r in run["rounds"]],
        "strategies": _count(r["strategy"] for r in recs),
        "by_strategy": {st: {"solved": sum(1 for r in solved if r["strategy"] == st),
                             "correct": sum(1 for r in solved if r["strategy"] == st and r["correct"])}
                        for st in sorted({r["strategy"] for r in solved})},
        "correct_using_abstractions": (round(sum(1 for r in correct if r.get("abstractions"))
                                             / len(correct), 4) if correct else None),
        "active_abstractions_by_seed": [run["stats"].get("active_abstractions")
                                        for run in runs_for_condition],
        "abstraction_uses_by_seed": [sorted((a["uses"] for a in run["abstractions"]
                                             if not a["archived"]), reverse=True)
                                     for run in runs_for_condition],
        "by_domain": _by_domain(recs),
    }


def _by_domain(recs):
    out = {}
    for d in sorted({r["domain"] for r in recs}):
        rs = [r for r in recs if r["domain"] == d]
        c = [r for r in rs if r["correct"]]
        out[d] = {"tasks": len(rs), "generalization_rate": round(len(c) / len(rs), 4),
                  "candidates_total": sum(r["candidates"] for r in rs),
                  "candidates_per_correct": round(sum(r["candidates"] for r in rs) / len(c))
                  if c else None}
    return out


def paired(a_runs, b_runs):
    """Paired per-task comparison b vs a (same tasks, same seeds)."""
    a = {(run["seed"], r["task"]): r for run in a_runs for r in run["test_records"]}
    b = {(run["seed"], r["task"]): r for run in b_runs for r in run["test_records"]}
    keys = sorted(set(a) & set(b))
    corr = bootstrap_diff([float(a[k]["correct"]) for k in keys],
                          [float(b[k]["correct"]) for k in keys])
    both = [k for k in keys if a[k]["correct"] and b[k]["correct"]]
    logc = bootstrap_diff([math.log10(max(1, a[k]["candidates"])) for k in both],
                          [math.log10(max(1, b[k]["candidates"])) for k in both])
    # Same comparison restricted to tasks that both conditions answered by search:
    # reuse answers skip the (>= 2,000-candidate) ambiguity check that search answers
    # pay, so they inflate effort differences that are not due to the library.
    both_s = [k for k in both if a[k]["strategy"] == "search" and b[k]["strategy"] == "search"]
    logs = bootstrap_diff([math.log10(max(1, a[k]["candidates"])) for k in both_s],
                          [math.log10(max(1, b[k]["candidates"])) for k in both_s])
    only_b = sum(1 for k in keys if b[k]["correct"] and not a[k]["correct"])
    only_a = sum(1 for k in keys if a[k]["correct"] and not b[k]["correct"])
    return {"n_tasks": len(keys), "delta_generalization": corr,
            "n_both_correct": len(both), "delta_log10_candidates_both_correct": logc,
            "effort_factor_median": _median_ratio(a, b, both),
            "n_both_correct_search": len(both_s),
            "delta_log10_candidates_both_search": logs,
            "effort_factor_median_both_search": _median_ratio(a, b, both_s),
            "solved_only_by_b": only_b, "solved_only_by_a": only_a}


def _median_ratio(a, b, keys):
    if not keys:
        return None
    rs = sorted(a[k]["candidates"] / max(1, b[k]["candidates"]) for k in keys)
    m = len(rs) // 2
    return round(rs[m] if len(rs) % 2 else (rs[m - 1] + rs[m]) / 2, 2)


def _count(xs):
    d = defaultdict(int)
    for x in xs:
        d[x] += 1
    return dict(d)


def _r(x, k=4):
    return round(x, k) if x is not None else None


# ----------------------------------------------------------------- figures
def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def fig_anytime(curves, mode):
    """Line chart: share of test tasks solved correctly vs candidate budget."""
    th = THEME[mode]
    W, H = 760, 430
    L, R, Tp, B = 70, 200, 78, 60
    pw, ph = W - L - R, H - Tp - B
    xs = [p["budget"] for p in next(iter(curves.values()))]
    lx = lambda b: L + (math.log10(b) - math.log10(xs[0])) / (math.log10(xs[-1]) - math.log10(xs[0])) * pw  # noqa: E731
    ly = lambda v: Tp + ph - v * ph  # noqa: E731
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-labelledby="t d" font-family=\'{FONT}\'>',
         f'<title id="t">Correct solutions versus search budget</title>',
         f'<desc id="d">Share of held-out test tasks solved correctly within a given number of '
         f'candidate programs, per condition. Pooled over seeds.</desc>',
         f'<rect width="{W}" height="{H}" fill="{th["surface"]}"/>',
         f'<text x="{L}" y="30" font-size="17" font-weight="600" fill="{th["ink"]}">'
         f'Correct solutions on unseen tasks vs. search budget</text>',
         f'<text x="{L}" y="52" font-size="13" fill="{th["ink2"]}">Share of held-out test tasks '
         f'solved and generalising, within N candidate programs (pooled over seeds)</text>']
    for v in (0, 0.25, 0.5, 0.75, 1.0):
        y = ly(v)
        o.append(f'<line x1="{L}" x2="{L + pw}" y1="{y:.1f}" y2="{y:.1f}" stroke="{th["grid"]}" stroke-width="1"/>')
        o.append(f'<text x="{L - 10}" y="{y + 4:.1f}" font-size="12" text-anchor="end" '
                 f'fill="{th["ink2"]}" style="font-variant-numeric: tabular-nums">{int(v * 100)}%</text>')
    o.append(f'<line x1="{L}" x2="{L + pw}" y1="{ly(0):.1f}" y2="{ly(0):.1f}" stroke="{th["axis"]}" stroke-width="1"/>')
    for b in xs:
        x = lx(b)
        lab = f"{b // 1000}K" if b < 1_000_000 else f"{b // 1_000_000}M"
        o.append(f'<text x="{x:.1f}" y="{Tp + ph + 20}" font-size="12" text-anchor="middle" '
                 f'fill="{th["ink2"]}" style="font-variant-numeric: tabular-nums">{lab}</text>')
    o.append(f'<text x="{L + pw / 2}" y="{H - 14}" font-size="12" text-anchor="middle" '
             f'fill="{th["ink2"]}">Candidate programs evaluated per task (log scale)</text>')
    ends = []
    for i, (name, curve) in enumerate(curves.items()):
        col = th["series"][i]
        pts = " ".join(f"{lx(p['budget']):.1f},{ly(p['correct_rate']):.1f}" for p in curve)
        o.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2" '
                 f'stroke-linejoin="round" stroke-linecap="round"/>')
        for p in curve:
            o.append(f'<circle cx="{lx(p["budget"]):.1f}" cy="{ly(p["correct_rate"]):.1f}" r="4.5" '
                     f'fill="{col}" stroke="{th["surface"]}" stroke-width="2"><title>{_esc(LABEL[name])}: '
                     f'{p["correct_rate"] * 100:.1f}% within {p["budget"]:,} candidates</title></circle>')
        ends.append((ly(curve[-1]["correct_rate"]), name, curve[-1]["correct_rate"], col))
    # direct end labels, de-collided with leader lines when close
    ends.sort()
    placed = []
    for y, name, v, col in ends:
        ty = y
        if placed and ty - placed[-1] < 30:
            ty = placed[-1] + 30
        placed.append(ty)
        x0 = L + pw
        o.append(f'<line x1="{x0 + 6}" x2="{x0 + 16}" y1="{y:.1f}" y2="{ty:.1f}" stroke="{th["axis"]}" stroke-width="1"/>')
        o.append(f'<circle cx="{x0 + 22}" cy="{ty:.1f}" r="4" fill="{col}"/>')
        o.append(f'<text x="{x0 + 32}" y="{ty - 2:.1f}" font-size="12" fill="{th["ink"]}">'
                 f'{_esc(LABEL[name].split(" (")[0])}</text>')
        o.append(f'<text x="{x0 + 32}" y="{ty + 13:.1f}" font-size="12" fill="{th["ink2"]}" '
                 f'style="font-variant-numeric: tabular-nums">{v * 100:.1f}%</text>')
    # legend (identity never by colour alone)
    lgx = L
    for i, name in enumerate(curves):
        col = th["series"][i]
        o.append(f'<line x1="{lgx}" x2="{lgx + 18}" y1="66" y2="66" stroke="{col}" stroke-width="2"/>')
        o.append(f'<circle cx="{lgx + 9}" cy="66" r="4" fill="{col}" stroke="{th["surface"]}" stroke-width="2"/>')
        txt = LABEL[name]
        o.append(f'<text x="{lgx + 24}" y="70" font-size="12" fill="{th["ink2"]}">{_esc(txt)}</text>')
        lgx += 34 + 6.3 * len(txt)
    o.append("</svg>")
    return "\n".join(o)


def fig_effort(values, mode):
    """Horizontal bars: candidate programs evaluated per correct solution."""
    th = THEME[mode]
    rows = [(LABEL[k], v) for k, v in values if v]
    W = 760
    L, R, Tp = 250, 90, 70
    bar, gap = 20, 18
    H = Tp + len(rows) * (bar + gap) + 30
    vmax = max(v for _, v in rows)
    sx = lambda v: (v / vmax) * (W - L - R)  # noqa: E731
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-labelledby="t2 d2" font-family=\'{FONT}\'>',
         '<title id="t2">Search effort per correct solution</title>',
         '<desc id="d2">Candidate programs evaluated per correct, generalising test solution, '
         'by condition. Lower is better. Pooled over seeds.</desc>',
         f'<rect width="{W}" height="{H}" fill="{th["surface"]}"/>',
         f'<text x="20" y="30" font-size="17" font-weight="600" fill="{th["ink"]}">'
         'Search effort per correct solution (lower is better)</text>',
         f'<text x="20" y="52" font-size="13" fill="{th["ink2"]}">Candidate programs evaluated on '
         'held-out tasks ÷ tasks solved correctly, pooled over seeds</text>']
    col = th["series"][0]
    for i, (name, v) in enumerate(rows):
        y = Tp + i * (bar + gap)
        w = max(sx(v), 6)
        o.append(f'<text x="{L - 12}" y="{y + bar / 2 + 4:.1f}" font-size="13" text-anchor="end" '
                 f'fill="{th["ink"]}">{_esc(name)}</text>')
        o.append(f'<path d="M{L},{y} h{w - 4:.1f} a4,4 0 0 1 4,4 v{bar - 8} a4,4 0 0 1 -4,4 '
                 f'h-{w - 4:.1f} z" fill="{col}"><title>{_esc(name)}: {v:,.0f} candidates per '
                 f'correct solution</title></path>')
        o.append(f'<text x="{L + w + 8:.1f}" y="{y + bar / 2 + 4:.1f}" font-size="12" '
                 f'fill="{th["ink"]}" style="font-variant-numeric: tabular-nums">{v / 1000:,.1f}K</text>')
    o.append(f'<line x1="{L}" x2="{L}" y1="{Tp - 6}" y2="{H - 30}" stroke="{th["axis"]}" stroke-width="1"/>')
    o.append("</svg>")
    return "\n".join(o)


# ----------------------------------------------------------------- report
def pct(x):
    return "—" if x is None else f"{100 * x:.1f}%"


def num(x, k=0):
    if x is None:
        return "—"
    return f"{x:,.{k}f}"


def main():
    runs, oe, mem = load()
    summary = {"cumulative": {}, "paired": {}, "transfer": {}, "control": {}, "fewshot": {},
               "learning_cost": {}, "profiles": {}}
    for cond in ORDER:
        if ("cumulative", cond) in runs:
            summary["cumulative"][cond] = pooled(runs[("cumulative", cond)])
    for cond in ORDER[1:]:
        if ("cumulative", cond) in runs and ("cumulative", "baseline") in runs:
            summary["paired"][f"{cond}_vs_baseline"] = paired(runs[("cumulative", "baseline")],
                                                              runs[("cumulative", cond)])
    if ("cumulative", "atlas_full") in runs and ("cumulative", "memory_only") in runs:
        summary["paired"]["atlas_full_vs_memory_only"] = paired(
            runs[("cumulative", "memory_only")], runs[("cumulative", "atlas_full")])
    for other in ("atlas_ungated", "atlas_single_task"):
        if ("cumulative", "atlas_full") in runs and ("cumulative", other) in runs:
            summary["paired"][f"atlas_full_vs_{other}"] = paired(
                runs[("cumulative", other)], runs[("cumulative", "atlas_full")])
    # Structured distribution restricted to the seed of the single-seed experiments,
    # as the reference for the control (H6) and few-shot (H9) comparisons.
    ref_seed = None
    for exp in ("control", "fewshot", "transfer"):
        if (exp, "atlas_full") in runs:
            ref_seed = runs[(exp, "atlas_full")][0]["seed"]
            break
    if ref_seed is not None and ("cumulative", "atlas_full") in runs:
        sel = lambda c: [r for r in runs.get(("cumulative", c), []) if r["seed"] == ref_seed]  # noqa: E731
        if sel("baseline") and sel("atlas_full"):
            summary["structured_reference"] = {
                "seed": ref_seed,
                "baseline": pooled(sel("baseline")), "atlas_full": pooled(sel("atlas_full")),
                "paired": paired(sel("baseline"), sel("atlas_full"))}
    for exp in ("transfer", "control", "fewshot"):
        for cond in ("baseline", "atlas_full"):
            if (exp, cond) in runs:
                summary[exp][cond] = pooled(runs[(exp, cond)])
        if (exp, "baseline") in runs and (exp, "atlas_full") in runs:
            summary[exp]["paired"] = paired(runs[(exp, "baseline")], runs[(exp, "atlas_full")])
            a = {(run["seed"], r["task"]): r for run in runs[(exp, "baseline")] for r in run["test_records"]}
            b = {(run["seed"], r["task"]): r for run in runs[(exp, "atlas_full")] for r in run["test_records"]}
            summary[exp]["effort_factor_by_domain"] = {
                d: _median_ratio(a, b, [k for k in a if k in b and a[k]["domain"] == d
                                        and a[k]["correct"] and b[k]["correct"]])
                for d in sorted({r["domain"] for r in a.values()})}
    if oe:
        summary["ablation_oe"] = oe
    if mem:
        summary["memory"] = mem
    cum = summary["cumulative"]
    def _break_even(overhead, saving):
        if saving <= 0:
            return None                      # never repaid
        return 0 if overhead <= 0 else round(overhead / saving)

    if "baseline" in cum:
        b = cum["baseline"]
        for cond, c in cum.items():
            n = max(1, c["tasks"])
            # Candidates: deterministic, hardware-independent (primary).
            ov_c = c["train_candidates"] + c["consolidation_candidates"] - b["train_candidates"]
            sv_c = (b["test_candidates"] - c["test_candidates"]) / n
            # CPU-seconds: noisy on this machine (secondary).
            ov_t = c["train_cpu_s"] + c["consolidation_cpu_s"] - b["train_cpu_s"]
            sv_t = (b["test_cpu_s"] - c["test_cpu_s"]) / n
            summary["learning_cost"][cond] = {
                "train_candidates": c["train_candidates"],
                "consolidation_candidates": c["consolidation_candidates"],
                "test_candidates": c["test_candidates"],
                "total_candidates": (c["train_candidates"] + c["consolidation_candidates"]
                                     + c["test_candidates"]),
                "learning_overhead_candidates": ov_c,
                "test_saving_candidates_per_task": round(sv_c, 1),
                "break_even_tasks_candidates": _break_even(ov_c, sv_c),
                "train_cpu_s": c["train_cpu_s"], "consolidation_cpu_s": c["consolidation_cpu_s"],
                "test_cpu_s": c["test_cpu_s"],
                "total_cpu_s": round(c["train_cpu_s"] + c["consolidation_cpu_s"] + c["test_cpu_s"], 2),
                "learning_overhead_cpu_s": round(ov_t, 2),
                "test_saving_cpu_s_per_task": round(sv_t, 4),
                "break_even_tasks_cpu": _break_even(ov_t, sv_t),
            }
    sweep_seed = None
    for (exp, cond), rs in runs.items():
        if exp.startswith("profile-"):
            prof = exp[len("profile-"):]
            summary["profiles"].setdefault(prof, {})[cond] = pooled(rs)
            sweep_seed = rs[0]["seed"]
    if summary["profiles"] and sweep_seed is not None:
        for cond in ("baseline", "atlas_full"):
            ref = [r for r in runs.get(("cumulative", cond), []) if r["seed"] == sweep_seed]
            if ref:
                summary["profiles"].setdefault("reference-12gb", {})[cond] = pooled(ref)
    abst = {}
    for exp in ("cumulative", "transfer"):
        if (exp, "atlas_full") in runs:
            abst[exp] = {run["seed"]: run["abstractions"] for run in runs[(exp, "atlas_full")]}
    summary["abstractions"] = abst
    env = next(iter(runs.values()))[0]["environment"] if runs else {}
    summary["environment"] = env
    (OUT / "SUMMARY.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")

    cum = summary["cumulative"]
    if cum:
        ASSETS.mkdir(parents=True, exist_ok=True)
        curves = {k: cum[k]["anytime"] for k in ("baseline", "memory_only", "atlas_full") if k in cum}
        for mode in ("light", "dark"):
            (ASSETS / f"fig-anytime-{mode}.svg").write_text(fig_anytime(curves, mode), encoding="utf-8")
            (ASSETS / f"fig-effort-{mode}.svg").write_text(
                fig_effort([(k, cum[k]["candidates_per_correct"]) for k in ORDER if k in cum], mode),
                encoding="utf-8")
    (OUT / "REPORT.md").write_text(render(summary), encoding="utf-8")
    print("wrote", OUT / "REPORT.md")


def render(s) -> str:
    cum = s["cumulative"]
    env = s.get("environment", {})
    L = ["# Experimental results — Atlas Genesis v0.1", "",
         "> Generated by `benchmarks/make_report.py` from `experiments/results/raw/*.json`. "
         "Do not edit by hand — re-run the benchmarks and regenerate.", "",
         f"Machine: {env.get('processor')} · {env.get('logical_cpus')} logical CPUs · "
         f"{env.get('platform')} · Python {env.get('python')}. No GPU. "
         "Resource profile `reference-12gb` (cumulative candidate budgets 5K → 60K → 700K per task). "
         "Six jobs ran in parallel on a hybrid-core (performance + efficiency cores) laptop CPU, so "
         "CPU-seconds depend on which core a job landed on: identical, deterministic jobs were "
         "observed to differ by more than 50 % in CPU time between runs. *Candidates evaluated* "
         "is deterministic and hardware-independent and is the primary effort measure.", ""]
    if cum:
        seeds = cum[next(iter(cum))]["seeds"]
        L += ["## 1. Cumulative learning (main experiment)", "",
              f"Curriculum: 3 rounds × 40 training tasks (10 per domain: integer lists, strings, "
              f"integers, grids), 24 validation tasks for the evolution gate, 40 **unseen** test "
              f"tasks per seed (2–3 composed stages). Seeds: {', '.join(map(str, seeds))} → "
              f"{cum[next(iter(cum))]['tasks']} test tasks per condition. "
              "A test task counts as *correct* only if the program also reproduces the 5 hidden "
              "examples it never saw.", "",
              "| Condition | Correct on unseen tasks | per seed | Solve rate | Candidates per correct | "
              "CPU-s per correct | CEI_cpu (correct/CPU-s) | CEI_search (correct/M cand.) | Anytime AUC | "
              "Retention (min) | Abstractions promoted / rejected (per run) |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for k in ORDER:
            if k not in cum:
                continue
            c = cum[k]
            L.append(f"| {LABEL[k]} | **{pct(c['generalization_rate'])}** | "
                     f"{' / '.join(pct(x) for x in c['generalization_by_seed'])} | "
                     f"{pct(c['solve_rate'])} | {num(c['candidates_per_correct'])} | "
                     f"{num(c['cpu_seconds_per_correct'], 3)} | {num(c['CEI_cpu'], 2)} | "
                     f"{num(c['CEI_search'], 1)} | {c['anytime_auc']:.3f} | "
                     f"{pct(c['retention_min'])} | {c['promoted_per_run']} / {c['rejected_per_run']} |")
        L += ["", "<picture><source media=\"(prefers-color-scheme: dark)\" "
              "srcset=\"../../docs/assets/fig-anytime-dark.svg\">"
              "<img alt=\"Correct solutions on unseen tasks versus search budget\" "
              "src=\"../../docs/assets/fig-anytime-light.svg\"></picture>", "",
              "Table view of the figure (share of test tasks solved correctly within N candidates):", "",
              "| Budget | " + " | ".join(LABEL[k] for k in ("baseline", "memory_only", "atlas_full") if k in cum) + " |",
              "|---|" + "---|" * len([k for k in ("baseline", "memory_only", "atlas_full") if k in cum])]
        grid = [p["budget"] for p in cum["baseline"]["anytime"]] if "baseline" in cum else []
        for i, b in enumerate(grid):
            L.append(f"| {b:,} | " + " | ".join(pct(cum[k]["anytime"][i]["correct_rate"])
                                                for k in ("baseline", "memory_only", "atlas_full")
                                                if k in cum) + " |")
        L += ["", "<picture><source media=\"(prefers-color-scheme: dark)\" "
              "srcset=\"../../docs/assets/fig-effort-dark.svg\">"
              "<img alt=\"Search effort per correct solution by condition\" "
              "src=\"../../docs/assets/fig-effort-light.svg\"></picture>", ""]
        L += ["### Paired statistics (same tasks, same seeds; 95% bootstrap intervals)", "",
              "| Comparison | Tasks | Δ correct (pp) [95% CI] | Solved only by B / only by A | "
              "Tasks correct in both | Δ log10(candidates) [95% CI] | Median effort factor (A÷B) |",
              "|---|---|---|---|---|---|---|"]
        for name, p in s["paired"].items():
            dg, dl = p["delta_generalization"], p["delta_log10_candidates_both_correct"]
            ci = dg["ci95"] or [None, None]
            cl = dl["ci95"] or [None, None]
            b_name, a_name = name.split("_vs_")
            L.append(f"| B = {LABEL.get(b_name, b_name)} vs A = {LABEL.get(a_name, a_name)} | "
                     f"{p['n_tasks']} | {num(100 * dg['mean'], 1)} [{num(100 * ci[0], 1)}, "
                     f"{num(100 * ci[1], 1)}] | {p['solved_only_by_b']} / {p['solved_only_by_a']} | "
                     f"{p['n_both_correct']} | {num(dl['mean'], 3)} [{num(cl[0], 3)}, {num(cl[1], 3)}] | "
                     f"{num(p['effort_factor_median'], 2)}× |")
        L += ["", "Δ log10 < 0 means B needed fewer candidates; the median effort factor is A's candidates ÷ B's on "
              "the median task (> 1 means B was cheaper). A mean far from the median means the saving is "
              "concentrated in a minority of tasks.", "",
              "**Search effort only.** Reuse answers skip the ambiguity check (≥ 2,000 extra candidates) that "
              "search answers pay, so part of any difference involving reuse is not due to the library. "
              "Restricted to tasks that *both* conditions answered correctly *by search*:", "",
              "| Comparison | Tasks (both correct, both by search) | Δ log10(candidates) [95% CI] | "
              "Median effort factor (A÷B) |", "|---|---|---|---|"]
        for name, p in s["paired"].items():
            dl = p.get("delta_log10_candidates_both_search") or {"mean": None, "ci95": None}
            cl = dl["ci95"] or [None, None]
            b_name, a_name = name.split("_vs_")
            L.append(f"| B = {LABEL.get(b_name, b_name)} vs A = {LABEL.get(a_name, a_name)} | "
                     f"{p.get('n_both_correct_search', '—')} | {num(dl['mean'], 3)} "
                     f"[{num(cl[0], 3)}, {num(cl[1], 3)}] | {num(p.get('effort_factor_median_both_search'), 2)}× |")
        L += ["", "### By domain (pooled over seeds)", "",
              "| Domain | Baseline correct | Atlas correct | Baseline candidates | Atlas candidates |",
              "|---|---|---|---|---|"]
        if "baseline" in cum and "atlas_full" in cum:
            for d, v in cum["baseline"]["by_domain"].items():
                a = cum["atlas_full"]["by_domain"][d]
                L.append(f"| {d} | {pct(v['generalization_rate'])} | {pct(a['generalization_rate'])} | "
                         f"{num(v['candidates_total'])} | {num(a['candidates_total'])} |")
        L += ["", "### Training dynamics (summed over seeds)", "",
              "| Condition | Round 1 candidates | Round 2 | Round 3 | Round 1 correct | Round 2 | Round 3 | "
              "Previously failed tasks solved on revisit |", "|---|---|---|---|---|---|---|---|"]
        for k in ORDER:
            if k in cum:
                c = cum[k]
                L.append(f"| {LABEL[k]} | " + " | ".join(num(x) for x in c["train_candidates_by_round"])
                         + " | " + " | ".join(pct(x) for x in c["train_generalization_by_round"])
                         + f" | {c['revisited_solved']} |")
        L += ["", "### Metacognition: calibration of confidence on unseen tasks", "",
              "Lower is better. *Prior* = the documented hand-set weights before any feedback; "
              "*learned* = after online updates from teacher feedback on training tasks only.", "",
              "| Condition | Brier (prior) | Brier (learned) | ECE (prior) | ECE (learned) | Precision when it answers |",
              "|---|---|---|---|---|---|"]
        for k in ORDER:
            if k in cum:
                c = cum[k]
                L.append(f"| {LABEL[k]} | {num(c['brier_prior'], 4)} | {num(c['brier'], 4)} | "
                         f"{num(c['calibration_error_prior'], 4)} | {num(c['calibration_error'], 4)} | "
                         f"{pct(c['precision'])} |")
        L += ["", "### Resources", "",
              "| Condition | Total CPU-s (test) | Total candidates (test) | Peak RAM per job (MB) | "
              "Memory DB size (KB) | External tokens | Cost |", "|---|---|---|---|---|---|---|"]
        for k in ORDER:
            if k in cum:
                c = cum[k]
                L.append(f"| {LABEL[k]} | {num(c['cpu_seconds_total'], 1)} | {num(c['candidates_total'])} | "
                         f"{num(c['peak_memory_mb_max'], 0)} | {num(c['storage_bytes_max'] / 1024, 0)} | 0 | $0 |")
        L += ["", "### How the answers were found (test phase)", "",
              "Correct ÷ answered, per strategy. *Recall* needs an identical set of examples, so it is not "
              "expected to fire on unseen test tasks; *reuse* applies a stored procedure of the same type "
              "that fits the visible examples — by default without searching for competing hypotheses "
              "(`verify_reuse=False`), so its precision is the measured cost of that shortcut.", "",
              "| Condition | Search | Reuse | Recall |", "|---|---|---|---|"]
        for k in ORDER:
            if k in cum:
                bs = cum[k]["by_strategy"]
                cell = lambda st: (f"{bs[st]['correct']} / {bs[st]['solved']}" if st in bs else "—")  # noqa: E731
                L.append(f"| {LABEL[k]} | {cell('search')} | {cell('reuse')} | {cell('recall')} |")
        L += ["", "### Reuse of what was learned", "",
              "| Condition | Correct test solutions that use ≥ 1 abstraction | Active abstractions at the end (per seed) | Stored training solutions using each active abstraction (per seed) |",
              "|---|---|---|---|"]
        for k in ORDER:
            if k in cum:
                c = cum[k]
                L.append(f"| {LABEL[k]} | {pct(c['correct_using_abstractions'])} | "
                         f"{c['active_abstractions_by_seed']} | {c['abstraction_uses_by_seed']} |")
        lc = s.get("learning_cost", {})
        if lc:
            L += ["", "### Full cost of learning (summed over seeds)", "",
                  "Learning is not free. *Consolidation & gate* counts the candidates evaluated by "
                  "the gate's sandboxed re-solving of the validation tasks for every proposal "
                  "(cache misses only) and by the revisiting of failed tasks; its CPU column also "
                  "includes proposal generation. *Learning overhead* is training plus consolidation "
                  "minus the baseline's effort on the same training tasks (negative = learning made "
                  "training cheaper by more than consolidation cost). *Break-even* is the number of "
                  "further tasks from the same distribution after which the overhead is repaid, if "
                  "the measured per-task test saving persists (0 = repaid immediately; — = never, "
                  "because there is no saving).", "",
                  "Candidates evaluated (deterministic, hardware-independent):", "",
                  "| Condition | Training (solving) | Consolidation & gate | Test | Total | "
                  "Learning overhead vs. baseline | Test saving per task | Break-even (tasks) |",
                  "|---|---|---|---|---|---|---|---|"]
            for k in ORDER:
                if k in lc:
                    c = lc[k]
                    L.append(f"| {LABEL[k]} | {num(c['train_candidates'])} | "
                             f"{num(c['consolidation_candidates'])} | {num(c['test_candidates'])} | "
                             f"{num(c['total_candidates'])} | {num(c['learning_overhead_candidates'])} | "
                             f"{num(c['test_saving_candidates_per_task'])} | "
                             f"{num(c['break_even_tasks_candidates'])} |")
            L += ["", "CPU-seconds (noisy on this machine — see the note at the top):", "",
                  "| Condition | Training (solving) | Consolidation & gate | Test | Total | "
                  "Learning overhead vs. baseline | Test saving per task | Break-even (tasks) |",
                  "|---|---|---|---|---|---|---|---|"]
            for k in ORDER:
                if k in lc:
                    c = lc[k]
                    L.append(f"| {LABEL[k]} | {num(c['train_cpu_s'], 1)} | {num(c['consolidation_cpu_s'], 1)} | "
                             f"{num(c['test_cpu_s'], 1)} | {num(c['total_cpu_s'], 1)} | "
                             f"{num(c['learning_overhead_cpu_s'], 1)} | "
                             f"{num(c['test_saving_cpu_s_per_task'], 3)} | {num(c['break_even_tasks_cpu'])} |")
        if "atlas_full" in cum:
            L += ["", "### Evolution gate decisions (Atlas full)", "",
                  "Every proposal is evaluated against the current library on the validation tasks; "
                  "it is promoted only with no regression and a measurable benefit "
                  "(see `atlas_genesis/evolution/gate.py`).", "",
                  "| Seed | Round | Promoted | Rejected (reason) |", "|---|---|---|---|"]
            for g in cum["atlas_full"]["gate_decisions"]:
                prom = "<br>".join(f"`{b}`" for b in g["promoted"]) or "—"
                rej = "<br>".join(f"`{b}` ({_esc(r or '')})" for b, r in g["rejected"]) or "—"
                L.append(f"| {g['seed']} | {g['round']} | {prom} | {rej} |")
            notes = []
            for k in ("atlas_ungated", "atlas_single_task"):
                if k in cum:
                    same = cum[k]["library_versions"] == cum["atlas_full"]["library_versions"]
                    notes.append(f"- {LABEL[k]}: libraries "
                                 + ("**identical** to Atlas full in every round and seed — the "
                                    "ablation changed nothing in this setting."
                                    if same else "differ from Atlas full.")
                                 + f" Minimum retention by round: "
                                 + ", ".join(pct(x) for x in cum[k]["retention_by_round"]) + ".")
            if notes:
                L += ["", "Ablation checks:", ""] + notes
    if s.get("abstractions", {}).get("cumulative"):
        L += ["", "### Abstractions discovered and promoted (Atlas full)", "",
              "Use counts are stored training solutions (training tasks solved after the promotion, "
              "including revisits) that call the abstraction; test solutions are never stored. An "
              "abstraction promoted in round 3 has no later training in which to be used.", ""]
        for seed, items in s["abstractions"]["cumulative"].items():
            L.append(f"Seed {seed}:")
            L.append("")
            for a in items:
                flag = " *(archived)*" if a["archived"] else ""
                L.append(f"- `{a['name']}` = `{a['body']}` :: `{a['signature']}` — used in "
                         f"{a['uses']} stored training solution(s){flag}")
            L.append("")
    for exp, title, text in (
            ("transfer", "## 2. Cross-domain transfer",
             "Trained **only on integer lists** (3 rounds × 20 tasks; gate validated on list tasks "
             "only). Tested on strings, grids and integers, which it never practised."),
            ("control", "## 3. Control: tasks without latent structure",
             "Same protocol, but tasks are compositions of primitive stages drawn uniformly — no "
             "recurring multi-step motifs. This tests whether gains depend on reusable structure."),
            ("fewshot", "## 4. Few-shot: 3 visible examples instead of 5",
             "Same protocol with only 3 examples per task (hidden checks unchanged).")):
        e = s.get(exp, {})
        if "baseline" not in e or "atlas_full" not in e:
            continue
        L += ["", title, "", text, "",
              "| Condition | Correct on unseen tasks | Solve rate | Precision | Candidates per correct | "
              "CPU-s per correct | Anytime AUC | Correct solutions using an abstraction |",
              "|---|---|---|---|---|---|---|---|"]
        for k in ("baseline", "atlas_full"):
            c = e[k]
            L.append(f"| {LABEL[k]} | **{pct(c['generalization_rate'])}** | {pct(c['solve_rate'])} | "
                     f"{pct(c['precision'])} | {num(c['candidates_per_correct'])} | "
                     f"{num(c['cpu_seconds_per_correct'], 3)} | {c['anytime_auc']:.3f} | "
                     f"{pct(c['correct_using_abstractions'])} |")
        ref = s.get("structured_reference")
        if ref and exp in ("control", "fewshot"):
            rp = ref["paired"]
            L += ["", f"Reference — main experiment, same seed ({ref['seed']}), structured "
                  f"distribution, 5 examples: baseline {pct(ref['baseline']['generalization_rate'])}, "
                  f"Atlas {pct(ref['atlas_full']['generalization_rate'])}; precision "
                  f"{pct(ref['baseline']['precision'])} / {pct(ref['atlas_full']['precision'])}; "
                  f"Δ correct {num(100 * rp['delta_generalization']['mean'], 1)} pp; Δ log10 candidates "
                  f"{num(rp['delta_log10_candidates_both_correct']['mean'], 3)}; median effort factor "
                  f"{num(rp['effort_factor_median'], 2)}×."]
        p = e.get("paired")
        if p:
            dg, dl = p["delta_generalization"], p["delta_log10_candidates_both_correct"]
            L += ["", f"Paired over {p['n_tasks']} tasks: Δ correct = {num(100 * dg['mean'], 1)} pp "
                  f"(95% CI {num(100 * (dg['ci95'] or [0, 0])[0], 1)} to {num(100 * (dg['ci95'] or [0, 0])[1], 1)}); "
                  f"solved only by Atlas {p['solved_only_by_b']}, only by baseline {p['solved_only_by_a']}; "
                  f"on the {p['n_both_correct']} tasks both solve correctly, Δ log10(candidates) = "
                  f"{num(dl['mean'], 3)} (95% CI {num((dl['ci95'] or [None, None])[0], 3)} to "
                  f"{num((dl['ci95'] or [None, None])[1], 3)}; negative = Atlas cheaper) and the median "
                  f"effort factor is {num(p['effort_factor_median'], 2)}× (> 1 = Atlas cheaper)."]
        if exp == "transfer":
            L += ["", "| Test domain | Baseline correct | Atlas correct | Baseline candidates | "
                  "Atlas candidates | Median effort factor (tasks both correct) |",
                  "|---|---|---|---|---|---|"]
            for d, v in e["baseline"]["by_domain"].items():
                a = e["atlas_full"]["by_domain"][d]
                L.append(f"| {d} | {pct(v['generalization_rate'])} | {pct(a['generalization_rate'])} | "
                         f"{num(v['candidates_total'])} | {num(a['candidates_total'])} | "
                         f"{num(e.get('effort_factor_by_domain', {}).get(d), 2)}× |")
            tr = s.get("abstractions", {}).get("transfer", {})
            for seed, items in tr.items():
                L += ["", "Abstractions learned from lists only (uses = stored training solutions "
                      "that call them; none was used by a correct test solution, see the table above):", ""]
                for a in items:
                    L.append(f"- `{a['body']}` :: `{a['signature']}` — used {a['uses']}×")
    oe = s.get("ablation_oe")
    if oe:
        L += ["", "## 5. Component ablation: observational equivalence in search", "",
              f"Same 13 tasks, same budget ({oe['budget']:,} candidates), OE on vs. off.", "",
              "| Task | OE: solved | OE: candidates | OE: bank entries | No OE: solved | No OE: candidates | No OE: bank entries |",
              "|---|---|---|---|---|---|---|"]
        for r in oe["rows"]:
            a, b = r["oe"], r["no_oe"]
            L.append(f"| {r['task']} | {a['solved']} | {num(a['candidates'])} | {num(a['bank_entries'])} | "
                     f"{b['solved']} | {num(b['candidates'])} | {num(b['bank_entries'])} |")
    prof = s.get("profiles", {})
    if prof:
        from atlas_genesis.compute.profiles import PROFILES
        L += ["", "## 6. Resource profiles (2 GB → 16 GB)", "",
              "The main suite (one seed) under every resource profile. Budgets per task are the "
              "profile's cumulative candidate tiers; the reference row is the same seed of the "
              "cumulative experiment.", "",
              "| Profile | RAM | Max candidates per task | Condition | Correct on unseen tasks | "
              "Candidates per correct | CPU-s per correct | Peak RAM per job (MB) | "
              "Total candidates (train + consolidation + test) |",
              "|---|---|---|---|---|---|---|---|---|"]
        for name in sorted(prof, key=lambda n: PROFILES[n].ram_gb):
            pr = PROFILES[name]
            for k in ("baseline", "atlas_full"):
                if k not in prof[name]:
                    continue
                c = prof[name][k]
                total = c["train_candidates"] + c["consolidation_candidates"] + c["test_candidates"]
                L.append(f"| `{name}` | {pr.ram_gb:g} GB | {pr.tiers[-1]:,} | {LABEL[k]} | "
                         f"**{pct(c['generalization_rate'])}** | {num(c['candidates_per_correct'])} | "
                         f"{num(c['cpu_seconds_per_correct'], 3)} | {num(c['peak_memory_mb_max'], 0)} | "
                         f"{num(total)} |")
    mem = s.get("memory")
    if mem:
        L += ["", "## 7. Memory cost of the search", "",
              f"Measured with `tracemalloc` (Python {mem['python']}, {mem['system']} "
              f"{mem['machine']}): traced memory of the enumerator's value bank against the number "
              "of bank entries, on tasks with no solution inside the budget.", "",
              "| Domain | Bytes per bank entry | Bank entries per candidate (OE) | Candidates | Entries |",
              "|---|---|---|---|---|"]
        for d in mem["domains"]:
            last = d["points"][-1]
            L.append(f"| {d['domain']} | {num(d['bytes_per_entry'])} | {d['entries_per_candidate']:.3f} | "
                     f"{num(last['candidates'])} | {num(last['entries'])} |")
        L += ["", "Worst-case bank memory of one solve per profile (the bank never holds more "
              "entries than candidates evaluated plus level-1 entries; `max_entries` is an "
              "additional hard cap):", "",
              "| Profile | RAM | Worst case per solve (MiB) | % of RAM | Hard cap (MiB) | % of RAM |",
              "|---|---|---|---|---|---|"]
        for p in mem["profiles"]:
            L.append(f"| `{p['profile']}` | {p['ram_gb']:g} GB | {num(p['worst_case_bank_mib_per_solve'], 1)} | "
                     f"{p['worst_case_bank_pct_ram']:.1f}% | {num(p['hard_cap_bank_mib'], 1)} | "
                     f"{p['hard_cap_pct_ram']:.1f}% |")
    L += ["", "## How to reproduce", "", "```bash",
          "python benchmarks/run_benchmarks.py --experiment all --seeds 7 11 23 --workers 6",
          "python benchmarks/ablation_oe.py", "python benchmarks/measure_memory.py",
          "python benchmarks/make_report.py", "```", ""]
    return "\n".join(L)


if __name__ == "__main__":
    main()
