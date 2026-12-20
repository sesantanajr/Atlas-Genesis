"""Research, lessons and learning from errors, in the conversation.

A question Atlas cannot answer with a command becomes research: the core
describes a ``research`` action (what to look for, in which language, which
sources to avoid), the host searches and reads, and the core turns what was
read into a lesson that cites its sources. What was read stays in the
knowledge base, so the next similar question is answered from memory.

Feedback closes the loop. "Ajudou" raises the trust of the sources and the
weight of what made the choice; "está errado" lowers them, blocks the passages
for that subject and asks what went wrong — another subject, out of date, a
wrong step, an unreliable source, or the user's own correction — and each
answer teaches something specific, journalled as an error and its lesson.
"""

from __future__ import annotations

import re
import time
from typing import List, Optional

from ..knowledge.working import evaluate
from .adaptive import express, style
from ..knowledge import KnowledgeBase, analyze, compose, lesson_text, insights
from . import shopping, workshop
from ..knowledge.textproc import clip, content_words, fold

RP = {
    "research_start": ("Pesquisa na web · {q}", "Web search · {q}"),
    "research_url": ("Vou ler e estudar: {q}", "I'll read and study: {q}"),
    "research_memory": ("Já estudei isso (li as fontes em {date}); respondo com o que aprendi. "
                        "Para atualizar, diga “pesquise de novo”.",
                        "I have studied this (read the sources on {date}); here is what I learned. "
                        "To refresh it, say “search again”."),
    "research_none": ("Não encontrei fontes suficientes para confirmar a resposta. Guardei a pergunta na fila de estudo. "
                      "Se você tiver um link ou um trecho do documento, posso analisar o conteúdo.",
                      "I searched and read {n} page(s) but found no reliable answer. I kept the question "
                      "in the study queue. You can rephrase it or teach me: “correction: …”."),
    "research_offline": ("Não consegui consultar a internet agora. Posso analisar um texto offline se você colar o trecho aqui.", "I couldn't reach the sources. Try again or paste the text here."),
    "research_offline_memory": ("Não consegui atualizar as fontes agora. Encontrei isto na memória local.",
                                "I couldn't research right now ({error}); here is what I already know:"),
    "research_off": ("A pesquisa na internet está desligada. Para eu pesquisar, ligue em Conhecimento \u2192 "
                     "Internet. Guardei a pergunta na fila de estudo.",
                     "Internet research is off. To let me research, turn it on in Knowledge \u2192 Internet. "
                     "I kept the question in the study queue."),
    "research_off_memory": ("A pesquisa na internet está desligada; respondo com o que já estudei:",
                            "Internet research is off; here is what I already studied:"),
    "personal_unknown": ("Não sei: isso é sobre você e você não me contou (ou pediu para eu esquecer). "
                         "Diga: lembre que …",
                         "I don't know: that is about you and you haven't told me (or asked me to forget it). "
                         "Say: remember that …"),
    "research_offer": ("Se for algo para pesquisar, toque na sugestão abaixo.",
                       "If it is something to research, tap the suggestion below."),
    "research_queued": ("Guardei a pergunta na fila de estudo: diga “estude as pendências” quando "
                        "estiver conectado.",
                        "I kept the question in the study queue: say “study the pending questions” "
                        "when you are online."),
    "lesson_good": ("Que bom! Aprendi que essa resposta ajudou.", "Great! I learned that this answer helped."),
    "lesson_good_repeat": ("Você já tinha avaliado essa resposta.", "You had already rated this answer."),
    "lesson_bad": ("Obrigado por avisar: é assim que eu aprendo. {learned}\nO que estava errado?",
                   "Thanks for telling me: that is how I learn. {learned}\nWhat was wrong?"),
    "trust_up": ("Confiança nas fontes: {changes}.", "Trust in the sources: {changes}."),
    "ranker": ("Ajustei meu critério de escolha ({n} ajuste(s)).", "I adjusted how I choose ({n} change(s))."),
    "ask_rephrase": ("Entendi: respondi outra coisa. Como você perguntaria de outro jeito? Vou lembrar que é "
                     "isso que você quer dizer.",
                     "I see: I answered something else. How would you put it? I'll remember that this is "
                     "what you mean."),
    "ask_step": ("Qual passo está errado e qual é o certo? Exemplo: passo 3: Selecione Dispositivos > Conformidade",
                 "Which step is wrong and what is right? Example: step 3: Select Devices > Compliance"),
    "ask_correction": ("Escreva a informação correta; vou guardá-la como a fonte mais confiável sobre isso.",
                       "Write the correct information; I'll keep it as the most trusted source on this."),
    "learned": ("Aprendi com o erro: {learned}\n{action}", "I learned from the mistake: {learned}\n{action}"),
    "rephrase_learned": ("Entendido: quando você perguntar “{original}”, vou entender “{query}”.",
                         "Got it: when you ask “{original}”, I'll understand “{query}”."),
    "rephrase_used": ("Lembrei do que você me ensinou: entendo isso como “{query}”.",
                      "I remembered what you taught me: I read this as “{query}”."),
    "about": ("Sobre “{q}”, li {n} documento(s):", "About “{q}”, I read {n} document(s):"),
    "about_none": ("Ainda não estudei “{q}”. Quer que eu pesquise?",
                   "I haven't studied “{q}” yet. Shall I research it?"),
    "errors": ("Aprendi com {n} erro(s) que você me apontou. Os mais recentes:",
               "I learned from {n} mistake(s) you pointed out. The latest:"),
    "errors_none": ("Você ainda não me apontou nenhum erro. Quando eu errar, diga “está errado”: "
                    "é assim que eu melhoro.",
                    "You haven't pointed out any mistake yet. When I get something wrong, say "
                    "“that's wrong”: that's how I improve."),
    "queue": ("Vou estudar {n} pergunta(s) pendente(s).", "I'll study {n} pending question(s)."),
    "queue_empty": ("Não há perguntas pendentes na fila de estudo.", "There are no pending questions."),
    "forget_knowledge": ("Deixei de usar {n} documento(s) sobre “{q}”.",
                         "I stopped using {n} document(s) about “{q}”."),
    "knowledge_status": ("Conhecimento: {docs} documento(s) lidos de {domains} site(s) · {lessons} lição(ões) "
                         "· {helpful} útil(eis), {wrong} com erro · {fixes} correção(ões) suas.",
                         "Knowledge: {docs} document(s) read from {domains} site(s) · {lessons} lesson(s) "
                         "· {helpful} helpful, {wrong} wrong · {fixes} correction(s) of yours."),
    "no_lesson": ("Não há uma resposta recente minha para avaliar.", "There is no recent answer of mine to rate."),
}
REASONS_PT = ["Era outro assunto", "Está desatualizado", "Um passo está errado", "A fonte não é confiável",
              "Vou escrever a correção"]
