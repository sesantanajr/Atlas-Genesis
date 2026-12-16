"""Functional, measurable metacognition.

* :class:`Calibrator` maps observable features of a solution to the
  probability that it is actually correct on unseen inputs. It starts from an
  explicit, documented prior and is updated online from feedback (logistic
  regression with L2, trained by SGD - no external libraries).
* :func:`brier` and :func:`calibration_error` measure how honest the
  confidence is. "Metacognition" here means exactly these measurable
  properties - nothing is claimed about awareness or experience.
* :class:`StrategyMonitor` keeps per-domain statistics of which strategy and
  which budget tier succeeded, used by the Elastic Cognitive Engine to decide
  whether escalating is expected to pay off.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence

FEATURES = ("bias", "size", "examples", "ambiguous", "behaviours", "abstraction",
            "recall", "reuse")

# Hand-set prior (documented in docs/metacognition.md): small programs, many
# examples and no observed ambiguity suggest a correct generalisation.
PRIOR_WEIGHTS = (1.2, -1.0, 1.0, -1.5, -0.4, 0.2, 0., 0.)
# Selected on synthetic integer sequences, see benchmarks/confidence_review.py.
# Do not apply this prior to unchecked programs, abstract operators or other input types.
SEQUENCE = "int_sequence_v1"
SEQUENCE_PRIOR = (4.297766, -0.053449, 1.805673, -4.678900, 0., .2, 0., 0.)


def features(size: int, n_examples: int, behaviours: int, uses_abstraction: bool,
             strategy: str) -> List[float]:
    return [
        1.0,
        size / 10.0,
        min(n_examples, 10) / 5.0,
        1.0 if behaviours > 1 else 0.0,
        math.log2(max(1, behaviours)),
        1.0 if uses_abstraction else 0.0,
        # Retain the two slots for old weight vectors. Retrieval is not evidence.
        0.0, 0.0,
    ]


def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


class Calibrator:
    def __init__(self, weights: Optional[Sequence[float]] = None, lr: float = 0.05,
                 l2: float = 1e-3):
        self.w = list(weights) if weights is not None else list(PRIOR_WEIGHTS)
        self.sequence = list(SEQUENCE_PRIOR)
        self.lr = lr
        self.l2 = l2
        self.n_updates = 0

    def predict(self, x: Sequence[float], stratum: str = "general") -> float:
        weights = self.sequence if stratum == SEQUENCE else self.w
        # Drop obsolete retrieval indicators even on a legacy feedback event.
        raw = _sigmoid(sum(wi * xi for wi, xi in zip(weights[:6], x[:6])))
        return min(.95, raw) if stratum == SEQUENCE else raw

    def update(self, x: Sequence[float], y: bool, stratum: str = "general") -> None:
        weights = self.sequence if stratum == SEQUENCE else self.w
        p = self.predict(x, stratum)
        g = p - (1.0 if y else 0.0)
        for i, xi in enumerate(x[:6]):
            weights[i] -= self.lr * (g * xi + self.l2 * weights[i])
        self.n_updates += 1

    def fit(self, X: Sequence[Sequence[float]], Y: Sequence[bool], epochs: int = 200) -> None:
        for _ in range(epochs):
            for x, y in zip(X, Y):
                self.update(x, y)

    def to_dict(self) -> dict:
        return {"w": list(self.w), "n_updates": self.n_updates, SEQUENCE: list(self.sequence)}

    @classmethod
    def from_dict(cls, d: Optional[dict]) -> "Calibrator":
        c = cls(d["w"] if d else None)
        if d and SEQUENCE in d:
            c.sequence = list(d[SEQUENCE])
        c.n_updates = d.get("n_updates", 0) if d else 0
        return c


def brier(ps: Sequence[float], ys: Sequence[bool]) -> Optional[float]:
    if not ps:
        return None
    return sum((p - (1.0 if y else 0.0)) ** 2 for p, y in zip(ps, ys)) / len(ps)


def calibration_error(ps: Sequence[float], ys: Sequence[bool], bins: int = 10) -> Optional[float]:
    """Expected calibration error (Naeini et al., 2015) with equal-width bins."""
    if not ps:
        return None
    total = 0.0
    n = len(ps)
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        idx = [i for i, p in enumerate(ps) if (lo <= p < hi) or (b == bins - 1 and p == 1.0)]
        if not idx:
            continue
        acc = sum(1.0 for i in idx if ys[i]) / len(idx)
        conf = sum(ps[i] for i in idx) / len(idx)
        total += abs(acc - conf) * len(idx) / n
    return total


def reliability_table(ps: Sequence[float], ys: Sequence[bool], bins: int = 5) -> List[dict]:
    rows = []
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        idx = [i for i, p in enumerate(ps) if (lo <= p < hi) or (b == bins - 1 and p == 1.0)]
        if idx:
            rows.append({"bin": f"{lo:.1f}-{hi:.1f}", "n": len(idx),
                         "confidence": round(sum(ps[i] for i in idx) / len(idx), 3),
                         "accuracy": round(sum(1 for i in idx if ys[i]) / len(idx), 3)})
    return rows


class StrategyMonitor:
    """Success statistics per (domain, tier) with a Beta(1, 1) prior."""

    def __init__(self, state: Optional[dict] = None):
        self.state: Dict[str, Dict[str, List[int]]] = state or {}

    def record(self, domain: str, tier: int, solved: bool) -> None:
        d = self.state.setdefault(domain, {})
        s = d.setdefault(str(tier), [0, 0])
        s[0] += int(solved)
        s[1] += 1

    def p_success(self, domain: str, tier: int) -> float:
        s = self.state.get(domain, {}).get(str(tier), [0, 0])
        return (s[0] + 1) / (s[1] + 2)

    def to_dict(self) -> dict:
        return self.state
