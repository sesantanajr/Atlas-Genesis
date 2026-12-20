"""Bounded, local writing and decision tools for both chat and Canvas."""
from __future__ import annotations

import re
from fractions import Fraction

from ..knowledge import library, notebook
from ..knowledge.base import domain_of
from ..reasoning.studio import portable
from . import rust_draft
from .text import fold

COMMANDS = {"analise": "review", "analyze": "review", "revise": "review", "review": "review",
            "resuma": "brief", "summarize": "brief", "dossie": "dossier", "dossier": "dossier",
            "compare": "compare", "remix": "remix", "rust": "rust", "gere structs em rust": "rust"}
_PASSAGE = re.compile(
    r"(?:(?:por favor|please|agora|now|atlas)[, ]+)?(?:(?:pode|can you|could you) )?"
    r"(analis[ae]r?|revis[ae]r?|resum[ai]r?|analyze|review|summarize)"
    r"(?: criticamente)?(?: (?:o |os |este |estes |esse |esses |the |this |these )?"
    r"(?:seguinte |seguintes |following )?(?:textos?|trechos?|texts?|passages?)(?: abaixo| a seguir| below)?)?")
_FOLLOWUP = re.compile(r"(?:agora |now )?(analise|revise|resuma|review|analyze|summarize) "
                       r"(?:(?:o |esse |este |the )?(?:(?:mesmo|ultimo|same|last) )?(?:texto|text))"
                       r"(?: #(\d{1,16}))?[.?!]?")
LIMIT = 16000
# Do not assume a conversion for currency, calendar months or ambiguous units.
_UNITS = {
    "s": ("time", 1), "segundo": ("time", 1), "second": ("time", 1),
    "min": ("time", 60), "minuto": ("time", 60), "minute": ("time", 60),
    "h": ("time", 3600), "hora": ("time", 3600), "hour": ("time", 3600),
    "g": ("mass", 1), "grama": ("mass", 1), "gram": ("mass", 1),
    "kg": ("mass", 1000), "quilo": ("mass", 1000), "kilogram": ("mass", 1000),
    "m": ("length", 1), "metro": ("length", 1), "meter": ("length", 1),
    "km": ("length", 1000), "quilometro": ("length", 1000), "kilometer": ("length", 1000),
}
_QUANTITY = re.compile(r"(?<!\w)([+-]?\d+(?:[.,]\d+)*)(?:\s*(" +
                       "|".join(k + ("s?" if len(k) > 2 else "") for k in _UNITS) + r")\b)?")
_PERIOD = re.compile(r"^(?:(?:em|no ano de|in) (?:19|20)\d{2}|ontem|hoje|amanha|today|yesterday|tomorrow)\b")
_TAIL = re.compile(r" ((?:em|no ano de|in) (?:19|20)\d{2}|ontem|hoje|amanha|today|yesterday|tomorrow)$")
_IDENTIFIER = re.compile(r"(?:^| )(?:produto|item|lote|modelo|pedido|loja|sala|linha|artigo|versao|"
                         r"filial|product|model|order|batch|room|version|id) (?:n[ºo] ?)?$")
_SMALL = dict(zip("zero um dois tres quatro cinco seis sete oito nove dez onze doze treze quatorze quinze "
                  "dezesseis dezessete dezoito dezenove vinte".split(), range(21)), duas=2, catorze=14)
_COUNT = re.compile(r"\b(" + "|".join(w for w in _SMALL if w != "um") + r")(?= [a-z]{2,}s\b)")
_ACTIVE = re.compile(r"^([oa] .+?) (aceitou|aprovou|recusou|rejeitou) ([oa] .+)$")
_PASSIVE = re.compile(r"^([oa] .+?) foi (aceit[oa]|aprovad[oa]|recusad[oa]|rejeitad[oa]) pel([oa] .+)$")
_ATTENDANCE = re.compile(r"^(?:(?:a )?(?:previsao|estimativa)(?: de publico)? e (?:de )?|"
                         r"esperamos |prevemos |sao esperad[oa]s )# (?:pessoas|visitantes|participantes)$")
