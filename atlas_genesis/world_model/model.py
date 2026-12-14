"""Evolving world model built from the same cognitive machinery.

The effect of each action is learned as an ACR *program* mapping a state to
the next state - induced by the same reasoning engine, stored in the same
memory and helped by the same library of abstractions that Atlas Genesis uses
for every other problem. There is no separate "world-model network".

Causal grounding: the model is learned from *interventions* - the system
chooses a state, performs an action and observes the result - not from
passive co-occurrence. When competing hypotheses explain the observations
equally well, the engine returns a disambiguating input and the model runs
that experiment (active learning) instead of guessing.

Capabilities: prediction, multi-step simulation, planning by search over
predicted states, and counterfactual comparison ("what if at step k we had
done B instead of A?").

Scope (v0.1): deterministic, fully observable environments whose states are
ACR values. Stochastic dynamics, partial observability and causal discovery
from observational data are open problems listed in the roadmap.
"""
from __future__ import annotations

from collections import deque
from typing import Callable, Dict, Hashable, List, Optional, Sequence, Tuple

from ..core.task import Task
from ..representation.interpreter import compile_program


class WorldModel:
    def __init__(self, atlas, name: str = "world"):
        self.atlas = atlas
        self.name = name
        self.observations: Dict[str, List[Tuple]] = {}
        self.programs: Dict[str, tuple] = {}
        self.confidence: Dict[str, float] = {}
        self._compiled: Dict[str, Callable] = {}
        self.experiments: List[dict] = []

    # ------------------------------------------------------------ learning
    def observe(self, state, action: str, next_state) -> None:
        obs = self.observations.setdefault(action, [])
        if (state, next_state) not in obs:
            obs.append((state, next_state))

    def induce(self, action: str):
        obs = self.observations.get(action, [])
        if not obs:
            raise ValueError(f"no observations for action {action!r}")
        task = Task(f"{self.name}:{action}", [((s,), s2) for s, s2 in obs], domain="world")
        # A stored procedure that happens to fit a few observations is a
        # hypothesis, not knowledge: check it against competing programs so
        # that an experiment can settle the question.
        res = self.atlas.solve(task, learn=True, verify_reuse=True)
        if res.solved:
            self.programs[action] = res.program
            self.confidence[action] = res.confidence
            self._compiled[action] = compile_program(res.program, self.atlas.library)
        return res

    def explore(self, env: Callable, actions: Sequence[str], seed_states: Sequence,
                max_experiments: int = 3) -> List[dict]:
        """Learn each action by intervention, running disambiguating
        experiments while the hypotheses disagree."""
        log = []
        for a in actions:
            for s in seed_states:
                self.observe(s, a, env(s, a))
            res = self.induce(a)
            n = 0
            while res.solved and res.query is not None and n < max_experiments:
                probe = res.query[0]
                try:
                    outcome = env(probe, a)
                except Exception:  # noqa: BLE001 - invalid state for env
                    break
                self.observe(probe, a, outcome)
                self.experiments.append({"action": a, "state": probe, "observed": outcome})
                n += 1
                res = self.induce(a)
            log.append({"action": a, "solved": res.solved, "program": res.program_text,
                        "experiments": n, "confidence": res.confidence,
                        "limitation": res.limitation})
        return log

    # ---------------------------------------------------------- prediction
    def predict(self, state, action: str):
        f = self._compiled.get(action)
        if f is None:
            raise KeyError(f"action {action!r} has no learned model")
        return f(state)

    def simulate(self, state, plan: Sequence[str]) -> List:
        traj = [state]
        for a in plan:
            state = self.predict(state, a)
            traj.append(state)
        return traj

    def plan(self, start, goal: Callable[[object], bool], actions: Optional[Sequence[str]] = None,
             max_depth: int = 6, max_nodes: int = 50_000) -> Optional[List[str]]:
        """Breadth-first search over *predicted* states (shortest plan)."""
        actions = list(actions or self.programs)
        if goal(start):
            return []
        frontier = deque([(start, [])])
        seen = {_key(start)}
        while frontier and len(seen) < max_nodes:
            state, path = frontier.popleft()
            if len(path) >= max_depth:
                continue
            for a in actions:
                try:
                    nxt = self.predict(state, a)
                except Exception:  # noqa: BLE001 - action not applicable here
                    continue
                k = _key(nxt)
                if k in seen:
                    continue
                if goal(nxt):
                    return path + [a]
                seen.add(k)
                frontier.append((nxt, path + [a]))
        return None

    def counterfactual(self, start, plan: Sequence[str], step: int, alternative: str) -> dict:
        actual = self.simulate(start, plan)
        alt_plan = list(plan)
        alt_plan[step] = alternative
        cf = self.simulate(start, alt_plan)
        diverges = next((i for i, (x, y) in enumerate(zip(actual, cf)) if x != y), None)
        return {"actual": actual, "counterfactual": cf, "alternative_plan": alt_plan,
                "diverges_at": diverges, "same_outcome": actual[-1] == cf[-1]}

    def accuracy(self, env: Callable, states: Sequence, actions: Optional[Sequence[str]] = None) -> float:
        """Fraction of correct one-step predictions on held-out states."""
        actions = list(actions or self.programs)
        ok = n = 0
        for s in states:
            for a in actions:
                try:
                    truth = env(s, a)
                except Exception:  # noqa: BLE001
                    continue
                n += 1
                try:
                    ok += int(self.predict(s, a) == truth)
                except Exception:  # noqa: BLE001
                    pass
        return ok / n if n else 0.0


def _key(state) -> Hashable:
    return state
