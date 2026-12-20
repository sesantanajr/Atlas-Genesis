"""Explicit rules, profile and expression. Formatting cannot change a decision."""
from __future__ import annotations

import re

from ..cir.session import CIRSession
from ..cir.semantic import RELATIONS
from ..knowledge.adaptive import ALIASES
from ..knowledge.textproc import fold, topic_key


def style(brain, intent=""):
    prefs = brain.profile()
    learned = brain.memory.get("atlas.preferences") or {}
    level = prefs["level"] if prefs["level"] != "auto" else learned.get("level", "standard")
    form = prefs["format"]
    if form == "auto":
        form = learned.get("format")
        if not form:
            scores = brain.memory.get("atlas.style_stats") or {}
            scores = {k: (p + 1) / (p + n + 2) for k, (p, n) in scores.items() if p + n >= 2}
            form = max(scores, key=scores.get) if scores and max(scores.values()) > .55 else (
                "steps" if intent == "howto" or level == "beginner" else "short" if level == "expert" else "normal")
    return prefs["voice"], level, form


def express(reply, brain):
    """Run once, after reasoning. Never paraphrase evidence or modify an action."""
    kind = reply["intent"]["name"]
    if kind not in ("library", "notebook", "lesson", "seed", "logic", "math", "relation", "teach", "recall", "greet"):
        return
    pt = reply["lang"] == "pt-BR"
    lesson = reply.get("lesson") or {}
    voice, level, form = style(brain, lesson.get("intent"))
    intro = []
    profile = brain.profile()
    if kind == "greet" and profile["name"]:
        if profile["formality"] == "formal":
            intro.append(("Olá, " if pt else "Hello, ") + profile["name"] + ".")
        else:
            intro.append(("Oi, " if pt else "Hi, ") + profile["name"] + "!")
    if voice == "playful":
        intro.append("Sem bola de cristal, vamos aos dados." if pt else "No crystal ball. Let's look at the data.")
    elif voice == "grumpy":
        intro.append("Sem rodeios." if pt else "Straight to the point.")
    elif voice == "teacher":
        intro.append("Vamos por partes." if pt else "Let's take it step by step.")
    elif voice == "analyst":
        if kind == "lesson":
            domains = {s.get("domain") for s in lesson.get("sources", []) if s.get("domain")}
            intro.append((f"Domínios citados · {len(domains)}" if pt else f"Cited domains · {len(domains)}"))
            if len(domains) < 2:
                intro.append("Busque confirmação independente." if pt else "Seek independent confirmation.")
        elif kind == "logic" and reply.get("has_answer"):
            intro.append("A conclusão depende das premissas informadas." if pt else
                         "The conclusion depends on the supplied premises.")
        elif kind == "library":
            intro.append("Confira a data da edição antes de usar estes dados." if pt else
                         "Check the edition date before using these figures.")
    if level == "beginner" or voice == "teacher":
        if kind == "lesson":
            intro.append("Os números entre colchetes indicam as fontes." if pt else "Numbers in brackets refer to sources.")
        elif kind == "logic" and reply.get("has_answer"):
            intro.append("Use “lógica: Por quê?” para conferir a dedução." if pt else "Use “logic: Why?” to see the proof.")
        elif kind == "math" and " = " in reply["text"]:
            intro.append("O valor à direita é o resultado." if pt else "The result is on the right.")
    if level == "expert" and kind == "lesson":
        intro.append(f"{len(lesson['sources'])} " + ("fontes" if pt else "sources") +
                     f" · {lesson['coverage']:.0%} " + ("de cobertura" if pt else "coverage"))
    if kind == "lesson":
        reply["layout"] = form
        if form == "steps" and lesson.get("steps"):
            intro.append(("Etapas" if pt else "Steps") + f" · {len(lesson['steps'])}")
    if intro:
        lead = " ".join(intro)
        reply["text"] = lead + "\n" + reply["text"]
        if kind == "lesson":
            reply["note"] = lead + "\n" + reply.get("note", "")


