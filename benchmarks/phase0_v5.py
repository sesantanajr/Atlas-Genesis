"""Phase 0 experiments of the v5.0 programme: hypotheses H11-H18.

    python benchmarks/phase0_v5.py                    # every section, then the report
    python benchmarks/phase0_v5.py --only concepts    # one section (see SECTIONS)
    python benchmarks/phase0_v5.py --report           # rebuild REPORT.md from raw/
    python benchmarks/phase0_v5.py --quick            # smoke test: tiny sizes, own folder

The hypotheses, thresholds and falsification rules were fixed before this
script first ran: research/v5-phase0/hypotheses.md. Raw results go to
experiments/phase0-v5/raw/ and the report to experiments/phase0-v5/REPORT.md.
The decision labels in the report are computed in code (``decide_*``) by the
rules of that document, never written by hand.

Oracles that answer the concept learner's questions are reference functions
written here; they stand in for a user. Reference ACR programs are used only
to check that a concept is expressible; they are never shown to the learner.

Sections run in this order. The parallel ones (concepts, skills) run first,
so that the latency measurements later run on a quiet machine:

    concepts   H11, H12  concept formation vs baselines; query strategies
    skills     H17       concept -> library operator -> new tasks
    hdc        H13, H14  hypervector similarity, cost, typo lookup
    compiler   H15       controlled compiler on the sentence set
    reasoner   H16       deduction at 1k-20k facts; local contradictions
    resources  H18       idle and peak memory, skill dispatch (fresh processes)
    slice      -         the vertical slice, recorded as a transcript
    refine     -         exploratory, added after the first run: H17 with the
                         refine-by-counterexample cycle (not pre-registered)
"""
from __future__ import annotations

import argparse
import difflib
import json
import math
import pathlib
import random
import re
import statistics
import subprocess
import sys
import time
from multiprocessing import Pool

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from atlas_genesis.cir.model import Atom, Rule  # noqa: E402
from atlas_genesis.cir.reasoner import KnowledgeBase  # noqa: E402
from atlas_genesis.cir.semantic import SemanticCompiler  # noqa: E402
from atlas_genesis.cir.session import CIRSession  # noqa: E402
from atlas_genesis.compute.meter import current_rss_mb, environment, peak_rss_mb  # noqa: E402
from atlas_genesis.concepts.formation import VALIDATED, ConceptLearner  # noqa: E402
from atlas_genesis.core.atlas import AtlasConfig, AtlasGenesis  # noqa: E402
from atlas_genesis.core.task import Task  # noqa: E402
from atlas_genesis.reasoning.engine import generalizes  # noqa: E402
from atlas_genesis.representation.expr import parse_sexpr, to_sexpr  # noqa: E402
from atlas_genesis.representation.hdc import (HDSpace, NearestNeighbour,  # noqa: E402
                                              PrototypeClassifier)
from atlas_genesis.representation.interpreter import compile_program  # noqa: E402
from atlas_genesis.validation.cei import bootstrap_diff  # noqa: E402

OUT = ROOT / "experiments" / "phase0-v5"
SENTENCES = ROOT / "benchmarks" / "data" / "phase0_v5_sentences.json"
SECTIONS = ("concepts", "skills", "hdc", "compiler", "reasoner", "resources", "slice", "refine")
PROFILE = "small-4gb"
SEEDS = (7, 11, 23)
KS = (2, 4, 8)
DIM = 10_000


def raw_dir(quick: bool) -> pathlib.Path:
    return OUT / ("quick" if quick else "raw")


# =================================================================== helpers
def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def pct(xs, p: float):
    """Percentile with linear interpolation (p in 0..100)."""
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * p / 100.0
    f, c = math.floor(k), math.ceil(k)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def ms(seconds_list):
    return [1000.0 * s for s in seconds_list]


def latency(seconds_list) -> dict:
    xs = ms(seconds_list)
    return {"n": len(xs), "p50_ms": round(pct(xs, 50), 4), "p95_ms": round(pct(xs, 95), 4),
            "max_ms": round(max(xs), 4)}


def dump(path: pathlib.Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False, default=str),
                    encoding="utf-8")


def load(path: pathlib.Path):
    return json.loads(path.read_text(encoding="utf-8"))


def new_atlas() -> AtlasGenesis:
    return AtlasGenesis(":memory:", AtlasConfig(profile=PROFILE))


# ============================================================ concept suite
ALPHA = "abcAB12"
INT_DOMAIN = range(2, 2001)


def rand_str(rng: random.Random) -> str:
    return "".join(rng.choice(ALPHA) for _ in range(rng.randint(2, 7)))


def rand_list(rng: random.Random) -> tuple:
    return tuple(rng.randint(0, 9) for _ in range(rng.randint(1, 6)))


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    return all(n % d for d in range(2, math.isqrt(n) + 1))


def digit_sum(n: int) -> int:
    return sum(int(d) for d in str(n))


# name, domain, reference function, reference ACR program (None: none known).
# Fixed before the first run (research/v5-phase0/hypotheses.md section 3).
CONCEPTS = [
    ("palindrome", "str", lambda s: s == s[::-1], "(eq x0 (reverse x0))"),
    ("starts_upper", "str", lambda s: s[0].isupper(), "(is_upper (head x0))"),
    ("ends_digit", "str", lambda s: s[-1].isdigit(), "(is_digit (last x0))"),
    ("all_letters", "str", lambda s: all(c.isalpha() for c in s),
     "(eq (count &is_alpha x0) (length x0))"),
    ("has_digit", "str", lambda s: any(c.isdigit() for c in s), "(is_pos (count &is_digit x0))"),
    ("no_repeats", "str", lambda s: len(set(s)) == len(s),
     "(eq (length (unique x0)) (length x0))"),
    ("even_length", "str", lambda s: len(s) % 2 == 0, "(is_even (length x0))"),
    ("longer_than_3", "str", lambda s: len(s) > 3, "(gt (length x0) 3)"),
    ("same_ends", "str", lambda s: s[0] == s[-1], "(eq (head x0) (last x0))"),
    ("sorted_chars", "str", lambda s: list(s) == sorted(s), "(eq x0 (sort x0))"),
    ("sorted_list", "list", lambda v: list(v) == sorted(v), "(eq x0 (sort x0))"),
    ("even_sum", "list", lambda v: sum(v) % 2 == 0, "(is_even (sum x0))"),
    ("all_even", "list", lambda v: all(x % 2 == 0 for x in v),
     "(eq (count &is_even x0) (length x0))"),
    ("has_zero", "list", lambda v: 0 in v, "(is_pos (count &is_zero x0))"),
    ("max_above_3", "list", lambda v: max(v) > 3, "(gt (maximum x0) 3)"),
    ("even", "int", lambda n: n % 2 == 0, "(is_even x0)"),
    ("multiple_of_3", "int", lambda n: n % 3 == 0, "(is_zero (mod x0 3))"),
    ("perfect_square", "int", lambda n: math.isqrt(n) ** 2 == n,
     "(is_pos (count (eq_k x0) (map &square (range x0))))"),
    ("prime", "int", is_prime, None),
    ("digit_sum_even", "int", lambda n: digit_sum(n) % 2 == 0, None),
]
SPEC = {c[0]: c for c in CONCEPTS}
QUICK_CONCEPTS = ("palindrome", "even", "prime")
SKILL_CONCEPTS = ("palindrome", "sorted_chars", "no_repeats")


def to_acr(value):
    return tuple(value) if isinstance(value, str) else value


def from_acr(value, domain: str):
    if domain == "str" and isinstance(value, tuple):
        return "".join(value)
    return value


def text_of(value) -> str:
    """Printed form used by the similarity baselines."""
    if isinstance(value, str):
        return value
    if isinstance(value, tuple):
        return ",".join(str(x) for x in value)
    return str(value)


def draw(domain: str, ref, rng: random.Random, label: bool, n: int, exclude,
         max_tries: int = 200_000) -> list:
    """Up to ``n`` distinct values with ``ref(v) == label`` and not in ``exclude``."""
    seen = set(exclude)
    if domain == "int":
        cands = [v for v in INT_DOMAIN if bool(ref(v)) == label and v not in seen]
        rng.shuffle(cands)
        return cands[:n]
    gen = rand_str if domain == "str" else rand_list
    out, tries = [], 0
    while len(out) < n and tries < max_tries:
        tries += 1
        v = gen(rng)
        if v in seen or bool(ref(v)) != label:
            continue
        seen.add(v)
        out.append(v)
    return out


def make_split(name: str, seed: int, quick: bool = False) -> dict:
    """Training (8+8, nested for k), balanced test (up to 100+100) and a pool."""
    _, domain, ref, _ = SPEC[name]
    rng = random.Random(f"phase0-v5:{name}:{seed}")
    n_test = 30 if quick else 100
    train_pos = draw(domain, ref, rng, True, max(KS), ())
    train_neg = draw(domain, ref, rng, False, max(KS), train_pos)
    used = set(train_pos) | set(train_neg)
    test_pos = draw(domain, ref, rng, True, n_test, used)
    test_neg = draw(domain, ref, rng, False, n_test, used | set(test_pos))
    m = min(len(test_pos), len(test_neg))
    test_pos, test_neg = test_pos[:m], test_neg[:m]
    used |= set(test_pos) | set(test_neg)
    pool_pos = draw(domain, ref, rng, True, 150, used)
    pool_neg = draw(domain, ref, rng, False, 150, used | set(pool_pos))
    pool = pool_pos + pool_neg
    rng.shuffle(pool)
    return {"train_pos": train_pos, "train_neg": train_neg,
            "test": [(v, True) for v in test_pos] + [(v, False) for v in test_neg],
            "pool": pool, "pool_positives": len(pool_pos)}


def expressibility(name: str, atlas, values) -> dict:
    _, _, ref, acr = SPEC[name]
    if acr is None:
        return {"expressible": False, "reason": "no reference ACR program is known"}
    f = compile_program(parse_sexpr(acr), atlas.library)
    for v in values:
        try:
            got = bool(f(to_acr(v)))
        except Exception as e:  # noqa: BLE001 - the reference cannot run here
            return {"expressible": False,
                    "reason": f"the reference program fails on {v!r}: {type(e).__name__}: {e}"}
        if got != bool(ref(v)):
            return {"expressible": False, "reason": f"the reference program disagrees on {v!r}"}
    return {"expressible": True, "reason": f"the reference agrees on {len(values)} values"}


def score(preds, test) -> dict:
    n = len(test)
    correct = sum(1 for p, (_, y) in zip(preds, test) if p is not None and p == y)
    covered = sum(1 for p in preds if p is not None)
    return {"acc": correct / n if n else None,
            "coverage": covered / n if n else None,
            "acc_covered": correct / covered if covered else None}


