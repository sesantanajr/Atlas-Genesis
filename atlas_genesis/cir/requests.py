"""Pure, bounded readings of dialogue turns. Bind resources only after parsing."""
from __future__ import annotations

from dataclasses import dataclass, asdict
import re
from typing import Literal, Optional, Tuple

from .semantic import SemanticCompiler


@dataclass(frozen=True)
class Scope:
    owner: str = "operator"
    tenant: str = "local"
    area: str = "private"
    project: str = "local"


@dataclass(frozen=True)
class Request:
    intent: Literal["watch", "inventory", "filter", "resume", "list", "pause", "cancel",
                    "inspect", "edit", "why", "attribute", "cause", "goal", "clarify", "confirm_intent"]
    scope: Scope
    thread: str
    entity: str = ""
    attribute: str = ""
    negated: bool = False
    previous: str = ""
    deadline: str = ""
    seconds: Optional[int] = None
    constraints: Tuple[str, ...] = ()
    origin: str = "user"
    alternatives: Tuple[str, ...] = ()

    def record(self) -> dict:
        return asdict(self)


NUM = {"um": 1, "uma": 1, "one": 1, "dois": 2, "duas": 2, "two": 2,
       "tres": 3, "three": 3, "quatro": 4, "four": 4, "seis": 6, "six": 6,
       "cinco": 5, "five": 5, "sete": 7, "seven": 7, "oito": 8, "eight": 8, "nove": 9, "nine": 9,
       "dez": 10, "ten": 10, "doze": 12, "twelve": 12, "quinze": 15, "fifteen": 15,
       "vinte e quatro": 24, "trinta": 30, "thirty": 30}
DURATION = re.compile(r"\b(\d{1,4}|" + "|".join(NUM) +
                      r")\s*(minutos?|minutes?|min|horas?|hours?|h|dias?|days?|d)\b")
TIME = re.compile(r"\b(?:ate|until|by)\s+(?:(?:as|a|o dia)\s+)?([^.!?,;]+?)"
                  r"(?=$|[.!?,;]|\s+(?:(?:e |and )?(?:avise|alerte|alert|notify|if|se)\b))")
ITEM = r"(?:equipamentos?|computadores?|dispositivos?|notebooks?|devices?|computers?|laptops?)"
ARTICLE = r"(?:(?:o|a|os|as|do|da|dos|das|de|the|of|in|grupo|group|meta|objetivo|goal)\s+)*"
ACTIONS = {"pause": "pause", "pausar": "pause", "suspenda": "pause", "retome": "resume",
           "retomar": "resume", "continue": "resume", "resume": "resume", "cancel": "cancel",
           "cancele": "cancel", "cancelar": "cancel", "inspecione": "inspect",
           "inspect": "inspect", "mostre": "inspect", "show": "inspect",
           "edite": "edit", "ajuste": "edit", "edit": "edit", "altere": "edit"}


def duration(text: str) -> Optional[int]:
    match = DURATION.search(text)
    if not match:
        return None
    n, unit = match.groups()
    count = int(n) if n.isdecimal() else NUM[n]
    seconds = count * (60 if unit.startswith("m") else 86400 if unit.startswith("d") else 3600)
    return seconds if 1 <= seconds <= 31536000 else None


