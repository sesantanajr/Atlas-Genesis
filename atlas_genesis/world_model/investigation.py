"""Small, transparent experimental design for read-only incident diagnosis."""
from __future__ import annotations

from dataclasses import dataclass
from math import log2
from typing import Tuple


@dataclass(frozen=True)
class Check:
    key: str
    predicted: Tuple[str, ...]
    cost: int
    risk: int = 0


def rank_checks(hypotheses, checks, budget):
    """Uniform prior over remaining explanations. Scores are not probabilities."""
    ranked = []
    for check in checks:
        if not 0 < check.cost <= budget or check.risk or len(check.predicted) != len(hypotheses):
            continue
        counts = [check.predicted.count(x) for x in sorted(set(check.predicted))]
        p = [n / len(hypotheses) for n in counts]
        gain = -sum(x * log2(x) for x in p)
        if gain > 0:
            ranked.append((gain / check.cost, check.key))
    return sorted(ranked, key=lambda pair: (-pair[0], pair[1]))


def investigate(goal, pt, budget=3, *, reported=None):
    """A missing sample triggers verification before comparative diagnosis."""
    from ..commitments import display
    tr = lambda a, b: a if pt else b
    evidence = {"source": goal["source"], "last_valid": goal["valid"],
                "open": len(goal["alerts"]), "gaps": goal["gaps"], "cause_proven": False}
    hypotheses = ("recent_change", "connectivity", "local_client", "shared_service")
    checks = [Check("comparison", ("cohort", "network", "one", "all"), 2),
              Check("client_log", ("change", "timeout", "client", "timeout"), 3),
              Check("sequence", ("after", "either", "either", "either"), 1)]
    chronology = ""
    active = goal.get("state") == "active"
    if active and not goal["issue"] and goal["alerts"]:
        incident = min(goal["alerts"].values(), key=lambda a: a["since"])
        threshold = incident.get("limit_at")
        if threshold is not None:
            # User-provided times have minute precision. Never infer ordering
            # within one minute. Preserve the threshold used at alert creation.
            evidence.update(limit_at=threshold, observed=incident["since"], zone=goal["zone"],
                            device=incident["label"], reported=reported)
            stamp = display(threshold, goal["zone"])
            chronology = (tr("Primeiro alerta em aberto", "First open alert") + f" · {incident['label']}. "
                          + tr("O limite foi atingido em ", "The threshold was reached at ") + stamp + ". ")
            if reported is not None:
                evidence["time_source"] = "user"
                if reported > threshold:
                    evidence["order"] = "after"
                    hypotheses = hypotheses[1:]
                    checks = [Check(c.key, c.predicted[1:], c.cost, c.risk) for c in checks if c.key != "sequence"]
                    chronology += tr("Pelo horário informado, a mudança veio depois do limite. "
                                     "Ela não explica o atraso inicial. ",
                                     "At the reported time the change came after the threshold. "
                                     "It cannot explain the initial delay. ")
                elif reported + 60 <= threshold:
                    evidence["order"] = "before"
                    chronology += tr("O horário informado é anterior ao limite. Ainda falta verificar a relação. ",
                                     "The time you supplied precedes the threshold. The link is unverified. ")
                else:
                    evidence["order"] = "indeterminate"
                    chronology += tr("A precisão em minutos não permite ordenar os eventos. ",
                                     "Minute precision cannot establish the order of events. ")
                checks = [c for c in checks if c.key != "sequence"]
    if goal["issue"] or not goal["opened"] or not active:
        next_step = tr("Verifique primeiro uma coleta atual e completa.",
                       "First obtain a fresh and complete observation.")
        ranking = []
    else:
        ranking = rank_checks(hypotheses, checks, budget)
        texts = {
            "comparison": tr("Compare o horário de aplicação e os erros de rede entre equipamentos "
                             "com e sem a mudança, na mesma rede e em redes diferentes.",
                             "Compare application times and network errors on devices with and without "
                             "the change, on the same network and across networks."),
            "sequence": tr("A mudança ocorreu antes do primeiro atraso?",
                           "Did the change precede the first delay?"),
            "client_log": tr("Compare os registros do cliente e do serviço.",
                             "Compare the client and service logs.")}
        next_step = texts[ranking[0][1]] if ranking else tr("Faltam dados.", "Insufficient evidence.")
    evidence.update(hypotheses=list(hypotheses), ranked=ranking)
    message = tr("É uma hipótese. O intervalo entre sincronizações não demonstra a causa. ",
                 "That is a hypothesis. A sync gap does not establish a cause. ")
    if goal["valid"]:
        message += tr("Alertas em aberto", "Open alerts") + f" · {evidence['open']} ({goal['source']}). "
    return message + chronology + next_step, evidence


def simulate_checks(hypotheses, checks, *, dependencies, budget, observe):
    """Evaluate a bounded read-only plan against an injected synthetic environment.

    Predictions are categorical. A missing reading consumes budget, leaves all
    explanations alive and triggers a new ranking. Never calls a host adapter.
    """
    remaining = list(range(len(hypotheses)))
    attempted, valid, trace = set(), set(), []
    total = budget
    reason = "insufficient_evidence"
    if not hypotheses or budget < 0 or len({c.key for c in checks}) != len(checks):
        raise ValueError("invalid read plan")
    if any(len(c.predicted) != len(hypotheses) for c in checks):
        raise ValueError("predictions must cover the hypotheses")
    while len(remaining) > 1 and budget > 0:
        candidates = [Check(c.key, tuple(c.predicted[i] for i in remaining), c.cost, c.risk)
                      for c in checks if c.key not in attempted and set(dependencies.get(c.key, ())) <= valid]
        ranking = rank_checks(remaining, candidates, budget)
        if not ranking:
            break
        choice = next(c for c in candidates if c.key == ranking[0][1])
        attempted.add(choice.key)
        budget -= choice.cost
        result = observe(choice.key)
        trace.append({"check": choice.key, "outcome": result, "cost": choice.cost})
        if result is None:
            continue
        valid.add(choice.key)
        matches = [i for i, expected in zip(remaining, choice.predicted) if expected == result]
        if not matches:
            remaining = []
            reason = "conflict"
            break
        remaining = matches
    if len(remaining) == 1:
        reason = "consistent"
    elif remaining and budget == 0:
        reason = "budget"
    return {"simulation": True, "status": reason, "spent": total - budget, "trace": trace,
            "remaining": [hypotheses[i] for i in remaining], "cause_proven": False}