def baselines(pos, neg, test, space: HDSpace, cache: dict) -> dict:
    def enc(v):
        t = text_of(v)
        h = cache.get(t)
        if h is None:
            h = cache[t] = space.encode_text(t, n=3, unit="char")
        return h

    xs, ys = [], []
    for p, q in zip(pos, neg):              # interleaved: neither class is "first"
        xs += [p, q]
        ys += [True, False]
    hdc = PrototypeClassifier(space, enc).fit(xs, ys)
    hdc_acc = mean(1.0 if hdc.predict(v) == y else 0.0 for v, y in test)
    train = list(zip(xs, ys))
    nn_correct = 0
    for v, y in test:
        t = text_of(v)
        best, best_r = None, -1.0
        for x, label in train:
            r = difflib.SequenceMatcher(None, text_of(x), t).ratio()
            if r > best_r:
                best, best_r = label, r
        nn_correct += best == y
    return {"hdc": hdc_acc, "nn": nn_correct / len(test)}


def concept_job(args) -> dict:
    """H11 and H12 for one (concept, seed), in its own process and Atlas."""
    name, seed, quick = args
    t0 = time.time()
    _, domain, ref, acr = SPEC[name]
    split = make_split(name, seed, quick)
    test = split["test"]
    atlas = new_atlas()
    learner = ConceptLearner(atlas)
    values = split["train_pos"] + split["train_neg"] + [v for v, _ in test]
    expr = expressibility(name, atlas, values)
    space = HDSpace(DIM, seed="phase0-v5")
    cache: dict = {}
    rec = {"concept": name, "domain": domain, "seed": seed, "reference": acr, **expr,
           "n_test": len(test), "pool_positives": split["pool_positives"],
           "learner": {"budget": learner.budget, "alt_budget": learner.alt_budget,
                       "committee": learner.committee},
           "h11": [], "h12": []}
    for k in KS:
        pos, neg = split["train_pos"][:k], split["train_neg"][:k]
        w0 = time.perf_counter()
        c = learner.form(name, pos, neg)
        wall = time.perf_counter() - w0
        preds = [learner.classify(c, v) for v, _ in test]
        s = score(preds, test)
        val = learner.validate(c, test)
        base = baselines(pos, neg, test, space, cache)
        rec["h11"].append({"k": k, "definition": c.definition, "status": val["status"],
                           **s, **base, "cpu_s": c.evidence.get("cpu_s"),
                           "candidates": c.evidence.get("candidates"),
                           "committee": c.evidence.get("committee"),
                           "limitation": c.evidence.get("limitation"),
                           "wall_s": round(wall, 4)})
    if expr["expressible"]:
        pos, neg = split["train_pos"][:2], split["train_neg"][:2]

        def oracle(x, _ref=ref, _domain=domain):
            return bool(_ref(from_acr(x, _domain)))

        for strategy in ("qbc", "random"):
            for q in (2, 4):
                w0 = time.perf_counter()
                c = learner.form(name, pos, neg, pool=split["pool"], oracle=oracle,
                                 queries=q, strategy=strategy, seed=seed)
                wall = time.perf_counter() - w0
                preds = [learner.classify(c, v) for v, _ in test]
                rec["h12"].append({"strategy": strategy, "q": q, "definition": c.definition,
                                   **score(preds, test),
                                   "labels_used": c.evidence.get("queries", 0),
                                   "cpu_s": c.evidence.get("cpu_s"),
                                   "candidates": c.evidence.get("candidates"),
                                   "wall_s": round(wall, 4)})
    rec["job_wall_s"] = round(time.time() - t0, 2)
    rec["peak_rss_mb"] = peak_rss_mb()
    return rec


# ================================================================== skills
def solve_and_score(atlas, task) -> dict:
    r = atlas.solve(task, learn=False)
    correct = bool(r.solved and generalizes(r.program, task, atlas.library))
    return {"task": task.name, "solved": bool(r.solved), "correct": correct,
            "program": r.program_text, "strategy": r.strategy, "candidates": r.candidates,
            "cpu_s": round(r.cpu_s, 4), "abstractions": list(r.abstractions_used)}


def skill_steps(name: str, seed: int, n_tasks: int, baseline: bool):
    """Form from 4+4, validate on 100+100, promote, solve new usage tasks."""
    _, domain, ref, _ = SPEC[name]
    rng = random.Random(f"phase0-v5:skill:{name}:{seed}")
    train_pos = draw(domain, ref, rng, True, 4, ())
    train_neg = draw(domain, ref, rng, False, 4, train_pos)
    used = set(train_pos) | set(train_neg)
    val_pos = draw(domain, ref, rng, True, 100, used)
    val_neg = draw(domain, ref, rng, False, 100, used | set(val_pos))
    used |= set(val_pos) | set(val_neg)
    fresh_pos = draw(domain, ref, rng, True, 40, used)
    fresh_neg = draw(domain, ref, rng, False, 40, used | set(fresh_pos))
    atlas = new_atlas()
    learner = ConceptLearner(atlas)
    c = learner.form(name, train_pos, train_neg)
    val = learner.validate(c, [(v, True) for v in val_pos] + [(v, False) for v in val_neg])
    gate_tasks = learner.usage_tasks(c, [(v, True) for v in val_pos] + [(v, False) for v in val_neg],
                                     n_tasks=4, seed=seed)
    gate = learner.promote(c, gate_tasks)
    tasks = learner.usage_tasks(c, [(v, True) for v in fresh_pos] + [(v, False) for v in fresh_neg],
                                n_tasks=n_tasks, seed=seed + 1000)
    rec = {"concept": name, "seed": seed, "definition": c.definition,
           "validation": {"n": val["n"], "accuracy": val["accuracy"], "status": val["status"]},
           "gate": {"decision": gate.decision, "accepted": bool(gate.accepted),
                    "reason": gate.reason},
           "operator": c.evidence.get("promotion", {}).get("operator"),
           "form_cpu_s": c.evidence.get("cpu_s"), "after": [], "before": []}
    for task in tasks:
        rec["after"].append(solve_and_score(atlas, task))
    if baseline:
        innate = new_atlas()
        for task in tasks:
            rec["before"].append(solve_and_score(innate, task))
    return rec, atlas, tasks