def interpret(text: str, normalized: str, lang: str, scope: Scope, thread: str,
              previous: str = "", choices: Tuple[str, ...] = ()) -> Optional[Request]:
    """No writes, host calls, time reads or permission inference."""
    s = re.sub(r"^(?:atlas[,! ]+)?(?:por favor[, ]+|please )?", "", normalized).strip(" .?!")
    no = bool(re.search(r"\b(nao|nunca|sem|not|no|never|don't)\b", s))

    def read(intent, **kwargs):
        return Request(intent, scope, thread, negated=no, previous=previous, **kwargs)

    if s in ("por que", "why", "porque"):
        return read("why")
    if re.fullmatch(r"(?:(?:vamos|podemos|quero|pode|lets|let's|can we) )?"
                    r"(?:retomar?|continuar?|retome|continue|resume|pick up)"
                    r"(?: (?:de onde paramos|onde paramos|a conversa|where we left off))?", s):
        return read("resume")
    if re.fullmatch(r"(?:(?:quais sao|listar?|liste|ver|mostre|what are|show|list) )?"
                    r"(?:(?:os|as|meus|minhas|the|my) )*(?:metas|objetivos|compromissos|goals|commitments)", s):
        return read("list")
    if s.startswith(("logica:", "logic:")) and len(text) <= 360:
        reading = SemanticCompiler().read(text.split(":", 1)[1].strip(), lang)
        if reading.ok and len(reading.statements) == 1 and reading.statements[0].kind == "goal":
            g = reading.statements[0].goal
            when = TIME.search(s)
            return read("goal", entity=g.target, attribute=g.intent, deadline=when[1] if when else "",
                        constraints=tuple(f"{k} {v}" for k, v in g.constraints))
        return None
    if re.match(r"^(?:quem|who|quando|when|onde|where|que horas|a que horas|what time)\b", s):
        attribute = ("cancelled_by" if re.search(r"\b(cancel\w*|desmarc\w*)\b", s) else
                     "person" if s.startswith(("quem", "who")) else
                     "place" if s.startswith(("onde", "where")) else "time")
        return read("attribute", entity=s, attribute=attribute)
    change = re.fullmatch(r"(?:mudanca em|change at) (.+)", s)
    if change:
        return read("cause", entity=change[1], attribute="change_time")
    if re.match(r"^(?:foi |a causa |was it |is it |what caused |o que causou |por que )", s) and previous:
        return read("cause", entity=s, attribute="causality")
    when = TIME.search(s)
    deadline = when[1].strip() if when else ""
    lapse = re.search(r"\b(?:sem (?:sincroniz\w*|sincronia)|without sync\w*|since (?:last )?sync\w*|"
                      r"no sync\w*|nao sincroniz\w*|offline)\b", s)
    seconds = duration(TIME.sub("", s)) if lapse else None
    watch = re.match(r"^(?:acompanhe|acompanhar|monitore|monitorar|monitor|watch|track)\s+" + ARTICLE, s)
    ambiguous = (len(TIME.findall(s)) > 1 or len(DURATION.findall(TIME.sub("", s))) > 1
                 or bool(re.search(r"\b(?:ou|or|talvez|maybe)\b", s)))
    if watch:
        if "?" in text or ambiguous or re.search(
                r"\b(?:nao (?:acompanhe|monitore|avise)|do not (?:watch|monitor|alert)|ou melhor)\b", s):
            return read("confirm_intent")
        target = re.split(r"[,.;!?]|\s+(?:ate|until|by|e avise|avise|alert|se|if|sem|nao)\b",
                          s[watch.end():], maxsplit=1)[0].strip()
        return read("watch", entity=target, attribute="last_sync" if lapse else "",
                    deadline=deadline, seconds=seconds, constraints=("read_only",))
    devices = re.match(r"^(?:mostre|liste|exiba|quais sao|show|list)\s+" + ARTICLE + ITEM +
                       r"\s+" + ARTICLE + r"(.+)", s)
    if devices:
        return read("inventory", entity=devices[1], attribute="last_sync", constraints=("read_only",))
    if lapse and re.match(r"^(?:agora |now )?(?:so |apenas |somente |only |filtre |filter )", s):
        return read("filter", attribute="last_sync", seconds=seconds, constraints=("read_only",))
    m = re.match(r"^(" + "|".join(ACTIONS) + r")\s+" + ARTICLE + r"(.+)", s)
    if m and (m[1] in ("retome", "resume", "retomar") or previous or re.search(r"\b(meta|goal|objetivo|acompanhamento)\b", s)):
        target = re.split(r"[.?!,]|\s+(?:ate|until|by)\b", m[2])[0].strip()
        if m[1] in ("mostre", "show", "altere") and not re.search(r"\b(meta|goal|objetivo)\b", s):
            return None
        action = ACTIONS[m[1]]
        # A complete imperative may precede a separate request for a report.
        # A question mark on the imperative itself is never an instruction.
        report = (action == "resume" and bool(re.fullmatch(
            r"[^.!?;,]+[.!]\s*(?:o que (?:mudou|aconteceu)|como (?:esta|andam?)(?: as coisas)?|"
            r"what (?:has )?(?:changed|happened)|how is it going)", s)))
        if action != "inspect":
            if ambiguous or re.search(r"\b(?:nao|not|never|nunca)\b", s):
                return read("confirm_intent")
            if "?" in text and not report:
                return read("confirm_intent")
            if action in ("cancel", "pause", "resume") and not report and re.search(r"[,.;!?]\s*\w", s):
                return read("confirm_intent")
        return read(action, entity=target, seconds=seconds, deadline=deadline,
                    attribute="status" if report else "")
    if choices == ("time",) and re.fullmatch(
            r"(?:(?:hoje|today|amanha|tomorrow|\d{4}-\d{2}-\d{2}) )?(?:as |at )?"
            r"\d\d?(?:h(?:\d\d)?|:\d\d|\s*(?:am|pm))", s):
        return read("clarify", entity=s, alternatives=choices, deadline=re.sub(r"^(as|at) ", "", s))
    if choices == ("condition",) and DURATION.fullmatch(s):
        return read("clarify", entity=s, alternatives=choices, seconds=duration(s))
    if choices and len(s) <= 140 and "?" not in text and (
            re.match(r"^(?:os |as |the |grupo |group |\d|ate |until )", s) or s in choices):
        return read("clarify", entity=s, alternatives=choices, deadline=deadline, seconds=seconds)
    return None