_NEGATIVE = re.compile(r"\b(?:nao|not|never|nunca)\b")
_CATEGORICAL = re.compile(r"\b(?:todos?|sempre|nunca|garantid[ao]|all|always|never|guaranteed)\b")
# Match a few specific predicate alternations. Keep subject, units and
# qualifiers intact. Matching the same number alone cannot join two claims.
_MEASURE = re.compile(r"^(?:a|o) (capacidade|preco|custo|duracao|peso) (da|do) (.+?) e (?:de )?((?:r\$ )?#.*)$")
_PREDICATE = {"capacidade": "comporta", "preco": "custa", "custo": "custa",
              "duracao": "dura", "peso": "pesa"}
_STATE = re.compile(r"^(.+?) (esta|estao|is|are) ([a-z]+)$")
_PAIRS = (("aberto", "fechado"), ("aberta", "fechada"), ("ativo", "inativo"), ("ativa", "inativa"),
          ("ligado", "desligado"), ("ligada", "desligada"), ("disponivel", "indisponivel"),
          ("online", "offline"), ("open", "closed"), ("enabled", "disabled"),
          ("available", "unavailable"), ("active", "inactive"))
_STATES = {word: (pair[0], bool(pos)) for pair in _PAIRS for pos, word in enumerate(pair)}
# Byte overlap alone ranks "uninstall" highly for "install". For procedural
# questions skip inverse operations unless the question mentions both.
_OPPOSITES = (("install", "uninstall"), ("instala", "desinstala"), ("enable", "disable"),
              ("ativar", "desativar"), ("conectar", "desconectar"), ("connect", "disconnect"))


def _inverse_actions(query):
    blocked = []
    for positive, inverse in _OPPOSITES:
        a = re.search(r"\b" + positive, query)
        b = re.search(r"\b" + inverse, query)
        if bool(a) != bool(b):
            blocked.append(inverse if a else positive)
    return re.compile(r"\b(?:" + "|".join(blocked) + ")") if blocked else None


def _sentences(text):
    for sentence in re.split(r"(?<=[?!.])\s+|[\r\n]+", text.strip()):
        clean = " ".join(sentence.split())
        if clean:
            yield library.excerpt(clean, 420)


def _claim(sentence, pt):
    plain = fold(sentence).strip(" .!?")
    period = _PERIOD.match(plain)
    context = period[0] if period else ""
    plain = plain[len(context):].strip(" ,")
    tail = _TAIL.search(plain)
    # A final year qualifies another measure, but may itself be the disputed date.
    if tail and not context and (not tail[1][-1].isdigit() or _QUANTITY.search(plain[:tail.start()])):
        plain, context = plain[:tail.start()], tail[1]
    if pt:
        plain = _COUNT.sub(lambda m: str(_SMALL[m[1]]), plain)
        plain = re.sub(r"\br\$\s*([\d.,]+)(?: reais?)?", r"\1 reais", plain)
        plain = re.sub(r"(\d) real\b", r"\1 reais", plain)
        active, passive = _ACTIVE.fullmatch(plain), _PASSIVE.fullmatch(plain)
        if (active or passive) and not _NEGATIVE.search(plain):
            agent, verb, obj = active.groups() if active else (passive[3], passive[2], passive[1])
            return (context, agent + " / " + obj, "decisao"), (), verb.startswith(("recus", "rejeit"))
    numbers = []

    def replace(match):
        value, unit = match.groups()
        if not unit and _IDENTIFIER.search(plain[:match.start()]):
            return value
        canonical = value.translate(str.maketrans(".,", ",.")) if pt else value
        if not re.fullmatch(r"[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?", canonical):
            return match[0]
        dimension, scale = _UNITS.get(unit or "", _UNITS.get((unit or "").rstrip("s"), ("", 1)))
        numbers.append(Fraction(canonical.replace(",", "")) * scale)
        return "#" + dimension

    negative = bool(_NEGATIVE.search(plain))
    body = _QUANTITY.sub(replace, plain).strip()
    if pt and _ATTENDANCE.fullmatch(body):
        body = "publico previsto #"
    measure = _MEASURE.fullmatch(body)
    if measure and not negative:
        noun, article, subject, value = measure.groups()
        body = f"{article[-1]} {subject} {_PREDICATE[noun]} {value}"
    state = _STATE.fullmatch(body)
    if state and not numbers and not negative and state[3] in _STATES:
        attribute, opposite = _STATES[state[3]]
        return (context, state[1] + " " + state[2], attribute), (), opposite
    template = " ".join(_NEGATIVE.sub("", body).split())
    return (context, template, ""), tuple(numbers), negative


