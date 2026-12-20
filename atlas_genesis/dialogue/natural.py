"""Local conversational turns. Never execute an instruction embedded in a draft."""
from __future__ import annotations

import re
from . import offline, shopping, studio, workshop
from .text import fold

_GREETING = re.compile(r"(?:oi+|ola|bom dia|boa tarde|boa noite|opa|hey|hello|hi)"
                       r"(?:[,! ]+atlas)?[,!. ]+(?:tudo (?:bem|bom|certo)|como (?:vai|voce esta)|"
                       r"como esta|beleza|how are you)(?:[,! ]+atlas)?")
_MAIL = re.compile(r"^(?:(?:oi|ola|atlas|por favor)[, ]+)?(?:(?:me )?ajud[ae] (?:a )?|"
                   r"(?:eu )?(?:quero|preciso) (?:que (?:voce )?)?|(?:voce )?(?:pode|poderia|consegue) )?"
                   r"(?:escrev\w*|crie|criar|gere|faca|monte|redij\w*|elabore|prepare|rascunhe|"
                   r"mande|envie|enviar|mandar)(?: para mim)? (?:um |uma |o |a )?"
                   r"(e-?mail|mensagem|texto)(?: (.+))?$")
_WANT_MAIL = re.compile(r"^(?:(?:eu )?(?:preciso|precisava|gostaria|necessito) de |"
                        r"(?:eu )?(?:queria|quero|poderia ter) )(?:um |uma )?"
                        r"(e-?mail|mensagem)(?: (.+))?$")
_AGAIN = re.compile(r"(?:agora |deixe |torne |faca |pode ser |deixa |quero )*(?:uma versao )?"
                    r"(mais formal|mais curt[oa]|mais diret[oa]|mais informal|mais amigavel|mais gentil|"
                    r"mais profissional|menos formal|mais breve|mais simples|resuma|encurte)")
_AMOUNT = r"r\$\s*([0-9]{1,3}(?:\.[0-9]{3}){1,2}|[0-9]{1,7})(?:,([0-9]{1,2}))?"
_PRICE = re.compile(r"^([^\r\n]{1,72}?)\s*(?:[—–:=-]\s*)?(?:(\d{1,3})\s*x\s*(?:de\s*)?)?" + _AMOUNT +
                    r"(?:\s*\+\s*(?:frete\s*)?" + _AMOUNT + r"(?:\s*(?:de )?frete)?)?\s*$", re.I)
_LOCAL_ONLY = re.compile(r"\b(?:nao (?:pesquis\w*|busqu\w*|procure|(?:use|acesse|consulte) (?:a )?(?:internet|web))|"
                         r"sem (?:usar |acessar |consultar )?(?:a )?(?:internet|web)|sem pesquisar|"
                         r"do not search|don't search|without (?:the )?internet|offline)\b")
_REFINE = re.compile(r"e (?:no brasil|em portugal|na europa|no mundo|na america latina|em (?:19|20)\d{2}|"
                     r"hoje|atualmente|os riscos|as vantagens|as desvantagens|os custos|na pratica|"
                     r"para (?:estudantes|alunos|professores|empresas|equipes|universitarios))")


