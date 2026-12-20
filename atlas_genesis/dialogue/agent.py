"""The conversation: talk to Atlas Genesis and give it commands.

:class:`Conversation` turns a message in Brazilian Portuguese or English into
one *intent*, acts on the cognitive core and answers. It is deterministic and
symbolic, like the rest of the core: no language model, no tokens, no network.
Every answer says how the message was understood (intent, rule and
confidence), so the user can see - and correct - the interpretation.

What it can do:

* **learn by example** - "transforme [1, 2, 3] em [3, 2, 1] e [4, 5] em [5, 4]"
  or ``input -> output`` lines: the core searches for a verified program;
* **grow its own language** - "chame isso de espelhar" turns the program into
  a new verb; "espelhar [7, 8, 9]" uses it from then on (skills persist);
* **use built-in verbs** - "ordene [3, 1, 2]", "some [1, 2, 3]", "maiúsculas 'oi'";
* **apply, explain and be corrected** - "e para [9, 8]?", "explique", "errado";
* **answer its ambiguity questions** - when programs that fit disagree, it asks;
* **remember facts** - "lembre que a reunião é às 15h", "quando é a reunião?";
* **take shortcuts** - "quando eu disser bom dia, diga que horas são";
* **calculate** - "quanto é 15% de 240?";
* **ask the computer** - "abra a calculadora": an action descriptor that the
  host carries out (see :mod:`.commands`); destructive commands are refused;
* **research, learn and improve** - "pesquise como criar uma política de
  conformidade no Intune": a ``research`` action the host carries out; what is
  read becomes knowledge, answers cite their sources, and "está errado" makes
  it learn from the mistake (see :mod:`.research`).

State (last program, pending question, skills, shortcuts, history) lives in
the memory file, so the conversation survives restarts.
"""
from __future__ import annotations

import datetime as _dt
import re
import time
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from ..cir.requests import Scope, interpret
from ..language.controlled import format_value, parse_examples, parse_inputs
from ..representation import types as T
from ..representation.expr import operators_used, parse_sexpr, to_sexpr
from ..representation.interpreter import run
from . import arith, commands
from ..knowledge.adaptive import Adaptive
from .adaptive import express, local
from . import goals, natural, offline, shopping, studio, workshop
from .practice import practice
from ..knowledge.notebook import private
from .research import LESSON_INTENTS, ResearchMixin
from .text import PLACEHOLDER, Literal, between, fold, scan_literals, skeleton, strip_quotes, tokens
from .verbs import TABLE as VERBS

MAX_MESSAGE = 4_000
MAX_EXAMPLES = 40
MAX_HISTORY = 300
RICH_HISTORY = 30        # the latest messages keep their lesson cards and research details
MAX_SKILLS = 500
MAX_ALIASES = 200
ALIAS_DEPTH = 3
FACT_PREDICATE = "user.is"
NOTE_PREDICATE = "user.note"

K_STATE, K_SKILLS, K_ALIASES, K_HISTORY = ("dialogue.state", "dialogue.skills",
                                          "dialogue.aliases", "dialogue.history")

POLITE = r"(?:(?:por favor|please|atlas|ei|hey|ok|agora|now|entao|so)[,!]?\s+)*"
STOPWORDS = set("""a o as os um uma uns umas de do da dos das e em no na nos nas para por com que
se meu minha meus minhas seu sua the an of to in on at for is are was my your and or what
qual quais quando onde quem como e eh sao foi era sobre about me you voce lembra sabe know
remember isso this that""".split())
SENSITIVE = re.compile(r"\b(senha|password|passwd|pin|token|cartao de credito|credit card|cvv|cpf"
                       r"|chave secreta|secret key|api key)\b")

# --------------------------------------------------------------- phrasebook
P = {
    "greet": ("Olá! Eu sou o Atlas Genesis. Pergunte o que quiser: eu pesquiso em fontes públicas, "
              "aprendo rotas e melhoro com as suas correções. Também aprendo tarefas pelos seus "
              "exemplos, lembro o que você me contar e abro coisas no computador.",
              "Hi! I'm Atlas Genesis. Ask me anything: I research public sources, learn search strategies "
              "and improve with your corrections. I also learn tasks from your examples, remember what you "
              "tell me and open things on your computer."),
    "greet_tip": ("Experimente: pesquise como criar uma política de conformidade no Intune",
                  "Try: research how to create a compliance policy in Intune"),
    "how_are_you": ("Tudo certo por aqui, pronto para pesquisar e aprender. O que você quer saber?",
                    "All good here, ready to research and learn. What would you like to know?"),
    "thanks": ("De nada! Quando quiser, é só pedir.", "You're welcome! Just ask whenever you want."),
    "identity": ("Sou o Atlas Genesis: uma inteligência simbólica que roda no seu computador, sem modelo "
                 "de linguagem. Quando não sei algo, pesquiso em fontes públicas (com a sua permissão), "
                 "leio as páginas em memória, cito as fontes e aprendo com os erros que você me aponta. Também "
                 "raciocino escrevendo pequenos programas verificáveis. Não tenho consciência nem "
                 "sentimentos — mostro sempre como entendi cada pedido e de onde veio cada resposta.",
                 "I'm Atlas Genesis: a symbolic intelligence that runs on your computer, without a language "
                 "model. When I don't know something, I research public sources (with your permission), read pages "
                 "in memory, cite my sources and learn from the mistakes you point out. I also reason by "
                 "writing small verifiable programs. I have no consciousness or feelings — I always show how "
                 "I understood each request and where each answer came from."),
    "solved": ("Encontrei uma regra compatível com os exemplos.", "I found the rule shown below by fitting the examples."),
    "solved_recall": ("Já conhecia esta tarefa: reconheci da memória.",
                      "I already knew this task: recalled from memory."),
    "solved_reuse": ("Reaproveitei um programa que já tinha aprendido.",
                     "I reused a program I had already learned."),
    "effort": ("{cand} candidatos avaliados · estratégia: {strategy}",
               "{cand} candidates evaluated · strategy: {strategy}"),
    "name_tip": ("Para guardar como comando, diga: chame isso de <nome>.",
                 "To keep it as a command, say: call it <name>."),
    "ambiguous": ("Mais de uma regra explica seus exemplos. Para a entrada {q}, qual deveria ser a saída?",
                  "More than one rule fits your examples. For the input {q}, what should the output be?"),
    "unsolved": ("Não encontrei uma regra dentro do orçamento de busca. {why}",
                 "I couldn't find a rule within the search budget. {why}"),
    "unsolved_tip": ("Tente dar mais exemplos ou exemplos mais simples.",
                     "Try giving more examples, or simpler ones."),
    "closest": ("Tentativa mais próxima: {p}", "Closest attempt: {p}"),
    "bad_examples": ("Não consegui ler os exemplos: {err}", "I couldn't read the examples: {err}"),
    "applied": ("Resultado:", "Result:"),
    "apply_error": ("Não deu para aplicar em {i}: {err}", "Could not apply to {i}: {err}"),
    "no_program": ("Ainda não tenho uma regra para aplicar. Me ensine com exemplos, como "
                   "[1, 2] -> [2, 1].",
                   "I have no rule to apply yet. Teach me with examples, such as [1, 2] -> [2, 1]."),
    "named": ("Pronto! \"{name}\" agora é um comando meu. Use assim: {name} {example}",
              "Done! \"{name}\" is now one of my commands. Use it like this: {name} {example}"),
    "renamed": ("Atualizei o comando \"{name}\" com a regra nova.",
                "I updated the command \"{name}\" with the new rule."),
    "bad_name": ("Nome inválido: use de 2 a 40 letras, números, espaços ou hífens.",
                 "Invalid name: use 2 to 40 letters, digits, spaces or hyphens."),
    "too_many": ("Já guardo {n} itens deste tipo; esqueça alguns antes.",
                 "I already keep {n} items of this kind; forget some first."),
    "skills": ("Comandos que você me ensinou:", "Commands you taught me:"),
    "no_skills": ("Você ainda não me ensinou comandos próprios.", "You haven't taught me commands yet."),
    "forgot_skill": ("Esqueci o comando \"{name}\".", "I forgot the command \"{name}\"."),
    "forgot_alias": ("Esqueci o atalho \"{name}\".", "I forgot the shortcut \"{name}\"."),
    "forgot_facts": ("Esqueci {n} lembrança(s) sobre \"{name}\".", "I forgot {n} memory(ies) about \"{name}\"."),
    "forget_none": ("Não encontrei comando, atalho ou lembrança chamado \"{name}\".",
                    "I found no command, shortcut or memory called \"{name}\"."),
    "remembered": ("Vou lembrar: {fact}", "I'll remember: {fact}"),
    "remembered_update": ("Atualizei: {fact} (a informação anterior ficou no histórico).",
                          "Updated: {fact} (the previous information stays in the history)."),
    "sensitive": ("Prefiro não guardar senhas, tokens, cartões ou documentos pessoais. "
                  "Use um gerenciador de senhas para isso.",
                  "I'd rather not store passwords, tokens, cards or personal documents. "
                  "Use a password manager for that."),
    "facts": ("O que você me contou:", "What you told me:"),
    "no_facts": ("Você ainda não me pediu para lembrar de nada. Diga: lembre que …",
                 "You haven't asked me to remember anything yet. Say: remember that …"),
    "recall": ("Pelo que você me contou: {fact}", "From what you told me: {fact}"),
    "alias_set": ("Combinado: quando você disser \"{phrase}\", eu faço \"{command}\".",
                  "Deal: when you say \"{phrase}\", I'll do \"{command}\"."),
    "alias_loop": ("Esse atalho chamaria a si mesmo; não vou criá-lo.",
                   "That shortcut would call itself; I won't create it."),
    "math": ("{expr} = {value}", "{expr} = {value}"),
    "div_zero": ("Divisão por zero não tem resultado.", "Division by zero has no result."),
    "time": ("Agora são {t}.", "It's {t}."),
    "date": ("Hoje é {d}.", "Today is {d}."),
    "feedback_ok": ("Obrigado! Marquei a solução como correta; isso calibra minha confiança.",
                    "Thanks! I marked the solution as correct; that calibrates my confidence."),
    "feedback_bad": ("Entendido, marquei como errada: não vou mais reutilizá-la. Mande mais "
                     "exemplos para eu tentar de novo.",
                     "Understood, I marked it as wrong: I won't reuse it any more. Send more "
                     "examples so I can try again."),
    "feedback_none": ("Não há uma solução recente para avaliar.", "There is no recent solution to judge."),
    "explain": ("Como cheguei lá:", "How I got there:"),
    "explain_none": ("Ainda não resolvi nada nesta conversa.", "I haven't solved anything in this conversation yet."),
    "consolidate": ("Vou consolidar: procuro padrões no que resolvi e só promovo abstrações que "
                    "ajudam em tarefas de validação.",
                    "I'll consolidate: I look for patterns in what I solved and only promote "
                    "abstractions that help on validation tasks."),
    "status": ("Episódios: {episodes} ({solved} resolvidos) · abstrações ativas: {abs} · "
               "biblioteca {version} · comandos seus: {skills} · lembranças: {facts} · atalhos: {aliases}",
               "Episodes: {episodes} ({solved} solved) · active abstractions: {abs} · "
               "library {version} · your commands: {skills} · memories: {facts} · shortcuts: {aliases}"),
    "help": ("Coisas que você pode me pedir:", "Things you can ask me:"),
    "unknown": ("Não entendi esse pedido. Se for uma pergunta, escreva-a por inteiro (por exemplo, "
                "\"pesquise sobre …\" ou \"o que é …?\") que eu pesquiso. Veja algumas sugestões.",
                "I didn't understand that request. If it is a question, write it in full (for example, "
                "\"research …\" or \"what is …?\") and I'll research it. Here are some suggestions."),
    "learned_phrase": ("Aprendi uma expressão nova: da próxima vez, \"{phrase}\" já vai funcionar.",
                       "I learned a new phrase: next time, \"{phrase}\" will just work."),
    "unknown_tip": ("Se eu não entendi, diga: quero dizer <um comando que eu conheço>. Eu aprendo a frase.",
                    "If I got it wrong, say: I mean <a command I know>. I'll learn the phrase."),
    "pending_skip": ("Tudo bem, deixei a pergunta de lado.", "OK, I set the question aside."),
    "refused": ("Não posso fazer isso: \"{t}\" está fora do que a política de segurança permite. "
                "Eu só abro apps e pastas conhecidos e sites com a sua confirmação.",
                "I can't do that: \"{t}\" is outside what the safety policy allows. "
                "I only open known apps and folders, and web sites after you confirm."),
    "action": ("Abrindo {label}…", "Opening {label}…"),
    "action_confirm": ("Posso abrir {label}? Confirme no botão.", "May I open {label}? Confirm with the button."),
    "unknown_target": ("Não sei abrir \"{t}\". Conheço: {known}.", "I don't know how to open \"{t}\". I know: {known}."),
    "navigate": ("Indo para {label}.", "Going to {label}."),
    "sysinfo": ("Vou consultar o computador.", "I'll check the computer."),
}