def _difference(template, before, after, pt):
    """Only quantify an unambiguous single physical measurement."""
    if len(before) != 1 or len(after) != 1:
        return ""
    diff = abs(before[0] - after[0])
    if not diff or diff.denominator != 1 or diff > 10**12:
        return ""
    units = {"#time": "s", "#mass": "g", "#length": "m"}
    unit = next((u for key, u in units.items() if key in template), None)
    if not unit:
        return ""
    if unit == "s" and diff % 60 == 0:
        diff, unit = diff // 60, "min"
    return (" · diferença de " if pt else " · difference of ") + f"{diff} {unit}"


def _checks(rows, pt):
    """Conservative syntactic leads. The same wording can describe different dates."""
    seen, flagged = {}, []
    for citation, sentence in rows:
        template, numbers, negative = _claim(sentence, pt)
        if len(template[1]) < 6 or sentence.rstrip().endswith("?"):
            continue
        if template in seen:
            ref, old, neg = seen[template]
            if negative != neg or numbers != old:
                if template[2]:
                    what = "estados opostos" if pt else "opposite states"
                elif negative != neg:
                    what = "negação" if pt else "negation"
                else:
                    what = "valores diferentes" if pt else "different figures"
                    what += _difference(template[1], old, numbers, pt)
                flagged.append(f"{ref} ↔ {citation} · {what}. " + (
                    "Confira o período, a unidade e as condições antes de concluir." if pt else
                    "Check the time period, units and conditions before drawing conclusions."))
        else:
            seen[template] = citation, numbers, negative
        if len(flagged) == 3:
            break
    for ref, sentence in rows:
        match = _CATEGORICAL.search(fold(sentence))
        if match:
            flagged.append((f"{ref} · Que exceção derrubaria a afirmação com “{match[0]}”?" if pt else
                            f"{ref} · What exception would disprove the claim containing “{match[0]}”?"))
            break
    return flagged


