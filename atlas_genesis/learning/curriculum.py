"""Procedural curriculum: tasks generated from hidden programs.

Tasks are produced by sampling a *hidden* ACR program, running it on random
inputs and keeping only the input/output pairs. The solver never sees the
program (it is stored in ``task.meta`` for analysis only). Because programs
are sampled freshly from a seed, answers cannot be memorised in advance, and
train / validation / test splits are disjoint at the level of programs.

Four domains share one representation: integer lists, strings, integers and
small grids (ARC-like). Two task distributions are provided:

* ``structured=True``  - stages are drawn partly from a fixed set of latent
  *motifs* (multi-step idioms such as "sort descending" or "sum of f(x)").
  This models the hypothesis that the world has reusable structure.
* ``structured=False`` - control distribution: only primitive stages, drawn
  uniformly. Abstraction learning is expected to help less here; we measure
  it instead of assuming it.
"""
from __future__ import annotations

import random
from typing import Callable, Dict, List, Optional, Sequence

from ..compiler.library import Library
from ..core.task import Task
from ..representation.expr import app, const, fval, inp, size, to_sexpr
from ..representation.interpreter import compile_program

X = inp(0)
F = fval
C = const
_LIB = Library()

INT_FUNCS = [F("double"), F("square"), F("inc"), F("dec"), F("negate"), F("abs"),
             app("plus_k", C(2)), app("plus_k", C(3)), app("times_k", C(3))]
INT_PREDS = [F("is_even"), F("is_odd"), F("is_pos"), F("is_neg"),
             app("gt_k", C(2)), app("lt_k", C(3)), app("not_f", F("is_zero"))]
CHAR_FUNCS = [F("upper"), F("lower")]
CHAR_PREDS = [F("is_alpha"), F("is_digit"), F("is_upper"), F("is_lower"),
              app("not_f", F("is_space"))]
GRID_CELL_FUNCS = [F("inc"), F("double"), app("plus_k", C(2)), F("square")]


# ------------------------------------------------------------------ stages
def _seq_stages(funcs, preds, rng: random.Random, structured: bool):
    prim = [
        lambda e: app("map", rng.choice(funcs), e),
        lambda e: app("filter", rng.choice(preds), e),
        lambda e: app("sort", e),
        lambda e: app("reverse", e),
        lambda e: app("unique", e),
        lambda e: app("take", C(rng.choice([1, 2, 3])), e),
        lambda e: app("drop", C(rng.choice([1, 2])), e),
    ]
    motifs = [
        lambda e: app("reverse", app("sort", e)),                         # sort descending
        lambda e: app("take", C(rng.choice([2, 3])), app("reverse", app("sort", e))),  # top-k
        lambda e: app("map", rng.choice(funcs), app("filter", rng.choice(preds), e)),  # select-transform
        lambda e: app("unique", app("sort", e)),                          # distinct sorted
        lambda e: app("append", e, app("reverse", e)),                    # mirror / palindrome
    ]
    if not structured:
        return lambda: rng.choice(prim)
    return lambda: rng.choice(motifs) if rng.random() < 0.55 else rng.choice(prim)


def _seq_reducers(funcs, preds, rng: random.Random, structured: bool, numeric: bool):
    prim = [lambda e: app("length", e), lambda e: app("count", rng.choice(preds), e)]
    if numeric:
        prim += [lambda e: app("sum", e), lambda e: app("maximum", e),
                 lambda e: app("minimum", e), lambda e: app("head", e)]
    motifs = [lambda e: app("count", rng.choice(preds), e)]
    if numeric:
        motifs += [lambda e: app("sum", app("map", rng.choice(funcs), e)),   # sum of f(x)
                   lambda e: app("head", app("reverse", app("sort", e)))]  # maximum via sort
    if not structured:
        return lambda: rng.choice(prim)
    return lambda: rng.choice(motifs) if rng.random() < 0.5 else rng.choice(prim)


def gen_list(rng, n_stages, structured=True):
    stage = _seq_stages(INT_FUNCS, INT_PREDS, rng, structured)
    e = X
    for _ in range(n_stages):
        e = stage()(e)
    if rng.random() < 0.4:
        e = _seq_reducers(INT_FUNCS, INT_PREDS, rng, structured, True)()(e)
    return e


def gen_string(rng, n_stages, structured=True):
    stage = _seq_stages(CHAR_FUNCS, CHAR_PREDS, rng, structured)
    e = X
    for _ in range(n_stages):
        e = stage()(e)
    if rng.random() < 0.25:
        e = _seq_reducers(CHAR_FUNCS, CHAR_PREDS, rng, structured, False)()(e)
    return e


def gen_integer(rng, n_stages, structured=True):
    unary = ["inc", "dec", "double", "square", "negate", "halve"]
    if structured and rng.random() < 0.6:
        # range-based motifs shared with the list domain
        body = rng.choice([
            lambda r: app("map", rng.choice(INT_FUNCS), r),
            lambda r: app("filter", rng.choice(INT_PREDS), r),
            lambda r: app("map", rng.choice(INT_FUNCS), app("filter", rng.choice(INT_PREDS), r)),
            lambda r: r,
        ])(app("range", X))
        red = rng.choice(["sum", "length", "maximum", "sum"])
        e = app(red, body)
        for _ in range(max(0, n_stages - 2)):
            e = app(rng.choice(unary), e)
        return e
    e = X
    for _ in range(n_stages):
        if rng.random() < 0.3:
            e = app(rng.choice(["add", "mul", "sub"]), e, rng.choice([X, C(rng.choice([1, 2, 3]))]))
        else:
            e = app(rng.choice(unary), e)
    return e


