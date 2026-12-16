"""Ground a typed request against the current authorised local catalogue."""
from __future__ import annotations

import re
from dataclasses import asdict

from ..commitments import DEFAULT_ZONE, Group, OPEN, display, inspect_sample
from .text import fold


def matches(groups, query):
    words = set(re.findall(r"\w+", fold(query))) - {
        "a", "as", "os", "o", "de", "do", "da", "com", "grupo", "the", "with", "of", "group",
        "notebooks", "laptops", "computadores", "devices", "equipamentos"}
    if not words:
        return []
    return [g for g in groups if words <= set(re.findall(r"\w+", fold(f"{g.name} {g.count} {g.platform}")))]


def label(group):
    return f"{group['name']} · {group['count']} · {group['platform']}"


def describe(g, events, pt, since=0):
    tr = lambda a, b: a if pt else b
    fmt = lambda stamp: display(stamp, g["zone"])
    states = {"active": "ativo", "cancelled": "cancelado", "paused": "pausado",
              "clarifying": "aguardando esclarecimento", "blocked": "bloqueado",
              "expired": "expirado", "completed": "concluído", "failed": "falha", "draft": "rascunho"}
    target = label(g["group"]) if g["group"] else g["target"]
    name = states[g["state"]] if pt else g["state"]
    reasons = {"unavailable": "sem dados", "conflict": "conflito", "denied": "acesso negado",
               "invalid": "inválida", "incomplete": "incompleta", "stale": "desatualizada"}
    reason_label = lambda key: reasons.get(key, key) if pt else key
    lines = [f"#{g['id']} · {target} · {name}"]
    if g["state"] == "clarifying":
        lines.append({"target": tr("Qual grupo?", "Which group?"),
                      "time": tr("Confirme o prazo com data e hora.", "Confirm the date and time."),
                      "condition": tr("Quanto tempo sem sincronizar?", "How long without syncing?")}[g["reason"]])
        lines.extend("• " + label(c) for c in g["choices"])
    if g["state"] in ("blocked", "failed"):
        reason = {"no_connector": tr("Falta um conector autorizado.", "An authorised connector is missing."),
                  "denied": tr("Acesso negado.", "Access denied."),
                  "no_verifier": tr("Falta uma fonte para verificar a condição.", "No verifier for this condition.")}
        lines.append(reason.get(g["reason"], tr("Coleta interrompida.", "Collection stopped.")))
    if g["seconds"]:
        length = g["seconds"]
        duration = f"{length//3600} h" if length % 3600 == 0 else (
            f"{length//60} min" if length % 60 == 0 else f"{length} s")
        lines.append(tr("Alerta após ", "Alert after ") + duration + " " +
                     tr("sem sincronizar.", "without syncing."))
    if g["source"]:
        lines.append(tr("Fonte", "Source") + " · " + g["source"])
    if g["deadline"]:
        lines.append(tr("Até ", "Until ") + fmt(g["deadline"]) + " · " + g["zone"])
    elif g["request"]["deadline"]:
        lines.append(tr("Prazo a confirmar", "Deadline to confirm") + " · " + g["request"]["deadline"])
    lines.append(tr("Somente leitura. Nenhuma alteração autorizada.", "Read only. No changes authorised."))
    if g["checked"]:
        lines.append(tr("Última verificação", "Last check") + " · " + fmt(g["checked"]))
    if g["due"] and g["state"] == "active":
        lines.append(tr("Próxima verificação", "Next check") + " · " + fmt(g["due"]))
    if g["valid"]:
        lines.append(tr("Última observação válida", "Last valid sample") + " · " + fmt(g["valid"]))
    if g["issue"] and g["state"] in OPEN:
        lines.append(tr("Dados indisponíveis", "Data unavailable") + f" ({reason_label(g['issue'])})")
    for event in events:
        if event["seq"] <= since:
            continue
        kind = event["kind"]
        if kind in ("alert", "recovery"):
            state = tr("Limite ultrapassado", "Threshold exceeded") if kind == "alert" else tr(
                "Sincronização recuperada", "Sync recovered")
            stamp = event["sync"] if kind == "recovery" else event["observed"]
            lines.append(f"• {state} · {event['device']} · {fmt(stamp)} · {event['source']}")
        elif kind in ("conflict", "incomplete", "unavailable", "stale", "denied", "invalid"):
            lines.append("• " + tr("Coleta indisponível", "Collection unavailable") +
                         f" ({reason_label(kind)}) · {fmt(event['at'])}")
    if g["final"]:
        lines.append(tr("Resumo", "Summary") + f" · {g['opened']} " + (tr("alerta", "alert") if g["opened"] == 1 else tr("alertas", "alerts")) +
                     f" · {g['recovered']} " + (tr("recuperação", "recovery") if g["recovered"] == 1
                                              else tr("recuperações", "recoveries")) +
                     f" · {g['gaps']} " + (tr("coleta sem dados válidos", "invalid collection")
                                          if g["gaps"] == 1 else tr("coletas sem dados válidos", "invalid collections")))
    return "\n".join(lines)