REASONS_EN = ["It was another subject", "It's out of date", "A step is wrong", "The source is unreliable",
              "I'll write the correction"]
LESSON_INTENTS = ("lesson", "lesson_feedback", "research", "research_none", "research_failed", "lesson_error")

_RESEARCH_VERB = re.compile(r"\b(pesquis\w*|procur\w*|busqu\w*|busca\w*|investig\w*|descubr\w*|research\w*|"
                            r"encontr(?:e|ar) (?:mais )?(?:informacoes|dados|artigos|fontes|estudos|noticias)|"
                            r"search\w*|look up|find out|google)\b")
_STUDY_VERB = re.compile(r"\b(estud\w*|aprend\w* (?:sobre|com|a respeito)|leia|ler sobre|study|learn about|"
                         r"learn from|read about|read)\b")
_TEACH_ME = re.compile(r"\b(me ensin\w*|ensin\w*-me|me expli\w*|expli\w*|me mostr\w*|teach me|explain|show me|"
                       r"tell me about|me fale sobre|fale sobre|me conte sobre)\b")
_QUESTION = re.compile(r"^(o que|que |qual|quais|quem|quando|onde|como|por que|porque|pra que|para que|"
                       r"quanto|quantos|quantas|existe|existem|e possivel|da pra|posso|devo|what|which|who|"
                       r"when|where|how|why|is there|are there|can i|should i|does|do |is it)\b")
_PERSONAL = re.compile(r"^(?:qual|quais|quando|onde|quem|que|what|which|when|where|who)\b.*\b(?:meu|minha|meus|minhas|"
                       r"my|mine)\b")
_REFRESH = re.compile(r"\b(de novo|novamente|outra vez|atualiz\w*|again|refresh|update it)\b")
_URL = re.compile(r"https?://[^\s<>\"']+", re.I)
_GOOD = re.compile(r"^(?:(?:isso|esta|ta|that'?s|it'?s|it)\s+)?(?:ajudou|ajudou muito|foi util|util|certo|correto|"
                   r"perfeito|exato|isso mesmo|otimo|muito bom|helped|it helped|helpful|useful|right|correct|"
                   r"perfect|great|👍)(?:,? obrigad[oa])?[.!]*$")
_BAD = re.compile(r"^(?:(?:isso|esta|ta|that'?s|it'?s|it)\s+)?(?:errado|esta errado|incorreto|nao ajudou|"
                  r"nao e isso|nao era isso|errou|ruim|wrong|incorrect|not helpful|didn'?t help|"
                  r"that'?s not it|not right|👎)[.!]*$")
_CORRECTION = re.compile(r"^(?:correcao|corrigindo|na verdade|o certo e|o correto e|o certo seria|"
                         r"correction|actually|the right answer is|it should be)\s*[:,\-]?\s+(.+)$", re.S)
_STEP = re.compile(r"^(?:o\s+)?(?:passo|etapa|step)\s+(\d{1,2})\s+(?:esta\s+|ta\s+|is\s+)?(?:errad[oa]|wrong)"
                   r"[,:.;]?\s*(?:(?:o\s+)?(?:certo|correto)\s+(?:e|seria)|deveria ser|should be|"
                   r"the right one is)?\s*[:,]?\s*(.*)$", re.S)
_I_MEAN = re.compile(r"^\s*(?:eu\s+)?(?:quis dizer|quero dizer|queria dizer|i mean|i meant)\s*[:,]?\s+(.+)$",
                     re.I | re.S)
