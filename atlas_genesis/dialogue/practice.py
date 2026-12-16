"""Local practice with explicit, user-supplied cards and observed performance."""
from __future__ import annotations

import re

from .text import fold


def practice(conv, text: str, lang: str):
    command = fold(text).strip(" .?!")
    pt = lang == "pt-BR"
    match = re.fullmatch(r"(?:ingles|english)\s*:\s*(.{1,100}?)\s*=\s*([^=]{1,100})", text, re.I)
    if not match:
        match = re.fullmatch(r"inglês\s*:\s*(.{1,100}?)\s*=\s*([^=]{1,100})", text, re.I)
    review = re.fullmatch(r"(?:praticar|retomar?|retome|revisar|treinar|practice|resume|review) "
                          r"(?:o )?(?:ingles|english)", command)
    answer = re.fullmatch(r"(?:resposta|answer)\s*:\s*(.{1,100})", text, re.I)
    forget = command in ("esqueca os exercicios de ingles", "forget english exercises")
    if answer and not conv.state.get("exercise"):
        return None
    if not (match or review or answer or forget):
        return None
    key = "practice.en." + conv.thread
    cards = conv.memory.get(key, {})
    question = conv.state.pop("exercise", None)
    reply = lambda msg, **data: conv._reply("practice", "local", 1., msg, **data)
    if forget:
        conv.memory.put(key, {})
        return reply("Exercícios removidos." if pt else "Exercises removed.")
    if match:
        cue, target = [x.strip() for x in match.groups()]
        if not cue or not target or (len(cards) >= 200 and cue not in cards):
            return reply("Revise o cartão ou o limite de 200." if pt else "Check the card or the 200-card limit.")
        cards[cue] = {"target": target, "hits": 0, "misses": 0, "at": 0}
        conv.memory.put(key, cards)
        return reply("Cartão salvo nesta conversa." if pt else "Card saved in this chat.")
    if review and cards:
        def priority(cue):
            r = cards[cue]
            return ((r["hits"] + 1) / (r["hits"] + r["misses"] + 2), r["at"], cue)
        cue = min(cards, key=priority)
        r = cards[cue]
        conv.state["exercise"] = cue
        explain = (f"Retomei este cartão pelo histórico de treino. Erros anteriores · {r['misses']}"
                   if pt else f"Selected from your practice history. Previous misses · {r['misses']}")
        return reply(explain + "\n" + cue + ("\nUse “resposta: …”." if pt else "\nUse “answer: …”."),
                     question=cue, mistakes=r["misses"])
    if answer and question in cards:
        r = cards[question]
        ok = answer[1].casefold().strip() == r["target"].casefold()
        r["hits" if ok else "misses"] += 1
        r["at"] = conv.clock()
        conv.memory.put(key, cards)
        lead = ("Correto." if pt else "Correct.") if ok else ("Resposta do cartão" if pt else "Card answer")
        return reply(lead + " · " + r["target"], correct=ok)
    return reply("Crie um cartão com “inglês: pergunta = resposta” e diga “praticar inglês”." if pt
                 else "Use “English: cue = answer”, then say “practice English”.")