HELP = {
    "pt-BR": [
        "pesquise como criar uma política de conformidade no Intune",
        "o que é BitLocker?",
        "o que você aprendeu com os erros?",
        "transforme [1, 2, 3] em [3, 2, 1] e [4, 5] em [5, 4]",
        "chame isso de espelhar",
        "espelhar [7, 8, 9]",
        "ordene [5, 3, 9, 1]",
        "maiúsculas \"atlas genesis\"",
        "quanto é 15% de 240?",
        "lembre que a reunião é às 15h",
        "quando é a reunião?",
        "quando eu disser bom dia, diga que horas são",
        "abra a calculadora",
        "abra a pasta Downloads",
        "como está o computador?",
        "o que você aprendeu?",
        "consolide",
    ],
    "en": [
        "research how to create a compliance policy in Intune",
        "what is BitLocker?",
        "what did you learn from your mistakes?",
        "turn [1, 2, 3] into [3, 2, 1] and [4, 5] into [5, 4]",
        "call it mirror",
        "mirror [7, 8, 9]",
        "sort [5, 3, 9, 1]",
        "uppercase \"atlas genesis\"",
        "what is 15% of 240?",
        "remember that the meeting is at 3 pm",
        "when is the meeting?",
        "when I say good morning, say what time it is",
        "open the calculator",
        "open the Downloads folder",
        "how is my computer?",
        "what have you learned?",
        "consolidate",
    ],
}

PAGE_LABELS = {"lab": ("Laboratório", "Lab"), "evolution": ("Evolução", "Evolution"),
               "training": ("Treino", "Training"), "memory": ("Memória", "Memory"),
               "safety": ("Segurança", "Safety")}

RULES_EN = {
    "saudação": "greeting", "exemplos: entrada → saída": "examples: input → output",
    "resposta à pergunta de ambiguidade": "answer to the ambiguity question",
    "chame isso de X": "call it X", "meus comandos": "my commands",
    "aplicar a última regra": "apply the last rule", "lembre que …": "remember that …",
    "o que você lembra?": "what do you remember?",
    "pergunta sobre algo que você me contou": "question about something you told me",
    "esqueça X": "forget X", "conta": "arithmetic", "certo / errado": "right / wrong",
    "explique": "explain", "consolide": "consolidate",
    "pedido ao computador (recusado)": "computer request (refused)", "abrir …": "open …",
    "ir para página": "go to a page", "informações do computador": "computer information",
    "abrir app, pasta ou site": "open an app, folder or site", "que horas são": "what time is it",
    "que dia é hoje": "what day is it", "o que você aprendeu?": "what have you learned?",
    "ajuda": "help", "agradecimento": "thanks", "quem é você?": "who are you?",
    "nenhuma regra reconheceu a mensagem": "no rule recognised the message",
    "quando eu disser X, faça Y": "when I say X, do Y", "quero dizer …": "I mean …",
    "pular": "skip", "confirmação": "confirmation", "limit": "limit",
    "pesquisei e montei uma lição": "researched and wrote a lesson",
    "respondi pelo que já estudei": "answered from what I studied", "pergunta que pede pesquisa": "question that "
    "needs research", "avaliação de resposta": "rating an answer", "passo errado": "wrong step",
    "era outro assunto": "another subject", "correção do usuário": "user correction",
    "aprendi com o erro": "learned from the mistake", "o que você aprendeu sobre X?": "what did you learn about X?",
    "o que aprendeu com os erros?": "what did you learn from mistakes?", "estude as pendências": "study the queue",
    "esqueça o que aprendeu sobre X": "forget what you learned about X",
    "pesquisa sem resposta confiável": "research without a reliable answer",
    "pesquisa indisponível": "research unavailable",
}
RULE_PREFIXES_EN = {"comando aprendido: ": "taught command: ", "verbo embutido: ": "built-in verb: "}


def rule_text(rule: str, lang: str) -> str:
    """Rules are named in Portuguese in the code; English answers show them in English."""
    if lang != "en" or not rule:
        return rule
    for pt, en in RULE_PREFIXES_EN.items():
        if rule.startswith(pt):
            return en + rule[len(pt):]
    return RULES_EN.get(rule, rule)


ARROWS = re.compile(r"^(?:->|=>|→|⇒)$")
CONNECTORS = re.compile(r"^(?:->|=>|→|⇒|em|vira|viram|vire|para|pra|da|dao|deve dar|devem dar|resulta em|"
                        r"vai para|to|into|becomes|become|gives|give|should give|maps to|goes to|is|=)$")
TEACH_WORDS = re.compile(r"\b(transform\w*|ensin\w*|aprend\w*|convert\w*|mude|troque|"
                         r"turn|teach|learn|map|change|exemplos?|examples?)\b")
SEPARATORS = re.compile(r"^(?:|,|;|e|and|,? e|, and|tambem|also|\.)$")


_ALIAS_PT = re.compile(
    r"^\s*(?:quando|sempre que|se)\s+eu\s+(?:disser|falar|digitar|escrever)\s+(.+?)\s*,?\s+"
    r"(?:(?:fa[cç]a|diga|responda|execute|rode|use)\s+|(?=(?:abra|abre|abrir|mostre|v[aá])\b))(.+)$",
    re.I | re.S)