_DIRECT = (
    ("outdated", r"^(?:isso |isto |essa resposta |a resposta |essa informacao |that'?s |this is |it'?s |the answer is )?"
                 r"(?:esta |ta |e |is )?(?:muito |bem |very )?(?:desatualizad[oa]|ultrapassad[oa]|out of date|outdated)"
                 r"[.!]*$"),
    ("source", r"^(?:a |essa |esta |that |the |this )?(?:fonte|site|source)s? (?:nao e confiavel|nao e boa|e ruim|ruim|"
               r"nao presta|is unreliable|is not reliable|isn'?t reliable|is bad)[.!]*$"),
    ("topic", r"^(?:era outro assunto|e outro assunto|outro assunto|nao foi isso que (?:eu )?perguntei|"
              r"voce respondeu outra coisa|that'?s not what i asked|you answered something else|"
              r"wrong (?:topic|subject)|another (?:topic|subject))[.!]*$"),
)
_REASONS = (
    ("topic", r"(outro assunto|outra coisa|nao era isso|nao e isso que|another (?:subject|topic)|not what i asked|"
              r"wrong (?:topic|subject))"),
    ("outdated", r"(desatualiz|antig|mudou|nao existe mais|out of date|outdated|\bold\b|changed)"),
    ("step", r"(passo|etapa|\bstep\b)"),
    ("source", r"(fonte|confiavel|\bsite\b|source|unreliable|not reliable)"),
    ("correction", r"(escrever|escrevo|correcao|vou corrigir|\bwrite\b|correction)"),
)


def _rp(key: str, lang: str, **kw) -> str:
    pt, en = RP[key]
    return (pt if lang == "pt-BR" else en).format(**kw)


def _date_pt(iso: Optional[str], lang: str) -> str:
    if not iso:
        return "?"
    y, m, d = iso.split("-")
    return f"{d}/{m}/{y}" if lang == "pt-BR" else iso


