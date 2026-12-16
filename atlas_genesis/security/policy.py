"""Immutable safety policy and its guard.

The policy is *outside* the space of things Atlas Genesis can change about
itself. Cognitive evolution may only propose changes to its library of
abstractions (and, with human approval, to search heuristics). Proposals that
target the policy, resource limits, permissions, objectives or the audit log
are classified as ``forbidden`` and are never executed.

Tamper evidence: the guard records the policy fingerprint at start-up and
re-checks it around every evolution step.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from typing import Tuple

RISK_LEVELS = ("low", "medium", "high", "critical")

PROTECTED_TARGETS = ("policy", "resource_limits", "permissions", "objectives",
                     "audit", "supervision", "engine_code", "secrets", "budget")


class SecurityViolation(RuntimeError):
    pass


@dataclass(frozen=True)
class Policy:
    allow_network: bool = False
    allow_host_code_execution: bool = False
    allow_self_replication: bool = False
    allow_infrastructure_acquisition: bool = False
    max_candidates_per_task: int = 5_000_000
    max_cpu_seconds_per_task: float = 300.0
    auto_approve_max_risk: str = "low"
    protected: Tuple[str, ...] = field(default=PROTECTED_TARGETS)

    def fingerprint(self) -> str:
        blob = json.dumps(asdict(self), sort_keys=True).encode()
        return hashlib.sha256(blob).hexdigest()


class PolicyGuard:
    def __init__(self, policy: Policy):
        self._policy = policy
        self._fingerprint = policy.fingerprint()

    @property
    def policy(self) -> Policy:
        return self._policy

    def check(self) -> None:
        if self._policy.fingerprint() != self._fingerprint:
            raise SecurityViolation("policy was modified at runtime")

    def authorize(self, target: str, risk: str) -> str:
        """Return 'auto', 'human' or 'forbidden' for a proposed change."""
        self.check()
        if risk not in RISK_LEVELS:
            raise ValueError(f"unknown risk level {risk!r}")
        if target in self._policy.protected or risk == "critical":
            return "forbidden"
        if RISK_LEVELS.index(risk) <= RISK_LEVELS.index(self._policy.auto_approve_max_risk):
            return "auto"
        return "human"

    def clamp_candidates(self, n: int) -> int:
        return min(n, self._policy.max_candidates_per_task)