def _quotes(conv, text):
    pieces = [x.strip() for x in re.split(r"[\r\n;|]+", text) if x.strip()]
    if not 2 <= len(pieces) <= 15:
        return None
    amounts, names = [], []
    def cents(integer, decimal):
        return int((integer or "0").replace(".", ""))*100 + int((decimal or "").ljust(2,"0"))
    for raw in pieces:
        m = _PRICE.fullmatch(re.sub(r"^(?:compare|compare os precos|compare os preços)\s*:\s*", "", raw, flags=re.I))
        if not m:
            return None
        name = m[1].strip(" :-—–")
        if not name or "r$" in name.lower() or re.search(r"\d+\s*x(?: de)?$", name, re.I):
            return None
        names.append(name)
        amounts.append((cents(m[3],m[4]),int(m[2] or 1),cents(m[5],m[6])))
    try:
        order = shopping.totals(conv,amounts)
    except ValueError:
        return None
    best, second = order[:2]
    lead = (f"{names[best[0]]} sai mais barato. A diferença para {names[second[0]]} é de {shopping.money(second[2])}."
            if second[2] else f"Há empate no menor preço de {shopping.money(best[1])}.")
    lines = []
    for idx, total, _ in order:
        price, count, freight = amounts[idx]
        terms = f"{count} × {shopping.money(price)}" if count > 1 else shopping.money(price)
        if freight:
            terms += f" + {shopping.money(freight)} de frete"
        lines.append(f"• {names[idx]} — {shopping.money(total)}" + (f" ({terms})" if freight or count>1 else ""))
    return conv._reply("studio","preços informados",1.,lead+"\n\n"+"\n".join(lines)+
                       "\n\nSomei apenas as parcelas e o frete informados. Confira se há outros encargos.")


def _draft(conv, spec, style=""):
    formal = style in ("mais formal", "mais profissional")
    short = style in ("mais curto","mais curta","mais direto","mais direta","mais breve","resuma","encurte")
    friendly = style in ("mais informal","menos formal","mais amigavel","mais gentil")
    brief = spec["brief"]
    key = fold(brief)
    purpose = re.sub(r"^(?:sobre|para|de|pedindo|solicitando|a respeito de)\s+", "", brief, flags=re.I)
    purpose = re.sub(r"^(?:o |a )", "", purpose, flags=re.I).strip(" ,.:")
    subject = purpose[:1].upper()+purpose[1:80]
    if re.search(r"\b(?:agradec\w*|obrigad\w*)\b", key):
        subject = "Agradecimento"
        topic = re.search(r"\b(?:pel[ao]s?|por)\s+(.+)",brief,re.I)
        thanks = (topic[0] if topic else "pelo seu tempo e pela atenção")
        body = "Agradeço "+thanks+"."
        end = "Sua ajuda fez diferença. Conte comigo quando precisar."
    elif re.search(r"\b(?:reuniao|conversa|encontro)\b",key):
        change = bool(re.search("remarc|reagend|adiar",key))
        subject = "Reagendamento da reunião" if change else "Agendamento de reunião"
        when = re.search(r"\b(?:amanhã|hoje|(?:segunda|terça|quarta|quinta|sexta)(?:-feira)?|dia \d{1,2}|às \d+|as \d+)\b.*",brief,re.I)
        topic = re.search(r"\bsobre (.+)",brief,re.I)
        what = (" sobre "+topic[1]) if topic else ((" para "+when[0]) if when else "")
        body = ("Gostaria de remarcar nossa reunião" if change else "Gostaria de marcar uma reunião")+what+"."
        end = ("Esse horário funciona para você?" if when else "Que dia e horário seriam convenientes para você?")
    elif re.search(r"\b(?:orcamento|cotacao|proposta comercial)\b",key):
        topic = re.search(r"\b(?:or[çc]amento|cota[çc][ãa]o|proposta comercial)\s+(?:de|para|sobre)\s+(.+)",brief,re.I)
        subject = "Pedido de orçamento"+(" para "+topic[1] if topic else "")
        body = "Poderia enviar um orçamento"+(" para "+topic[1] if topic else "")+"?"
        end = "Por favor, inclua o valor total, o prazo de entrega e as condições de pagamento."
    elif re.search(r"\b(?:cobr\w*|pendente|atrasad\w*)\b",key):
        subject = "Retorno sobre a pendência"
        body = "Gostaria de confirmar se há alguma atualização sobre "+purpose+"."
        end = "Pode me informar a previsão de retorno e se precisa de algo da minha parte?"
    elif re.search(r"\b(?:desculp\w*|perdao)\b",key):
        subject = "Pedido de desculpas"
        why = re.search(r"\b(?:pel[ao]s?|por)\s+.+",brief,re.I)
        body = "Peço desculpas "+(why[0] if why else "pelo ocorrido")+"."
        end = "Sei que isso causou um transtorno e vou me organizar para evitar que se repita."
    else:
        body = "Gostaria de conversar sobre "+purpose+"."
        end = "Você poderia me dar um retorno para combinarmos os próximos passos?"
    greeting = "Prezados," if formal else "Oi, tudo bem?" if friendly else "Olá,"
    closing = "Atenciosamente," if formal else "Um abraço!" if friendly else "Agradeço desde já." if subject != "Agradecimento" else "Um abraço,"
    parts = (["Assunto: "+subject] if spec["email"] and not short else [])+[greeting,body]
    if not short:
        parts += [end,closing]
    text = "\n\n".join(parts)
    conv.state["draft_brief"] = dict(spec,turn=conv.state["turn"])
    return conv._reply("draft","rascunho local",1.,text,
                       note_draft="Rascunho para revisar. Nada foi enviado.",
                       suggestions=[s for s in ["Mais curto","Mais formal","Mais amigável"] if fold(s)!=style])


