"""Controlled semantic compiler: Portuguese and English sentences -> CIR (v0.1).

A small, hand-written grammar that turns a documented set of constructions
into CIR statements (``cir.model``) and abstains, with a reason, on
everything else. It is not a general parser. Its purpose in Phase 0 is to
measure whether abstaining keeps misreadings rare (hypothesis H15 in
research/hypotheses-v5-phase0.md), and how fast coverage falls on
paraphrases it was not written for.

Constructions (both languages)
------------------------------
facts       ``srv-db1 é um servidor de produção`` / ``srv-db1 is a production
            server``; ``X é crítico`` / ``X is critical``; ``X depende de Y`` /
            ``X depends on Y`` for the verbs in ``RELATIONS``; negation
            (``não``, ``not``, ``does not``); coordinated subjects
            (``arara, osso e radar são palíndromos``)
rules       ``Todo/Toda``, ``Todos os/Todas as``, ``Nenhum/Nenhuma`` and
            ``Every``, ``All``, ``No`` + class [+ ``que``/``that`` + verb
            phrase] + verb phrase; ``'depende de' é transitiva`` (or
            ``simétrica``) / ``'depends on' is transitive`` (``symmetric``)
questions   yes/no (``srv-db1 é crítico?``, ``Is srv-db1 critical?``,
            ``Does X depend on Y?``, ``É verdade que ...?``, ``Is it true
            that ...?``); subject questions (``Quais servidores são
            críticos?``, ``Quais são palíndromos?``, ``Quem/O que depende de
            X?``, ``Which/Who/What ...?``); ``Por quê?`` / ``Why?``,
            optionally followed by a yes/no question
goals       ``Quero/Preciso <desativar|impedir|...> <alvo> [sem <afetar> <x>]``
            / ``I need/want to <disable|prevent|...> <target> [without
            <affecting> <x>]``; target and constraint are kept as text

It abstains on quantifiers other than the universal and the negative
universal ones, frequency and time words, tenses other than the present,
modality, comparison, disjunction, conditionals, restriction (``só``,
``only``), counting, pronouns, prepositions inside class names (other than
Portuguese ``de`` and its contractions), the passive voice, object
questions, unknown verbs, more than one sentence, and any word order it does
not know.

Class and property names are the words of the sentence, singularised and
folded ("servidores de produção" -> ``servidor_de_producao``): words from
different languages or genders stay different predicates.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from .model import Atom, Goal, Rule, Statement, fold

OK, ABSTAIN = "ok", "abstain"

# relation id, verb forms (folded), prepositions that must follow (folded)
RELATIONS: Dict[str, List[Tuple[str, Tuple[str, ...], Tuple[str, ...]]]] = {
    "pt": [
        ("depends_on", ("depende", "dependem"), ("de", "do", "da", "dos", "das")),
        ("requires", ("exige", "exigem"), ()),
        ("requires", ("precisa", "precisam"), ("de", "do", "da", "dos", "das")),
        ("has", ("tem",), ()),
        ("uses", ("usa", "usam"), ()),
        ("protects", ("protege", "protegem"), ()),
        ("monitors", ("monitora", "monitoram"), ()),
        ("runs_on", ("roda", "rodam"), ("em", "no", "na", "nos", "nas")),
        ("manages", ("gerencia", "gerenciam"), ()),
        ("contains", ("contem",), ()),
        ("belongs_to", ("pertence", "pertencem"), ("a", "ao", "aos", "as")),
        ("connects_to", ("conecta-se", "conectam-se", "conecta", "conectam"),
         ("a", "ao", "aos", "as", "com")),
    ],
    "en": [
        ("depends_on", ("depends", "depend"), ("on",)),
        ("requires", ("requires", "require", "needs", "need"), ()),
        ("has", ("has", "have"), ()),
        ("uses", ("uses", "use"), ()),
        ("protects", ("protects", "protect"), ()),
        ("monitors", ("monitors", "monitor"), ()),
        ("runs_on", ("runs", "run"), ("on",)),
        ("manages", ("manages", "manage"), ()),
        ("contains", ("contains", "contain"), ()),
        ("belongs_to", ("belongs", "belong"), ("to",)),
        ("connects_to", ("connects", "connect"), ("to",)),
    ],
}

PROPERTIES = {
    "pt": {"transitiva": "transitive", "transitivo": "transitive",
           "simetrica": "symmetric", "simetrico": "symmetric"},
    "en": {"transitive": "transitive", "symmetric": "symmetric"},
}

PT_CONNECTORS = frozenset({"de", "do", "da", "dos", "das"})

_LEX = {
    "pt": {
        "articles": {"o", "a", "os", "as", "um", "uma", "uns", "umas"},
        "definite": {"o", "a", "os", "as"},
        "indefinite": {"um", "uma"},
        "conj": {"e"},                     # matched on the lower-case form: "é" is the copula
        "rel": {"que"},
        "quantifiers": {"todo", "toda", "todos", "todas", "qualquer", "cada", "nenhum", "nenhuma"},
        "wh": {"quais", "qual", "quem", "porque"},
        "blocked": {"por", "pelo", "pela", "pelos", "pelas", "para", "pra", "em", "no", "na",
                    "nos", "nas", "num", "numa", "com", "sem", "sobre", "entre", "contra", "ate",
                    "ao", "aos", "o", "a", "os", "as", "um", "uma", "uns", "umas", "que", "quem",
                    "qual", "quais", "onde", "como", "e", "ou", "nao", "se"},
    },
    "en": {
        "articles": {"the", "a", "an"},
        "definite": {"the"},
        "indefinite": {"a", "an"},
        "conj": {"and"},
        "rel": {"that"},
        "quantifiers": {"every", "each", "any", "all", "no"},
        "wh": {"which", "who", "what", "why"},
        "blocked": {"by", "to", "on", "from", "with", "for", "of", "in", "at", "into", "onto",
                    "over", "under", "about", "than", "without", "via", "per", "through",
                    "between", "across", "after", "before", "a", "an", "the", "that", "which",
                    "who", "whom", "whose", "what", "where", "and", "or", "not", "is", "are",
                    "does", "do"},
    },
}

# (reason, folded words). Checked on every token outside quotes.
GUARDS = {
    "pt": [
        ("only 'todo', 'todos' and 'nenhum' are understood as quantifiers",
         {"alguns", "algumas", "algum", "alguma", "muitos", "muitas", "poucos", "poucas",
          "varios", "varias", "diversos", "diversas", "maioria", "qualquer", "quaisquer",
          "cada", "ambos", "ambas", "certos", "certas", "existe", "existem", "ha"}),
        ("frequency words are not supported",
         {"sempre", "nunca", "jamais", "geralmente", "normalmente", "frequentemente",
          "raramente", "costuma", "costumam", "usualmente", "tipicamente"}),
        ("time and tenses other than the present are not supported",
         {"ontem", "hoje", "amanha", "agora", "antes", "depois", "ate", "desde", "quando",
          "durante", "era", "eram", "foi", "foram", "sera", "serao", "estava", "estavam",
          "esteve", "ja", "ainda", "esta", "estao", "ficou", "virou", "tinha", "tinham",
          "tera", "teve"}),
        ("modality is not supported",
         {"talvez", "pode", "podem", "poderia", "poderiam", "deve", "devem", "deveria",
          "deveriam", "seja", "sejam", "esteja", "estejam", "provavelmente", "possivelmente",
          "certamente", "precisaria"}),
        ("comparisons are not supported",
         {"mais", "menos", "maior", "menor", "melhor", "pior", "igual", "iguais",
          "diferente", "diferentes", "tanto", "quanto", "como"}),
        ("disjunction is not supported", {"ou", "nem"}),
        ("restrictions and contrasts are not supported",
         {"so", "somente", "apenas", "exceto", "salvo", "unicamente", "inclusive", "mas",
          "porem", "contudo", "entretanto"}),
        ("counting and quantities are not supported",
         {"quantos", "quantas", "total", "soma", "media", "numero", "dois", "duas", "tres",
          "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "cem", "mil", "metade"}),
        ("pronouns cannot be resolved",
         {"ele", "ela", "eles", "elas", "isso", "isto", "aquilo", "eu", "voce", "voces",
          "este", "esse", "aquele", "essa", "aquela", "estes", "esses", "aqueles", "estas",
          "essas", "aquelas", "lhe", "seu", "sua", "seus", "suas"}),
        ("only quais/qual/quem/o que questions are supported", {"onde", "cujo", "cuja"}),
        ("causal statements are not supported", {"pois", "portanto", "logo"}),
    ],
    "en": [
        ("only 'every', 'all' and 'no' are understood as quantifiers",
         {"some", "many", "most", "few", "several", "various", "certain", "any", "each",
          "both", "either", "neither", "there", "exists", "exist"}),
        ("frequency words are not supported",
         {"always", "never", "usually", "often", "sometimes", "rarely", "generally",
          "typically", "normally", "seldom", "frequently", "occasionally"}),
        ("time and tenses other than the present are not supported",
         {"yesterday", "today", "tomorrow", "now", "before", "after", "until", "since",
          "when", "whenever", "during", "was", "were", "will", "had", "already", "still",
          "ago", "currently", "became", "been", "did"}),
        ("modality is not supported",
         {"might", "may", "could", "should", "must", "would", "can", "perhaps", "maybe",
          "probably", "possibly", "shall", "ought", "cannot", "likely"}),
        ("comparisons are not supported",
         {"more", "less", "fewer", "than", "same", "different", "equal", "as"}),
        ("disjunction is not supported", {"or", "nor"}),
        ("restrictions and contrasts are not supported",
         {"only", "except", "just", "solely", "but", "however", "although", "unless"}),
        ("conditionals are not supported", {"if"}),
        ("counting and quantities are not supported",
         {"how", "number", "total", "sum", "average", "count", "two", "three", "four",
          "five", "six", "seven", "eight", "nine", "ten", "hundred", "thousand",
          "million", "half", "dozen"}),
        ("pronouns cannot be resolved",
         {"it", "its", "this", "these", "those", "they", "them", "he", "she", "him", "her",
          "we", "us", "you", "i", "me", "my", "our", "your", "their"}),
        ("only which/who/what questions are supported", {"where", "whose", "whom"}),
        ("causal statements are not supported", {"because", "so", "therefore", "thus", "hence"}),
    ],
}

PT_WANT = {"quero", "queremos", "preciso", "precisamos", "desejo", "desejamos", "gostaria",
           "gostariamos"}
PT_INTENTS = {"desativar": "disable", "desabilitar": "disable", "ativar": "enable",
              "habilitar": "enable", "impedir": "prevent", "evitar": "prevent",
              "prevenir": "prevent", "bloquear": "prevent", "proibir": "prevent",
              "permitir": "allow", "liberar": "allow", "garantir": "ensure",
              "assegurar": "ensure"}
PT_KEEP = {"afetar", "bloquear", "quebrar", "impactar", "interromper", "prejudicar", "perder",
           "desativar", "parar", "derrubar", "comprometer"}
EN_INTENTS = {"disable": "disable", "enable": "enable", "prevent": "prevent", "stop": "prevent",
              "block": "prevent", "avoid": "prevent", "allow": "allow", "permit": "allow",
              "ensure": "ensure"}
EN_INTENTS2 = {("turn", "off"): "disable", ("turn", "on"): "enable", ("make", "sure"): "ensure"}
EN_KEEP = {"affecting", "blocking", "breaking", "disrupting", "impacting", "stopping",
           "losing", "disabling", "interrupting", "harming"}

_MARKERS = {
    "pt": {"é", "são", "não", "de", "do", "da", "dos", "das", "que", "todo", "toda", "todos",
           "todas", "nenhum", "nenhuma", "quais", "qual", "quem", "um", "uma", "o", "os", "as",
           "tem", "por", "quê", "quero", "preciso", "sem", "e", "depende", "dependem", "exige",
           "exigem", "usa", "verdade", "se", "em", "na", "com", "para", "eu"},
    "en": {"is", "are", "not", "the", "an", "every", "all", "which", "who", "what", "does",
           "do", "has", "have", "i", "need", "want", "to", "without", "of", "that", "and",
           "depends", "depend", "requires", "require", "uses", "why", "true", "on", "it",
           "by", "for", "in", "with", "if", "was"},
}

_TOKEN = re.compile(r"'([^']+)'|\"([^\"]+)\"|([^\W_](?:[\w.\-]*[^\W_])?)|([,;:?!.])")
_WORD = re.compile(r"[a-z0-9]+(?:[-.][a-z0-9]+)*")
_NAME = re.compile(r"[a-z0-9][a-z0-9._\-]*")


class _Abstain(Exception):
    """Raised anywhere in the grammar: the sentence is not read."""


@dataclass(frozen=True)
class Tok:
    surface: str
    low: str          # lower case, accents kept ("é" is not "e")
    fold: str         # lower-case ASCII
    quoted: bool = False
    punct: bool = False


@dataclass
class Reading:
    status: str
    statements: List[Statement] = field(default_factory=list)
    reason: str = ""
    lang: str = ""
    text: str = ""

    @property
    def ok(self) -> bool:
        return self.status == OK

    def readings(self) -> List[str]:
        return [s.reading() for s in self.statements]

    def to_dict(self) -> dict:
        return {"status": self.status, "readings": self.readings(), "reason": self.reason,
                "lang": self.lang, "text": self.text}


def tokens(text: str) -> Optional[List[Tok]]:
    """Words, quoted strings and punctuation; None if a character is not handled."""
    t = (text.replace("’", "'").replace("‘", "'")
         .replace("“", '"').replace("”", '"'))
    t = re.sub(r"\b(can)'t\b", r"\1 not", t, flags=re.I)
    t = re.sub(r"\bwon't\b", "will not", t, flags=re.I)
    t = re.sub(r"\b(\w+)n't\b", r"\1 not", t, flags=re.I)
    t = re.sub(r"\b(I|we|you|they)'d\b", r"\1 would", t, flags=re.I)
    t = re.sub(r"\b(I)'m\b", r"\1 am", t, flags=re.I)
    out: List[Tok] = []
    pos = 0
    for m in _TOKEN.finditer(t):
        if t[pos:m.start()].strip():
            return None
        pos = m.end()
        quoted = m.group(1) if m.group(1) is not None else m.group(2)
        if quoted is not None:
            out.append(Tok(quoted, quoted.lower(), fold(quoted), quoted=True))
        elif m.group(3) is not None:
            w = m.group(3)
            out.append(Tok(w, w.lower(), fold(w)))
        else:
            out.append(Tok(m.group(4), m.group(4), m.group(4), punct=True))
    if t[pos:].strip():
        return None
    return out


_PT_INVARIANT = {"lapis", "onibus", "virus", "status", "campus", "bonus", "atlas", "simples",
                 "mais", "menos", "tenis", "pires", "oculos", "pais", "gas", "mes", "ingles",
                 "portugues", "atraves", "anus"}


def singular_pt(word: str) -> str:
    """Portuguese plural -> singular for regular forms (lower case, accents kept)."""
    if fold(word) in _PT_INVARIANT or len(word) <= 3:
        return word
    if word.endswith(("ões", "ães")):
        return word[:-3] + "ão"
    if word.endswith("éis"):
        return word[:-3] + "el"
    if word.endswith("óis"):
        return word[:-3] + "ol"
    if word.endswith("ais"):
        return word[:-2] + "l"
    if word.endswith("ns"):
        return word[:-2] + "m"
    if word.endswith("res") and word[-4] in "aeiouáéíóúâêôãõ":
        return word[:-2]
    if word.endswith("zes"):
        return word[:-2]
    if word.endswith("s") and word[-2] in "aeiouáéíóúâêôãõ":
        return word[:-1]
    return word


_EN_IRREGULAR = {"people": "person", "children": "child", "men": "man", "women": "woman",
                 "mice": "mouse", "feet": "foot", "teeth": "tooth", "indices": "index",
                 "matrices": "matrix", "vertices": "vertex", "criteria": "criterion",
                 "analyses": "analysis"}
_EN_INVARIANT = {"series", "species", "news", "status", "lens", "chaos", "physics",
                 "mathematics", "analysis", "basis", "crisis", "thesis"}


def singular_en(word: str) -> str:
    """English plural -> singular for regular forms (lower case)."""
    if word in _EN_IRREGULAR:
        return _EN_IRREGULAR[word]
    if word in _EN_INVARIANT or len(word) <= 3 or word.endswith(("ss", "us", "is", "ous")):
        return word
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith(("sses", "shes", "ches", "xes", "zzes")):
        return word[:-2]
    if word.endswith("s"):
        return word[:-1]
    return word


def _guess(toks: Sequence[Tok]) -> List[str]:
    pt = sum(1 for t in toks if not t.quoted and t.low in _MARKERS["pt"])
    en = sum(1 for t in toks if not t.quoted and t.low in _MARKERS["en"])
    if pt > en:
        return ["pt"]
    if en > pt:
        return ["en"]
    return ["pt", "en"]


def _ident(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


class _Parser:
    """One sentence in one language. Every failure raises _Abstain."""

    def __init__(self, lang: str, toks: List[Tok], question: bool):
        self.lang = lang
        self.pt = lang == "pt"
        self.toks = toks
        self.question = question
        self.first = toks[0]
        self.names: Dict[str, str] = {}
        lex = _LEX[lang]
        self.articles = lex["articles"]
        self.definite = lex["definite"]
        self.indefinite = lex["indefinite"]
        self.conj = lex["conj"]
        self.rel = lex["rel"]
        self.verb_forms = {f for _, forms, _ in RELATIONS[lang] for f in forms}
        self.blocked = lex["blocked"] | self.verb_forms
        self.function_words = self.blocked | lex["quantifiers"] | lex["wh"]

    # ------------------------------------------------------------- entry
    def parse(self) -> List[Statement]:
        why = self._why()
        if why is not None:
            return why
        goal = self._goal()
        if goal is not None:
            return [goal]
        toks, forced = self._truth_prefix(self.toks)
        # Imperative prefixes introduce a wh-query, never an assertion.
        lead = [t.fold for t in toks[:3]]
        if lead in (["me", "diga", "quais"], ["tell", "me", "which"]):
            toks, forced = toks[2:], True
        question = self.question or forced
        # Only the narrow quantifier constructions below can consume words
        # otherwise guarded as temporal or existential. Keep every other guard.
        if question:
            existential = self._witness_query(toks)
            if existential is not None:
                return existential
        else:
            toks = self._generic_always(toks)
        self._guards(toks)
        inverse = self._object_question(toks)
        if inverse is not None:
            return inverse
        for path in (self._wh, self._property, self._universal):
            out = path(toks, question)
            if out is not None:
                return out
        if not self.pt and toks[0].fold in ("is", "are", "does", "do"):
            return [Statement("query", query=tuple(self._inverted(toks)))]
        atoms = self._clause(toks)
        if question:
            return [Statement("query", query=tuple(atoms))]
        return [Statement("fact", atom=a) for a in atoms]

    def _generic_always(self, toks: List[Tok]) -> List[Tok]:
        """Read a generic class with an explicit invariant. Never quantify a name."""
        marker = "sempre" if self.pt else "always"
        indices = [i for i, t in enumerate(toks) if t.fold == marker and not t.quoted]
        if len(indices) != 1:
            return toks
        k = indices[0] - 1
        if k < 1 or k + 2 >= len(toks) or toks[k].quoted:
            return toks
        copula = toks[k].low
        noun = toks[:k]
        if noun[0].fold in self.indefinite and copula == ("é" if self.pt else "is"):
            noun = noun[1:]
            quantifier = ["todo"] if self.pt else ["every"]
        elif copula in (("são", "sao") if self.pt else ("are",)):
            head = noun[0] if self.pt else noun[-1]
            if not head.fold.endswith("s"):
                return toks
            quantifier = ["todos", "os"] if self.pt else ["all"]
        else:
            return toks
        if not noun or any(self._namey(t) or t.fold in self.function_words for t in noun):
            return toks
        return [Tok(q, q, q) for q in quantifier] + noun + [toks[k]] + toks[k + 2:]

    def _witness_query(self, toks: List[Tok]) -> Optional[List[Statement]]:
        """Ask for matching witnesses. No witness is not evidence of non-existence."""
        words = [t.fold for t in toks]
        if self.pt and words[:2] in (["existe", "algum"], ["existe", "alguma"], ["ha", "algum"],
                                      ["ha", "alguma"]):
            body = toks[2:]
        elif not self.pt and words[:3] in (["is", "there", "a"], ["is", "there", "an"]):
            body = toks[3:]
        else:
            return None
        if len(body) not in (1, 2) or any(t.quoted or t.punct for t in toks):
            raise _Abstain("expected one class with at most one property")
        self._guards(body)
        # Require an adjective in the two-word form to avoid splitting compound nouns.
        if len(body) == 2:
            attr = body[-1] if self.pt else body[0]
            if attr.fold not in {"ativo", "ativa", "inativo", "inativa", "critico", "critica", "livre",
                                 "disponivel", "indisponivel", "conforme", "seguro", "segura", "pendente",
                                 "active", "inactive", "critical", "available", "unavailable", "safe", "free"}:
                raise _Abstain("uncertain adjective or compound class")
        return [Statement("query", query=tuple(Atom(self._class_pred([t], False, article=False), ("?x",))
                                               for t in body))]

    def _object_question(self, toks: List[Tok]) -> Optional[List[Statement]]:
        """Bind the unknown object of an existing binary relation."""
        if len(toks) < 4 or toks[0].quoted or toks[1].quoted:
            return None
        if self.pt and toks[1].fold == "que" and toks[0].fold in ("de", "do", "da", "em", "a", "com"):
            subject = toks[2:-1]
            verb = [toks[-1], toks[0]]
        elif not self.pt and toks[0].fold == "what" and toks[1].fold == "does":
            first = 3 if toks[2].fold in self.definite and not toks[2].quoted else 2
            subject, verb = toks[2:first + 1], toks[first + 1:]
        else:
            return None
        if not subject or not verb:
            raise _Abstain("incomplete relation question")
        names, end = self._subjects(subject)
        relation = self._match_verb(verb, 0)
        if (len(names) != 1 or end != len(subject) or relation is None or relation[1] != len(verb)):
            raise _Abstain("unclear subject or object")
        return [Statement("query", query=(Atom(relation[0], (names[0], "?x")),))]

    # ------------------------------------------------------------ guards
    def _guards(self, toks: Sequence[Tok]) -> None:
        if any(t.punct and t.surface != "," for t in toks):
            raise _Abstain("one sentence at a time, please")
        for n, t in enumerate(toks):
            if t.quoted or t.punct:
                continue
            if n == 0 and t.fold in (("cada", "qualquer") if self.pt else ("each", "any")):
                continue
            for reason, words in GUARDS[self.lang]:
                if t.fold in words:
                    raise _Abstain(f"{reason} ('{t.surface}')")
            if self.pt and t.low in ("nós", "vós"):
                raise _Abstain(f"pronouns cannot be resolved ('{t.surface}')")
            if t.fold.isdigit() and n + 1 < len(toks):
                nxt = toks[n + 1]
                if not nxt.punct and not self._namey(nxt) and nxt.fold not in self.function_words:
                    raise _Abstain(f"counting and quantities are not supported ('{t.surface} "
                                   f"{nxt.surface}')")
        if self.pt and toks and toks[0].fold in ("se", "caso"):
            raise _Abstain(f"conditionals are not supported ('{toks[0].surface}')")

    def _truth_prefix(self, toks: List[Tok]) -> Tuple[List[Tok], bool]:
        prefix = ("é", "verdade", "que") if self.pt else ("is", "it", "true", "that")
        if tuple(t.low for t in toks[:len(prefix)]) == prefix:
            rest = toks[len(prefix):]
            if not rest:
                raise _Abstain("nothing after the question prefix")
            return rest, True
        return toks, False

    # -------------------------------------------------------------- words
    def _namey(self, t: Tok) -> bool:
        """Looks like a name: quoted, digits, '-', '_', '.', or capitals not due to
        the start of the sentence."""
        if t.quoted:
            return True
        s = t.surface
        if any(ch.isdigit() or ch in "-_." for ch in s):
            return True
        rest = s[1:] if t is self.first else s
        return any(ch.isupper() for ch in rest)

    def _is_blocked(self, t: Tok) -> bool:
        return t.fold in self.blocked or t.low in ("é", "são")

    def _remember(self, const: str, surface: str) -> str:
        self.names.setdefault(const, surface)
        return const

    def _name(self, t: Tok) -> str:
        if t.quoted:
            return self._remember(fold(t.surface).strip(), t.surface)
        return self._remember(t.fold, t.surface)

    def _is_subject(self, t: Tok) -> bool:
        if t.punct:
            return False
        if t.quoted:
            return True
        if t.fold in self.function_words or t.low in ("é", "são"):
            return False
        return bool(_NAME.fullmatch(t.fold))

    def _singular_words(self, words: List[str]) -> List[str]:
        if not self.pt:
            return words[:-1] + [singular_en(words[-1])]
        out, after = [], False
        for w in words:
            if fold(w) in PT_CONNECTORS:
                after = True
            out.append(w if after else singular_pt(w))
        return out

    # ----------------------------------------------------- verb phrases
    def _match_verb(self, toks: Sequence[Tok], k: int) -> Optional[Tuple[str, int]]:
        """(relation, index after the verb and its preposition) or None."""
        j, reflexive = k, False
        if self.pt and j < len(toks) and toks[j].fold == "se" and not toks[j].quoted:
            reflexive, j = True, j + 1
        if j >= len(toks) or toks[j].quoted or toks[j].punct:
            return None
        w = toks[j].fold
        for rel, forms, preps in RELATIONS[self.lang]:
            if w not in forms:
                continue
            if reflexive and rel != "connects_to":
                return None
            n = j + 1
            if preps:
                if n < len(toks) and toks[n].fold in preps and not toks[n].quoted:
                    return rel, n + 1
                return None
            return rel, n
        return None

    def _starts_vp(self, toks: Sequence[Tok], k: int) -> bool:
        t = toks[k]
        if t.quoted or t.punct:
            return False
        if self.pt:
            if t.fold == "nao" or t.low in ("é", "são", "sao"):
                return True
        else:
            if t.fold in ("is", "are"):
                return True
            if t.fold in ("does", "do") and k + 1 < len(toks) and toks[k + 1].fold == "not":
                return True
        return self._match_verb(toks, k) is not None

    def _vp_start(self, toks: Sequence[Tok], start: int) -> Optional[int]:
        for k in range(start, len(toks)):
            if self._starts_vp(toks, k):
                return k
        return None

    def _complement(self, toks, plural, neg):
        """A passive with an explicit agent reverses the argument order."""
        if len(toks) >= 3 and not toks[0].quoted and not toks[1].quoted:
            word = toks[0].fold
            if self.pt:
                passive = {"usad": "uses", "protegid": "protects", "gerenciad": "manages",
                           "monitorad": "monitors"}
                if toks[1].fold in ("por", "pelo", "pela", "pelos", "pelas"):
                    m = re.fullmatch(r"(.+)[oa](s?)", word)
                    if m and m[1] in passive and bool(m[2]) == plural:
                        return "inverse:" + passive[m[1]], self._object(toks[2:]), neg
            elif toks[1].fold == "by":
                passive = {"used": "uses", "protected": "protects", "managed": "manages",
                           "monitored": "monitors"}
                if word in passive:
                    return "inverse:" + passive[word], self._object(toks[2:]), neg
        return self._class_pred(toks, plural), None, neg

    def _vp(self, toks: Sequence[Tok], plural: bool) -> Tuple[str, Optional[str], bool]:
        """(predicate, object constant or None, negated) for a whole verb phrase."""
        if not toks:
            raise _Abstain("missing verb")
        neg, i = False, 0
        if self.pt:
            if toks[0].fold == "nao":
                neg, i = True, 1
            if i < len(toks) and toks[i].low in ("é", "são", "sao"):
                if (toks[i].low != "é") != plural:
                    raise _Abstain("the verb does not agree with the subject")
                return self._complement(toks[i + 1:], plural, neg)
        else:
            if toks[0].fold in ("is", "are"):
                if (toks[0].fold == "are") != plural:
                    raise _Abstain("the verb does not agree with the subject")
                i = 1
                if i < len(toks) and toks[i].fold == "not":
                    neg, i = True, 2
                return self._complement(toks[i:], plural, neg)
            if toks[0].fold in ("does", "do"):
                if len(toks) < 2 or toks[1].fold != "not":
                    raise _Abstain("'do'/'does' is only understood in questions and in 'does not'")
                neg, i = True, 2
        if i >= len(toks):
            raise _Abstain("missing verb")
        m = self._match_verb(toks, i)
        if m is None:
            raise _Abstain(f"unknown verb '{toks[i].surface}'")
        rel, k = m
        return rel, self._object(toks[k:]), neg

    def _class_pred(self, toks: Sequence[Tok], plural: bool, article: bool = True) -> str:
        """Predicate name for a class or property ("um servidor de produção")."""
        toks = list(toks)
        if toks and toks[0].fold in self.indefinite and not toks[0].quoted:
            if plural or not article:
                raise _Abstain(f"unexpected article '{toks[0].surface}'")
            toks = toks[1:]
        if not toks:
            raise _Abstain("missing class or property")
        # Controlled deployment environments used as noun modifiers.
        if (not self.pt and len(toks) == 3 and toks[1].fold == "for" and not toks[1].quoted
                and toks[2].fold in {"production", "test", "staging", "development"}):
            toks = [toks[2], toks[0]]
        words = []
        for n, t in enumerate(toks):
            if t.quoted or t.punct:
                raise _Abstain(f"'{t.surface}' cannot be part of a class or property name")
            connector = self.pt and t.fold in PT_CONNECTORS
            if connector and 0 < n < len(toks) - 1:
                words.append(t.low)
                continue
            if self._is_blocked(t) or connector:
                raise _Abstain(f"'{t.surface}' inside a class or property name is not supported")
            if not _WORD.fullmatch(t.fold):
                raise _Abstain(f"'{t.surface}' cannot be part of a class or property name")
            words.append(t.low)
        if plural:
            words = self._singular_words(words)
        pred = _ident("_".join(fold(w) for w in words))
        if not pred:
            raise _Abstain("empty class name")
        return pred

    def _object(self, toks: Sequence[Tok]) -> str:
        toks = list(toks)
        if toks and toks[0].fold in self.articles and not toks[0].quoted:
            toks = toks[1:]
        if not toks:
            raise _Abstain("missing object")
        if len(toks) == 1 and toks[0].quoted:
            return self._name(toks[0])
        for n, t in enumerate(toks):
            if t.punct:
                raise _Abstain("lists or clauses after the object are not supported")
            if t.quoted:
                raise _Abstain("quotes inside an object are not supported")
            connector = self.pt and t.fold in PT_CONNECTORS and 0 < n < len(toks) - 1
            if (self._is_blocked(t) and not connector) or t.fold in self.rel:
                raise _Abstain(f"'{t.surface}' inside an object is not supported")
            if not _WORD.fullmatch(t.fold):
                raise _Abstain(f"'{t.surface}' cannot be part of an object")
        words = [t.low for t in toks]
        if not any(self._namey(t) for t in toks):
            words = self._singular_words(words)
        const = fold(" ".join(words))
        return self._remember(const, " ".join(t.surface for t in toks))

    @staticmethod
    def _atom(pred: str, subj: str, obj: Optional[str], neg: bool) -> Atom:
        if pred.startswith("inverse:") and obj is not None:
            return Atom(pred[8:], (obj, subj), not neg)
        return Atom(pred, (subj,) if obj is None else (subj, obj), not neg)

    # ----------------------------------------------------------- clauses
    def _subjects(self, toks: Sequence[Tok]) -> Tuple[List[str], int]:
        n = len(toks)
        i = 0
        subs: List[str] = []

        def one():
            nonlocal i
            if (i + 1 < n and toks[i].fold in self.definite and not toks[i].quoted
                    and self._namey(toks[i + 1])):
                i += 1
            if i >= n or not self._is_subject(toks[i]):
                what = toks[i].surface if i < n else "nothing"
                raise _Abstain(f"'{what}' is not a name the compiler can use as a subject")
            subs.append(self._name(toks[i]))
            i += 1

        one()
        commas = 0
        while i < n:
            if toks[i].surface == ",":
                i += 1
                commas += 1
                if i < n and toks[i].low in self.conj:
                    i += 1
                    one()
                    return subs, i
                one()
                continue
            if toks[i].low in self.conj:
                i += 1
                one()
                return subs, i
            break
        if commas:
            raise _Abstain("a list needs 'e'/'and' before its last item")
        return subs, i

    def _clause(self, toks: Sequence[Tok]) -> List[Atom]:
        """Subjects + verb phrase, in statement word order."""
        subs, i = self._subjects(toks)
        if i >= len(toks):
            raise _Abstain("missing verb")
        pred, obj, neg = self._vp(toks[i:], len(subs) > 1)
        return [self._atom(pred, s, obj, neg) for s in subs]

    def _inverted(self, toks: Sequence[Tok]) -> List[Atom]:
        """English yes/no question: Is/Are/Does/Do + subject + rest."""
        aux = toks[0].fold
        subs, i = self._subjects(toks[1:])
        rest = list(toks[1 + i:])
        plural = len(subs) > 1
        if aux in ("is", "are"):
            vp = [toks[0]] + rest
        else:
            if (aux == "does") == plural:
                raise _Abstain("the verb does not agree with the subject")
            vp = ([toks[0]] + rest) if rest and rest[0].fold == "not" else rest
        pred, obj, neg = self._vp(vp, plural)
        return [self._atom(pred, s, obj, neg) for s in subs]

    # ------------------------------------------------------------- paths
    def _why(self) -> Optional[List[Statement]]:
        toks = self.toks
        f = [t.fold for t in toks]
        if self.pt:
            if f[:2] == ["por", "que"]:
                n = 2
            elif f[:1] == ["porque"]:
                n = 1
                if len(toks) > 1 and not self.question:
                    raise _Abstain("causal statements are not supported ('porque')")
            else:
                return None
        else:
            if f[:1] != ["why"]:
                return None
            n = 1
        rest = list(toks[n:])
        if not rest:
            return [Statement("why")]
        self._guards(rest)
        if not self.pt and rest[0].fold in ("is", "are", "does", "do"):
            atoms = self._inverted(rest)
        else:
            atoms = self._clause(rest)
        return [Statement("why", query=tuple(atoms))]

    def _goal(self) -> Optional[Statement]:
        toks = self.toks
        f = [t.fold for t in toks]
        i = 0
        if self.pt:
            if f and f[0] == "eu":
                i = 1
            if i >= len(f) or f[i] not in PT_WANT:
                return None
            i += 1
            if i < len(f) and f[i] == "de":
                i += 1
            if i >= len(f) or f[i] not in PT_INTENTS:
                raise _Abstain("goal verb not understood (known: "
                               + ", ".join(sorted(PT_INTENTS)) + ")")
            intent = PT_INTENTS[f[i]]
            i += 1
            if i < len(f) and f[i] == "que":
                i += 1
            without, keep_verbs = "sem", PT_KEEP
        else:
            if not f or f[0] not in ("i", "we"):
                return None
            i = 1
            if f[i:i + 2] in (["need", "to"], ["want", "to"], ["have", "to"]):
                i += 2
            elif f[i:i + 3] == ["would", "like", "to"]:
                i += 3
            else:
                return None
            two = tuple(f[i:i + 2])
            if two in EN_INTENTS2:
                intent = EN_INTENTS2[two]
                i += 2
            elif i < len(f) and f[i] in EN_INTENTS:
                intent = EN_INTENTS[f[i]]
                i += 1
            else:
                raise _Abstain("goal verb not understood (known: "
                               + ", ".join(sorted(EN_INTENTS)) + ")")
            if intent == "ensure" and i < len(f) and f[i] == "that":
                i += 1
            without, keep_verbs = "without", EN_KEEP
        rest = list(toks[i:])
        cut = next((n for n, t in enumerate(rest) if t.fold == without and not t.quoted), None)
        target, keep = rest, None
        if cut is not None:
            if cut + 1 >= len(rest) or rest[cut + 1].fold not in keep_verbs:
                raise _Abstain(f"the constraint after '{without}' is not understood")
            target, keep = rest[:cut], rest[cut + 2:]
        constraints: Tuple[Tuple[str, str], ...] = ()
        if keep is not None:
            constraints = (("preserve", self._span(keep)),)
        return Statement("goal", goal=Goal(intent, self._span(target), constraints))

    def _span(self, toks: Sequence[Tok]) -> str:
        toks = [t for t in toks if not (t.punct and t.surface == ",")]
        if toks and toks[0].fold in self.articles and not toks[0].quoted:
            toks = toks[1:]
        if not toks:
            raise _Abstain("missing goal target")
        if any(t.punct for t in toks):
            raise _Abstain("one sentence at a time, please")
        return fold(" ".join(t.surface for t in toks))

    def _wh(self, toks: List[Tok], question: bool) -> Optional[List[Statement]]:
        f0 = toks[0].fold
        if self.pt:
            if toks[0].low == "quem":
                atoms = self._wh_subject(toks[1:])
            elif f0 == "o" and len(toks) > 1 and toks[1].fold == "que":
                atoms = self._wh_subject(toks[2:])
            elif f0 in ("quais", "qual") and len(toks) > 1 and self._starts_vp(toks, 1):
                pred, obj, neg = self._vp(toks[1:], f0 == "quais")      # "Quais são palíndromos?"
                atoms = [self._atom(pred, "?x", obj, neg)]
            elif f0 in ("quais", "qual"):
                atoms = self._wh_class(toks[1:], plural=f0 == "quais")
            else:
                return None
        else:
            if f0 == "who":
                atoms = self._wh_subject(toks[1:])
            elif f0 in ("which", "what"):
                if len(toks) > 1 and self._starts_vp(toks, 1):
                    if f0 == "which":
                        raise _Abstain("'which' needs a class, as in 'which servers ...'")
                    atoms = self._wh_subject(toks[1:])
                else:
                    atoms = self._wh_class(toks[1:], plural=None)
            else:
                return None
        return [Statement("query", query=tuple(atoms))]

    def _wh_subject(self, toks: Sequence[Tok]) -> List[Atom]:
        pred, obj, neg = self._vp(toks, False)
        return [self._atom(pred, "?x", obj, neg)]

    def _wh_class(self, toks: Sequence[Tok], plural: Optional[bool]) -> List[Atom]:
        k = self._vp_start(toks, 0)
        if not k:
            raise _Abstain("missing class or verb in the question")
        if plural is None:   # English: the copula tells the number
            plural = toks[k].fold != "is"
        cls = self._class_pred(toks[:k], True, article=False) if not self.pt else \
            self._class_pred(toks[:k], plural, article=False)
        pred, obj, neg = self._vp(toks[k:], plural)
        return [Atom(cls, ("?x",)), self._atom(pred, "?x", obj, neg)]

    def _property(self, toks: List[Tok], question: bool) -> Optional[List[Statement]]:
        if toks[-1].fold not in PROPERTIES[self.lang]:
            return None
        prefix = ("a", "relacao") if self.pt else ("the", "relation")
        i = 2 if tuple(t.fold for t in toks[:2]) == prefix else 0
        if i >= len(toks) or not toks[i].quoted:
            return None
        if question:
            raise _Abstain("questions about relation properties are not supported")
        inner = tokens(toks[i].surface) or []
        m = self._match_verb(inner, 0) if inner else None
        if m is None or m[1] != len(inner):
            raise _Abstain(f"unknown relation '{toks[i].surface}'")
        rel = m[0]
        rest = toks[i + 1:]
        copula = len(rest) == 2 and (rest[0].low == "é" if self.pt else rest[0].fold == "is")
        if not copula:
            raise _Abstain("expected '<relation> é transitiva' or '<relation> is transitive'")
        if PROPERTIES[self.lang][rest[1].fold] == "transitive":
            rule = Rule(Atom(rel, ("?x", "?z")), (Atom(rel, ("?x", "?y")), Atom(rel, ("?y", "?z"))))
        else:
            rule = Rule(Atom(rel, ("?y", "?x")), (Atom(rel, ("?x", "?y")),))
        return [Statement("rule", rule=rule)]

    def _universal(self, toks: List[Tok], question: bool) -> Optional[List[Statement]]:
        f = [t.fold for t in toks]
        if self.pt:
            if f[0] in ("todo", "toda", "qualquer", "cada"):
                plural, negative, start = False, False, 1
            elif f[:2] in (["todos", "os"], ["todas", "as"]):
                plural, negative, start = True, False, 2
            elif f[0] in ("nenhum", "nenhuma"):
                plural, negative, start = False, True, 1
            else:
                return None
        else:
            if f[0] in ("every", "any", "each"):
                plural, negative, start = False, False, 1
            elif f[0] == "all":
                plural, negative, start = True, False, 1
            elif f[0] == "no":
                plural, negative, start = False, True, 1
            else:
                return None
        if question:
            raise _Abstain("questions about a whole class are not supported; ask about one item")
        k = start
        while k < len(toks) and toks[k].fold not in self.rel and not self._starts_vp(toks, k):
            k += 1
        if k == start or k >= len(toks):
            raise _Abstain("missing class or verb")
        body = [Atom(self._class_pred(toks[start:k], plural, article=False), ("?x",))]
        if toks[k].fold in self.rel:
            r0 = k + 1
            if r0 >= len(toks) or not self._starts_vp(toks, r0):
                raise _Abstain("relative clause not understood")
            if toks[r0].fold in ("nao", "not", "does", "do"):
                raise _Abstain("negation inside a relative clause is not supported "
                               "(it would need negation as failure)")
            mv = self._match_verb(toks, r0)
            m = self._vp_start(toks, mv[1] if mv else r0 + 1)
            if m is None:
                raise _Abstain("missing main verb after the relative clause")
            pred, obj, neg = self._vp(toks[r0:m], plural)
            body.append(self._atom(pred, "?x", obj, neg))
            k = m
        pred, obj, neg = self._vp(toks[k:], plural)
        if neg:
            raise _Abstain("negation after a quantifier is ambiguous; use 'nenhum'/'no'")
        head = self._atom(pred, "?x", obj, negative)
        return [Statement("rule", rule=Rule(head, tuple(body)))]


class SemanticCompiler:
    """Reads one sentence at a time into CIR statements; abstains rather than guess."""

    def read(self, text: str, lang: Optional[str] = None, source: str = "user") -> Reading:
        if lang is not None:
            lang = lang[:2].lower()
            if lang not in RELATIONS:
                raise ValueError("lang must be 'pt' or 'en'")
        toks = tokens(text)
        if toks is None:
            return Reading(ABSTAIN, [], "a character the compiler does not handle",
                           lang or "", text)
        question = False
        while toks and toks[-1].punct and toks[-1].surface in ".?!":
            question = question or toks[-1].surface == "?"
            toks = toks[:-1]
        if not toks:
            return Reading(ABSTAIN, [], "empty sentence", lang or "", text)
        langs = [lang] if lang else _guess(toks)
        done: List[Tuple[str, List[Statement]]] = []
        errors: List[Tuple[str, str]] = []
        for lg in langs:
            parser = _Parser(lg, toks, question)
            try:
                statements = parser.parse()
            except _Abstain as e:
                errors.append((lg, str(e)))
                continue
            for st in statements:
                st.text, st.lang, st.source = text, lg, source
                st.names = dict(parser.names)
            done.append((lg, statements))
        if len(done) == 1:
            return Reading(OK, done[0][1], "", done[0][0], text)
        if len(done) > 1:
            first, second = done
            if [s.reading() for s in first[1]] == [s.reading() for s in second[1]]:
                return Reading(OK, first[1], "", first[0], text)
            return Reading(ABSTAIN, [], "the sentence reads differently in Portuguese and "
                           "in English", "", text)
        lg, why = errors[0]
        return Reading(ABSTAIN, [], why, lg if len(langs) == 1 else "", text)