_ALIAS_EN = re.compile(
    r"^\s*when(?:ever)?\s+i\s+(?:say|type|write)\s+(.+?)\s*,?\s+"
    r"(?:(?:do|say|run|answer|use)\s+|(?=(?:open|show|go)\b))(.+)$", re.I | re.S)


def original_tail(text: str, folded_tail: str, window: int = 600) -> str:
    """The end of ``text`` whose folded form is ``folded_tail`` (keeps case and accents)."""
    target = folded_tail.strip()
    for i in range(max(0, len(text) - window), len(text)):
        if fold(text[i:]) == target:
            return text[i:].strip()
    return target


def detect_lang(text: str) -> Optional[str]:
    """``"pt-BR"`` or ``"en"`` from a few frequent words; ``None`` when unsure."""
    f = " " + fold(text) + " "
    pt = sum(f.count(w) for w in (" que ", " de ", " voce ", " o ", " a ", " e ", " em ", " para ",
                                  " quanto ", " lembre ", " abra ", " como ", " nao ", " isso ", " ola "))
    pt += 3 * sum(ch in text for ch in "ãõçáéêíóú")
    en = sum(f.count(w) for w in (" the ", " what ", " is ", " you ", " please ", " to ", " and ",
                                  " open ", " remember ", " how ", " into ", " it ", " hello ", " hi "))
    if en == pt:
        return None
    return "en" if en > pt else "pt-BR"


def _say(key: str, lang: str, **kw) -> str:
    pt, en = P[key]
    return (pt if lang == "pt-BR" else en).format(**kw)


def input_types_of(signature: str) -> tuple:
    """``"(int, [int]) -> [int]"`` -> the parsed input types."""
    inputs = signature.split(" -> ", 1)[0].strip()
    if not (inputs.startswith("(") and inputs.endswith(")")):
        raise ValueError(f"not a task type signature: {signature!r}")
    parts, depth, cur = [], 0, ""
    for ch in inputs[1:-1]:
        depth += ch in "[("
        depth -= ch in "])"
        if ch == "," and depth == 0:
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur.strip())
    return tuple(T.parse(p) for p in parts)


def _src(lit: Literal) -> str:
    return repr(lit.value)


STRATEGY_PT = {"search": "busca", "reuse": "reaproveitamento", "recall": "lembrança"}


def _strategy(name: str, lang: str) -> str:
    return STRATEGY_PT.get(name, name) if lang == "pt-BR" else name


def _pct(x: float) -> str:
    return f"{round(100 * x)}%"