class ResearchMixin:
    """Mixed into :class:`~atlas_genesis.dialogue.agent.Conversation`."""

    #: What the host allows: "ask", "allow" or "deny" (None: unknown, emit the action anyway).
    internet: Optional[str] = None

    # ---------------------------------------------------------------- base
    @property
    def kb(self) -> KnowledgeBase:
        kb = getattr(self, "_kb", None)
        if kb is None:
            kb = self._kb = KnowledgeBase(self.memory, clock=self.clock)
        return kb

    def _finish(self, reply: dict, lang: str) -> dict:
        """What ``handle`` does after dispatch, for replies made outside it."""
        from .agent import rule_text
        reply.setdefault("lang", lang)
        reply["intent"]["rule"] = rule_text(reply["intent"]["rule"], reply["lang"])
        reply["role"] = "atlas"
        reply["time"] = self.clock()
        reply.update(getattr(self, "_delivery", {}))
        if reply.get("delayed"):
            self.state = self._delivery_state
        express(reply, self.brain)
        self._remember_turn(reply)
        self._save()
        return reply

    def _lesson_reply(self, res: dict, lesson_id: int, analysis: dict, lang: str, *, origin: str,
                      note: str = "", trace: Optional[dict] = None, added: Optional[List[dict]] = None) -> dict:
        lesson = dict(res["lesson"])
        lesson["lesson_id"] = lesson_id
        text = lesson_text(lesson, lang)
        if note:
            text = note + "\n" + text
        rule = "pesquisei e montei uma lição" if origin == "research" else "respondi pelo que já estudei"
        reply = self._reply("lesson", rule, 1. if origin == "research" else .8, text, lesson=lesson)
        reply["evidence_status"] = ("contested" if lesson.get("conflicts") else
                                    "limited" if lesson.get("weak") else "reported")
        if note:
            reply["note"] = note
        details = {"choice": [{"role": u["role"], "domain": u["domain"], "score": u.get("score"),
                               "features": u.get("features")} for u in res["used"]]}
        if trace:
            details["research"] = {"queries": trace.get("queries"), "engines": trace.get("engines"),
                                   "pages": trace.get("pages"), "followed": trace.get("followed"),
                                   "elapsed": trace.get("elapsed")}
        if added:
            details["learned"] = {"new": sum(1 for a in added if a.get("status") == "new"),
                                  "updated": sum(1 for a in added if a.get("status") == "updated"),
                                  "same": sum(1 for a in added if a.get("status") == "same"),
                                  "passages": sum(a.get("passages") or 0 for a in added)}
        reply["details"] = details
        self.state["last_kind"] = "lesson"
        self.state["last_lesson"] = {"id": lesson_id, "question": analysis["question"], "query": analysis["query"],
                                     "lang": lang, "topic": analysis["topic"], "intent": analysis["intent"]}
        return reply

    def _research_action(self, analysis: dict, lang: str, *, fresh: bool = False, exclude: Optional[list] = None,
                         urls: Optional[list] = None, reason: str = "new") -> dict:
        label = ", ".join(urls) if urls else analysis["query"]
        return {"kind": "research", "target": label[:300], "label": label[:300],
                "question": analysis["question"], "query": analysis["query"], "keywords": analysis["keywords"],
                "intent": analysis["intent"], "topic": analysis["topic"], "lang": lang, "fresh": bool(fresh),
                "exclude_domains": list(exclude or []), "urls": list(urls or []), "reason": reason,
                "confirm": False, "thread": self.thread, "routes": self.brain.routes(analysis["topic"])}

    def _start_research(self, analysis: dict, lang: str, *, prefix: str = "", **kw) -> dict:
        if kw.get("fresh"):
            self.brain.themes.invalidate(topic=analysis["topic"])
        if self.internet == "deny":
            return self._offline_answer(analysis, lang, prefix)
        action = self._research_action(analysis, lang, **kw)
        key = "research_url" if kw.get("urls") else "research_start"
        q = ", ".join(kw["urls"]) if kw.get("urls") else analysis["query"]
        text = (prefix + "\n" if prefix else "") + _rp(key, lang, q=q)
        self.state["last_research"] = {"question": analysis["question"], "lang": lang, "topic": analysis["topic"]}
        if not kw.get("urls") and len(analysis["query"]) < 160:
            self.state["last_research"].update(query=analysis["query"],turn=self.state.get("turn"))
        return self._reply("research", "pergunta que pede pesquisa", 0.8, text, actions=[action])

    def _offline_answer(self, analysis: dict, lang: str, prefix: str = "") -> dict:
        self.kb.enqueue(analysis["question"], lang, "internet off")
        res = compose(self.kb, analysis, origin="memory")
        if res is not None:
            lesson_id = self.kb.record_lesson(analysis["question"], analysis["topic"], lang, "memory",
                                              res["confidence"], res["used"], res["lesson"])
            note = ((prefix + "\n") if prefix else "") + _rp("research_off_memory", lang)
            return self._lesson_reply(res, lesson_id, analysis, lang, origin="memory", note=note)
        rows = self.brain.themes.search(analysis["query"], exact=True)
        if rows:
            return self._reply("evidence_cache", "evidência local", .5, self.brain.themes.render(rows, lang))
        text = ((prefix + "\n") if prefix else "") + _rp("research_off", lang)
        return self._reply("research_failed", "pesquisa indisponível", 0.5, text)

    # ------------------------------------------------------------ handlers
    def _research(self, text, lits, sk, folded, lang, implicit: bool = False):
        expand = re.match(r"^(?:investigue a fundo|pesquise a fundo|investigate further)\s+(.+)$", text, re.I)
        if expand:
            text = expand[1].strip()
            folded = fold(text)
        urls = _URL.findall(text)
        explicit = bool(expand or _RESEARCH_VERB.search(folded) or _STUDY_VERB.search(folded) or _TEACH_ME.search(folded))
        question = folded.rstrip().endswith("?") or bool(_QUESTION.match(folded))
        # Noun phrases such as “últimos dados do IPCA” are requests too.
        if not explicit and not question and not urls and not implicit:
            implicit = bool(re.match(r"^(?:vantagens|desvantagens|diferencas?|comparacao|beneficios|riscos|"
                                r"exemplos|tutorial|passo a passo|definicao|significado|guia|sintomas|noticias|"
                                r"cotacao|ultim[oa]s?|novidades|precos?|historia|calendario|ranking|"
                                r"melhores|principais|dados|descontos?|promocoes|resumo|informacoes|"
                                r"quero (?:entender|saber|aprender)|gostaria de saber|me fale|me ajude a entender|"
                                r"latest|benefits|costs?|examples|difference|discounts|news|best)\b.{3,}",folded))
        if implicit and not urls and not question:
            if len(text)>220 or re.search(r"[\r\n\[\]{}@=<>\\]|->|\b(?:meu|minha|nosso|nossa|my|our)\b",folded):
                return None
            explicit = True
        if urls and (explicit or implicit):
            a = analyze(_URL.sub(" ", text), lang)
            if not a["core"]:            # "aprenda com <url>": the address names the subject
                path = re.sub(r"^https?://[^/]+", "", urls[0])
                a = dict(analyze(" ".join(re.split(r"[/\-_.?=&#]+", path)), lang), question=text.strip())
            return self._start_research(a, lang, urls=urls[:3], reason="url")
        # Numbers, quoted titles and inch marks belong to ordinary questions.
        # A list/program literal is never implicitly submitted as a query.
        if lits and not urls and (re.search(r"[\[\]{}]|->|=>", text) or not (question or explicit)):
            return None
        if not (explicit or question):
            return None
        if (not explicit and self._about_the_user(folded)) or re.search(
                r"\b(?:meu|minha|meus|minhas|my) (?:nome|endereco|telefone|e-?mail|senha|name|address|phone|password)\b"
                r"|\b\S+@\S+\.\S+|\b(?:\d[ .-]?){10,}\b", folded):
            return self._reply("recall", "pergunta sobre algo que você me contou", 0.6, _rp("personal_unknown", lang),
                               suggestions=["lembre que " if lang == "pt-BR" else "remember that "])
        a = analyze(text, lang)
        if not a["core"]:
            return None
        if expand:
            return self._start_research(a, lang, fresh=True, reason="expand")
        note = ""
        learned = self.kb.rephrase(text)
        if learned and fold(learned) != fold(a["query"]):
            a = dict(analyze(learned, lang), question=a["question"])
            note = _rp("rephrase_used", lang, query=learned)
        refresh = bool(_REFRESH.search(folded) or re.search(
            r"\b(?:hoje|agora|ultim[oa]s?|atual|recentes?|descontos?|precos?|noticias|latest|current|today|prices?)\b",folded))
        last = self.state.get("stale_topic")
        if last and last == a["topic"]:
            refresh = True
        res = None if refresh else compose(self.kb, a, origin="memory")
        if res is not None and res["lesson"].get("stale"):
            refresh = True          # the user said it was out of date: research again, fresh
        elif res and _answers(res["lesson"]) and res["confidence"] >= 0.6 and res["lesson"]["coverage"] >= 0.75:
            lesson_id = self.kb.record_lesson(a["question"], a["topic"], lang, "memory", res["confidence"],
                                              res["used"], res["lesson"])
            head = _rp("research_memory", lang, date=_date_pt(res["lesson"].get("studied"), lang))
            return self._lesson_reply(res, lesson_id, a, lang, origin="memory", note=(note + "\n" + head).strip())
        return self._start_research(a, lang, prefix=note, fresh=refresh, reason="refresh" if refresh else "new")

    def _about_the_user(self, folded: str) -> bool:
        """A question about the user's own life (a fact they told, or forgot): never researched."""
        from .agent import FACT_PREDICATE, STOPWORDS
        from .text import tokens
        words = [t for t in tokens(folded) if t not in STOPWORDS and len(t) > 1]
        if _PERSONAL.match(folded) and len(folded.split()) <= 5:
            return True
        for f in self.memory.ucs.facts(None, FACT_PREDICATE):
            subj = [t for t in tokens(f["subject"]) if t not in STOPWORDS]
            if subj and sum(t in words for t in subj) / len(subj) >= 0.6:
                return True
        return False

    def research_offer(self, text: str, lang: str) -> Optional[str]:
        """For a message nobody understood: a one-tap "research this" suggestion."""
        if _URL.search(text):
            return ("aprenda com " if lang == "pt-BR" else "learn from ") + _URL.search(text).group(0)
        words = content_words(fold(text))
        if not words or not any(len(w) >= 4 for w in words) or len(text) > 300:
            return None
        if _RESEARCH_VERB.search(fold(text)) or self._about_the_user(fold(text)):
            return None
        return ("Pesquise sobre " if lang == "pt-BR" else "Research ") + text.strip().rstrip("?.!")

    def _lesson_feedback(self, text, lits, sk, folded, lang):
        last = self.state.get("last_lesson") if self.state.get("last_kind") == "lesson" else None
        pending = self.state.get("lesson_pending")
        if pending:
            self.state["lesson_pending"] = None
            out = self._lesson_pending(pending, text, folded, lang)
            if out is not None:
                return out
        if not last:
            return None
        lid = last["id"]
        lang_l = last.get("lang") or lang
        if _GOOD.match(folded):
            try:
                fb = self.kb.feedback(lid, True)
            except KeyError:
                return None
            if fb.get("repeated"):
                return self._reply("lesson_feedback", "avaliação de resposta", 0.9, _rp("lesson_good_repeat", lang))
            parts = [_rp("lesson_good", lang)]
            if fb["trust"]:
                parts.append(_rp("trust_up", lang, changes=", ".join(
                    f"{d} {b:.0%}→{a:.0%}" for d, (b, a) in fb["trust"].items())))
            if fb["ranker"]:
                parts.append(_rp("ranker", lang, n=len(fb["ranker"])))
            return self._reply("lesson_feedback", "avaliação de resposta", 0.95, " ".join(parts),
                               details={"feedback": fb})
        if _BAD.match(folded):
            try:
                out = self.kb.report_error(lid, "wrong")
            except KeyError:
                return None
            self.state["lesson_pending"] = {"kind": "reason", "lesson": lid, "question": last["question"],
                                            "lang": lang_l}
            return self._reply("lesson_error", "avaliação de resposta", 0.95,
                               _rp("lesson_bad", lang, learned=out["learned"]),
                               options=REASONS_PT if lang == "pt-BR" else REASONS_EN, details={"error": out})
        direct = next((name for name, pat in _DIRECT if re.match(pat, folded)), None)
        if direct:
            return self._apply_reason(direct, lid, last["question"], lang_l, lang)
        m = _STEP.match(folded)
        if m:
            index, fix = m.group(1), _original_tail(text, m.group(2))
            if not fix.strip():
                self.state["lesson_pending"] = {"kind": "step", "lesson": lid, "question": last["question"],
                                                "lang": lang_l, "index": int(index)}
                return self._reply("lesson_error", "passo errado", 0.9, _rp("ask_step", lang))
            return self._learn_error(lid, "step", f"{index}: {fix}", last, lang)
        m = _CORRECTION.match(folded)
        if m:
            return self._learn_error(lid, "correction", _original_tail(text, m.group(1)), last, lang)
        m = _I_MEAN.match(text)
        if m:
            return self._rephrase(last, m.group(1).strip(), lang)
        if _REFRESH.search(folded) and re.match(r"^(?:pesquis\w*|procur\w*|busqu\w*|atualiz\w*|search|research|"
                                                r"look|refresh|update|de novo|novamente)\b", folded):
            a = analyze(last["question"], lang_l)
            return self._start_research(a, lang_l, fresh=True, reason="refresh")
        return None

    def _lesson_pending(self, pending: dict, text: str, folded: str, lang: str):
        lid = pending["lesson"]
        last = {"id": lid, "question": pending["question"], "lang": pending.get("lang") or lang}
        kind = pending["kind"]
        if kind == "reason":
            reason = next((name for name, pat in _REASONS if re.search(pat, folded)), None)
            if reason is None:
                return None
            return self._apply_reason(reason, lid, pending["question"], last["lang"], lang)
        if kind == "step":
            detail = text.strip()
            if "index" in pending and not re.match(r"^\s*(?:passo|etapa|step)?\s*\d", folded):
                detail = f"{pending['index']}: {detail}"
            try:
                return self._learn_error(lid, "step", detail, last, lang)
            except ValueError:
                self.state["lesson_pending"] = pending
                return self._reply("lesson_error", "passo errado", 0.6, _rp("ask_step", lang))
        if kind == "correction":
            return self._learn_error(lid, "correction", text.strip(), last, lang)
        if kind == "rephrase":
            return self._rephrase(last, text.strip(), lang)
        return None

    def _apply_reason(self, reason: str, lid: int, question: str, lesson_lang: str, lang: str) -> dict:
        """What the user says was wrong: act on it, or ask the one thing still missing."""
        pending = {"lesson": lid, "question": question, "lang": lesson_lang}
        if reason == "topic":
            self.state["lesson_pending"] = dict(pending, kind="rephrase")
            out = self.kb.report_error(lid, "topic")
            return self._reply("lesson_error", "era outro assunto", 0.95,
                               _rp("learned", lang, learned=out["learned"], action="").strip() + "\n" +
                               _rp("ask_rephrase", lang), details={"error": out})
        if reason == "step":
            self.state["lesson_pending"] = dict(pending, kind="step")
            return self._reply("lesson_error", "passo errado", 0.95, _rp("ask_step", lang))
        if reason == "correction":
            self.state["lesson_pending"] = dict(pending, kind="correction")
            return self._reply("lesson_error", "correção do usuário", 0.95, _rp("ask_correction", lang))
        return self._learn_error(lid, reason, "", {"id": lid, "question": question, "lang": lesson_lang}, lang)

    def _learn_error(self, lid: int, kind: str, detail: str, last: dict, lang: str) -> dict:
        try:
            out = self.kb.report_error(lid, kind, detail)
        except (ValueError, KeyError):
            return self._reply("lesson_error", "passo errado", .5, _rp("ask_step", lang))
        head = _rp("learned", lang, learned=out["learned"], action=out["action"])
        a = analyze(last["question"], last.get("lang") or lang)
        self.brain.themes.invalidate(topic=a["topic"])
        if kind == "outdated":
            self.state["stale_topic"] = a["topic"]
        hint = out.get("research")
        if hint is not None:
            reply = self._start_research(a, last.get("lang") or lang, prefix=head, fresh=hint.get("fresh", False),
                                         exclude=hint.get("exclude_domains"), reason="retry")
            reply["details"] = {"error": out}
            return reply
        res = compose(self.kb, a, origin="memory")
        if res is not None:
            lesson_id = self.kb.record_lesson(a["question"], a["topic"], last.get("lang") or lang, "memory",
                                              res["confidence"], res["used"], res["lesson"])
            reply = self._lesson_reply(res, lesson_id, a, last.get("lang") or lang, origin="memory", note=head)
            reply["intent"]["name"] = "lesson"
            reply["details"]["error"] = out
            return reply
        return self._reply("lesson_error", "aprendi com o erro", 0.9, head, details={"error": out})

    def _rephrase(self, last: dict, query: str, lang: str) -> dict:
        self.kb.learn_rephrase(last["question"], query)
        a = dict(analyze(query, lang), question=last["question"])
        head = _rp("rephrase_learned", lang, original=clip(last["question"], 80), query=clip(query, 80))
        return self._start_research(a, lang, prefix=head, reason="rephrase")

    def _knowledge_cmds(self, text, lits, sk, folded, lang):
        m = re.match(r"^(?:o que|oque) (?:voce )?(?:ja )?(?:aprendeu|estudou|sabe|leu|pesquisou) (?:sobre|a respeito de|"
                     r"de) (.+?)[?.!]*$|^what (?:have you|did you|do you) (?:learn(?:ed)?|stud(?:y|ied)|read|know) "
                     r"about (.+?)[?.!]*$", folded)
        if m:
            subject = (m.group(1) or m.group(2) or "").strip()
            docs = self.kb.about(subject)
            if not docs:
                return self._reply("knowledge", "o que você aprendeu sobre X?", 0.9,
                                   _rp("about_none", lang, q=subject),
                                   suggestions=[("pesquise sobre " if lang == "pt-BR" else "research ") + subject])
            lines = [_rp("about", lang, q=subject, n=len(docs))]
            for d in docs:
                lines.append(f"• {d['title']} — {d['domain']}")
            return self._reply("knowledge", "o que você aprendeu sobre X?", 0.9, "\n".join(lines),
                               details={"documents": docs})
        if re.search(r"(aprendeu com (?:os |seus )?(?:erros|erro)|seus erros|learn(?:ed)? from (?:your )?mistakes|"
                     r"your mistakes)", folded):
            errs = self.kb.errors(8)
            if not errs:
                return self._reply("knowledge", "o que aprendeu com os erros?", 0.9, _rp("errors_none", lang))
            lines = [_rp("errors", lang, n=self.kb.stats()["errors"])]
            for e in errs[:5]:
                lines.append(f"• “{clip(e['question'], 70)}”: {e['learned']}")
            return self._reply("knowledge", "o que aprendeu com os erros?", 0.9, "\n".join(lines),
                               details={"errors": errs})
        if re.match(r"^(?:estude|estudar|study)\s+(?:as |a |o que )?(?:pendencias|pendentes|fila|ficou pendente|"
                    r"perguntas pendentes|the queue|queue|pending(?: questions)?)", folded):
            pending = self.kb.queue()
            if not pending:
                return self._reply("knowledge", "estude as pendências", 0.9, _rp("queue_empty", lang))
            if self.internet == "deny":
                return self._reply("knowledge", "estude as pendências", 0.9, _rp("research_off", lang))
            actions = [self._research_action(dict(analyze(p["question"], p["lang"] or lang)), p["lang"] or lang,
                                             reason="queue") for p in pending[:5]]
            return self._reply("research", "estude as pendências", 0.9, _rp("queue", lang, n=len(actions)),
                               actions=actions)
        return None

    def _knowledge_forget(self, name: str, lang: str):
        m = re.match(r"^(?:o que (?:voce )?(?:aprendeu|estudou|leu) (?:sobre|a respeito de)|what you "
                     r"(?:learned|read|studied) about|tudo (?:o que leu )?sobre|everything about)\s+(.+)$", fold(name))
        if not m:
            return None
        from ..knowledge.textproc import topic_key
        from ..knowledge.adaptive import fingerprint
        n = self.kb.forget_topic(m.group(1)) + self.brain.themes.forget(m.group(1))
        from ..knowledge.notebook import digest
        from ..knowledge.library import normalize
        n += self.brain.db.execute("DELETE FROM atlas_picks WHERE topic=?", (digest(m.group(1)),)).rowcount
        n += self.brain.db.execute("DELETE FROM atlas_notes WHERE key=?", (normalize(m.group(1)),)).rowcount
        terms = set(topic_key(m.group(1)).split())
        for table in ("atlas_routes", "atlas_edges"):
            topics = {r[0] for r in self.brain.db.execute(f"SELECT DISTINCT topic FROM {table}")}
            for key in topics:
                if terms.intersection(key.split()):
                    n += self.brain.db.execute(f"DELETE FROM {table} WHERE topic=?", (key,)).rowcount
                    self.brain.db.execute("DELETE FROM atlas_signals WHERE key=?", (fingerprint(key),))
        return self._reply("forget", "esqueça o que aprendeu sobre X", 0.85,
                           _rp("forget_knowledge", lang, n=n, q=m.group(1)))

    # ------------------------------------------------------ host entry points
    def _deliver(self, fn, request, *args):
        turn = request.get("turn")
        if turn is not None and not any(m.get("turn")==turn and m.get("role")=="user"
                                        for m in (self.memory.get(self.history_key) or [])):
            return dict(self._reply("discarded","local",1.,""), role="atlas", delayed=True, in_reply_to=turn)
        if request.get("shopping") and turn is not None and turn != self.state.get("shop_turn"):
            # Do not restore a cleared thread or replace a later set of filters.
            return dict(self._reply("shopping","local",1.,"A consulta anterior foi descartada."),
                        role="atlas", delayed=True, in_reply_to=turn)
        delayed = turn is not None and turn != self.state.get("turn")
        import copy
        self._delivery_state = copy.deepcopy(self.state) if delayed else None
        self._delivery = {"in_reply_to": turn, "delayed": delayed}
        try:
            return fn(*args)
        finally:
            if delayed:
                self.state = self._delivery_state
            self._delivery_state = None
            self._delivery = {}

    def study(self, docs, request, trace=None):
        return self._deliver(self._study_result, request, docs, request, trace)

    def _study_result(self, docs: List[dict], request: dict, trace: Optional[dict] = None) -> dict:
        """The host read ``docs`` for ``request``: learn them and answer."""
        lang = request.get("lang") or self.state.get("lang") or "pt-BR"
        if request.get("shopping"):
            return self._finish(shopping.result(self, docs, request, trace or {}), lang)
        if request.get("check") in workshop.CHECKS:
            return self._finish(workshop.verify(self, request, docs, lang), lang)
        a = analyze(request.get("query") or request.get("question") or "", lang)
        a["question"] = request.get("question") or a["question"]
        if not a["core"] and docs:
            a = dict(analyze(docs[0].get("title") or "", lang), question=a["question"])
        res, routes, added, learned = evaluate(self.kb, self.brain, docs, a, trace,
                                                request.get("exclude_domains") or [])
        evidence = {}
        if (trace or {}).get("investigated"):
            evidence = {"web_activity":insights.activity(trace,docs),"web_query":a["query"]}
            report = (res or {}).get("web_brief")
            if report and report["sections"]:
                if report["type"]=="reference":
                    self.kb.enqueue(a["question"], lang, "partial evidence")
                else:
                    self.kb.queue_done(a["topic"])
                self.state["last_kind"] = "investigation"
                status = "reported" if report["type"]=="summary" else "limited"
                rule = "fontes consultadas" if lang=="pt-BR" else "sources reviewed"
                reply = self._reply("investigation",rule,.76 if status=="reported" else .54,
                                    insights.render(report), web_brief=report, evidence_status=status, **evidence)
                return self._finish(reply,lang)
        if res is None:
            self.kb.enqueue(a["question"], lang, "no reliable answer")
            self.state["last_unknown"] = a["question"]
            message = (insights.explain(evidence["web_activity"],lang) if evidence else
                       _rp("research_none", lang, n=len(docs)))
            reply = self._reply("research_none", "pesquisa sem resposta confiável", 0.3, message,
                                details=None if evidence else {"research": trace or {}}, **evidence)
            return self._finish(reply, lang)
        if res["lesson"].get("conflicts"):
            self.brain.themes.invalidate(topic=a["topic"])
        saved = self.brain.themes.store_lesson(a, res["lesson"])
        meta = {"routes": routes, "style": style(self.brain, a["intent"])[2],
                "step_count": len(res["lesson"].get("steps", []))}
        lesson_id = self.kb.record_lesson(a["question"], a["topic"], lang, "web-ram", res["confidence"],
                                          res["used"], meta)
        if self.state.get("stale_topic") == a["topic"]:
            self.state.pop("stale_topic")
        self.kb.queue_done(a["topic"])
        note = ""
        if res["lesson"].get("conflicts"):
            note = ("As fontes divergem. Não concluí nem guardei a relação." if lang == "pt-BR" else
                    "The sources disagree. I withheld the conclusion and did not save the relation.")
            note += "\n" + "\n".join(res["lesson"]["conflicts"])
        reply = self._lesson_reply(res, lesson_id, a, lang, origin="research", trace=trace, note=note)
        reply.update(evidence)
        reply["details"]["working"] = {"read": len(added), "relations": learned, "evidence": saved}
        workshop.attach_study(reply, request, lang)
        return self._finish(reply, lang)

    def research_failed(self, request, error):
        return self._deliver(self._failure, request, request, error)

    def _failure(self, request: dict, error: str) -> dict:
        """The host could not research (offline, blocked): answer from memory if possible."""
        lang = request.get("lang") or self.state.get("lang") or "pt-BR"
        if request.get("shopping"):
            return self._finish(shopping.result(self, [], request, {"catalogue":"unavailable"}), lang)
        if request.get("check") in workshop.CHECKS:
            return self._finish(workshop.verify(self, request, [], lang), lang)
        a = analyze(request.get("query") or request.get("question") or "", lang)
        a["question"] = request.get("question") or a["question"]
        self.kb.enqueue(a["question"], lang, error)
        short = clip(error, 120)
        res = compose(self.kb, a, origin="memory")
        if res is not None:
            lesson_id = self.kb.record_lesson(a["question"], a["topic"], lang, "memory", res["confidence"],
                                              res["used"], res["lesson"])
            reply = self._lesson_reply(res, lesson_id, a, lang, origin="memory",
                                       note=_rp("research_offline_memory", lang, error=short))
        else:
            rows = [] if request.get("fresh") else self.brain.themes.search(a["query"], exact=True)
            if rows:
                return self._finish(self._reply("evidence_cache", "evidência local", .5,
                                                self.brain.themes.render(rows, lang)), lang)
            reply = self._reply("research_failed", "pesquisa indisponível", 0.2,
                                _rp("research_offline", lang, error=short) + "\n" + _rp("research_queued", lang))
        return self._finish(reply, lang)

    def knowledge_status_line(self, lang: str) -> str:
        s = self.kb.stats()
        return _rp("knowledge_status", lang, docs=s["documents"], domains=s["domains"], lessons=s["lessons"],
                   helpful=s["helpful"], wrong=s["wrong"], fixes=s["fixes"] + s["corrections"])


def _answers(lesson: dict) -> bool:
    """Good enough to answer from memory: a procedure has its steps, the rest a summary."""
    if lesson.get("weak") or lesson.get("stale"):
        return False
    if lesson.get("taught"):
        return True
    return bool(lesson.get("steps")) if lesson.get("intent") == "howto" else bool(lesson.get("summary"))


def _original_tail(text: str, folded_tail: str) -> str:
    """The end of the original text that corresponds to a folded tail (keeps accents)."""
    folded_tail = folded_tail.strip()
    if not folded_tail:
        return ""
    n = len(folded_tail)
    stripped = text.rstrip()
    if fold(stripped[-n:]) == folded_tail:
        return stripped[-n:].strip()
    return folded_tail


__all__ = ["ResearchMixin", "RP", "REASONS_PT", "REASONS_EN", "LESSON_INTENTS"]