def preferences(conv, folded, lang):
    name = re.fullmatch(r"(?:me chame de|pode me chamar de|call me) ([^\W\d_][^\d_!?]{0,39})[.!]?", folded)
    if name:
        conv.memory.put("atlas.profile", dict(conv.brain.profile(), name=name[1].strip(".").title()))
        return conv._reply("preference", "local", 1.,
                           "Nome preferido salvo." if lang == "pt-BR" else "Preferred name saved.")
    if folded.strip(" ?.!") in ("minhas preferencias", "my preferences", "esqueca minhas preferencias",
                                 "forget my preferences"):
        if folded.startswith(("esqueca", "forget")):
            for key in ("atlas.preferences", "atlas.profile", "atlas.style_stats"):
                conv.memory.put(key, {})
            return conv._reply("preference", "local", 1.,
                               "Preferências removidas." if lang == "pt-BR" else "Preferences removed.")
        data = {**conv.brain.profile(), **(conv.memory.get("atlas.preferences") or {})}
        return conv._reply("preference", "local", 1., "\n".join(f"{k} · {v}" for k, v in data.items()))
    values = {"prefiro respostas curtas": ("format", "short"), "i prefer short answers": ("format", "short"),
              "prefiro passo a passo": ("format", "steps"), "i prefer steps": ("format", "steps"),
              "sou iniciante": ("level", "beginner"), "i am a beginner": ("level", "beginner"),
              "sou especialista": ("level", "expert"), "i am an expert": ("level", "expert")}
    choice = values.get(folded.strip(" .!"))
    if not choice:
        return None
    old = conv.memory.get("atlas.preferences") or {}
    old[choice[0]] = choice[1]
    conv.memory.put("atlas.preferences", old)
    return conv._reply("preference", "preferência explícita", 1.,
                       "Aprendi sua preferência. Ela vale no modo automático." if lang == "pt-BR" else
                       "Saved your preference for automatic mode.")


def _next_questions(session, reading, lang):
    """Only show follow-ups which compile back to a supported, grounded claim."""
    kb = session.kb
    facts = {st.atom for st in reading.statements if st.kind == "fact"}
    rules = {st.rule.id for st in reading.statements if st.kind == "rule"}
    closure = kb.closure()
    hints = []
    pt = lang == "pt"
    # A new fact can complete an older rule, or vice versa. Limit rendering
    # attempts independently of the inference budget, even for dense graphs.
    attempts = 0
    for key, support in reversed(closure.literals.items()):
        positive, pred, args = key
        if not positive or support.kind != "derived" or not (
                support.rule_id in rules or any(a.key in support.premises for a in facts)):
            continue
        if attempts == 12 or len(hints) == 2:
            break
        attempts += 1
        subject = kb.names.get(args[0], args[0])
        if len(args) == 1:
            phrase = pred.replace("_", " ")
            question = f"{subject} é {phrase}?" if pt else f"Is {subject} {phrase}?"
        elif len(args) == 2:
            verb = next((v[0] + (" " + p[0] if p else "") for rel, v, p in RELATIONS[lang] if rel == pred), None)
            if not verb:
                continue
            obj = kb.names.get(args[1], args[1]).replace("_", " ")
            question = f"{subject} {verb} {obj}?"
        else:
            continue
        if len(question) > 350:
            continue
        check = session.compiler.read(question, lang)
        if (check.ok and len(check.statements) == 1 and check.statements[0].kind == "query"
                and [a.key for a in check.statements[0].query] == [key]):
            hints.append(("lógica: " if pt else "logic: ") + question)
    return hints