def _inventory(c, r, pt):
    inv = c.atlas.inventory
    tr = lambda a, b: a if pt else b
    if r.intent == "clarify":
        offered = c.state.pop("inventory_choices")
        groups = matches([g for g in inv.groups if [inv.source, asdict(g)] in offered], r.entity)
    elif r.intent == "filter":
        groups = [g for g in inv.groups if [inv.source, g.key] == c.state.get("inventory_group")]
        if not r.seconds:
            groups = []
    else:
        groups = matches(inv.groups, r.entity)
    if len(groups) != 1:
        c.state.pop("inventory_group", None)
        prompt = tr("Indique um único grupo e a duração.", "Specify one group and a duration.")
        if len(groups) > 1:
            prompt = tr("Qual grupo?", "Which group?")
            c.state["choices"] = [fold(g.name) for g in groups]
            c.state["inventory_choices"] = [[inv.source, asdict(g)] for g in groups]
        if not inv.source:
            prompt = tr("Sem conector autorizado.", "No authorised connector.")
        return c._reply("clarify", "local", .5, prompt, options=[g.name for g in groups])
    group = groups[0]
    c.state["inventory_group"] = [inv.source, group.key]
    sample = next((s for s in inv.samples if s.group == group.key), None)
    if not sample or inspect_sample(sample, group, c.clock()):
        return c._reply("inventory", "local", 1., tr("Dados indisponíveis.", "Data unavailable."))
    devices = [d.label for d in sample.devices if not r.seconds or sample.observed - d.last_sync > r.seconds]
    stamp = display(sample.observed, c.brain.profile().get("zone", DEFAULT_ZONE))
    content = f"{group.name} · {inv.source} · {stamp}\n{len(devices)} · " + ", ".join(devices[:100])
    return c._reply("inventory", "local", 1., content, devices=devices[:100], observed=sample.observed)


def respond(c, r, lang):
    pt = lang == "pt-BR"
    tr = lambda a, b: a if pt else b
    book, inv, now = c.atlas.commitments, c.atlas.inventory, c.clock()
    if inv.scope != r.scope:
        raise PermissionError("invalid catalogue scope")
    if r.intent == "clarify" and c.state.get("inventory_choices"):
        c.state.pop("choices", None)
        return _inventory(c, r, pt)
    c.state.pop("inventory_choices", None)
    if r.intent in ("inventory", "filter"):
        c.state.pop("choices", None)
        return _inventory(c, r, pt)
    if r.intent == "list":
        c.state.pop("choices", None)
        goals = book.list()
        lines = [describe(g, (), pt) for g in goals]
        return c._reply("goals", "local", 1., "\n\n".join(lines) or tr("Sem metas.", "No goals."),
                        goals=goals)
    if r.intent in ("goal", "watch"):
        groups = matches(inv.groups, r.entity) if r.intent == "watch" else []
        only = len(groups) == 1
        g = book.create(r, now, c.brain.profile().get("zone", DEFAULT_ZONE),
                        inv.source if r.intent == "watch" else "", groups[0] if only else None,
                        () if only else groups)
    else:
        goals = book.list()
        if r.entity and r.intent not in ("cause", "clarify"):
            needle = re.sub(r"^(?:acompanhamento |monitoramento )?(?:do |da )?#?", "", r.entity)
            goals = [g for g in goals if needle == str(g["id"]) or needle == g["target"]
                     or needle == fold((g["group"] or {}).get("name", ""))]
        elif r.previous:
            goals = [g for g in goals if str(g["id"]) == r.previous]
        if len(goals) != 1:
            return c._reply("clarify", "local", .4, tr("Qual meta? Informe o número.", "Which goal number?"),
                            suggestions=[("Mostre a meta " if pt else "Show goal ") + str(g["id"]) for g in goals])
        g = goals[0]
        if r.intent == "cause":
            from ..world_model.investigation import investigate
            message, evidence = investigate(g, pt)
            return c._reply("investigate", "local", .8, message, evidence=evidence)
        if r.intent == "clarify" and (g["state"] != "clarifying" or
                g["revision"] != c.state.get("choice_revision")):
            return c._reply("clarify", "local", .5, tr("A meta mudou. Consulte-a de novo.",
                                                      "The goal changed. Check it again."))
        if r.intent != "inspect" and not (r.intent == "resume" and g["state"] not in ("paused", "blocked", "failed")):
            group = None
            if r.intent == "clarify" and g["reason"] == "target":
                choices = [x for x in inv.groups if not g["choices"] or asdict(x) in g["choices"]]
                found = matches(choices, r.entity)
                if len(found) != 1:
                    return c._reply("clarify", "local", .5, tr("Qual grupo?", "Which group?"),
                                    options=[x.name for x in choices])
                group = found[0]
            try:
                g = book.change(g["id"], g["revision"], r.intent, now, inv.source,
                                group=group, deadline=r.deadline, seconds=r.seconds)
            except ValueError:
                return c._reply("clarify", "local", .5, tr("Não alterei a meta. Confira o estado e o prazo.",
                                                          "Goal unchanged. Check state and deadline."))
    c.state["subject_id"] = str(g["id"])
    c.state["choice_revision"] = g["revision"]
    c.state["choices"] = ([fold(x["name"]) for x in g["choices"]] or [g["reason"]]) if (
        g["state"] == "clarifying") else []
    events = book.events(g["id"])
    seen = c.state.setdefault("goal_cursor", {})
    cursor = seen.get(str(g["id"]), 0)
    if events:
        seen[str(g["id"])] = events[-1]["seq"]
    text = describe(g, events, pt, cursor)
    if r.intent in ("watch", "goal", "clarify") and g["state"] != "clarifying":
        text = tr("Objetivo salvo.", "Goal saved.") + "\n" + text
    return c._reply("goal", "local", 1., text, goal=g,
                    options=[x["name"] for x in g["choices"]])