def _evidence(run, sources, query, pt, critical, profile):
    # Interleave sources so a long first article cannot monopolise the budget.
    sources = sources[:12]
    groups = [list(_sentences(s["body"])) for s in sources]
    refs, normalized = [], []
    budget = 125000
    clipped = sum(map(len, groups)) > 96
    for line in range(min(96, max(map(len, groups), default=0))):
        for i, group in enumerate(groups):
            if line >= len(group) or len(refs) >= 96:
                continue
            sentence = group[line]
            prefix = sources[i]["title"] + " " if query and not line else ""
            norm = fold(prefix + sentence)
            if not norm:
                continue
            budget -= len(norm.encode("utf-8"))
            if budget < 0:
                clipped = True
                break
            normalized.append(norm)
            refs.append((i, line+1, sentence))
    data = run(1, "\n".join([fold(query)[:360], *normalized])) if refs else []
    focus = fold(query)
    inverse = _inverse_actions(focus) if any(s.get("procedure") for s in sources) else None
    # Short topics like "IA" otherwise match the final bytes of "economia".
    exact = re.compile(r"\b" + re.escape(focus) + r"\b") if 0 < len(focus) <= 3 and focus.isalnum() else None
    ranked = [i for i, score in zip(data[::3], data[1::3])
              if (not query or score >= 330) and not (inverse and inverse.search(normalized[i]))
              and (not exact or exact.search(normalized[i]))]
    if not ranked:
        return {"text": ("Não encontrei trechos relevantes. Tente outro foco ou acrescente texto." if pt else
                         "No matching passages. Change the focus or add text."), "output": ""}
    count = 3 if not critical or profile.get("format") == "short" else 6
    # Prefer different sources before adding more passages from an existing one.
    first = {}
    for k in ranked:
        first.setdefault(refs[k][0], k)
    anchors = [k for k in ranked if sources[refs[k][0]].get("exact") and refs[k][1] == 1]
    selected = list(dict.fromkeys([*anchors, *first.values(), *ranked]))[:count]

    def quote(k):
        i, pos, body = refs[k]
        return f"[{i+1}.{pos}]", body

    # Check near-duplicates too. Different figures can look almost identical.
    considered = []
    if critical:
        templates = {_claim(refs[k][2], pt)[0] for k in ranked} if query else set()
        considered = [k for k, (_, _, s) in enumerate(refs) if not query or _claim(s, pt)[0] in templates]
    alerts = _checks([quote(k) for k in considered], pt) if critical else []
    for k in considered:
        if any(quote(k)[0] in warning for warning in alerts) and k not in selected:
            selected.append(k)
    if not query:
        selected.sort(key=lambda k: refs[k][:2])
    ids = {refs[k][0] for k in selected}
    cited = [f"• {body} {ref}" for ref, body in map(quote, selected)]
    credits = []
    origins = set()
    for i in sorted(ids):
        source = sources[i]
        url = source.get("url", "")
        origins.add(source.get("origin") or domain_of(url) or str(i))
        credits.append(f"[{i+1}] " + " · ".join(filter(None, (source["title"], source.get("credit"), url))))
    if critical and len(origins) == 1:
        alerts.append("Só há uma origem. Procure uma medição independente." if pt else
                      "Only one origin. Look for an independent measurement.")
    if clipped:
        alerts.append("A análise usou uma amostra limitada." if pt else "Analysis used a limited sample.")
    sections = []
    if profile.get("voice") == "teacher":
        sections.append("Cada referência indica a fonte e o trecho, nessa ordem." if pt else
                        "Each reference gives the source followed by the passage number.")
    if critical and profile.get("voice") == "analyst":
        sections.append((f"{len(refs)} trechos avaliados · {len(origins)} origem(ns)" if pt else
                         f"{len(refs)} passages examined · {len(origins)} origin(s)"))
    sections.extend(cited)
    if alerts:
        sections += ["", "Pontos a verificar" if pt else "Checks"] + ["• " + s for s in alerts]
    if critical and not alerts:
        sections += ["", "A semelhança textual não confirma a veracidade das fontes." if pt else
                     "Textual similarity cannot establish the accuracy of the sources."]
    sections += ["", "Fontes" if pt else "Sources", *credits]
    result = "\n".join(sections)
    return {"text": result, "output": result, "alerts": alerts, "passages": len(refs),
            "origins": len(origins), "excerpts": [quote(k)[1] for k in selected]}


