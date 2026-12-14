"""CPU-first resource profiles.

Each profile bounds the reasoning engine for a class of machine. Within one
solve, the enumerator's value bank can never hold more entries than the
candidates evaluated (plus the level-1 entries), so the candidate tiers bound
both CPU time and the memory of a solve. ``max_entries`` is an independent
hard cap on the bank. The memory cost of a bank entry is measured by
``benchmarks/measure_memory.py``; the resulting worst case per profile is
reported in ``experiments/results/REPORT.md`` (section "Memory cost of the
search") and discussed in ``docs/runtime.md``.

``tiers`` are *cumulative* candidate budgets used by the Elastic Cognitive
Engine: cheap first, escalate only when needed.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class ResourceProfile:
    name: str
    ram_gb: float
    vcpus: int
    tiers: Tuple[int, ...]
    max_cost: int
    max_entries: int
    alt_budget_cap: int
    consolidation_corpus: int
    workers: int
    cpu_seconds_per_task: float

    @property
    def max_candidates(self) -> int:
        return self.tiers[-1]


PROFILES: Dict[str, ResourceProfile] = {
    "tiny-2gb": ResourceProfile("tiny-2gb", 2, 1, (2_000, 20_000, 150_000), 12,
                                300_000, 5_000, 120, 1, 20.0),
    "small-4gb": ResourceProfile("small-4gb", 4, 2, (2_000, 30_000, 300_000), 12,
                                 700_000, 10_000, 200, 2, 30.0),
    "medium-8gb": ResourceProfile("medium-8gb", 8, 4, (3_000, 50_000, 500_000), 14,
                                  1_500_000, 20_000, 300, 4, 45.0),
    "reference-12gb": ResourceProfile("reference-12gb", 12, 6, (5_000, 60_000, 700_000), 14,
                                      2_500_000, 30_000, 400, 6, 60.0),
    "large-16gb": ResourceProfile("large-16gb", 16, 8, (5_000, 80_000, 1_000_000), 16,
                                  3_500_000, 40_000, 600, 8, 90.0),
    # Small budgets for unit tests / CI.
    "test": ResourceProfile("test", 1, 1, (1_000, 10_000, 60_000), 10,
                            200_000, 2_000, 80, 1, 10.0),
}

DEFAULT_PROFILE = "reference-12gb"


def get_profile(name_or_profile) -> ResourceProfile:
    if isinstance(name_or_profile, ResourceProfile):
        return name_or_profile
    try:
        return PROFILES[name_or_profile]
    except KeyError:
        raise KeyError(f"unknown profile {name_or_profile!r}; "
                       f"available: {', '.join(PROFILES)}") from None