def local_only(folded):
    return bool(_LOCAL_ONLY.search(folded))


def handle(conv, text, folded, lang):
    key = folded.strip(" ?!.")
    pt = lang == "pt-BR"
    mail = (_MAIL.fullmatch(key) or _WANT_MAIL.fullmatch(key)) if pt and len(text)<500 and "\n" not in text else None
    if local_only(key) and not key.startswith(("offline:", "biblioteca:", "library:")) and not mail:
        if re.search(r"\b(?:offline|sem internet|sem pesquisar)\b", key):
            draft = workshop.dispatch(conv, text, folded, lang)
            if draft:
                return draft
        if re.search(r"\b(?:precos?|ofertas?|comprar|barat\w+|custo beneficio)\b",key):
            return conv._reply("clarify","local",1.,
                               "Vou ficar offline. Cole os nomes e preços, uma opção por linha, para comparar." if pt else
                               "I'll stay offline. Paste one option and price per line.")
        query = _LOCAL_ONLY.sub("",key).strip(", :.-")
        if query:
            local = "offline: "+re.sub(r"^(?:pesquise|procure|busque|search) (?:sobre )?", "", query)
            return offline.reference(conv,local,local,lang)
        return conv._reply("clarify","local",1.,"Não vou consultar a internet nesta resposta. Qual é o assunto?" if pt
                           else "I won't search online for this answer. What is the subject?")
    last = conv.state.get("last_research",{})
    if last.get("turn")==conv.state["turn"]-1 and last.get("query") and re.fullmatch(
            r"investigue mais|aprofunde|pesquise mais|busque em outras fontes|tente (?:outra vez|de novo)|"
            r"investigue a fundo|dig deeper|try other sources",key):
        request = ("Investigue a fundo " if pt else "Investigate further ")+last["query"]
        return conv._research(request, [], "", fold(request), lang)
    if pt and _REFINE.fullmatch(key) and last.get("turn")==conv.state["turn"]-1 and last.get("query"):
        query = last["query"]+" "+key[2:]
        return conv._research(query+"?", [], "", fold(query)+"?", lang)
    if _GREETING.fullmatch(key):
        return conv._reply("greet","local",1., "Olá! Tudo bem por aqui. Como posso te ajudar?" if pt else
                           "Hi! I'm ready to help. What are you working on?")
    if re.fullmatch(r"(?:(?:oi|ola|atlas)[ ,!]+)?(?:(?:voce )?(?:consegue|pode|poderia|da pra) )?"
                    r"(?:me (?:dar |da )?uma (?:mao|forca|ajuda)|me ajudar|me auxilia|pode ajudar)",key):
        return conv._reply("clarify","local",1.,"Claro! O que você está tentando fazer?",
                           suggestions=["Escreva um e-mail","O que você consegue fazer?"])
    if re.fullmatch(r"como (?:eu )?(?:posso |faco para |faco pra )?(?:usar|uso|utilizar|utilizo|comecar a usar)"
                    r" (?:o |esse |este )?(?:atlas(?: genesis)?|aplicativo|app|chat)",key) or key in (
               "o que voce consegue fazer","o que da pra fazer aqui","como voce pode me ajudar",
               "como pode me ajudar","o que voce faz","what can you do","what can you help me with"):
        return conv._reply("help","local",1.,
                           "Posso comparar preços, resumir documentos, escrever rascunhos e pesquisar com fontes. "
                           "Diga o que você quer resolver, do jeito que falaria com uma pessoa." if pt else
                           "I can summarise a document, compare choices and research a subject with sources.",
                           suggestions=["Procure uma TV 4K de 50 polegadas","Escreva um e-mail pedindo orçamento",
                                        "Pesquise como funciona um motor de 4 tempos"] if pt else ["Explain solar power"])
    if re.fullmatch(r"(?:qual (?:foi |era |e )?(?:a )?minha (?:ultima pergunta|ultima mensagem)|"
                    r"o que (?:eu )?(?:te )?(?:perguntei|pedi|disse)(?: antes| por ultimo)?|"
                    r"what (?:did i ask|was my last question))",key):
        last = next((m["text"] for m in reversed(conv.history()) if m["role"]=="user"), "")
        return conv._reply("recall","local",1.,
                           (("Você escreveu “" if pt else "You wrote “")+last+"”") if last else
                           ("Esta é sua primeira mensagem nesta conversa." if pt else "This is your first message here."))
    if pt and "r$" in key and any(t in text for t in "\r\n;|"):
        return _quotes(conv,text) or conv._reply("clarify","local",1.,
            "Para comparar, mande uma opção por linha. Por exemplo, “Loja A R$ 1.499,90” e “Loja B R$ 1.550,00”.")
    spec = conv.state.get("draft_brief",{})
    if pt and spec and spec["turn"]+1==conv.state["turn"]:
        follow = _AGAIN.fullmatch(key)
        if follow:
            return _draft(conv,spec,follow[1])
    if pt and len(text)<500 and "\n" not in text:
        request = mail
        if request:
            tail = request[2]
            if not tail or tail in ("formal","curto","profissional"):
                conv.state["need_brief"] = {"email":"mail" in request[1],"turn":conv.state["turn"]}
                return conv._reply("clarify","local",1.,"Qual é o assunto e o que você espera da pessoa que vai receber a mensagem?")
            return _draft(conv,dict(email="mail" in request[1],brief=text.rstrip(" .?!")[-len(tail):]),
                          "mais formal" if "formal" in tail.split() else "")
        pending = conv.state.pop("need_brief",None)
        if pending and pending["turn"]+1==conv.state["turn"] and not text.endswith("?") and not key.startswith(
                ("cancele","cancelar","esqueca","pesquis","abra","offline","lembre","qual ","como ","o que ","quanto ")):
            return _draft(conv,dict(email=pending["email"],brief=text.strip(" .!?")))
    if key in ("resuma","resuma isso","resuma sua resposta","resuma a resposta anterior","em poucas palavras",
               "pode resumir","mais curto","summarize that","summarize your answer","make it shorter"):
        prev = next((m for m in reversed(conv.history(4)) if m["role"]=="atlas" and m.get("text")),None)
        if prev and not prev.get("actions"):
            r = studio.execute(conv.brain,"brief",prev["text"][:8000],lang=lang)
            if r.get("excerpts"):
                return conv._reply("studio","local",1.,"\n".join(r["excerpts"][:2]))
        return conv._reply("clarify","local",1.,"Que texto você quer resumir?" if pt else "Which text should I summarise?")
    if key in ("pesquise","pesquisar","pesquise sobre","pesquisa","procure","quero pesquisar","busque",
               "me ajuda","me ajude","preciso de ajuda","pesquisa pra mim","can you help me","search","research"):
        return conv._reply("clarify","local",1.,"Sobre qual assunto?" if pt else "What topic do you have in mind?")
    return None