def _compare(run, text, pt):
    guide = ("Use critérios, pesos de 1 a 100 e notas inteiras de 0 a 100. A maior nota é melhor." if pt else
             "Use criteria, weights from 1 to 100 and integer ratings from 0 to 100. Higher is better.")
    guide += "\n\n" + ("Opção;Rapidez;Economia\nPesos;3;2" if pt else "Option;Speed;Savings\nWeights;3;2")
    guide += "\nA;90;40\nB;60;85"
    rows = [[x.strip() for x in row.split(";")] for row in text.splitlines() if row.strip()]
    if not 4 <= len(rows) <= 22 or not 3 <= len(rows[0]) <= 13 or any(
            len(r) != len(rows[0]) or any(not x or len(x) > 60 for x in r) for r in rows):
        return {"text": guide, "output": ""}
    criteria = rows[0][1:]
    names = [r[0] for r in rows[2:]]
    if (len(set(names)) != len(names) or len(set(criteria)) != len(criteria) or
            any(not re.fullmatch(r"[0-9]{1,3}", v) or int(v) > 100 for r in rows[1:] for v in r[1:])):
        return {"text": guide, "output": ""}
    weights = list(map(int, rows[1][1:]))
    if min(weights) == 0:
        return {"text": guide, "output": ""}
    raw = run(3, "\n".join(",".join(r[1:]) for r in rows[1:]))
    n = len(criteria)+1
    totals = raw[::n]

    def winners(values):
        return [name for name, v in zip(names, values) if v == max(values)]

    leaders = winners(totals)
    report = [("Liderança · " if pt else "Lead · ") + " / ".join(leaders)]
    scores = []
    for i in sorted(range(len(names)), key=lambda i: -totals[i]):
        score = totals[i] / sum(weights)
        scores.append({"name": names[i], "score": score})
        display = f"{score:.2f}".replace(".", ",") if pt else f"{score:.2f}"
        report.append(f"{names[i]} · {display}/100 ({totals[i]} ÷ {sum(weights)})")
    report += ["", "Sensibilidade aos pesos" if pt else "Weight sensitivity"]
    for j, key in enumerate(criteria, 1):
        others = winners(raw[j::n])
        effect = (" · muda a liderança" if pt else " · changes the lead") if leaders != others else ""
        report.append(("Sem " if pt else "Without ") + key + " → " + " / ".join(others) + effect)
    report += ["", "A classificação depende das notas e dos pesos informados." if pt else
               "Ranking depends on your scores and weights."]
    return {"text": "\n".join(report), "output": "\n".join(report), "leaders": leaders,
            "matrix": {"scores": scores, "criteria": criteria, "weights": weights,
                       "sensitivity": "\n".join(report[len(names)+2:])}}


def execute(brain, mode, text, query="", lang="pt-BR", seed=0, sources=None):
    pt = lang == "pt-BR"
    run = getattr(brain.policy, "studio", portable)
    engine = "Python" if run is portable else "Rust"
    query = query.strip()
    if mode == "compare":
        answer = _compare(run, text, pt)
    elif mode == "rust":
        engine = "Python → Rust"
        try:
            code = rust_draft.generate(text)
        except (ValueError, RecursionError, OverflowError):
            return {"text": ("Use objetos JSON com chaves distintas, tipos consistentes e exemplos não nulos." if pt
                             else "Use JSON objects with distinct keys, consistent types and non-null examples."),
                    "output": "", "engine": engine}
        answer = {"text": ("Modelo Rust inferido. Revise os nomes normalizados e os campos opcionais." if pt else
                           "Inferred Rust data model. Review normalized names and optional fields."),
                  "output": code, "filename": "model.rs"}
    elif mode == "remix":
        corpus = "\n".join(_sentences(text))
        output = "".join(map(chr, run(2, corpus, seed))) if corpus else ""
        if output:
            label = ("Variação experimental. Pode inventar combinações." if pt else
                     "Experimental variation. It may invent combinations.")
            answer = {"text": label + "\n\n" + output, "output": output}
        else:
            answer = {"text": ("Inclua frases com expressões em comum e finais diferentes." if pt else
                               "Add sentences with overlapping phrases and different endings."), "output": ""}
    else:
        if sources is None:
            parts = re.split(r"(?m)^[ \t]*---[ \t]*\r?$", text)
            parts = [p for p in parts if p.strip()]
            if len(parts) > 6:
                return {"text": ("Use até seis textos por vez." if pt else "Use up to six texts at a time."),
                        "output": "", "engine": engine}
            sources = [{"title": ("Texto " if pt else "Text ") + str(i+1), "body": p, "origin": "input"}
                       for i, p in enumerate(parts)]
        if mode == "dossier" and query:
            for note in notebook.listing(brain.db, brain.clock(), query, limit=3):
                body = "\n".join(filter(None, [note["value"], note["alternative"]]))
                sources.append({"title": note["title"], "body": body, "origin": "notes",
                                "credit": ("Nota local" if pt else "Local note") +
                                ((" · em revisão" if pt else " · under review") if note["alternative"] else "")})
            for article in library.search(query, limit=3):
                sources.append(dict(article, origin="wikipedia"))
        answer = _evidence(run, sources, query, pt, mode != "brief", brain.profile())
    return dict(answer, engine=engine)