def refine_job(args) -> dict:
    """Exploratory, added after the first run (not pre-registered).

    H17's cycle plus refinement: while validation finds an error, refine with
    its first counterexample (at most 3 rounds); then check on 100 + 100
    values drawn after everything else, which the loop never saw; promote
    only if that check validates; solve the same 20 tasks as H17.
    """
    name, seed, quick = args
    t0 = time.time()
    _, domain, ref, _ = SPEC[name]
    rng = random.Random(f"phase0-v5:skill:{name}:{seed}")
    # the same draws, in the same order, as skill_steps ...
    train_pos = draw(domain, ref, rng, True, 4, ())
    train_neg = draw(domain, ref, rng, False, 4, train_pos)
    used = set(train_pos) | set(train_neg)
    val_pos = draw(domain, ref, rng, True, 100, used)
    val_neg = draw(domain, ref, rng, False, 100, used | set(val_pos))
    used |= set(val_pos) | set(val_neg)
    fresh_pos = draw(domain, ref, rng, True, 40, used)
    fresh_neg = draw(domain, ref, rng, False, 40, used | set(fresh_pos))
    used |= set(fresh_pos) | set(fresh_neg)
    # ... then an independent check set
    chk_pos = draw(domain, ref, rng, True, 100, used)
    chk_neg = draw(domain, ref, rng, False, 100, used | set(chk_pos))
    val_l = [(v, True) for v in val_pos] + [(v, False) for v in val_neg]
    chk_l = [(v, True) for v in chk_pos] + [(v, False) for v in chk_neg]
    fresh_l = [(v, True) for v in fresh_pos] + [(v, False) for v in fresh_neg]
    atlas = new_atlas()
    learner = ConceptLearner(atlas)
    c = learner.form(name, train_pos, train_neg)
    rep = learner.validate(c, val_l)
    steps = [{"definition": c.definition, "accuracy": rep["accuracy"], "status": rep["status"]}]
    while rep["status"] != VALIDATED and rep["counterexamples"] and len(steps) <= 3:
        v, y = rep["counterexamples"][0]
        learner.refine(c, v, y)
        rep = learner.validate(c, val_l)
        steps.append({"counterexample": [text_of(from_acr(v, domain)), y],
                      "definition": c.definition, "accuracy": rep["accuracy"],
                      "status": rep["status"]})
    chk = learner.validate(c, chk_l)
    gate = learner.promote(c, learner.usage_tasks(c, val_l, n_tasks=4, seed=seed))
    tasks = learner.usage_tasks(c, fresh_l, n_tasks=2 if quick else 20, seed=seed + 1000)
    after = [solve_and_score(atlas, t) for t in tasks]
    return {"concept": name, "seed": seed, "steps": steps, "refinements": len(steps) - 1,
            "check": {"n": chk["n"], "accuracy": chk["accuracy"], "status": chk["status"]},
            "gate": {"decision": gate.decision, "accepted": bool(gate.accepted)},
            "after": after, "added_after_first_run": True,
            "code_sha256": code_fingerprint(), "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "job_wall_s": round(time.time() - t0, 2), "peak_rss_mb": peak_rss_mb()}


def skill_job(args) -> dict:
    name, seed, quick = args
    t0 = time.time()
    rec, _, _ = skill_steps(name, seed, 2 if quick else 20, baseline=True)
    rec["job_wall_s"] = round(time.time() - t0, 2)
    rec["peak_rss_mb"] = peak_rss_mb()
    return rec


# ===================================================================== HDC
LETTERS = "abcdefghijklmnopqrstuvwxyz"
ENCODINGS = (("char", 3), ("char", 2), ("char", 4), ("byte", 3))

# H13 (b): written before measuring. "different": one letter apart, different
# meanings. "same": same meaning, different spelling.
PAIRS = {
    "pt": {
        "different": [("avó", "avô"), ("casa", "caso"), ("gato", "pato"), ("mala", "mola"),
                      ("fala", "bala"), ("vela", "tela"), ("pena", "pera"), ("mesa", "musa"),
                      ("bolo", "bola"), ("selo", "solo"), ("dedo", "dado"), ("lama", "cama"),
                      ("porta", "ponta"), ("carta", "certa"), ("festa", "testa")],
        "same": [("carro", "automóvel"), ("casa", "lar"), ("rápido", "veloz"),
                 ("começar", "iniciar"), ("acabar", "terminar"), ("bonito", "belo"),
                 ("menino", "garoto"), ("ajudar", "auxiliar"), ("cachorro", "cão"),
                 ("morrer", "falecer"), ("rosto", "face"), ("escolher", "selecionar"),
                 ("perto", "próximo"), ("feliz", "alegre"), ("longe", "distante")],
    },
    "en": {
        "different": [("desert", "dessert"), ("bear", "beer"), ("lose", "loose"),
                      ("mouse", "house"), ("light", "night"), ("bread", "break"),
                      ("train", "brain"), ("sheep", "sleep"), ("plate", "plane"),
                      ("rice", "race"), ("coat", "boat"), ("pen", "pan"), ("hand", "hard"),
                      ("fine", "fire"), ("cat", "hat")],
        "same": [("car", "automobile"), ("big", "large"), ("begin", "start"), ("end", "finish"),
                 ("fast", "quick"), ("happy", "glad"), ("buy", "purchase"), ("help", "assist"),
                 ("child", "kid"), ("small", "little"), ("choose", "select"), ("near", "close"),
                 ("rich", "wealthy"), ("answer", "reply"), ("sick", "ill")],
    },
}


def readme_words() -> list:
    words: dict = {}
    for fname, lang in (("README.md", "en"), ("README.pt-BR.md", "pt")):
        text = (ROOT / fname).read_text(encoding="utf-8")
        for w in re.findall(r"[^\W\d_]+", text):
            w = w.lower()
            if 4 <= len(w) <= 14:
                words.setdefault(w, lang)
    return sorted(words.items())


def typo(word: str, rng: random.Random):
    """One random edit: substitution, insertion, deletion or transposition."""
    while True:
        kind = rng.choice(("substitution", "insertion", "deletion", "transposition"))
        if kind == "substitution":
            i = rng.randrange(len(word))
            c = rng.choice(LETTERS)
            if c == word[i]:
                continue
            out = word[:i] + c + word[i + 1:]
        elif kind == "insertion":
            i = rng.randrange(len(word) + 1)
            out = word[:i] + rng.choice(LETTERS) + word[i:]
        elif kind == "deletion":
            i = rng.randrange(len(word))
            out = word[:i] + word[i + 1:]
        else:
            i = rng.randrange(len(word) - 1)
            if word[i] == word[i + 1]:
                continue
            out = word[:i] + word[i + 1] + word[i] + word[i + 2:]
        if out != word:
            return kind, out


def bucket(n: int) -> str:
    return "4-5" if n <= 5 else "6-7" if n <= 7 else "8-9" if n <= 9 else "10-14"


def summary(xs) -> dict:
    return {"n": len(xs), "mean": round(mean(xs), 4),
            "sd": round(statistics.pstdev(xs), 4) if len(xs) > 1 else 0.0,
            "min": round(min(xs), 4), "max": round(max(xs), 4),
            "frac_ge_082": round(sum(1 for x in xs if x >= 0.82) / len(xs), 4)}


def auc(pos_scores, neg_scores) -> float:
    wins = 0.0
    for p in pos_scores:
        for q in neg_scores:
            wins += 1.0 if p > q else 0.5 if p == q else 0.0
    return wins / (len(pos_scores) * len(neg_scores))


def run_hdc(quick: bool) -> dict:
    space = HDSpace(DIM, seed="phase0-v5")
    words = readme_words()
    if quick:
        words = words[:150]
    out = {"dim": DIM, "words": len(words), "words_by_lang": {
        lang: sum(1 for _, lg in words if lg == lang) for lang in ("en", "pt")}}

    # --- H13 (a): similarity after one edit, by length, metric and encoding
    sims = {f"{u}{n}": {"hamming": {}, "cosine": {}} for u, n in ENCODINGS}
    by_kind = {"hamming": {}, "cosine": {}}
    for seed in ((7,) if quick else SEEDS):
        rng = random.Random(f"typo:{seed}")
        for w, _ in words:
            kind, t = typo(w, rng)
            b = bucket(len(w))
            for u, n in ENCODINGS:
                a, c = space.encode_text(w, n=n, unit=u), space.encode_text(t, n=n, unit=u)
                key = f"{u}{n}"
                sims[key]["hamming"].setdefault(b, []).append(space.similarity(a, c))
                sims[key]["cosine"].setdefault(b, []).append(space.cosine(a, c))
                if key == "char3":
                    by_kind["hamming"].setdefault(kind, []).append(space.similarity(a, c))
                    by_kind["cosine"].setdefault(kind, []).append(space.cosine(a, c))
    order = ["4-5", "6-7", "8-9", "10-14"]
    out["typo"] = {key: {metric: {b: summary(v[metric][b]) for b in order if b in v[metric]}
                         for metric in ("hamming", "cosine")} for key, v in sims.items()}
    out["typo_by_kind_char3"] = {m: {k: summary(v) for k, v in d.items()}
                                 for m, d in by_kind.items()}
    # unrelated words, for scale
    rng = random.Random("unrelated:7")
    pairs = [(rng.choice(words)[0], rng.choice(words)[0]) for _ in range(300)]
    unrel = [space.cosine(space.encode_text(a), space.encode_text(b)) for a, b in pairs if a != b]
    out["unrelated_cosine_char3"] = summary(unrel)

    # --- H13 (b): similarity against meaning
    res_b = {}
    for u, n in (("char", 3), ("byte", 3)):
        per = {}
        allpos, allneg = [], []
        for lang, groups in PAIRS.items():
            same = [space.cosine(space.encode_text(a, n=n, unit=u), space.encode_text(b, n=n, unit=u))
                    for a, b in groups["same"]]
            diff = [space.cosine(space.encode_text(a, n=n, unit=u), space.encode_text(b, n=n, unit=u))
                    for a, b in groups["different"]]
            per[lang] = {"same_mean": round(mean(same), 4), "different_mean": round(mean(diff), 4),
                         "auc": round(auc(same, diff), 4)}
            allpos += same
            allneg += diff
        per["pooled"] = {"same_mean": round(mean(allpos), 4),
                         "different_mean": round(mean(allneg), 4),
                         "auc": round(auc(allpos, allneg), 4)}
        res_b[f"{u}{n}"] = per
    same = [difflib.SequenceMatcher(None, a, b).ratio()
            for g in PAIRS.values() for a, b in g["same"]]
    diff = [difflib.SequenceMatcher(None, a, b).ratio()
            for g in PAIRS.values() for a, b in g["different"]]
    res_b["difflib_ratio"] = {"pooled": {"same_mean": round(mean(same), 4),
                                         "different_mean": round(mean(diff), 4),
                                         "auc": round(auc(same, diff), 4)}}
    out["meaning"] = res_b
    out["pairs"] = PAIRS

    # --- H14 (a): cost of byte-level encoding against whitespace splitting
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    nbytes = len(text.encode("utf-8"))
    enc_t = []
    for _ in range(1 if quick else 3):
        c0 = time.process_time()
        w0 = time.perf_counter()
        space.encode_text(text, n=3, unit="byte")
        enc_t.append((time.process_time() - c0, time.perf_counter() - w0))
    reps = 2000
    c0, w0 = time.process_time(), time.perf_counter()
    for _ in range(reps):
        text.split()
    split_cpu, split_wall = (time.process_time() - c0) / reps, (time.perf_counter() - w0) / reps
    w0 = time.perf_counter()
    for _ in range(reps // 10):
        re.findall(r"\w+", text)
    regex_wall = (time.perf_counter() - w0) / (reps // 10)
    hdc_cpu = statistics.median(t[0] for t in enc_t)
    hdc_wall = statistics.median(t[1] for t in enc_t)
    out["cost"] = {"bytes": nbytes, "hdc_cpu_s": round(hdc_cpu, 4), "hdc_wall_s": round(hdc_wall, 4),
                   "split_cpu_s": split_cpu, "split_wall_s": split_wall,
                   "regex_wall_s": regex_wall,
                   "ratio_wall": round(hdc_wall / split_wall, 1),
                   "ratio_cpu": round(hdc_cpu / split_cpu, 1) if split_cpu > 0 else None,
                   "hdc_us_per_byte": round(1e6 * hdc_wall / nbytes, 3),
                   "split_us_per_byte": round(1e6 * split_wall / nbytes, 6)}

    # --- H14 (b): typo-tolerant lookup, HDC nearest neighbour against difflib
    vocab = [w for w, _ in words]
    vocab_set = set(vocab)
    rng = random.Random("lookup:7")
    queries, excluded = [], 0
    for w in rng.sample(vocab, min(60 if quick else 300, len(vocab))):
        _, t = typo(w, rng)
        if t in vocab_set:
            excluded += 1
            continue
        queries.append((w, t))
    nn = NearestNeighbour(space)
    w0 = time.perf_counter()
    for w in vocab:
        nn.add(w)
    build = time.perf_counter() - w0
    hdc_lat, hdc_ok = [], 0
    for w, t in queries:
        s0 = time.perf_counter()
        got = nn.lookup(t, 1)[0][0]
        hdc_lat.append(time.perf_counter() - s0)
        hdc_ok += got == w
    dl_lat, dl_ok = [], 0
    for w, t in queries:
        s0 = time.perf_counter()
        got = difflib.get_close_matches(t, vocab, n=1, cutoff=0.0)
        dl_lat.append(time.perf_counter() - s0)
        dl_ok += bool(got) and got[0] == w
    out["lookup"] = {"vocabulary": len(vocab), "queries": len(queries),
                     "excluded_typo_is_a_word": excluded, "index_build_s": round(build, 3),
                     "index_mb": round(len(vocab) * DIM / 8 / 2 ** 20, 2),
                     "hdc": {"top1": round(hdc_ok / len(queries), 4), **latency(hdc_lat)},
                     "difflib": {"top1": round(dl_ok / len(queries), 4), **latency(dl_lat)}}
    return out


# ================================================================ compiler
def run_compiler(quick: bool) -> dict:
    data = load(SENTENCES)
    comp = SemanticCompiler()
    items, lat = [], []
    for item in data["sentences"]:
        if item["category"] == "dev":
            continue
        s0 = time.perf_counter()
        r = comp.read(item["text"])
        lat.append(time.perf_counter() - s0)
        got = r.readings() if r.ok else "ABSTAIN"
        exp = item["expected"]
        if exp == "ABSTAIN":
            outcome = "correct" if not r.ok else "misread"
        elif not r.ok:
            outcome = "abstained"
        else:
            outcome = "correct" if got == exp else "misread"
        items.append({"category": item["category"], "lang": item["lang"], "text": item["text"],
                      "expected": exp, "got": got, "outcome": outcome,
                      "detected_lang": r.lang if r.ok else None,
                      "reason": r.reason if not r.ok else ""})
    out = {"items": items, "latency": latency(lat), "n": len(items)}
    by_cat = {}
    for cat in ("core", "paraphrase", "out_of_scope"):
        rows = [i for i in items if i["category"] == cat]
        by_cat[cat] = {o: sum(1 for i in rows if i["outcome"] == o)
                       for o in ("correct", "abstained", "misread")}
        by_cat[cat]["n"] = len(rows)
    out["by_category"] = by_cat
    read = [i for i in items if i["detected_lang"] is not None]
    out["misread_rate"] = sum(1 for i in items if i["outcome"] == "misread") / len(items)
    out["oos_abstained"] = by_cat["out_of_scope"]["correct"] / by_cat["out_of_scope"]["n"]
    out["paraphrase_correct"] = by_cat["paraphrase"]["correct"] / by_cat["paraphrase"]["n"]
    out["lang_accuracy"] = (sum(1 for i in read if i["detected_lang"] == i["lang"]) / len(read)
                            if read else None)
    out["lang_read"] = len(read)
    return out


# ================================================================ reasoner
def build_inventory(n_facts: int, seed: int = 7):
    """A synthetic IT inventory with ``n_facts`` stated facts and six rules."""
    rng = random.Random(f"inventory:{n_facts}:{seed}")
    kb = KnowledgeBase()
    n_servers = max(4, n_facts // 4)
    storage = [f"san-{j}" for j in range(max(2, n_servers // 20))]
    servers = [f"srv-{i}" for i in range(n_servers)]
    apps = [f"app-{i}" for i in range(n_servers)]
    production = []
    for s in servers:
        if rng.random() < 0.5:
            kb.tell_fact(Atom("env_production", (s,)), source="synthetic")
            production.append(s)
        else:
            kb.tell_fact(Atom("env_test", (s,)), source="synthetic")
        kb.tell_fact(Atom("depends_on", (s, rng.choice(storage))), source="synthetic")
    for a in apps:
        for s in rng.sample(servers, 2):
            kb.tell_fact(Atom("depends_on", (a, s)), source="synthetic")
    x, y, z = "?x", "?y", "?z"
    rules = [
        Rule(Atom("critical", (x,)), (Atom("env_production", (x,)),)),
        Rule(Atom("requires", (x, "daily_backup")), (Atom("env_production", (x,)),)),
        Rule(Atom("critical", (x,), False), (Atom("env_test", (x,)),)),
        Rule(Atom("depends_on", (x, z)), (Atom("depends_on", (x, y)), Atom("depends_on", (y, z)))),
        Rule(Atom("critical_dependency", (x,)), (Atom("depends_on", (x, y)), Atom("critical", (y,)))),
        Rule(Atom("patch_any_time", (x,)), (Atom("critical", (x,), False),)),
    ]
    for r in rules:
        kb.tell_rule(r, source="synthetic")
    info = {"facts": len(kb.facts), "rules": len(rules), "servers": servers,
            "storage": storage, "apps": apps, "production": production}
    return kb, info


def _atom(key) -> Atom:
    return Atom(key[1], key[2])


def reasoner_size(n_facts: int, quick: bool) -> dict:
    kb, info = build_inventory(n_facts)
    rng = random.Random(f"asks:{n_facts}")
    cpu, wall = [], []
    for _ in range(3):
        kb._cached = None                     # force a recomputation
        c0, w0 = time.process_time(), time.perf_counter()
        cl = kb.closure()
        cpu.append(time.process_time() - c0)
        wall.append(time.perf_counter() - w0)
    out = {"facts": info["facts"], "literals": len(cl.literals), "derived": cl.derived,
           "rounds": cl.rounds, "complete": cl.complete,
           "closure_cpu_s": [round(c, 4) for c in cpu], "closure_wall_s": [round(w, 4) for w in wall],
           "closure_cpu_median_s": round(statistics.median(cpu), 4)}
    derived = [k for k, s in cl.literals.items() if s.kind == "derived" and k[0]]
    asserted = [k for k, s in cl.literals.items() if s.kind == "asserted"]
    unknown = [Atom("critical", (rng.choice(info["apps"]),)) for _ in range(50)] + \
              [Atom("depends_on", (rng.choice(info["storage"]), rng.choice(info["servers"])))
               for _ in range(50)]
    n = 30 if quick else 100
    sample = [_atom(k) for k in rng.sample(derived, min(n, len(derived)))] + \
             [_atom(k) for k in rng.sample(asserted, min(n, len(asserted)))] + unknown[:n]
    ask_t = []
    for a in sample:
        s0 = time.perf_counter()
        kb.ask(a)
        ask_t.append(time.perf_counter() - s0)
    exp_t = []
    for k in (rng.choices(derived, k=3 * n)):
        s0 = time.perf_counter()
        kb.explain(_atom(k))
        exp_t.append(time.perf_counter() - s0)
    out["ask"] = latency(ask_t)
    out["explain"] = latency(exp_t)

    # (c) local contradictions: 1 % of the servers, all in production, also
    # stated "not critical"; compare every answer before and after
    pre = kb.closure()
    atoms = {(k[1], k[2]) for k in pre.literals}
    atoms |= {(a.predicate, a.args) for a in unknown}
    atoms = sorted(atoms)
    before = {a: kb.ask(Atom(a[0], a[1]))["value"] for a in atoms}
    n_conf = max(1, round(0.01 * len(info["servers"])))
    conflicted = set(rng.sample(info["production"], min(n_conf, len(info["production"]))))
    for s in sorted(conflicted):
        kb.tell_fact(Atom("critical", (s,), False), source="synthetic-conflict")
    post = kb.closure()
    changed_mentioning, changed_dependent, changed_unrelated, examples = 0, 0, 0, []
    for a in atoms:
        after = kb.ask(Atom(a[0], a[1]))["value"]
        if after == before[a]:
            continue
        if conflicted & set(a[1]):
            changed_mentioning += 1
            continue
        facts = set()
        for sign in (True, False):
            if (sign, a[0], a[1]) in post.literals:
                facts |= kb.grounds((sign, a[0], a[1]), post)[0]
        if any(conflicted & set(kb.facts[f]["atom"].args) for f in facts):
            changed_dependent += 1
        else:
            changed_unrelated += 1
            if len(examples) < 5:
                examples.append([a[0], list(a[1]), before[a], after])
    contra = kb.contradictions()
    out["conflict"] = {"conflicted_servers": len(conflicted), "atoms_compared": len(atoms),
                       "changed_mentioning_conflicted": changed_mentioning,
                       "changed_dependent": changed_dependent,
                       "changed_unrelated": changed_unrelated, "unrelated_examples": examples,
                       "contradictions_reported": len(contra)}

    # (d) the first answer after a new fact recomputes the closure
    first = []
    reps = 3 if quick else 10
    probe = sample[0]
    for i in range(reps):
        kb.tell_fact(Atom("note", (f"n-{i}",)), source="synthetic")
        s0 = time.perf_counter()
        kb.ask(probe)
        first.append(time.perf_counter() - s0)
    out["first_answer_after_tell"] = latency(first)
    return out


def run_reasoner(quick: bool) -> dict:
    sizes = (1000,) if quick else (1000, 5000, 10000, 20000)
    out = {"sizes": {}}
    for n in sizes:
        print(f"  reasoner: {n} facts", flush=True)
        out["sizes"][str(n)] = reasoner_size(n, quick)
    # exploratory: a chain whose closure exceeds the derivation budget
    n = 400 if quick else 2000
    kb = KnowledgeBase()
    for i in range(n - 1):
        kb.tell_fact(Atom("next", (f"c{i}", f"c{i + 1}")), source="synthetic")
    kb.tell_rule(Rule(Atom("reach", ("?x", "?y")), (Atom("next", ("?x", "?y")),)))
    kb.tell_rule(Rule(Atom("reach", ("?x", "?z")),
                      (Atom("reach", ("?x", "?y")), Atom("next", ("?y", "?z")))))
    c0 = time.process_time()
    cl = kb.closure()
    out["chain"] = {"links": n - 1, "full_closure_size": n * (n - 1) // 2,
                    "max_derived": kb.max_derived, "derived": cl.derived, "rounds": cl.rounds,
                    "complete": cl.complete, "cpu_s": round(time.process_time() - c0, 3),
                    "near": kb.ask(Atom("reach", ("c0", "c1")))["value"],
                    "far": kb.ask(Atom("reach", ("c0", f"c{n - 1}")))["value"]}
    return out


# =============================================================== resources
IDLE_PROBE = r'''
import gc, json, sys, time
t0 = time.perf_counter()
sys.path.insert(0, ".")
from atlas_genesis.compute.meter import current_rss_mb, peak_rss_mb
interpreter = current_rss_mb()
from atlas_genesis.core.atlas import AtlasGenesis, AtlasConfig
from atlas_genesis.cir.reasoner import KnowledgeBase
from atlas_genesis.cir.semantic import SemanticCompiler
from atlas_genesis.cir.session import CIRSession
from atlas_genesis.concepts.formation import ConceptLearner
atlas = AtlasGenesis(":memory:", AtlasConfig(profile="small-4gb"))
kb = KnowledgeBase()
compiler = SemanticCompiler()
learner = ConceptLearner(atlas)
session = CIRSession(kb=kb, compiler=compiler, learner=learner)
gc.collect()
print(json.dumps({"rss_mb": current_rss_mb(), "peak_mb": peak_rss_mb(),
                  "interpreter_rss_mb": interpreter,
                  "startup_s": round(time.perf_counter() - t0, 3)}))
'''


def slice_probe() -> dict:
    """H18 (b, c), run in a fresh process: a light vertical slice."""
    out = {"rss_start_mb": current_rss_mb()}
    kb, info = build_inventory(1000)
    kb.closure()
    for s in info["servers"][:50]:
        kb.ask(Atom("critical", (s,)))
    rec, atlas, tasks = skill_steps("palindrome", 7, 20, baseline=False)
    out["slice"] = {"kb_facts": info["facts"], "definition": rec["definition"],
                    "gate": rec["gate"]["decision"],
                    "after_correct": sum(r["correct"] for r in rec["after"]),
                    "tasks": len(rec["after"])}
    out["rss_after_slice_mb"] = current_rss_mb()
    out["peak_mb"] = peak_rss_mb()
    # (c) dispatch of a known skill: the same task again, answered by recall
    task = tasks[0]
    first = atlas.solve(task)
    lat, strategies = [], {}
    for _ in range(200):
        s0 = time.perf_counter()
        r = atlas.solve(task)
        lat.append(time.perf_counter() - s0)
        strategies[r.strategy] = strategies.get(r.strategy, 0) + 1
    lat_nolearn = []
    for _ in range(200):
        s0 = time.perf_counter()
        atlas.solve(task, learn=False)
        lat_nolearn.append(time.perf_counter() - s0)
    out["dispatch"] = {"first_strategy": first.strategy, "strategies": strategies,
                       "learn_true": latency(lat), "learn_false": latency(lat_nolearn)}
    out["peak_end_mb"] = peak_rss_mb()
    return out


def run_resources(quick: bool) -> dict:
    idle = []
    for _ in range(1 if quick else 3):
        p = subprocess.run([sys.executable, "-c", IDLE_PROBE], cwd=str(ROOT),
                           capture_output=True, text=True, timeout=600)
        if p.returncode != 0:
            raise RuntimeError("idle probe failed: " + p.stderr[-2000:])
        idle.append(json.loads(p.stdout.strip().splitlines()[-1]))
    p = subprocess.run([sys.executable, str(pathlib.Path(__file__)), "--probe", "slice"],
                       cwd=str(ROOT), capture_output=True, text=True, timeout=1800)
    if p.returncode != 0:
        raise RuntimeError("slice probe failed: " + p.stderr[-2000:])
    slice_ = json.loads(p.stdout.strip().splitlines()[-1])
    return {"idle": idle, "idle_rss_median_mb": statistics.median(i["rss_mb"] for i in idle),
            "slice": slice_}


# ================================================================== slice
SLICE_IT = [
    "srv-db1 é um servidor de produção.",
    "Todo servidor de produção é crítico.",
    "Todos os servidores de produção exigem backup diário.",
    "srv-db1 depende de SAN-01.",
    "O app-vendas depende do srv-db1.",
    "A relação 'depende de' é transitiva.",
    "srv-db1 exige backup diário?",
    "Por quê?",
    "É verdade que app-vendas depende de SAN-01?",
    "Por quê?",
    "Quem depende de SAN-01?",
    "srv-web2 é um servidor de produção.",
    "srv-web2 não é crítico.",
    "srv-db1 é crítico?",
    "Quais servidores são críticos?",
    "Todo servidor de produção é um servidor.",
    "Quais servidores são críticos?",
    "srv-db1 é crítica?",
    "Alguns servidores são críticos.",
    "Is srv-db1 critical?",
    "Quero desativar o acesso USB sem afetar teclados e mouses.",
]
SLICE_CONCEPT = ["arara, osso e radar são palíndromos.", "casa e bola não são palíndromos."]
SLICE_AFTER = ["ovo é palíndromo?", "Por quê?", "mesa é palíndromo?", "reviver não é palíndromo."]
WORDS = ["ovo", "osso", "arara", "radar", "reviver", "ama", "ele", "asa", "salas", "rever",
         "reger", "anilina", "matam", "solos", "aia", "casa", "bola", "mesa", "porta",
         "janela", "livro", "carro", "sapo", "rato", "festa", "servidor", "rede", "banco",
         "cabo", "disco", "teclado", "mouse", "backup", "nuvem", "senha"]


def run_slice(quick: bool) -> dict:
    atlas = new_atlas()
    learner = ConceptLearner(atlas)
    s = CIRSession(learner=learner)
    turns = []

    def say(text):
        r = s.say(text)
        turns.append({"in": text, "status": r["status"], "readings": r["readings"],
                      "replies": r["replies"], "notes": r["notes"]})

    for t in SLICE_IT + SLICE_CONCEPT:
        say(t)
    c = s.learn_concept("palindromo")
    turns.append({"in": "[learn_concept palindromo]", "status": "action", "readings": [],
                  "replies": [f"{c.definition} (status {c.status}, confidence {c.confidence}, "
                              f"{c.evidence.get('candidates')} candidates, "
                              f"{c.evidence.get('cpu_s')} CPU-s)"], "notes": []})
    for t in SLICE_AFTER:
        say(t)
    stated = {"arara", "osso", "radar", "casa", "bola"}
    held = [(w, w == w[::-1]) for w in WORDS if w not in stated]
    val = learner.validate(c, held)
    # the gate's tasks and the new task use disjoint halves of the held-out words
    tasks = learner.usage_tasks(c, held[::2], n_tasks=4, seed=7)
    gate = learner.promote(c, tasks)
    new_task = learner.usage_tasks(c, held[1::2], n_tasks=1, seed=99)[0]
    after = solve_and_score(atlas, new_task)
    before = solve_and_score(new_atlas(), new_task)
    return {"turns": turns, "kb": s.kb.stats(),
            "concept": {"definition": c.definition, "status": c.status,
                        "validation": {"n": val["n"], "accuracy": val["accuracy"]},
                        "gate": gate.decision, "reason": gate.reason,
                        "operator": c.evidence.get("promotion", {}).get("operator")},
            "new_task": {"examples": [[list(map("".join, ins[0])), list(map("".join, out))]
                                      for ins, out in new_task.examples]},
            "after": after, "before": before}


# ================================================================ decisions
def label_diff(stat: dict, threshold: float = 0.0) -> str:
    lo, hi = stat["ci95"]
    if lo > 0 and stat["mean"] >= threshold:
        return "Supported"
    if hi < 0:
        return "Contradicted"
    return "Not supported"


def decide_h11(primary: dict) -> str:
    d_hdc, d_nn = label_diff(primary["vs_hdc"]), label_diff(primary["vs_nn"])
    if "Contradicted" in (d_hdc, d_nn):
        return "Contradicted"
    if primary["mean"] >= 0.90 and d_hdc == d_nn == "Supported":
        return "Supported"
    return "Not supported"


def decide_h13a(typo: dict) -> str:
    ham, cos = typo["char3"]["hamming"], typo["char3"]["cosine"]
    long_ok = ham["10-14"]["mean"] >= 0.82
    short_ok = ham["4-5"]["mean"] < 0.82
    cos_ok = all(v["mean"] < 0.82 for v in cos.values())
    falsified = all(v["mean"] >= 0.82 for v in ham.values()) and \
        all(v["mean"] >= 0.82 for v in cos.values())
    if falsified:
        return "Contradicted"
    return "Supported" if (long_ok and short_ok and cos_ok) else "Not supported"


def decide_h13b(a: float) -> str:
    return "Supported" if a <= 0.2 else "Contradicted" if a > 0.5 else "Not supported"


# ================================================================== report
def fmt(x, nd: int = 3) -> str:
    return "—" if x is None else f"{x:.{nd}f}"


def pc(x, nd: int = 1) -> str:
    return "—" if x is None else f"{100 * x:.{nd}f} %"


def ci(stat: dict, scale: float = 100.0, unit: str = " pp") -> str:
    lo, hi = stat["ci95"]
    return f"{scale * stat['mean']:+.1f}{unit} [{scale * lo:+.1f}, {scale * hi:+.1f}]"


def code_fingerprint() -> str:
    """SHA-256 over the measured code and data: the package, this script, the sentences."""
    import hashlib
    h = hashlib.sha256()
    files = sorted((ROOT / "atlas_genesis").rglob("*.py")) + [pathlib.Path(__file__), SENTENCES]
    for f in files:
        h.update(f.relative_to(ROOT).as_posix().encode())
        h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def git_state() -> str:
    try:
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(ROOT),
                              capture_output=True, text=True).stdout.strip()
        branch = subprocess.run(["git", "branch", "--show-current"], cwd=str(ROOT),
                                capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=str(ROOT),
                               capture_output=True, text=True).stdout.strip()
        return f"{branch} at {head}" + (" with uncommitted changes" if dirty else "")
    except OSError:
        return "unknown"


def analyse_concepts(raw: pathlib.Path) -> dict:
    recs = sorted((load(p) for p in (raw / "concepts").glob("*.json")),
                  key=lambda r: (r["concept"], r["seed"]))
    by_concept: dict = {}
    for r in recs:
        by_concept.setdefault(r["concept"], []).append(r)
    expressible = sorted(c for c, rs in by_concept.items() if all(r["expressible"] for r in rs))
    rows = {}
    for c, rs in by_concept.items():
        rows[c] = {k: [h for r in rs for h in r["h11"] if h["k"] == k] for k in KS}
    a4 = [h["acc"] for c in expressible for h in rows[c][4]]
    hdc4 = [h["hdc"] for c in expressible for h in rows[c][4]]
    nn4 = [h["nn"] for c in expressible for h in rows[c][4]]
    half4 = [(h["acc"] if h["definition"] is not None else 0.5)
             for c in expressible for h in rows[c][4]]
    primary = {"n": len(a4), "mean": mean(a4), "vs_hdc": bootstrap_diff(hdc4, a4),
               "vs_nn": bootstrap_diff(nn4, a4), "hdc_mean": mean(hdc4), "nn_mean": mean(nn4),
               "exact": sum(1 for x in a4 if x == 1.0),
               "no_definition": sum(1 for c in expressible for h in rows[c][4]
                                    if h["definition"] is None),
               "mean_abstain_as_half": mean(half4)}
    by_k = {k: {"atlas": mean(h["acc"] for c in expressible for h in rows[c][k]),
                "hdc": mean(h["hdc"] for c in expressible for h in rows[c][k]),
                "nn": mean(h["nn"] for c in expressible for h in rows[c][k]),
                "cpu_s": mean(h["cpu_s"] or 0.0 for c in expressible for h in rows[c][k]),
                "candidates": mean(h["candidates"] or 0 for c in expressible for h in rows[c][k])}
            for k in KS}
    h12 = {}
    for q in (2, 4):
        qbc = [h["acc"] for c in expressible for r in by_concept[c] for h in r["h12"]
               if h["strategy"] == "qbc" and h["q"] == q]
        rnd = [h["acc"] for c in expressible for r in by_concept[c] for h in r["h12"]
               if h["strategy"] == "random" and h["q"] == q]
        lab_q = [h["labels_used"] for c in expressible for r in by_concept[c] for h in r["h12"]
                 if h["strategy"] == "qbc" and h["q"] == q]
        h12[q] = {"n": len(qbc), "qbc": mean(qbc), "random": mean(rnd),
                  "diff": bootstrap_diff(rnd, qbc) if qbc and rnd else None,
                  "qbc_labels_used": mean(lab_q)}
    return {"recs": recs, "by_concept": by_concept, "expressible": expressible, "rows": rows,
            "primary": primary, "by_k": by_k, "h12": h12}


def make_report(raw: pathlib.Path) -> str:
    meta = load(raw / "meta.json") if (raw / "meta.json").exists() else {}
    L = []
    w = L.append
    w("# Phase 0 (v5.0) — results report")
    w("")
    # The quick report is one directory deeper, next to its own input files.
    prefix, source = ("../../..", "./") if raw == raw_dir(True) else ("../..", "raw/")
    w(f"*Generated by [`benchmarks/phase0_v5.py`]({prefix}/benchmarks/phase0_v5.py) on "
      f"{time.strftime('%Y-%m-%d')} from `{source}`. Do not edit by hand: change the script and "
      f"regenerate. Hypotheses, thresholds and decision rules: "
      f"[research/v5-phase0/hypotheses.md]({prefix}/research/v5-phase0/hypotheses.md), fixed "
      f"before the first run.*")
    w("")
    env = meta.get("environment", {})
    w("| Environment | |")
    w("|---|---|")
    for k in ("python", "implementation", "platform", "machine", "processor", "logical_cpus"):
        w(f"| {k} | {env.get(k, '—')} |")
    code = meta.get("git", "—")
    if meta.get("code_sha256"):
        code += (f"; SHA-256 of `atlas_genesis/`, this script and the "
                 f"sentence set: `{meta['code_sha256']}`")
    w(f"| code | {code} |")
    w(f"| run started | {meta.get('started', '—')} |")
    w(f"| workers | {meta.get('workers', '—')} (concept and skill jobs only; every other "
      f"section ran alone) |")
    w("")
    w("**Protocol details fixed in code before the first run.**")
    w("")
    w("- Profile `small-4gb` (candidate tiers 2,000 / 30,000 / 300,000, maximum program "
      "cost 12). The concept learner uses its defaults: at most 60,000 candidates per search, "
      "4,000 more to collect alternatives, a committee of at most 24 programs.")
    w("- Concept data: strings over `abcAB12` with lengths 2–7; integer lists of 1–6 digits; "
      "integers 2–2000. Training sets are nested (the k = 2 set is part of the k = 4 set, "
      "which is part of the k = 8 set). The test set is the same for every k and both "
      "strategies.")
    w("- A concept with no definition abstains on every value. Abstention counts as an error "
      "(accuracy 0). A sensitivity line scores it as a coin flip (0.5).")
    w("- H12 pool: 300 values, half positive and half negative where enough distinct "
      "positives exist. A balanced pool helps random queries more than an imbalanced one "
      "would.")
    w("- Latency: wall-clock `time.perf_counter()`, single-threaded, warm caches, "
      "percentiles with linear interpolation. CPU: `time.process_time()`, which has a "
      "granularity of about 15.6 ms on Windows.")
    w("- Memory: resident set from `compute/meter.py`. On Windows that is the working set.")
    w("")

    sections = {}
    if (raw / "concepts").exists():
        sections["concepts"] = analyse_concepts(raw)
    for name in ("hdc", "compiler", "reasoner", "resources", "slice"):
        if (raw / f"{name}.json").exists():
            sections[name] = load(raw / f"{name}.json")
    skills = sorted((load(p) for p in (raw / "skills").glob("*.json")),
                    key=lambda r: (r["concept"], r["seed"])) if (raw / "skills").exists() else []

    # ------------------------------------------------------------ summary
    summary_rows = []
    if "concepts" in sections:
        A = sections["concepts"]
        p = A["primary"]
        summary_rows.append(("H11", "Concepts from 4 + 4 examples: accuracy ≥ 0.90, beats "
                             "the HDC prototype and 1-NN",
                             f"{fmt(p['mean'])}; vs HDC {ci(p['vs_hdc'])}; vs 1-NN "
                             f"{ci(p['vs_nn'])}", decide_h11(p)))
        d = A["h12"][4]["diff"]
        if d:
            summary_rows.append(("H12", "QBC beats random queries by ≥ 5 points after 4 queries",
                                 f"{ci(d)}", label_diff(d, 0.05)))
    if "hdc" in sections:
        H = sections["hdc"]
        ham, cos = H["typo"]["char3"]["hamming"], H["typo"]["char3"]["cosine"]
        summary_rows.append(("H13 (a)", "One typo keeps ≥ 0.82 similarity only for long words "
                             "under Hamming; never under cosine",
                             f"Hamming {fmt(ham['4-5']['mean'])} (4–5 letters) to "
                             f"{fmt(ham['10-14']['mean'])} (10–14); cosine "
                             f"{fmt(cos['4-5']['mean'])} to {fmt(cos['10-14']['mean'])}",
                             decide_h13a(H["typo"])))
        a = H["meaning"]["char3"]["pooled"]["auc"]
        summary_rows.append(("H13 (b)", "Similarity does not predict same meaning (AUC ≤ 0.2)",
                             f"AUC {fmt(a)}", decide_h13b(a)))
        r = H["cost"]["ratio_wall"]
        summary_rows.append(("H14 (a)", "Byte-level HDC encoding costs ≥ 10× whitespace "
                             "splitting", f"{r:,.0f}×",
                             "Supported" if r >= 10 else "Not supported"))
        lk = H["lookup"]
        summary_rows.append(("H14 (b)", "HDC typo lookup against difflib (exploratory)",
                             f"top-1 {pc(lk['hdc']['top1'])} vs {pc(lk['difflib']['top1'])}; "
                             f"p95 {fmt(lk['hdc']['p95_ms'], 2)} vs "
                             f"{fmt(lk['difflib']['p95_ms'], 2)} ms", "exploratory"))
    if "compiler" in sections:
        C = sections["compiler"]
        summary_rows.append(("H15 (a)", "Misreadings < 5 %", pc(C["misread_rate"]),
                             "Supported" if C["misread_rate"] < 0.05 else "Not supported"))
        summary_rows.append(("H15 (b)", "Out-of-scope abstained ≥ 90 %", pc(C["oos_abstained"]),
                             "Supported" if C["oos_abstained"] >= 0.90 else "Not supported"))
        par = [i for i in C["items"] if i["category"] == "paraphrase"]
        par_read = [i for i in par if i["expected"] != "ABSTAIN"]
        par_ok = sum(1 for i in par_read if i["outcome"] == "correct")
        par_abs = [i for i in par if i["expected"] == "ABSTAIN"]
        note = (f"{pc(C['paraphrase_correct'])} as expected: {par_ok} of the {len(par_read)} "
                f"that call for a reading read correctly")
        if par_abs:
            ok = sum(1 for i in par_abs if i["outcome"] == "correct")
            note += f"; {ok} of the {len(par_abs)} that call for abstention abstained"
        summary_rows.append(("H15 (c)", "Paraphrases handled as expected (predicted < 50 %)",
                             note, "exploratory"))
        la = C["lang_accuracy"]
        summary_rows.append(("H15 (d)", "Language detected ≥ 95 %", pc(la),
                             "Supported" if la is not None and la >= 0.95 else "Not supported"))
    if "reasoner" in sections:
        R = sections["reasoner"]["sizes"].get("10000")
        if R:
            summary_rows.append(("H16 (a)", "Closure ≤ 2 CPU-s at 10,000 facts",
                                 f"{fmt(R['closure_cpu_median_s'], 2)} CPU-s",
                                 "Supported" if R["closure_cpu_median_s"] <= 2 else "Not supported"))
            ok = R["ask"]["p95_ms"] <= 20 and R["explain"]["p95_ms"] <= 20
            summary_rows.append(("H16 (b)", "ask and explain p95 ≤ 20 ms (warm)",
                                 f"ask {fmt(R['ask']['p95_ms'], 3)} ms; explain "
                                 f"{fmt(R['explain']['p95_ms'], 3)} ms",
                                 "Supported" if ok else "Not supported"))
        unrel = sum(v["conflict"]["changed_unrelated"] for v in sections["reasoner"]["sizes"].values())
        summary_rows.append(("H16 (c)", "Contradictions change no unrelated answer",
                             f"{unrel} unrelated answers changed",
                             "Supported" if unrel == 0 else "Contradicted"))
        if R:
            summary_rows.append(("H16 (d)", "First answer after a new fact (measured)",
                                 f"p50 {fmt(R['first_answer_after_tell']['p50_ms'], 0)} ms",
                                 "measured"))
    if skills:
        verdict, parts = "Supported", []
        for c in SKILL_CONCEPTS:
            rs = [r for r in skills if r["concept"] == c]
            if not rs:
                continue
            after = mean(t["correct"] for r in rs for t in r["after"])
            before = mean(t["correct"] for r in rs for t in r["before"])
            parts.append(f"{c} {pc(before, 0)} → {pc(after, 0)}")
            if not (after >= 0.8 and before <= 0.2):
                verdict = "Not supported"
        summary_rows.append(("H17", "A validated concept becomes a skill: ≥ 80 % after, "
                             "≤ 20 % before", "; ".join(parts), verdict))
    if "resources" in sections:
        Rs = sections["resources"]
        idle = Rs["idle_rss_median_mb"]
        sl = Rs["slice"]
        summary_rows.append(("H18 (a)", "Idle memory ≤ 150 MB", f"{fmt(idle, 1)} MB",
                             "Supported" if idle <= 150 else "Not supported"))
        peak = sl["peak_end_mb"]
        summary_rows.append(("H18 (b)", "Peak during the light slice ≤ 500 MB",
                             f"{fmt(peak, 1)} MB",
                             "Supported" if peak is not None and peak <= 500 else "Not supported"))
        d95 = sl["dispatch"]["learn_true"]["p95_ms"]
        summary_rows.append(("H18 (c)", "Known-skill dispatch p95 ≤ 100 ms", f"{fmt(d95, 2)} ms",
                             "Supported" if d95 <= 100 else "Not supported"))
    w("## Summary")
    w("")
    w("| Hypothesis | Prediction | Result | Label |")
    w("|---|---|---|---|")
    for h, claim, res, lab in summary_rows:
        w(f"| {h} | {claim} | {res} | **{lab}** |")
    w("")

    # ----------------------------------------------------------------- H11
    if "concepts" in sections:
        A = sections["concepts"]
        p = A["primary"]
        w("## 1. H11 — concepts learned as executable predicates")
        w("")
        w(f"Expressible concepts (the reference ACR program agrees with the Python reference "
          f"on every training and test value of every seed): **{len(A['expressible'])} of "
          f"{len(A['by_concept'])}**. Primary analysis at k = 4 over {p['n']} (concept, seed) "
          f"pairs:")
        w("")
        w(f"- mean held-out accuracy **{fmt(p['mean'])}**; HDC prototype {fmt(p['hdc_mean'])}; "
          f"1-NN (difflib) {fmt(p['nn_mean'])}; chance 0.5 (balanced test sets);")
        w(f"- difference against HDC {ci(p['vs_hdc'])}, against 1-NN {ci(p['vs_nn'])} (paired "
          f"bootstrap, 95 % CI);")
        w(f"- learned exactly (accuracy 1.0): {p['exact']} of {p['n']}; no definition found: "
          f"{p['no_definition']};")
        w(f"- sensitivity, abstention scored 0.5: mean {fmt(p['mean_abstain_as_half'])}.")
        w("")
        w("| k | Atlas | HDC prototype | 1-NN | CPU-s per concept | candidates |")
        w("|---|---|---|---|---|---|")
        for k in KS:
            b = A["by_k"][k]
            w(f"| {k} + {k} | {fmt(b['atlas'])} | {fmt(b['hdc'])} | {fmt(b['nn'])} | "
              f"{fmt(b['cpu_s'], 2)} | {b['candidates']:,.0f} |")
        w("")
        w("Per concept (mean over seeds; definitions at k = 4 for each seed):")
        w("")
        w("| Concept | Expressible | k=2 | k=4 | k=8 | HDC k=4 | 1-NN k=4 | Definitions at k = 4 (seeds 7, 11, 23) |")
        w("|---|---|---|---|---|---|---|---|")
        for name, *_ in CONCEPTS:
            if name not in A["rows"]:
                continue
            rows = A["rows"][name]
            defs = "; ".join(f"`{h['definition']}`" if h["definition"] else "*none*"
                             for h in rows[4])
            ex = "yes" if name in A["expressible"] else "no"
            w(f"| {name} | {ex} | {fmt(mean(h['acc'] for h in rows[2]), 2)} | "
              f"{fmt(mean(h['acc'] for h in rows[4]), 2)} | "
              f"{fmt(mean(h['acc'] for h in rows[8]), 2)} | "
              f"{fmt(mean(h['hdc'] for h in rows[4]), 2)} | {fmt(mean(h['nn'] for h in rows[4]), 2)} | "
              f"{defs} |")
        w("")
        nonex = [c for c in A["by_concept"] if c not in A["expressible"]]
        if nonex:
            w("Concepts that are not expressible, reported apart (exploratory prediction: no "
              "definition, or one that validation contradicts; accuracy below 0.90):")
            w("")
            for c in nonex:
                r0 = A["by_concept"][c][0]
                statuses = ", ".join(sorted({h["status"] for r in A["by_concept"][c] for h in r["h11"]}))
                best = max(h["acc"] for r in A["by_concept"][c] for h in r["h11"])
                w(f"- **{c}**: {r0['reason']}. Validation statuses: {statuses}; best accuracy "
                  f"{fmt(best, 2)}.")
            w("")
        # ------------------------------------------------------------- H12
        w("## 2. H12 — query by committee against random queries")
        w("")
        w("Start: 2 positive and 2 negative examples (the k = 2 training set); pool of 300 "
          "unlabelled values; the oracle is the reference function.")
        w("")
        w("| Queries | n | QBC | random | QBC − random (95 % CI) | labels QBC actually asked |")
        w("|---|---|---|---|---|---|")
        for q in (2, 4):
            h = A["h12"][q]
            if not h["n"]:
                continue
            w(f"| {q} | {h['n']} | {fmt(h['qbc'])} | {fmt(h['random'])} | {ci(h['diff'])} | "
              f"{fmt(h['qbc_labels_used'], 2)} |")
        w("")

    # ------------------------------------------------------------- H13/14
    if "hdc" in sections:
        H = sections["hdc"]
        w("## 3. H13 and H14 — hypervectors: similarity, meaning and cost")
        w("")
        w(f"D = {H['dim']:,} bits. Words: {H['words']} distinct words of 4–14 letters from "
          f"`README.md` ({H['words_by_lang']['en']}) and `README.pt-BR.md` "
          f"({H['words_by_lang']['pt']}). One random edit per word and seed (3 seeds).")
        w("")
        w("**(a) Similarity after one typo**, character trigrams with boundary marks:")
        w("")
        w("| Letters | n | Hamming similarity (mean ± sd) | Hamming ≥ 0.82 | cosine (mean ± sd) | cosine ≥ 0.82 |")
        w("|---|---|---|---|---|---|")
        for b in ("4-5", "6-7", "8-9", "10-14"):
            hm, cs = H["typo"]["char3"]["hamming"].get(b), H["typo"]["char3"]["cosine"].get(b)
            if hm:
                w(f"| {b} | {hm['n']} | {fmt(hm['mean'])} ± {fmt(hm['sd'])} | "
                  f"{pc(hm['frac_ge_082'])} | {fmt(cs['mean'])} ± {fmt(cs['sd'])} | "
                  f"{pc(cs['frac_ge_082'])} |")
        u = H["unrelated_cosine_char3"]
        w("")
        w(f"Unrelated word pairs, for scale: cosine {fmt(u['mean'])} ± {fmt(u['sd'])} "
          f"(Hamming similarity ≈ 0.5 + cosine/2).")
        w("")
        w("Sensitivity (mean Hamming similarity / mean cosine, by encoding):")
        w("")
        w("| Encoding | 4–5 | 6–7 | 8–9 | 10–14 |")
        w("|---|---|---|---|---|")
        for key in ("char2", "char3", "char4", "byte3"):
            hm, cs = H["typo"][key]["hamming"], H["typo"][key]["cosine"]
            cells = " | ".join(f"{fmt(hm[b]['mean'], 2)} / {fmt(cs[b]['mean'], 2)}"
                               for b in ("4-5", "6-7", "8-9", "10-14") if b in hm)
            w(f"| {key} | {cells} |")
        w("")
        w("By kind of edit (character trigrams, mean cosine): " + "; ".join(
            f"{k} {fmt(v['mean'])}" for k, v in sorted(H["typo_by_kind_char3"]["cosine"].items())) + ".")
        w("")
        w("**(b) Similarity against meaning.** Cosine similarity of 15 + 15 word pairs per "
          "language. AUC = probability that a same-meaning pair is more similar than a "
          "different-meaning pair; 0.5 is no information, 0 is perfectly inverted.")
        w("")
        w("| Encoding | Language | same meaning (mean) | one letter apart, different meaning (mean) | AUC |")
        w("|---|---|---|---|---|")
        for key in ("char3", "byte3", "difflib_ratio"):
            for lang, v in H["meaning"][key].items():
                w(f"| {key} | {lang} | {fmt(v['same_mean'])} | {fmt(v['different_mean'])} | "
                  f"{fmt(v['auc'])} |")
        w("")
        c = H["cost"]
        w(f"**H14 (a) Cost.** Encoding `README.md` ({c['bytes']:,} bytes) as byte trigrams: "
          f"{fmt(c['hdc_wall_s'], 3)} s wall ({fmt(c['hdc_cpu_s'], 3)} CPU-s), "
          f"{fmt(c['hdc_us_per_byte'], 2)} µs per byte. `str.split` of the same text: "
          f"{1e3 * c['split_wall_s']:.3f} ms. Ratio (wall): **{c['ratio_wall']:,.0f}×**. A "
          f"regular-expression word tokeniser takes {1e3 * c['regex_wall_s']:.3f} ms.")
        w("")
        lk = H["lookup"]
        w(f"**H14 (b) Typo-tolerant lookup** (exploratory). Vocabulary {lk['vocabulary']:,} "
          f"words; {lk['queries']} queries with one random edit ({lk['excluded_typo_is_a_word']} "
          f"excluded because the typo is itself a vocabulary word). HDC index: "
          f"{lk['index_mb']} MB, built in {lk['index_build_s']} s.")
        w("")
        w("| Method | top-1 | p50 | p95 |")
        w("|---|---|---|---|")
        for m in ("hdc", "difflib"):
            v = lk[m]
            w(f"| {m} | {pc(v['top1'])} | {fmt(v['p50_ms'], 2)} ms | {fmt(v['p95_ms'], 2)} ms |")
        w("")

    # ----------------------------------------------------------------- H15
    if "compiler" in sections:
        C = sections["compiler"]
        w("## 4. H15 — the controlled compiler")
        w("")
        w(f"{C['n']} scored sentences, language detected automatically. Latency per sentence: "
          f"p50 {fmt(C['latency']['p50_ms'], 2)} ms, p95 {fmt(C['latency']['p95_ms'], 2)} ms.")
        w("")
        w("| Category | n | correct | abstained | misread |")
        w("|---|---|---|---|---|")
        for cat, v in C["by_category"].items():
            w(f"| {cat} | {v['n']} | {v['correct']} | {v['abstained']} | {v['misread']} |")
        w("")
        w(f"For out-of-scope sentences, *correct* means abstained. Language detected correctly "
          f"for {pc(C['lang_accuracy'])} of the {C['lang_read']} sentences read. Core accuracy "
          f"is not evidence of understanding: the grammar was written for those constructions.")
        w("")
        mis = [i for i in C["items"] if i["outcome"] == "misread"]
        if mis:
            w("Misreadings:")
            w("")
            for i in mis:
                w(f"- ({i['category']}) \"{i['text']}\" → `{i['got']}`; expected `{i['expected']}`")
            w("")
        par = [i for i in C["items"] if i["category"] == "paraphrase"]
        w("Paraphrases:")
        w("")
        for i in par:
            got = "abstained: " + i["reason"] if i["got"] == "ABSTAIN" else f"`{'; '.join(i['got'])}`"
            label = i["outcome"] + (" (abstention expected)" if i["expected"] == "ABSTAIN" else "")
            w(f"- **{label}** — \"{i['text']}\" → {got}")
        w("")

    # ----------------------------------------------------------------- H16
    if "reasoner" in sections:
        R = sections["reasoner"]
        w("## 5. H16 — deduction at scale, and local contradictions")
        w("")
        w("Synthetic IT inventory: servers in production or test, each on one storage unit, "
          "applications depending on two servers. Six rules: production → critical; "
          "production → requires daily backup; test → not critical; transitive dependency; "
          "dependency on a critical server → critical dependency; not critical → may be "
          "patched any time.")
        w("")
        w("| Facts | Literals | Rounds | Closure CPU-s (median of 3) | ask p50 / p95 | explain p50 / p95 | first answer after a new fact, p50 |")
        w("|---|---|---|---|---|---|---|")
        for n, v in R["sizes"].items():
            w(f"| {int(n):,} | {v['literals']:,} | {v['rounds']} | {fmt(v['closure_cpu_median_s'], 3)} | "
              f"{fmt(v['ask']['p50_ms'], 3)} / {fmt(v['ask']['p95_ms'], 3)} ms | "
              f"{fmt(v['explain']['p50_ms'], 3)} / {fmt(v['explain']['p95_ms'], 3)} ms | "
              f"{fmt(v['first_answer_after_tell']['p50_ms'], 1)} ms |")
        w("")
        w("Contradictions: 1 % of the servers (all in production) were also stated *not "
          "critical*. Every answer was compared before and after:")
        w("")
        w("| Facts | Conflicted servers | Answers compared | Changed: mention a conflicted server | Changed: derived from one | Changed: unrelated |")
        w("|---|---|---|---|---|---|")
        for n, v in R["sizes"].items():
            cf = v["conflict"]
            w(f"| {int(n):,} | {cf['conflicted_servers']} | {cf['atoms_compared']:,} | "
              f"{cf['changed_mentioning_conflicted']} | {cf['changed_dependent']} | "
              f"**{cf['changed_unrelated']}** |")
        w("")
        ch = R["chain"]
        w(f"Exploratory, budget: a chain of {ch['links']:,} links whose full transitive closure "
          f"has {ch['full_closure_size']:,} facts. With `max_derived` = {ch['max_derived']:,} "
          f"the closure stopped after {ch['rounds']} rounds and {ch['derived']:,} derived facts "
          f"({ch['cpu_s']} CPU-s), complete = {ch['complete']}. A near atom is answered "
          f"`{ch['near']}`; a far one `{ch['far']}`.")
        w("")

    # ----------------------------------------------------------------- H17
    if skills:
        w("## 6. H17 — a validated concept becomes a new skill")
        w("")
        w("For each concept and seed: formed from 4 + 4 examples, validated on 100 + 100 "
          "held-out values, offered to the evolution gate with 4 usage tasks built from the "
          "validation values, then 20 new tasks (10 *filter*, 10 *count*, 5 visible and 3 "
          "hidden examples each, fresh values) solved by the promoted library (*after*) and by "
          "the innate library (*before*). Correct = reproduces the visible and the hidden "
          "examples.")
        w("")
        w("| Concept | Seed | Definition | Validation | Gate | Operator | Before | After |")
        w("|---|---|---|---|---|---|---|---|")
        for r in skills:
            b = sum(t["correct"] for t in r["before"])
            a = sum(t["correct"] for t in r["after"])
            w(f"| {r['concept']} | {r['seed']} | `{r['definition']}` | "
              f"{fmt(r['validation']['accuracy'], 3)} ({r['validation']['status']}) | "
              f"{r['gate']['decision']} | {r['operator'] or '—'} | {b}/{len(r['before'])} | "
              f"{a}/{len(r['after'])} |")
        w("")
        progs = sorted({t["program"] for r in skills for t in r["after"] if t["correct"]})
        if progs:
            w("Programs found after promotion: " + ", ".join(f"`{p}`" for p in progs[:8]) + ".")
            w("")
        fails = [(r["concept"], r["seed"], t) for r in skills if r["gate"]["accepted"]
                 for t in r["after"] if not t["correct"]]
        if fails:
            w("Tasks answered wrongly after a successful promotion (visible examples reproduced, "
              "hidden ones not):")
            w("")
            for c, sd, t in fails:
                w(f"- {c}, seed {sd}: `{t['task']}` answered by `{t['program']}`")
            w("")
        refine = sorted((load(p) for p in (raw / "refine").glob("*.json")),
                        key=lambda r: (r["concept"], r["seed"])) \
            if (raw / "refine").exists() else []
        if refine:
            w("**Exploratory follow-up, added after the first run (not pre-registered).** The "
              "same 9 runs, with the refine cycle the learner provides: while validation finds "
              "an error, refine with its first counterexample (at most 3 rounds); then check on "
              "100 + 100 values that the loop never saw, promote only if that check validates, "
              "and solve the same 20 tasks. Code SHA-256 of the follow-up: "
              f"`{refine[0]['code_sha256']}`, run {refine[0]['time']}.")
            w("")
            w("| Concept | Seed | Refinements | Definitions (first → last) | Independent check | Gate | After |")
            w("|---|---|---|---|---|---|---|")
            for r in refine:
                defs = " → ".join(f"`{st['definition']}`" for st in r["steps"])
                a = sum(t["correct"] for t in r["after"])
                w(f"| {r['concept']} | {r['seed']} | {r['refinements']} | {defs} | "
                  f"{fmt(r['check']['accuracy'], 3)} ({r['check']['status']}) | "
                  f"{r['gate']['decision']} | {a}/{len(r['after'])} |")
            w("")
            for c in SKILL_CONCEPTS:
                rs = [r for r in refine if r["concept"] == c]
                if rs:
                    w(f"- {c}: {pc(mean(t['correct'] for r in rs for t in r['after']), 0)} of the "
                      f"tasks correct after promotion, with refinement.")
            w("")

    # ----------------------------------------------------------------- H18
    if "resources" in sections:
        Rs = sections["resources"]
        sl = Rs["slice"]
        w("## 7. H18 — resources")
        w("")
        w("Each measurement runs in a fresh Python process.")
        w("")
        w("| Measurement | Value |")
        w("|---|---|")
        w(f"| Interpreter alone (after importing the meter) | "
          f"{fmt(statistics.median(i['interpreter_rss_mb'] for i in Rs['idle']), 1)} MB |")
        w(f"| **Idle**: core imported; Atlas, knowledge base, compiler, learner and session "
          f"created (median of {len(Rs['idle'])}) | **{fmt(Rs['idle_rss_median_mb'], 1)} MB** |")
        w(f"| Start-up time to that state | {fmt(statistics.median(i['startup_s'] for i in Rs['idle']), 2)} s |")
        w(f"| Light slice: 1,000-fact knowledge base, then the H17 steps for *palindrome* (seed 7): "
          f"resident after | {fmt(sl['rss_after_slice_mb'], 1)} MB |")
        w(f"| **Peak** during the slice and the dispatch test | **{fmt(sl['peak_end_mb'], 1)} MB** |")
        d = sl["dispatch"]
        w(f"| **Known-skill dispatch** (recall; `solve` as called by the app, which also records "
          f"the episode), p50 / p95 | {fmt(d['learn_true']['p50_ms'], 2)} / "
          f"**{fmt(d['learn_true']['p95_ms'], 2)} ms** |")
        w(f"| Dispatch without recording (`learn=False`), p50 / p95 | "
          f"{fmt(d['learn_false']['p50_ms'], 2)} / {fmt(d['learn_false']['p95_ms'], 2)} ms |")
        w(f"| Strategies over the 200 dispatches | {d['strategies']} |")
        w("")

    # --------------------------------------------------------------- slice
    if "slice" in sections:
        S = sections["slice"]
        w("## 8. The vertical slice, as a transcript")
        w("")
        w("A fresh session, in Portuguese, from statements to explanations, a contradiction, "
          "abstentions, a concept learned from stated examples, its promotion, and a new task "
          "that needs it. Recorded by the runner; nothing below was edited. The held-out words "
          "used for validation carry labels computed by a reference function, standing in for "
          "a user.")
        w("")
        w("```text")
        for t in S["turns"]:
            w(f"> {t['in']}")
            if t["readings"]:
                w(f"  [CIR] {' ; '.join(t['readings'])}")
            for r in t["replies"]:
                for line in str(r).splitlines():
                    w(f"  {line}")
            for n in t["notes"]:
                w(f"  (note) {n}")
        w("```")
        w("")
        cc = S["concept"]
        w(f"Concept: `{cc['definition']}`, validated on {cc['validation']['n']} held-out words "
          f"(accuracy {fmt(cc['validation']['accuracy'], 3)}). Gate: **{cc['gate']}** "
          f"({cc['reason']}); operator `{cc['operator']}`.")
        w("")
        ex = S["new_task"]["examples"][:3]
        w("New task (first visible examples): " + "; ".join(
            f"{e[0]} → {e[1]}" for e in ex) + ".")
        w("")
        w(f"- Promoted library: correct = {S['after']['correct']}, program "
          f"`{S['after']['program']}`, {S['after']['candidates']:,} candidates.")
        w(f"- Innate library: correct = {S['before']['correct']}, program "
          f"`{S['before']['program']}`, {S['before']['candidates']:,} candidates.")
        w("")
    return "\n".join(L) + "\n"


# ==================================================================== main
def run_pool(fn, jobs, workers: int, out_dir: pathlib.Path, label: str) -> None:
    todo = [j for j in jobs if not (out_dir / f"{j[0]}-{j[1]}.json").exists()]
    if not todo:
        print(f"{label}: cached", flush=True)
        return
    t0 = time.time()
    print(f"{label}: {len(todo)} job(s), {workers} worker(s)", flush=True)
    with Pool(workers, maxtasksperchild=1) as pool:
        for rec in pool.imap_unordered(fn, todo):
            dump(out_dir / f"{rec['concept']}-{rec['seed']}.json", rec)
            print(f"  [{time.time() - t0:6.0f}s] {rec['concept']} seed {rec['seed']} "
                  f"({rec['job_wall_s']} s)", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", nargs="+", choices=SECTIONS)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--force", action="store_true", help="ignore cached raw results")
    ap.add_argument("--quick", action="store_true", help="tiny smoke test, written to quick/")
    ap.add_argument("--report", action="store_true", help="only rebuild the report")
    ap.add_argument("--probe", choices=["slice"], help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.probe == "slice":
        print(json.dumps(slice_probe(), default=str))
        return
    raw = raw_dir(args.quick)
    report_path = raw / "REPORT.md" if args.quick else OUT / "REPORT.md"
    if args.report:
        report_path.write_text(make_report(raw), encoding="utf-8")
        print(f"report written: {report_path}")
        return
    raw.mkdir(parents=True, exist_ok=True)
    if args.force:
        for p in list(raw.rglob("*.json")):
            p.unlink()
    meta_path = raw / "meta.json"
    if not meta_path.exists():
        dump(meta_path, {"environment": environment(), "git": git_state(),
                         "code_sha256": code_fingerprint(),
                         "started": time.strftime("%Y-%m-%d %H:%M:%S"),
                         "workers": args.workers, "quick": args.quick})
    sections = args.only or SECTIONS
    seeds = (7,) if args.quick else SEEDS
    names = QUICK_CONCEPTS if args.quick else [c[0] for c in CONCEPTS]
    t0 = time.time()
    if "concepts" in sections:
        run_pool(concept_job, [(n, s, args.quick) for n in names for s in seeds],
                 args.workers, raw / "concepts", "concepts")
    if "skills" in sections:
        skill_names = SKILL_CONCEPTS[:1] if args.quick else SKILL_CONCEPTS
        run_pool(skill_job, [(n, s, args.quick) for n in skill_names for s in seeds],
                 args.workers, raw / "skills", "skills")
    if "refine" in sections:
        skill_names = SKILL_CONCEPTS[:1] if args.quick else SKILL_CONCEPTS
        run_pool(refine_job, [(n, s, args.quick) for n in skill_names for s in seeds],
                 args.workers, raw / "refine", "refine (exploratory)")
    for name, fn in (("hdc", run_hdc), ("compiler", run_compiler), ("reasoner", run_reasoner),
                     ("resources", run_resources), ("slice", run_slice)):
        if name not in sections:
            continue
        path = raw / f"{name}.json"
        if path.exists():
            print(f"{name}: cached", flush=True)
            continue
        s0 = time.time()
        print(f"{name}: running", flush=True)
        dump(path, fn(args.quick))
        print(f"{name}: done in {time.time() - s0:.0f} s", flush=True)
    print(f"all sections done in {time.time() - t0:.0f} s", flush=True)
    if not args.quick and not args.only:
        (OUT / "REPORT.md").write_text(make_report(raw), encoding="utf-8")
        print("report written", flush=True)


if __name__ == "__main__":
    main()