# ===================================================================== core
class Conversation(ResearchMixin):
    """A conversation with an :class:`~atlas_genesis.AtlasGenesis` instance.

    ``handle(message)`` returns a JSON-ready reply::

        {"role": "atlas", "text": ..., "lang": "pt-BR",
         "intent": {"name": ..., "rule": ..., "confidence": ...},
         "program": ..., "explanation": ..., "details": {...},
         "options": [...], "suggestions": [...], "feedback": bool,
         "actions": [{"kind": ..., "target": ..., "label": ..., "confirm": bool}]}

    Actions are descriptors only: the caller (a host) executes them.
    """

    def __init__(self, atlas, clock: Callable[[], float] = time.time, thread: str = "main"):
        self.atlas = atlas
        self.memory = atlas.memory
        self.thread = thread
        suffix = "" if thread == "main" else "." + thread
        self.history_key, self.state_key = K_HISTORY + suffix, K_STATE + suffix
        self.brain = Adaptive(self.memory, getattr(atlas, "route_policy", None), clock)
        if not self.brain.db.execute("SELECT 1 FROM atlas_dialogues WHERE id=?", (thread,)).fetchone():
            raise ValueError("unknown conversation")
        self.scope = getattr(atlas, "scope", Scope())
        self.clock = clock
        self.fact_predicate = FACT_PREDICATE + suffix
        self.note_predicate = NOTE_PREDICATE + suffix
        self.skills_key, self.aliases_key = K_SKILLS + suffix, K_ALIASES + suffix
        self.memory.ucs.declare_predicate(self.fact_predicate, True)
        self.memory.ucs.declare_predicate(self.note_predicate, False)
        self.state: dict = self.memory.get(self.state_key) or {}
        self.skills: Dict[str, dict] = self.memory.get(self.skills_key) or {}
        self.aliases: Dict[str, dict] = self.memory.get(self.aliases_key) or {}

    # ------------------------------------------------------------ public
    def handle(self, message: str, lang: Optional[str] = None,
               act: Optional[Callable[[dict], None]] = None) -> dict:
        """Answer one message. ``act(reply)``, if given, carries out the reply's
        actions (and may add their outcome to it) before the turn is stored."""
        message = (message or "").strip()[:MAX_MESSAGE]
        if not message:
            raise ValueError("empty message")
        if lang not in ("pt-BR", "en"):
            lang = detect_lang(message) or self.state.get("lang") or "pt-BR"
        self.state["lang"] = lang
        if (SENSITIVE.search(fold(message)) and not message.strip().endswith("?")) or private(message):
            return dict(self._reply("sensitive", "privacidade", 1.,
                        "Não guardo senhas nem dados sensíveis." if lang == "pt-BR" else
                        "I do not store passwords or other secrets."), lang=lang, role="atlas")
        turn = self.memory.get(self.state_key + ".seq", 0) + 1
        self.memory.ucs.set_meta(self.state_key + ".seq", turn)
        self.state["turn"] = turn
        user = {"role": "user", "text": message, "lang": lang, "turn": turn, "time": self.clock()}
        choice = re.fullmatch(r"(?:grupo|group) #(\d{1,6}) (?:da resposta|from answer) #(\d{1,16})", fold(message))
        if choice:
            via = None
            reply = goals.select(self, int(choice[1]), int(choice[2]), lang)
        else:
            expanded, via = self._expand_alias(message)
            reply = self._dispatch(expanded, lang)
        if via:
            reply["intent"]["via_alias"] = via
        reply.setdefault("lang", lang)
        reply["intent"]["rule"] = rule_text(reply["intent"]["rule"], reply["lang"])
        reply["role"] = "atlas"
        reply["answer_id"] = turn
        for action in reply.get("actions", []):
            if action["kind"] == "research":
                action["turn"] = turn
        self.state["focus"] = {"intent": reply["intent"]["name"], "answer_id": turn,
                               "catalogue": len(reply.get("catalogue", ()))}
        reply["time"] = self.clock()
        if reply.get("program") and reply["intent"]["name"] not in LESSON_INTENTS:
            self.state["last_kind"] = "program"
        if reply["intent"]["name"] not in ("forget", "lesson_feedback", "lesson_error", "sensitive", "evidence_cache"):
            research_topic = next((a.get("topic", "") for a in reply["actions"] if a.get("kind") == "research"), "")
            self.brain.themes.observe(message, self.thread, research_topic)
        if act is not None and reply["actions"]:
            act(reply)
        express(reply, self.brain)
        self._remember_turn(reply, user)
        self._save()
        return reply

    def history(self, limit: int = 100) -> List[dict]:
        return (self.memory.get(self.history_key) or [])[-limit:]

    def clear_history(self) -> None:
        getattr(self.atlas, "_offer_cache", {}).pop(self.thread, None)
        self.memory.ucs.set_meta(self.history_key, [])
        self.brain.db.execute("UPDATE atlas_dialogues SET title='' WHERE id=?", (self.thread,))
        self.state.clear()
        self._save()

    def record(self, entry: dict) -> None:
        """Append a message produced outside the core (for example a host's)."""
        self._remember_turn(dict(entry))
        self.memory.commit()

    def skill_list(self) -> List[dict]:
        return sorted(self.skills.values(), key=lambda s: s["name"])

    # ----------------------------------------------------------- routing
    def _dispatch(self, text: str, lang: str) -> dict:
        if (fold(text).partition(":")[0] in ("investigar","investigate","pesquisa avancada","deep research")
                and natural.local_only(fold(text))):
            return self._reply("clarify","local",1.,"A pesquisa avançada usa a internet. Posso consultar a biblioteca local."
                               if lang == "pt-BR" else "Deep research uses the internet. I can use the offline library.")
        result = studio.command(self, text, lang)
        if result:
            self.state.pop("shop", None)
            self.state.pop("shop_turn", None)
            self.state["pending"] = None
            return result
        folded = fold(text)
        conversational = natural.handle(self, text, folded, lang) or shopping.handle(self, text, lang)
        if conversational:
            if self.state.get("shop_turn") != self.state["turn"]:
                self.state.pop("shop", None)
                self.state.pop("shop_turn", None)
            self.state["pending"] = None
            self.state.pop("exercise", None)
            return conversational
        self.state.pop("shop", None)
        self.state.pop("shop_turn", None)
        exercise = practice(self, text, lang)
        if exercise:
            self.state["pending"] = None
            return exercise
        self.state.pop("exercise", None)
        focus = self.state.get("focus", {})
        request = interpret(text, folded, lang, self.scope, self.thread,
                            self.state.get("subject_id", ""), tuple(self.state.get("choices", ())))
        if request and request.attribute == "change_time" and focus.get("intent") != "investigate":
            return self._reply("clarify", "local", .5, "Retome a investigação de uma meta primeiro."
                               if lang == "pt-BR" else "Return to a goal investigation first.")
        if request and request.intent == "cause" and focus.get("intent") not in ("goal", "investigate"):
            request = None
        if folded.strip(" .?!") in ("esqueca minhas preferencias", "forget my preferences"):
            from .adaptive import preferences
            return preferences(self, folded, lang)
        if request and request.intent == "why":
            if focus.get("intent") in ("math", "logic"):
                self.state["pending"] = None
                return self.explain_answer(focus["answer_id"], lang)
        if request and request.intent == "attribute":
            reply = self._attribute(request, lang)
            if reply:
                self.state["pending"] = None
                return reply
        if request and request.intent == "resume" and not request.entity:
            self.state["pending"] = None
            last = next((r for r in reversed(self.history()) if r["role"] == "atlas"
                         and (r.get("intent") or {}).get("name") not in ("resume", "sensitive")), None)
            prompt = "Qual assunto quer retomar?" if lang == "pt-BR" else "Which topic should we resume?"
            if last:
                prompt += "\n" + last["text"][:240]
            return self._reply("resume", "local", 1., prompt)
        if request and request.intent not in ("attribute", "why"):
            self.state["pending"] = None
            if request.intent == "goal":
                from .adaptive import logic
                context = logic(self, text.split(":", 1)[1].strip(), lang)
                answer = goals.respond(self, request, lang)
                answer["details"] = context.get("details")
                return answer
            return goals.respond(self, request, lang)
        self.state.pop("choices", None)
        self.state.pop("inventory_choices", None)
        cached = re.match(r"^(?:evidencias|evidence):\s*(.+)$", folded)
        if cached:
            rows = self.brain.themes.search(cached.group(1))
            return self._reply("evidence_cache", "evidência local", .5 if rows else .1,
                               self.brain.themes.render(rows, lang))
        local_answer = offline.commands(self, text, folded, lang) or workshop.dispatch(self, text, folded, lang)
        if local_answer:
            self.state["pending"] = None
            return local_answer
        lits = scan_literals(text)
        sk = skeleton(text, lits)
        handlers = (self._pending_answer, self._lesson_feedback, self._i_mean, self._define_alias, self._teach,
                    self._name_skill, self._forget, self._remember_fact, self._list_facts, self._list_skills,
                    self._adaptive, self._knowledge_cmds, self._invoke_skill, self._invoke_verb, self._apply_last, self._math,
                    self._feedback, self._explain, self._consolidate, self._command,
                    self._clock, self._status, self._help, self._small_talk, self._personal, self._recall, self._library, self._research)
        for handler in handlers:
            reply = handler(text, lits, sk, folded, lang)
            if reply is not None:
                return reply
            if handler == self._pending_answer:
                # A question is answered by the very next message, or dropped.
                self.state["pending"] = None
        # Unrecognised short public topics still get a concrete, editable
        # search proposal. They require confirmation even under auto-search.
        if (self.internet in ("allow","ask") and 3<=len(text)<=180 and not lits
                and self.research_offer(text,lang)
                and not re.search(r"[\r\n\[\]{}@=<>\x5c:]|\b(?:eu|meu|minha|meus|minhas|nosso|nossa|"
                                  r"voce|te|mim|my|me|i|we|our|you|nao|sem|lembre|esqueca|salve|"
                                  r"feche|abra|envie|mande|pare|execute|cancele|crie|edite)\b",folded)):
            from ..knowledge import analyze
            query=analyze(text,lang)
            if query["core"]:
                return self._start_research(query,lang,reason="proposal")
        return self._unknown(text, lang)

    def explain_answer(self, answer_id: int, lang: str) -> dict:
        """Only a snapshot from this conversation can answer an old button."""
        pt = lang == "pt-BR"
        item = next((r for r in self.history(MAX_HISTORY) if r.get("answer_id") == answer_id), {})
        explanation = "\n".join(item.get("proof", ())) or item.get("calculation")
        if not explanation:
            explanation = "Prova indisponível nesta conversa." if pt else "No proof in this conversation."
        return self._reply("explain", "local", 1., explanation, explains=answer_id)

    def _attribute(self, request, lang):
        words = set(tokens(request.entity))
        candidates = [f for f in self._facts() if f["predicate"] == self.fact_predicate
                      and set(tokens(f["subject"])).issubset(words)]
        if not candidates:
            return None
        pt = lang == "pt-BR"
        if len({f["subject"] for f in candidates}) > 1:
            return self._reply("clarify", "local", .5,
                               "A qual item se refere?" if pt else "Which item do you mean?")
        record = candidates[-1]
        fact = fold(record["object"])
        if request.attribute == "cancelled_by" and not re.search(r"\b(cancel\w*|desmarc\w*)\b", fact):
            return self._reply("recall", "local", 1.,
                               "Não há registro de cancelamento nem de responsável." if pt else
                               "There is no record of a cancellation or who was responsible.")
        if request.attribute == "time" and re.search(
                r"\b(?:\d{1,2}(?:h|:\d{2}| am| pm)|hoje|amanha|today|tomorrow|segunda|sexta)\b", fact):
            return self._reply("recall", "local", 1., _say("recall", lang, fact=record["object"]))
        if request.attribute == "place" and re.search(r"\b(em|na|no|sala|at|in|room)\b", fact):
            return self._reply("recall", "local", .9, _say("recall", lang, fact=record["object"]))
        if request.attribute == "person" and re.search(r"\b(responsavel|organizador|owner|organizer)\b", fact):
            return self._reply("recall", "local", .9, _say("recall", lang, fact=record["object"]))
        if request.attribute in ("time", "cancelled_by", "person", "place"):
            return self._reply("recall", "local", .5, "Esse detalhe não está registrado." if pt
                               else "I have no record of that detail.")
        return None

    def _personal(self, text, lits, sk, folded, lang):
        return offline.recall(self, folded, lang)

    def _library(self, text, lits, sk, folded, lang):
        if self.internet in ("ask","allow") and not offline.EXPLICIT.match(folded):
            if re.search(r"\b(?:hoje|atual|ultim[oa]s?|recentes?|precos?|noticias|descontos?|latest|current|today)\b",folded):
                return None
            local = offline.reference(self,text,folded,lang)
            if local and local.get("references") and local["intent"]["confidence"]<.6:
                self.state.pop("offline_vote",None)
                return self._research(text,lits,sk,folded,lang,implicit=True) or local
            return local
        return offline.reference(self,text,folded,lang)

    def _adaptive(self, text, lits, sk, folded, lang):
        return local(self, text, lits, sk, folded, lang)

    @staticmethod
    def _reply(name: str, rule: str, confidence: float, text: str, **extra) -> dict:
        out = {"intent": {"name": name, "rule": rule, "confidence": round(confidence, 2)},
               "text": text, "program": None, "explanation": None, "details": None,
               "options": [], "suggestions": [], "feedback": False, "actions": []}
        out.update(extra)
        return out

    # ------------------------------------------------------------ aliases
    def _expand_alias(self, message: str) -> Tuple[str, Optional[str]]:
        via = None
        for _ in range(ALIAS_DEPTH):
            a = self.aliases.get(fold(message).strip(" .!?"))
            if a:
                via = via or a["phrase"]
                message = a["command"]
                continue
            lits = scan_literals(message)
            a = self.aliases.get(skeleton(message, lits).strip(" .!?")) if lits else None
            if not a or "template" not in a or a.get("slots") != len(lits):
                break
            via = via or a["phrase"]
            message = a["template"].format(*(_src(x) for x in lits))
        return message, via

    @staticmethod
    def _phrase_template(missed: str, command: str) -> Optional[Tuple[str, str, int]]:
        """Generalise "organiza pra mim [3, 1, 2]" = "ordene [3, 1, 2]" into a
        pattern over its data: ("organiza pra mim §", "ordene {0}", 1)."""
        a, b = scan_literals(missed), scan_literals(command)
        if not a or len(a) != len(b):
            return None
        order, used = [], set()
        for lit in b:
            j = next((k for k, x in enumerate(a) if k not in used and x.value == lit.value), None)
            if j is None:
                return None
            used.add(j)
            order.append(j)
        parts, pos = [], 0
        for lit, j in zip(b, order):
            parts.append(command[pos:lit.start].replace("{", "{{").replace("}", "}}"))
            parts.append("{%d}" % j)
            pos = lit.end
        parts.append(command[pos:].replace("{", "{{").replace("}", "}}"))
        return skeleton(missed, a).strip(" .!?"), "".join(parts), len(a)

    def _define_alias(self, text, lits, sk, folded, lang):
        m = _ALIAS_PT.match(text) or _ALIAS_EN.match(text)
        if not m:
            return None
        phrase = strip_quotes(m.group(1))
        command = strip_quotes(m.group(2))
        key = fold(phrase).strip(" .!?")
        if not key or not command:
            return None
        if fold(command).strip(" .!?") == key:
            return self._reply("define_alias", "quando eu disser X, faça Y", 0.9, _say("alias_loop", lang))
        if key not in self.aliases and len(self.aliases) >= MAX_ALIASES:
            return self._reply("define_alias", "limit", 0.9, _say("too_many", lang, n=MAX_ALIASES))
        self.aliases[key] = {"phrase": phrase, "command": command, "created": self.clock()}
        self.memory.put(self.aliases_key, self.aliases)
        self.memory.ucs.audit("dialogue", "define_alias", {"phrase": phrase, "command": command})
        return self._reply("define_alias", "quando eu disser X, faça Y", 0.9,
                           _say("alias_set", lang, phrase=phrase, command=command),
                           suggestions=[phrase])

    # ------------------------------------------------------------ teaching
    def _example_pairs(self, text: str, lits: List[Literal], folded: str
                       ) -> Optional[List[Tuple[List[Literal], Literal]]]:
        """Group literals into (inputs, output) pairs using arrows or connectors."""
        if len(lits) < 2:
            return None
        explicit = any(ARROWS.match(between(text, a, b)) for a, b in zip(lits, lits[1:]))
        teach = bool(TEACH_WORDS.search(folded))
        pairs, cur, i = [], [], 0
        while i < len(lits):
            cur.append(lits[i])
            if i + 1 >= len(lits):
                break
            gap = between(text, lits[i], lits[i + 1])
            if ARROWS.match(gap) or (not explicit and CONNECTORS.match(gap)):
                pairs.append((cur, lits[i + 1]))
                cur = []
                i += 2
                if i < len(lits) and not SEPARATORS.match(between(text, lits[i - 1], lits[i])):
                    return None
                continue
            if gap != "," or not explicit:
                return None
            i += 1
        if cur or not pairs:
            return None
        if not explicit and not teach and len(pairs) < 2:
            return None
        if len({len(ins) for ins, _ in pairs}) != 1:
            return None
        return pairs

    def _teach(self, text, lits, sk, folded, lang):
        pairs = self._example_pairs(text, lits, folded)
        if pairs is None:
            return None
        if len(pairs) > MAX_EXAMPLES:
            return self._reply("teach", "examples", 0.95, _say("bad_examples", lang,
                               err=f"max {MAX_EXAMPLES}"))
        lines = "\n".join(", ".join(_src(x) for x in ins) + " -> " + _src(out) for ins, out in pairs)
        return self._solve_examples(lines, lang, rule="exemplos: entrada → saída", confidence=0.95)

    def _solve_examples(self, lines: str, lang: str, rule: str, confidence: float) -> dict:
        try:
            task = parse_examples(lines, name="chat", domain="general")
        except (ValueError, SyntaxError, TypeError, RecursionError) as exc:
            return self._reply("teach", rule, confidence, _say("bad_examples", lang, err=str(exc)))
        task.name = "chat-" + task.signature()[:12]
        task.context = "local" if self.thread == "main" else "chat." + self.thread
        res = self.atlas.solve(task, learn=True, verify_reuse=True)
        details = {"strategy": res.strategy, "candidates": int(res.candidates),
                   "cpu_s": round(float(res.cpu_s), 4), "confidence": round(float(res.confidence), 4),
                   "tier": res.tier, "size": res.size, "type": task.type_signature(),
                   "evidence": res.evidence, "calibration": res.calibration, "hypotheses": res.hypotheses,
                   "behaviours": res.behaviours, "checked": res.checked,
                   "abstractions_used": list(res.abstractions_used),
                   "library_version": res.library_version,
                   "episode_id": getattr(res, "episode_id", None), "examples": len(task.examples)}
        if not res.solved:
            why = res.limitation or _say("unsolved_tip", lang)
            text = _say("unsolved", lang, why=why)
            if res.partial:
                text += "\n" + _say("closest", lang, p=res.partial.get("program"))
            self.state["pending"] = None
            return self._reply("teach", rule, confidence, text, details=details,
                               suggestions=HELP[lang][:1])
        explanation = self.atlas.explain(res)
        self.state["last"] = {"program": res.program_text, "signature": task.type_signature(),
                              "examples": lines, "episode_id": details["episode_id"], "answer_id": self.state["turn"],
                              "explanation": explanation, "details": details, "source": "search",
                              "skill": None}
        lead = {"recall": "solved_recall", "reuse": "solved_reuse"}.get(res.strategy, "solved")
        text = _say(lead, lang) + "\n" + _say("effort", lang, conf=_pct(res.confidence),
                                               cand=f"{int(res.candidates):,}".replace(",", "." if lang == "pt-BR" else ","),
                                               strategy=_strategy(res.strategy, lang))
        if res.evidence == "confirmed":
            text += "\n" + ("Confirmada por avaliação." if lang == "pt-BR" else "Confirmed by feedback.")
        else:
            text += "\n" + ("Hipótese ainda sem confirmação." if lang == "pt-BR" else "Unconfirmed hypothesis.")
        options: List[str] = []
        if res.query is not None:
            q = ", ".join(format_value(v) for v in res.query)
            options = [format_value(v) for v in res.query_options][:6]
            self.state["pending"] = {"examples": lines, "query": q, "options": options}
            text += "\n" + _say("ambiguous", lang, q=q)
        else:
            self.state["pending"] = None
            text += "\n" + _say("name_tip", lang)
        return self._reply("teach", rule, confidence, text, program=res.program_text,
                           explanation=explanation, details=details, options=options,
                           feedback=details["episode_id"] is not None)

    def _pending_answer(self, text, lits, sk, folded, lang):
        pending = self.state.get("pending")
        if not pending:
            return None
        if re.fullmatch(r"(pular|pule|deixa pra la|esquece|cancelar?|skip|never ?mind|cancel)[.!]?", folded):
            self.state["pending"] = None
            return self._reply("answer_question", "pular", 0.9, _say("pending_skip", lang))
        answer = None
        m = re.fullmatch(r"(?:a |the )?(?:opcao|option|alternativa|numero|number)?\s*(\d)[.!]?|"
                         r"(?:a |the )?(primeira|segunda|terceira|first|second|third)(?: opcao| option)?[.!]?",
                         folded)
        if m and not lits or (m and m.group(2)):
            idx = int(m.group(1)) - 1 if m.group(1) else {"primeira": 0, "first": 0, "segunda": 1,
                                                         "second": 1, "terceira": 2, "third": 2}[m.group(2)]
            if 0 <= idx < len(pending["options"]):
                answer = pending["options"][idx]
        if answer is None and len(lits) == 1 and re.fullmatch(
                rf"(?:(?:a )?(?:resposta|saida) (?:e|eh|seria|deveria ser)|(?:the )?(?:answer|output) "
                rf"(?:is|should be)|e|eh|is|=|->)?\s*{PLACEHOLDER}[.!]?", sk):
            answer = _src(lits[0])
        if answer is None:
            return None
        lines = pending["examples"] + "\n" + pending["query"] + " -> " + answer
        self.state["pending"] = None
        return self._solve_examples(lines, lang, rule="resposta à pergunta de ambiguidade", confidence=0.9)

    # ------------------------------------------------------------- skills
    def _rejected(self, record):
        eid = record.get("origin_episode") or (record.get("details") or {}).get("episode_id")
        if eid:
            return (self.memory.episode(eid) or {}).get("correct") == 0
        if record.get("examples") and record.get("program"):
            try:
                task = parse_examples(record["examples"], name="legacy", domain="general")
                task.context = "local" if self.thread == "main" else "chat." + self.thread
                return parse_sexpr(record["program"]) in self.memory.refutations(task, self.atlas.library.version)
            except (ValueError, SyntaxError, TypeError):
                return True
        return False

    def _name_skill(self, text, lits, sk, folded, lang):
        m = re.match(rf"^{POLITE}(?:chame (?:isso|isto|essa regra|esse programa)?\s*de|nomeie (?:isso |isto )?(?:de|como)|"
                     r"salve (?:isso |isto |a regra |o programa )?como|guarde (?:isso |isto )?como|"
                     r"de o nome (?:de )?|call (?:it|this)|name (?:it|this)|save (?:it|this) as|"
                     r"remember (?:it|this) as)\s+(.+)$", folded)
        if not m:
            return None
        last = self.state.get("last")
        if not last or self._rejected(last):
            return self._reply("name_skill", "chame isso de X", 0.9, _say("no_program", lang))
        name = strip_quotes(original_tail(text, m.group(1), window=120))
        key = fold(name)
        if not re.fullmatch(r"[a-z0-9][a-z0-9 \-]{1,39}", key) or PLACEHOLDER in key:
            return self._reply("name_skill", "chame isso de X", 0.9, _say("bad_name", lang))
        if key not in self.skills and len(self.skills) >= MAX_SKILLS:
            return self._reply("name_skill", "limit", 0.9, _say("too_many", lang, n=MAX_SKILLS))
        existed = key in self.skills
        first_input = last["examples"].splitlines()[0].split(" -> ")[0]
        self.skills[key] = {"name": name, "key": key, "program": last["program"],
                            "origin_episode": last.get("origin_episode") or
                            (last.get("details") or {}).get("episode_id"),
                            "signature": last["signature"], "examples": last["examples"],
                            "explanation": last.get("explanation"), "created": self.clock(),
                            "uses": self.skills.get(key, {}).get("uses", 0)}
        self.memory.put(self.skills_key, self.skills)
        self.memory.ucs.audit("dialogue", "define_skill", {"name": name, "program": last["program"],
                                                           "signature": last["signature"]})
        say = _say("renamed", lang, name=name) if existed else _say("named", lang, name=name,
                                                                       example=first_input)
        return self._reply("name_skill", "chame isso de X", 0.95, say, program=last["program"],
                           suggestions=[f"{name} {first_input}"])

    def _list_skills(self, text, lits, sk, folded, lang):
        if not re.search(r"\b(meus comandos|comandos que (?:eu )?te ensinei|suas habilidades|minhas habilidades|"
                         r"o que (?:eu )?te ensinei|habilidades|my commands|your skills|skills|"
                         r"what did i teach you)\b", folded):
            return None
        if not self.skills:
            return self._reply("list_skills", "meus comandos", 0.9, _say("no_skills", lang),
                               suggestions=HELP[lang][:2])
        lines = [_say("skills", lang)]
        for s in self.skill_list():
            lines.append(f"• {s['name']} — {s['program']}  ({s['signature']})")
        return self._reply("list_skills", "meus comandos", 0.9, "\n".join(lines),
                           suggestions=[s["name"] + " " + s["examples"].splitlines()[0].split(" -> ")[0]
                                        for s in self.skill_list()[:4]])

    def _run_program(self, program: str, signature: Optional[str], lits: List[Literal]) -> List[dict]:
        prog = parse_sexpr(program)
        unknown = sorted({n for n in operators_used(prog) if not self.atlas.library.has(n)})
        if unknown:
            raise ValueError("unknown operator(s): " + ", ".join(unknown))
        types = input_types_of(signature) if signature else None
        n = len(types) if types else 1
        if len(lits) % n:
            raise ValueError(f"expected {n} value(s) per input")
        groups = [lits[i:i + n] for i in range(0, len(lits), n)][:20]
        rows = []
        for g in groups:
            shown = ", ".join(_src(x) for x in g)
            try:
                ins = parse_inputs(shown, types)[0]
                rows.append({"input": shown, "output": format_value(run(prog, ins, self.atlas.library))})
            except Exception as exc:  # noqa: BLE001 - any failure is reported per input
                rows.append({"input": shown, "error": str(exc) or type(exc).__name__})
        return rows

    def _rows_reply(self, intent: str, rule: str, confidence: float, lang: str, program: str,
                    rows: List[dict], explanation: Optional[str]) -> dict:
        lines = [_say("applied", lang)]
        for r in rows:
            if "error" in r:
                lines.append(_say("apply_error", lang, i=r["input"], err=r["error"]))
            else:
                lines.append(f"{r['input']} → {r['output']}")
        return self._reply(intent, rule, confidence, "\n".join(lines), program=program,
                           explanation=explanation, details={"rows": rows})

    def _invoke_skill(self, text, lits, sk, folded, lang):
        if not lits or not self.skills:
            return None
        head = re.sub(rf"^{POLITE}(?:use|usar|aplique|rode|execute|apply|run)?\s*(?:o comando |the command )?", "",
                      sk.split(PLACEHOLDER)[0]).strip(" :,")
        head = re.sub(r"\s+(?:em|no|na|nos|nas|on|to|for|com|with)$", "", head).strip()
        skill = self.skills.get(head)
        if skill is None:
            return None
        if self._rejected(skill):
            return self._reply("use_skill", "feedback", 1.,
                               "Regra rejeitada. Envie novos exemplos." if lang == "pt-BR"
                               else "Rejected rule. Please send new examples.")
        try:
            rows = self._run_program(skill["program"], skill["signature"], lits)
        except ValueError as exc:
            return self._reply("use_skill", skill["name"], 0.9,
                               _say("apply_error", lang, i=", ".join(_src(x) for x in lits), err=str(exc)))
        skill["uses"] = skill.get("uses", 0) + 1
        self.memory.put(self.skills_key, self.skills)
        self.state["last"] = {"program": skill["program"], "signature": skill["signature"],
                              "examples": skill["examples"], "episode_id": None,
                              "origin_episode": skill.get("origin_episode"),
                              "explanation": skill.get("explanation"), "details": None,
                              "source": "skill", "skill": skill["name"]}
        return self._rows_reply("use_skill", f"comando aprendido: {skill['name']}", 0.95, lang,
                                skill["program"], rows, skill.get("explanation"))

    def _invoke_verb(self, text, lits, sk, folded, lang):
        if not lits:
            return None
        head = re.sub(rf"^{POLITE}(?:pode |voce pode |can you |could you )?", "", sk.split(PLACEHOLDER)[0]).strip(" :,")
        head = re.sub(r"\s+(?:em|de|do|da|dos|das|no|na|on|of|in|for|a lista|the list|o texto|the text)$", "", head).strip()
        head = re.sub(r"^(?:me de|me diga|diga|calcule|mostre|give me|tell me|show me|show|compute)\s+", "", head)
        if head not in VERBS:
            return None
        programs, en, pt = VERBS[head]
        last_error = None
        for program in programs:
            try:
                rows = self._run_program(program, None, lits)
            except ValueError as exc:
                last_error = exc
                continue
            if all("error" not in r for r in rows):
                prog = parse_sexpr(program)
                self.state["last"] = {"program": program, "signature": None,
                                      "examples": ", ".join(_src(x) for x in lits[:1]) + " -> ?",
                                      "episode_id": None, "explanation": None, "details": None,
                                      "source": "verb", "skill": pt if lang == "pt-BR" else en}
                from ..language.controlled import describe
                return self._rows_reply("use_verb", f"verbo embutido: {pt if lang == 'pt-BR' else en}",
                                        0.9, lang, program, rows, describe(prog, self.atlas.library))
            last_error = ValueError(rows[0].get("error", ""))
        return self._reply("use_verb", f"verbo embutido: {pt if lang == 'pt-BR' else en}", 0.6,
                           _say("apply_error", lang, i=", ".join(_src(x) for x in lits), err=str(last_error)))

    def _apply_last(self, text, lits, sk, folded, lang):
        if not lits:
            return None
        bare = re.fullmatch(rf"(?:{PLACEHOLDER}\s*(?:,|e|and)?\s*)+[?.!]?", sk)
        cue = re.fullmatch(rf"{POLITE}(?:(?:e|and) )?(?:aplique|aplica|aplicar|teste|testa|rode|use|apply|run|try|test|"
                           r"(?:e )?(?:para|pra|com|em)|what about|how about|and for|for|com|agora com|now with|"
                           r"(?:e )?se (?:fosse|for))\s*(?:(?:isso|isto|a regra|it|this)\s*)?(?:em|no|na|a|ao|on|to|for|com|with)?\s*"
                           rf"(?:{PLACEHOLDER}\s*(?:,|e|and)?\s*)+[?.!]?", sk)
        if not (bare or cue):
            return None
        last = self.state.get("last")
        if not last or not last.get("program") or self._rejected(last):
            return self._reply("apply", "aplicar a última regra", 0.6, _say("no_program", lang),
                               suggestions=HELP[lang][:1])
        try:
            rows = self._run_program(last["program"], last.get("signature"), lits)
        except ValueError as exc:
            return self._reply("apply", "aplicar a última regra", 0.8,
                               _say("apply_error", lang, i=", ".join(_src(x) for x in lits), err=str(exc)))
        return self._rows_reply("apply", "aplicar a última regra", 0.85 if cue else 0.7, lang,
                                last["program"], rows, last.get("explanation"))

    # ------------------------------------------------------------- facts
    def _remember_fact(self, text, lits, sk, folded, lang):
        m = re.match(rf"^{POLITE}(?:lembr(?:e|a)(?:-se)?|anote|guarde|memorize|grave|remember|note|keep in mind)"
                     r"(?:\s+(?:que|de que|disso|that|this))?[:,]?\s+(.+)$", folded)
        if not m or re.match(r"^(?:it|this|isso|isto) as\b", m.group(1)):
            return None
        fact = original_tail(text, m.group(1))
        fact = re.sub(r"^(?:que|de que|that)\s+", "", fact, flags=re.I).strip().rstrip(".")
        if SENSITIVE.search(fold(fact)):
            return self._reply("remember", "lembre que …", 0.9, _say("sensitive", lang))
        subject, value = self._split_fact(fact)
        now = self.clock()
        if subject:
            before = [f for f in self.memory.query(subject, self.fact_predicate)]
            self.memory.assert_fact(subject, self.fact_predicate, fact, status="reported", source="user",
                                    confidence=0.9, valid_from=now)
            key = "remembered_update" if before else "remembered"
        else:
            self.memory.assert_fact(fold(fact)[:80], self.note_predicate, fact, status="reported",
                                    source="user", confidence=0.9, valid_from=now)
            key = "remembered"
        return self._reply("remember", "lembre que …", 0.95, _say(key, lang, fact=fact))

    @staticmethod
    def _split_fact(fact: str) -> Tuple[Optional[str], Optional[str]]:
        f = fold(fact)
        m = re.match(r"^(.{1,60}?)\s+(?:e|eh|sao|fica|ficam|sera|vai ser|is|are|will be)\s+(.+)$", f)
        if not m:
            return None, None
        subj = " ".join(t for t in tokens(m.group(1)) if t not in STOPWORDS)
        return (subj or None), m.group(2)

    def _facts(self) -> List[dict]:
        rows = []
        for pred in (self.fact_predicate, self.note_predicate):
            for f in self.memory.ucs.facts(None, pred):
                if f["status"] != "obsolete" and f["valid_to"] is None:
                    rows.append(dict(f))
        rows.sort(key=lambda f: f["id"])
        return rows

    def _list_facts(self, text, lits, sk, folded, lang):
        if not re.search(r"\b(o que (?:voce )?(?:lembra|sabe sobre mim|guardou|anotou)|"
                         r"(?:suas|minhas) (?:lembrancas|anotacoes|notas)|"
                         r"what do you remember|what did i tell you|my notes)\b", folded):
            return None
        facts = self._facts()
        if not facts:
            return self._reply("list_facts", "o que você lembra?", 0.9, _say("no_facts", lang))
        lines = [_say("facts", lang)] + [f"• {f['object']}" for f in facts[-30:]]
        return self._reply("list_facts", "o que você lembra?", 0.9, "\n".join(lines))

    def _recall(self, text, lits, sk, folded, lang):
        words = [t for t in tokens(folded) if t not in STOPWORDS and len(t) > 1]
        if not words:
            return None
        best, best_score = None, 0.0
        for f in self._facts():
            subj = [t for t in tokens(f["subject"]) if t not in STOPWORDS]
            if f["predicate"] == self.fact_predicate and subj:
                score = sum(t in words for t in subj) / len(subj)
            else:
                body = [t for t in tokens(fold(f["object"])) if t not in STOPWORDS]
                score = 0.8 * sum(t in body for t in words) / max(1, len(words))
            if score > best_score or (score == best_score and best is not None and f["id"] > best["id"]):
                best, best_score = f, score
        if best is None or best_score < 0.6:
            return None
        return self._reply("recall", "pergunta sobre algo que você me contou", round(best_score, 2),
                           _say("recall", lang, fact=best["object"]))

    def _forget(self, text, lits, sk, folded, lang):
        m = re.match(rf"^{POLITE}(?:esqueca|esquece|apague da memoria|forget)\s+(?:o comando |o atalho |"
                     r"a lembranca |que |the command |the shortcut |that |about |sobre |de )?(.+)$", folded)
        if not m:
            return None
        name = strip_quotes(m.group(1))
        key = fold(name)
        kb_reply = self._knowledge_forget(name, lang)
        if kb_reply is not None:
            return kb_reply
        if key in self.skills:
            del self.skills[key]
            self.memory.put(self.skills_key, self.skills)
            self.memory.ucs.audit("dialogue", "forget_skill", {"name": name})
            return self._reply("forget", "esqueça X", 0.9, _say("forgot_skill", lang, name=name))
        alias_key = key.strip(" .!?")
        if alias_key not in self.aliases:
            alias_key = next((k for k, a in self.aliases.items()
                              if fold(a["phrase"]).strip(" .!?") == alias_key), alias_key)
        if alias_key in self.aliases:
            del self.aliases[alias_key]
            self.memory.put(self.aliases_key, self.aliases)
            self.memory.ucs.audit("dialogue", "forget_alias", {"phrase": name})
            return self._reply("forget", "esqueça X", 0.9, _say("forgot_alias", lang, name=name))
        words = [t for t in tokens(key) if t not in STOPWORDS]
        n = 0
        for f in self._facts():
            hay = set(tokens(f["subject"])) | set(tokens(fold(f["object"])))
            if words and all(w in hay for w in words):
                self.memory.ucs.update_fact(f["id"], status="obsolete", valid_to=self.clock())
                n += 1
        if n:
            self.memory.ucs.audit("dialogue", "forget_facts", {"about": name, "count": n})
            self.memory.commit()
            return self._reply("forget", "esqueça X", 0.85, _say("forgot_facts", lang, n=n, name=name))
        return self._reply("forget", "esqueça X", 0.6, _say("forget_none", lang, name=name))

    # -------------------------------------------------------------- misc
    def _math(self, text, lits, sk, folded, lang):
        m = re.match(rf"^{POLITE}(?:quanto (?:e|eh|da|fica)|calcule|calcula|qual (?:e|eh) o resultado de|"
                     r"what(?:'s| is)|how much is|calculate|compute)\s+(.+)$", folded)
        expr = m.group(1) if m else (folded if arith.looks_arithmetic(folded) else None)
        if expr is None:
            return None
        try:
            value = arith.evaluate(expr, decimal_comma=(lang == "pt-BR"))
        except ZeroDivisionError:
            return self._reply("math", "conta", 0.9, _say("div_zero", lang))
        except arith.NotArithmetic:
            return None
        shown = expr.strip(" ?=!")
        answer = _say("math", lang, expr=shown, value=arith.format_number(value, lang == "pt-BR"))
        plus = re.fullmatch(r"(\d+)\s*\+\s*(\d+)", shown)
        if plus:
            step = (f"Parti de {plus[1]} e somei {plus[2]}." if lang == "pt-BR" else
                    f"I started from {plus[1]} and added {plus[2]}.")
        else:
            step = ("Calculei a expressão respeitando parênteses e precedência dos operadores."
                    if lang == "pt-BR" else "I evaluated parentheses first, then applied operator precedence.")
        return self._reply("math", "conta", 0.95, answer, calculation=step + " " + answer)

    def _feedback(self, text, lits, sk, folded, lang):
        good = re.fullmatch(r"(?:(?:isso|esta|ta|that'?s|it'?s)\s+)?(?:certo|correto|perfeito|exato|isso mesmo|"
                            r"acertou|muito bem|right|correct|perfect|exactly|well done|good job|👍)[.!]*", folded)
        bad = re.fullmatch(r"(?:(?:isso|esta|ta|that'?s|it'?s)\s+)?(?:errado|incorreto|nao e isso|nao era isso|"
                           r"errou|wrong|incorrect|that'?s not it|not right|👎)[.!]*", folded)
        if not (good or bad):
            return None
        last = self.state.get("last") or {}
        eid = last.get("episode_id")
        focus = self.state.get("focus", {})
        if eid is None or focus.get("intent") != "teach" or last.get("answer_id") != focus.get("answer_id"):
            return self._reply("feedback", "certo / errado", 0.8, _say("feedback_none", lang))
        try:
            self.atlas.feedback_episode(int(eid), bool(good))
        except KeyError:
            return self._reply("feedback", "certo / errado", 0.8, _say("feedback_none", lang))
        last["episode_id"] = None
        return self._reply("feedback", "certo / errado", 0.9,
                           _say("feedback_ok" if good else "feedback_bad", lang))

    def _explain(self, text, lits, sk, folded, lang):
        if not re.fullmatch(rf"{POLITE}(?:explique|explica|explique isso|por que|porque|como (?:voce )?(?:fez|chegou nisso|pensou)"
                            r"|mostre o raciocinio|explain|explain it|why|how did you do (?:it|that))[?.!]*", folded):
            return None
        last = self.state.get("last")
        if not last:
            return self._reply("explain", "explique", 0.9, _say("explain_none", lang))
        lines = [_say("explain", lang), f"• {last['program']}"]
        if last.get("explanation"):
            lines.append(f"• {last['explanation']}")
        d = last.get("details") or {}
        if d:
            lines.append("• " + _say("effort", lang, conf=_pct(d.get("confidence", 0)),
                                     cand=d.get("candidates"), strategy=_strategy(d.get("strategy", ""), lang)))
            if d.get("abstractions_used"):
                lines.append("• " + ", ".join(d["abstractions_used"]))
        if last.get("source") in ("skill", "verb"):
            lines.append(f"• {last.get('skill')}")
        return self._reply("explain", "explique", 0.9, "\n".join(lines), program=last["program"],
                           explanation=last.get("explanation"), details=d or None)

    def _consolidate(self, text, lits, sk, folded, lang):
        if not re.fullmatch(rf"{POLITE}(?:consolide|consolidar|consolida|durma|va dormir|aprenda com (?:a experiencia|o que fizemos|"
                            r"isso)|consolidate|sleep|learn from (?:experience|what we did))[.!]*", folded):
            return None
        return self._reply("consolidate", "consolide", 0.95, _say("consolidate", lang),
                           actions=[{"kind": "consolidate", "target": "library", "confirm": False,
                                     "label": "consolidate"}])

    def _command(self, text, lits, sk, folded, lang):
        if lits and not re.search(r"https?://|\.[a-z]{2,}", folded):
            return None
        action = commands.parse(text, lang)
        if action is None:
            return None
        kind, target = action["kind"], action["target"]
        if kind == "refused":
            self.memory.ucs.audit("dialogue", "refused_command", {"target": target})
            self.memory.commit()
            return self._reply("command", "pedido ao computador (recusado)", 0.9,
                               _say("refused", lang, t=target))
        if kind == "unknown_target":
            known = ", ".join(commands.label("open_app", k, lang) for k in commands.APPS)
            return self._reply("command", "abrir …", 0.6, _say("unknown_target", lang, t=target, known=known))
        if kind == "navigate":
            lbl = PAGE_LABELS[target][0 if lang == "pt-BR" else 1]
            action["label"] = lbl
            return self._reply("command", "ir para página", 0.9, _say("navigate", lang, label=lbl),
                               actions=[action])
        if kind == "sysinfo":
            action["label"] = "sysinfo"
            return self._reply("command", "informações do computador", 0.9, _say("sysinfo", lang),
                               actions=[action])
        lbl = target if kind == "open_url" else commands.label(kind, target, lang)
        action["label"] = lbl
        say = _say("action_confirm" if action["confirm"] else "action", lang, label=lbl)
        return self._reply("command", "abrir app, pasta ou site", 0.9, say, actions=[action])

    def _clock(self, text, lits, sk, folded, lang):
        now = _dt.datetime.fromtimestamp(self.clock())
        if re.search(r"\b(que horas? (?:sao|e)|horas agora|what time is it|the time|current time)\b", folded):
            return self._reply("time", "que horas são", 0.95, _say("time", lang, t=now.strftime("%H:%M")))
        if re.search(r"\b(que dia e hoje|qual (?:e )?a data|data de hoje|hoje e que dia|what(?:'s| is) the date|"
                     r"what day is (?:it|today)|today'?s date)\b", folded):
            if lang == "pt-BR":
                days = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira",
                        "sábado", "domingo"]
                months = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
                          "setembro", "outubro", "novembro", "dezembro"]
                d = f"{days[now.weekday()]}, {now.day} de {months[now.month - 1]} de {now.year}"
            else:
                d = now.strftime("%A, %B %d, %Y")
            return self._reply("date", "que dia é hoje", 0.95, _say("date", lang, d=d))
        return None

    def _status(self, text, lits, sk, folded, lang):
        if not re.search(r"\b(o que voce (?:ja )?aprendeu|estatisticas|status|seu estado|como voce esta|"
                         r"what have you learned|stats|statistics|how are you)\b", folded):
            return None
        s = self.atlas.stats()
        text_ = _say("status", lang, episodes=s["episodes"], solved=s["solved_episodes"],
                     abs=s["active_abstractions"], version=s["library_version"], skills=len(self.skills),
                     facts=len(self._facts()), aliases=len(self.aliases))
        text_ += "\n" + self.knowledge_status_line(lang)
        return self._reply("status", "o que você aprendeu?", 0.9, text_, details={"stats": s})

    def _help(self, text, lits, sk, folded, lang):
        if not re.fullmatch(rf"{POLITE}(?:ajuda|socorro|help|comandos|commands|menu|\?|o que (?:voce )?(?:sabe|consegue|pode) fazer|"
                            r"o que eu posso (?:pedir|fazer|dizer)|como (?:te )?uso|como funciona|what can you do|"
                            r"how does (?:this|it) work|how do i use (?:this|you))[?.!]*", folded):
            return None
        lines = [_say("help", lang)] + [f"• {h}" for h in HELP[lang]]
        if self.skills:
            lines.append(_say("skills", lang) + " " + ", ".join(s["name"] for s in self.skill_list()))
        return self._reply("help", "ajuda", 0.95, "\n".join(lines), suggestions=HELP[lang][:6])

    def _small_talk(self, text, lits, sk, folded, lang):
        if re.fullmatch(rf"{POLITE}(?:oi+|ola|opa|e ai|bom dia|boa tarde|boa noite|hello|hi|hey|good (?:morning|afternoon|evening))"
                        r"(?:,? atlas)?[!.]*", folded):
            return self._reply("greet", "saudação", 0.95, _say("greet", lang) + "\n" + _say("greet_tip", lang),
                               suggestions=HELP[lang][:4])
        if re.fullmatch(rf"{POLITE}(?:tudo bem|tudo bom|como vai|beleza|e ai,? tudo bem|how are you doing|how'?s it going)"
                        r"(?:,? atlas)?[?!.]*", folded):
            return self._reply("greet", "saudação", 0.9, _say("how_are_you", lang), suggestions=HELP[lang][:4])
        if re.fullmatch(r"(?:muito )?(?:obrigad[oa]|valeu|brigad[oa]|thanks|thank you|thx)(?: atlas)?[!.]*", folded):
            return self._reply("thanks", "agradecimento", 0.95, _say("thanks", lang))
        if re.search(r"\b(quem (?:e|eh) voce|o que (?:e|eh) voce|voce (?:e|eh) uma ia|who are you|what are you|"
                     r"are you (?:an )?ai|voce tem (?:consciencia|sentimentos)|are you conscious)\b", folded):
            return self._reply("identity", "quem é você?", 0.95, _say("identity", lang))
        return None

    def _i_mean(self, text, lits, sk, folded, lang):
        """After a message it did not understand: "quero dizer <command>" teaches the phrase."""
        m = re.match(r"^\s*(?:eu\s+)?(?:quis dizer|quero dizer|queria dizer|isso significa|significa|"
                     r"i mean|i meant|that means)\s*[:,]?\s+(.+)$", text, re.I | re.S)
        missed = self.state.get("last_unknown")
        if not m or not missed:
            return None
        command = strip_quotes(m.group(1))
        key = fold(missed).strip(" .!?")
        if not command or fold(command).strip(" .!?") == key:
            return None
        self.state["last_unknown"] = None
        entry = {"phrase": missed, "command": command, "created": self.clock(), "learned": True}
        tpl = self._phrase_template(missed, command)
        if tpl is not None:
            key = tpl[0]
            entry.update(template=tpl[1], slots=tpl[2], pattern=tpl[0])
        if key not in self.aliases and len(self.aliases) >= MAX_ALIASES:
            return self._reply("learn_phrase", "quero dizer …", 0.9, _say("too_many", lang, n=MAX_ALIASES))
        self.aliases[key] = entry
        self.memory.put(self.aliases_key, self.aliases)
        self.memory.ucs.audit("dialogue", "learn_phrase", {"phrase": missed, "command": command})
        reply = self._dispatch(command, lang)
        shown = tpl[0].replace(PLACEHOLDER, "…") if tpl is not None else missed
        reply["text"] = _say("learned_phrase", lang, phrase=shown) + "\n" + reply["text"]
        reply["intent"]["learned_phrase"] = missed
        return reply

    def _unknown(self, text: str, lang: str) -> dict:
        self.state["last_unknown"] = text
        pt = lang == "pt-BR"
        suggestions = []
        offer = self.research_offer(text, lang)
        if offer:
            suggestions.append(offer)
        else:
            suggestions.append("O que você consegue fazer?" if pt else "What can you do?")
        return self._reply("unknown", "nenhuma regra reconheceu a mensagem", 0.0,
                           ("Quer que eu pesquise esse assunto ou ajude a escrever algo sobre ele?" if pt else
                            "Should I research that topic or help you write about it?") if offer else
                           ("Pode me dar um pouco mais de contexto? O que gostaria de conseguir?" if pt else
                            "Could you give me a little more context? What would you like to achieve?"),
                           suggestions=suggestions)

    # ---------------------------------------------------------- storage
    def _remember_turn(self, entry: dict, user=None) -> None:
        # One history rewrite per pair, including the title. The authoritative
        # device list and alert state already have a home in commitments.
        hist = self.memory.get(self.history_key) or []
        if user:
            hist.append(user)
        entry = dict(entry)
        if entry.get("card") and entry.get("goal"):
            entry["goal"] = {k: entry["goal"][k] for k in ("id", "state", "revision")}
        entry.pop("goals", None)
        entry.setdefault("time", self.clock())
        if (entry.get("intent") or {}).get("name") == "evidence_cache":
            entry = dict(entry, text=("Consulta à memória seletiva." if entry.get("lang")=="pt-BR" else "Selective memory lookup."))
        if entry.get("web_brief") or (entry.get("lesson") and entry["lesson"].get("origin") == "research"):
            # Reopening a chat must not rehydrate the pages that produced the answer.
            cites = ([s["host"] for s in entry["web_brief"]["sections"]] if entry.get("web_brief")
                     else [s["domain"] for s in entry["lesson"].get("sources", [])])
            query = entry.get("web_query") or entry.get("lesson",{}).get("question","")
            msg = "Pesquisa concluída. Fontes" if entry.get("lang") == "pt-BR" else "Research complete. Sources"
            entry = {"role": "atlas", "intent": entry["intent"], "time": entry["time"],
                     "in_reply_to": entry.get("in_reply_to"), "delayed": entry.get("delayed"),
                     "lang": entry["lang"], "text": msg + " · " + ", ".join(cites),
                     "suggestions": [query]}
        if entry.get("actions"):
            entry["actions"] = [{k: v for k, v in a.items() if k not in ("routes", "token")}
                                for a in entry["actions"]]
        hist.append(entry)
        hist = hist[-MAX_HISTORY:]
        # Lessons carry their sources and how they were made; older ones keep only their text.
        for old in hist[:-RICH_HISTORY]:
            old.pop("files", None)
            old.pop("comparison", None)
            if "lesson" in old or (old.get("details") or {}).get("research"):
                old.pop("lesson", None)
                old.pop("details", None)
        self.memory.ucs.set_meta(self.history_key, hist)
        title_entry = user or entry
        self.brain.db.execute("UPDATE atlas_dialogues SET updated=?,title=CASE WHEN title='' AND ?='user' "
                              "THEN ? ELSE title END WHERE id=?",
                              (self.clock(), title_entry.get("role"), title_entry.get("text", "")[:60], self.thread))

    def _save(self) -> None:
        self.memory.ucs.set_meta(self.state_key, self.state)
        self.memory.commit()


def known_skill_names(conv: Conversation) -> Sequence[str]:
    return [s["name"] for s in conv.skill_list()]


__all__ = ["Conversation", "detect_lang", "HELP", "to_sexpr"]