def _local_mode(prefix):
    key = fold(prefix)
    if key in COMMANDS:
        return COMMANDS[key]
    match = _PASSAGE.fullmatch(key)
    if match:
        return "brief" if match[1].startswith(("resum", "summar")) else "review"
    return None


def _previous_passage(conv, number):
    # Use only explicit source text from this dialogue, never an assistant
    # response, a transient web result or an action. Store no additional copy.
    for item in reversed(conv.history(300)):
        if item.get("role") != "user" or not item.get("turn") or (number and str(item["turn"]) != number):
            continue
        prefix, sep, body = item["text"].partition(":")
        if sep and body.strip() and _local_mode(prefix) in ("brief", "review"):
            return item["turn"], body.strip()
    return None, ""


def command(conv, text, lang):
    prefix, sep, body = text.partition(":")
    if sep and fold(prefix) in ("investigar", "investigate", "pesquisa avancada", "deep research"):
        return investigation(conv, body, lang)
    mode = _local_mode(prefix) if sep else None
    turn = conv.state["turn"]
    follow = _FOLLOWUP.fullmatch(fold(text)) if not sep else None
    if follow:
        mode = COMMANDS[follow[1]]
        turn, body = _previous_passage(conv, follow[2])
        if not body:
            return conv._reply("studio", "local", 1.,
                               "Envie o texto nesta conversa com “analise:” ou “resuma:”." if lang == "pt-BR"
                               else "Share the passage in this conversation using “review:” or “summarize:”.")
    if not mode:
        return None
    body = body.strip()
    if mode == "dossier" and not 0 < len(body) <= 180:
        return conv._reply("studio", "Canvas", 1., "Informe um tema com até 180 caracteres." if lang == "pt-BR"
                           else "Enter a topic up to 180 characters long.")
    result = execute(conv.brain, mode, "" if mode == "dossier" else body,
                     body if mode == "dossier" else "", lang, conv.state["turn"])
    extra = {}
    if mode in ("brief", "review") and result.get("output"):
        if lang == "pt-BR":
            label = "Resuma o texto" if mode == "review" else "Revise o texto"
        else:
            label = "Summarize the text" if mode == "review" else "Review the text"
        extra["suggestions"] = [f"{label} #{turn}"]
        if follow:
            result["text"] = (f"Texto #{turn}\n\n" if lang == "pt-BR" else f"Text #{turn}\n\n") + result["text"]
    if "filename" in result:
        extra["files"] = [{"name": result["filename"], "content": result["output"]}]
    return conv._reply("studio", result["engine"], 1., result["text"], **extra)


def investigation(conv, body, lang):
    """Only explicit questions become research actions. Never expand with private context."""
    from ..knowledge import analyze
    pt = lang == "pt-BR"
    questions = list(dict.fromkeys(s.strip() for s in body.split("|") if s.strip()))
    if conv.internet == "deny":
        return conv._reply("studio", "offline", 1.,
                           "A internet está desativada. Use o Dossiê local para consultar notas e referências."
                           if pt else "Internet is off. Use Local dossier for notes and references.")
    if (not 1 <= len(questions) <= 3 or any(len(s) > 180 or not analyze(s, lang)["core"]
                                            or conv._about_the_user(fold(s)) for s in questions)):
        return conv._reply("studio", "web", 1.,
                           "Informe até três perguntas públicas de até 180 caracteres, separadas por |."
                           if pt else "Enter up to three public questions, each up to 180 characters, separated by |.")
    actions = [conv._research_action(analyze(s, lang), lang, fresh=True, reason="investigation")
               for s in questions]
    label = "Plano de pesquisa" if pt else "Research plan"
    lines = [f"{i}. {q}" for i, q in enumerate(questions, 1)]
    return conv._reply("research", label, 1., "\n".join([label, *lines]), actions=actions)