def gen_grid(rng, n_stages, structured=True):
    prim = [
        lambda g: app("reverse", g),                                  # vertical flip
        lambda g: app("map", F("reverse"), g),                        # horizontal flip
        lambda g: app("transpose", g),
        lambda g: app("map", app("mapf", rng.choice(GRID_CELL_FUNCS)), g),  # recolour
        lambda g: app("map", F("sort"), g),
        lambda g: app("take", C(2), g),
    ]
    motifs = [
        lambda g: app("map", F("reverse"), app("transpose", g)),      # rotate 90
        lambda g: app("reverse", app("map", F("reverse"), g)),        # rotate 180
        lambda g: app("append", g, app("reverse", g)),                # vertical mirror
    ]
    e = X
    for _ in range(n_stages):
        pool = motifs if (structured and rng.random() < 0.55) else prim
        e = rng.choice(pool)(e)
    if rng.random() < 0.2:
        e = app(rng.choice(["sum", "maximum"]), app("flatten", e))
    return e


GENERATORS: Dict[str, Callable] = {
    "list": gen_list, "string": gen_string, "integer": gen_integer, "grid": gen_grid}


# ------------------------------------------------------------------ inputs
def sample_input(domain: str, rng: random.Random):
    if domain == "list":
        return tuple(rng.randint(-9, 9) for _ in range(rng.randint(4, 7)))
    if domain == "string":
        alphabet = "abcdefghxyzABCDXYZ0123 "
        return tuple(rng.choice(alphabet) for _ in range(rng.randint(5, 9)))
    if domain == "integer":
        return rng.randint(1, 12)
    if domain == "grid":
        h, w = rng.randint(2, 4), rng.randint(2, 4)
        return tuple(tuple(rng.randint(0, 9) for _ in range(w)) for _ in range(h))
    raise KeyError(domain)


def make_task(name: str, domain: str, program, rng: random.Random,
              n_visible: int = 5, n_hidden: int = 5) -> Optional[Task]:
    f = compile_program(program, _LIB)
    examples = []
    tries = 0
    while len(examples) < n_visible + n_hidden and tries < 300:
        tries += 1
        x = sample_input(domain, rng)
        try:
            y = f(x)
        except Exception:  # noqa: BLE001
            continue
        if isinstance(y, tuple) and len(y) > 24:
            continue
        if isinstance(y, int) and not isinstance(y, bool) and abs(y) > 10_000:
            continue
        examples.append(((x,), y))
    if len(examples) < n_visible + n_hidden:
        return None
    outs = [y for _, y in examples]
    if len({repr(y) for y in outs}) <= 2:
        return None                                   # (near-)constant output
    if all(y == x[0] for x, y in examples):
        return None                                   # identity
    if sum(1 for y in outs if y == ()) > len(outs) // 3:
        return None                                   # mostly empty
    return Task(name, examples[:n_visible], domain=domain, hidden=examples[n_visible:],
                meta={"program": to_sexpr(program), "size": size(program)})


def generate(domain: str, n: int, seed: int, stages: Sequence[int], structured: bool = True,
             exclude: Optional[set] = None, prefix: str = "", n_visible: int = 5) -> List[Task]:
    rng = random.Random(seed)
    exclude = set() if exclude is None else exclude
    out: List[Task] = []
    attempts = 0
    while len(out) < n and attempts < n * 200:
        attempts += 1
        prog = GENERATORS[domain](rng, rng.choice(list(stages)), structured)
        text = to_sexpr(prog)
        if text in exclude:
            continue
        t = make_task(f"{prefix}{domain}-{seed}-{len(out):03d}", domain, prog, rng,
                      n_visible=n_visible)
        if t is None:
            continue
        exclude.add(text)
        out.append(t)
    return out


def build_suite(seed: int = 7, domains: Sequence[str] = ("list", "string", "integer", "grid"),
                rounds: int = 3, train_per_domain: int = 8, val_per_domain: int = 4,
                test_per_domain: int = 10, structured: bool = True,
                n_visible: int = 5) -> dict:
    """Disjoint train (per round, increasing difficulty) / validation / test."""
    seen: set = set()
    train = []
    for r in range(rounds):
        stages = list(range(1, min(r + 2, 3) + 1))
        batch = []
        for i, d in enumerate(domains):
            batch += generate(d, train_per_domain, seed * 1000 + r * 37 + i, stages,
                              structured, seen, prefix=f"r{r + 1}-", n_visible=n_visible)
        train.append(batch)
    validation = []
    for i, d in enumerate(domains):
        validation += generate(d, val_per_domain, seed * 7919 + i, [2, 3], structured,
                               seen, prefix="val-", n_visible=n_visible)
    test = []
    for i, d in enumerate(domains):
        test += generate(d, test_per_domain, seed * 104729 + i, [2, 3], structured,
                         seen, prefix="test-", n_visible=n_visible)
    return {"train": train, "validation": validation, "test": test}