def logic(conv, text, lang):
    """Replay a bounded, thread-specific notebook, never web content."""
    code = "pt" if lang == "pt-BR" else "en"
    data = conv.state.setdefault("logic", [])
    session = CIRSession(lang=code)
    for entry, lg in data:
        session.say(entry, lg)
    if conv.state.get("logic_question"):
        session.say(*conv.state["logic_question"])
    compiler = session.compiler
    reading = compiler.read(text, code, "user")
    changes = reading.ok and any(s.kind in ("fact", "rule") for s in reading.statements)
    if changes and len(data) >= 80:
        return conv._reply("logic", "limite", 1., "Limite de 80 regras e fatos por conversa." if code == "pt"
                           else "Limit of 80 rules and facts per conversation.")
    result = session.say(text, code)
    if changes and [text, code] not in data:
        data.append([text, code])
        conv.memory.ucs.audit("logic", "taught", {"thread": conv.thread, "count": len(data)})
    proof_snapshot = []
    if result["answers"]:
        conv.state["logic_question"] = [text, code]
        proof_snapshot = session.say("Por quê?" if code == "pt" else "Why?", code)["replies"]
    lines = result["replies"] + result["notes"]
    if code == "pt" and result["explanations"]:
        proof = []
        for line in lines:
            # Show the original utterances when the formal proof has them.
            if ' - by rule ' in line or ' - stated by user ' in line:
                quote = re.search(r' "([^"]+)"(?: \([^)]*\))?$', line)
                if quote:
                    prefix = "Pela regra" if " - by rule " in line else "Pelo fato"
                    proof.append(f"{prefix} “{quote[1]}”")
                    continue
            proof.append(line)
        lines = proof
    hints = _next_questions(session, reading, code) if changes else []
    return conv._reply("logic", "CIR", 1. if reading.ok else 0., "\n".join(lines),
                       has_answer=bool(result["answers"]), proof=proof_snapshot, suggestions=hints, details={"readings": result["readings"],
                       "answers": result["answers"], "conflicts": result["contradictions"],
                       "unknown": session.goals[-1]["unknown"] if session.goals else []})


def local(conv, text, lits, sk, folded, lang):
    pt = lang == "pt-BR"
    clean = folded.strip(" .!?")
    if clean.startswith(("logica:", "logic:")):
        statement = text.split(":", 1)[1].strip()
        if len(statement) > 350:
            return conv._reply("logic", "limite", 0., "Use até 350 caracteres por enunciado." if pt
                               else "Use at most 350 characters per statement.")
        return logic(conv, statement, lang)
    pref = preferences(conv, folded, lang)
    if pref:
        return pref
    match = re.fullmatch(r"(?:o que (?:e|significa)|what is|defina|define) (?:um |uma |a |o |an? )?([\w-]+)", clean)
    if match:
        key = ALIASES.get(match[1], match[1])
        row = conv.brain.db.execute("SELECT pt,en FROM atlas_seed WHERE term=?", (key,)).fetchone()
        if row:
            return conv._reply("seed", "semente", 1., row["pt" if pt else "en"])
    match = re.fullmatch(r"(?:o que (?:voce )?(?:sabe|aprendeu) sobre|what do you know about) (.+)", clean)
    if match:
        query = set(topic_key(match[1]).split())
        lines = []
        for r in conv.brain.db.execute("SELECT * FROM atlas_edges WHERE expires>? ORDER BY observed DESC",
                                       (conv.clock(),)):
            if not query.intersection(topic_key(r["subject"] + " " + r["object"]).split()):
                continue
            labels = {"supports": ("suporta", "supports"), "requires": ("exige", "requires"),
                      "renamed": ("passou a se chamar", "was renamed to")}
            relation = labels[r["predicate"]][int(not pt)]
            claim = f'{r["subject"]} {relation} {r["object"]}'
            if r["polarity"] < 0:
                claim = ("Negação de " if pt else "Negation of ") + claim
            lines.append(f'• {claim} — {r["source"]}')
        if lines:
            title = "Relações extraídas de fontes" if pt else "Relations reported by sources"
            return conv._reply("relation", "grafo", .75, title + "\n" + "\n".join(lines[:8]))
    return None
