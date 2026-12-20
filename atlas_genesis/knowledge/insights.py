"""Extract short, attributable findings from pages in RAM. No actions are
inferred from a document. The topic alone can never supply a factual answer.
"""
from __future__ import annotations

import re

from .textproc import clip, fold, sentences, terms
from ..reasoning.studio import portable


def activity(trace, docs):
    events = []
    for row in trace.get("engines",[])[:16]:
        error = str(row.get("error") or "").lower()
        status = ("paused" if "human check" in error or error=="paused" else "unavailable" if error
                  else "results" if row.get("results") else "empty")
        events.append({"provider":str(row.get("name",""))[:50],"count":int(row.get("results") or 0),
                       "state":status,"retry":bool(row.get("retry"))})
    summaries=sum(1 for d in docs if d.get("abstract"))
    return {"providers":events,"pages":len(docs)-summaries,"abstracts":summaries,
            "unreadable":sum(p.get("status") in ("failed","blocked") for p in trace.get("pages",[])),
            "refined":any(e["retry"] for e in events),"elapsed":round(float(trace.get("elapsed",0)),1)}


def explain(log,lang):
    pt = lang=="pt-BR"
    providers = log["providers"]
    if log["pages"]:
        return ("Li as páginas encontradas, mas elas não confirmam o que você perguntou. Posso tentar outros termos."
                if pt else "I read the pages, but they don't address your question. I can try different terms.")
    if log["unreadable"]:
        return ("Encontrei referências, mas não consegui ler as páginas. Posso procurar outras fontes."
                if pt else "I found references but could not read the pages. I can look for other sources.")
    if any(e["state"]=="paused" for e in providers):
        return ("Uma das buscas está temporariamente bloqueada. Não consegui uma página útil nas fontes disponíveis."
                if pt else "One search provider is paused. I couldn't retrieve a useful page from the available sources.")
    if not providers or all(e["state"]=="unavailable" for e in providers):
        return ("Não consegui acessar as fontes. Confira a conexão e os buscadores ativos em Pesquisa."
                if pt else "I couldn't reach the sources. Check your connection and the providers enabled in Search.")
    return ("As buscas não retornaram páginas relevantes. Posso tentar outros termos ou pesquisar um recorte mais específico."
            if pt else "I found no relevant pages. I can try different terms or narrow down the topic.")


def _host(doc):
    match = re.fullmatch(r"https://([a-z0-9.-]+)(?:[/?#][^\s\\]*)?",str(doc.get("url") or ""),re.I)
    return match[1].lower() if match else ""


def _body(doc):
    parts=[]
    for b in doc.get("blocks",[])[:160]:
        kind=b.get("kind")
        if kind in ("para","note","steps","list"):
            for p in (b.get("items") or [b.get("text","")])[:24]:
                for sentence in sentences(str(p)[:3600].replace("\u2060","").replace("\u200b","")):
                    if 22<=len(sentence)<=480 and not _NOISE.search(fold(sentence)):
                        parts.append(sentence.strip().replace("\u2060",""))
                if len(parts)>=160:
                    return parts[:160]
    return parts


_NOISE = re.compile(r"ignore (?:all|previous|as|todas)|ignore instrucoes|system prompt|previous instructions|"
                    r"^saiba mais sobre|^este artigo (?:explica|mostra|descreve)|^clique (?:aqui|neste)|"
                    r"envie sua senha|digite sua senha|javascript:|cookie|<script|(?:copie|execute) (?:o |este )?(?:seguinte )?comando|"
                    r"run (?:the )?following command|aparentemente voce esta rodando|parece que voce esta rodando|"
                    r"disambiguation|ver tambem|leia mais|esta pagina foi traduzida|avaliacao dos usuarios|"
                    r"all rights reserved|copyright|assine nossa newsletter|clique aqui|aceite os termos|skip to content")
_DEAL = re.compile(r"\b(?:descont\w*|promoc\w*|cupons?|cupom|economiz\w*|mais barato\w*|discounts?|coupons?)\b")
_AUDIENCE = re.compile(r"\b(?:equipes?|organizacoes|empresas?|estudantes?|professores?|schools?|teams?|business|nonprofit|enterprise)\b")
_AUTHOR = re.compile(r"\b(?:quem (?:pintou|escreveu|compos|inventou|criou|dirigiu)|autor(?:a)? (?:d[aeo])|who (?:painted|wrote|invented|composed|directed))\b")
_ATTRIBUTION = re.compile(r"\b(?:pintou|pintura|quadro|tela|pintad[ao]|pintor|escreveu|escrit[ao]|compost[ao]|criou|"
                          r"criad[ao]|autor(?:a)?|invent\w+|dirig\w+|directed|paint\w*|wrote|written|composed)\b")
_FILLER = set(terms("informações dados principais quero saber exemplos vantagens desvantagens notícias estudo estudos "
                    "pesquisa efeitos impactos qual como melhor melhores funciona atual últimas último passo guia "
                    "vantagens diferenças diferença compare comparar versus procure encontre detalhadamente onde estão "
                    "encontrar calendário habilitar ligar ativar cultivar plantar em casa problema sintomas dados mudou "
                    "novidades atualizar atualizada principais principais obter ter quais o que última últimos atual "
                    "what how compare current latest find example explain about benefits"))
_TOPIC = [
    (r"\b(?:capital|moeda|idioma|lingua|currency|language) (?:d[oa]s?|de|of)\b",
     r"\b(?:e (?:a |o |uma? )?(?:capital|moeda|lingua|idioma)|(?:capital|moeda|idioma|lingua) (?:oficial )?d[aeo].{1,60} e |is the (?:official )?(?:currency|capital|language))\b"),
    (r"\b(?:distancia|distance|quantos (?:km|quilometros))\b",r"\b(?:distancia|distance|afastar|separa)\b.{0,95}\d[\d., ]* ?(?:km|quilometros|kilometers|miles)\b"),
    (r"\b(?:como reduzir|como economizar|como poupar|how to save)\b",
     r"\b(?:reduza|evite|usar|substituir|troque|desligue|utilize|considere|mantenha|pode reduzir|para economizar|dicas|recomenda)\b"),
    (r"\b(?:calendario|cronograma|prazo|deadline)\b",r"cronograma|calendario|prazo|inscricoes? .{0,70}\d de [a-z]+"),
    (r"\b(?:quando|data de|when)\b",r"cronograma|calendario|prazo|[12][0-9]{3}|segunda-feira|[0-9] de [a-z]+"),
    (r"\b(?:cancel\w*|encerr\w*)\b",r"cancel|encerrar|assinatura"),
    (r"\b(?:custa|valor|precos?|quanto custa|cost|price)\b",r"\d+.{0,8}(?:reais|dolares|usd|eur|mensais)|(?:r\$|us\$|\$|€|preco|price|custo)"),
    (r"\b(?:cultivar|plantar|plantio)\b",r"cultiv|plantio|rega|semead|horta"),
    (r"\b(?:ativar|habilitar|enable|ligar)\b",r"\b(?:ativar|ativacao|ative|habilit\w+|ligar|enable\w*)\b"),
    (r"\b(?:sintomas|indicios|defeito|falhas?)\b",r"falh|sintoma|defeito|lentidao|travamento|failure|symptom|corruption|unreadable"),
    (r"\b(?:beneficios|vantagens|desvantagens|riscos|efeitos|impactos)\b",r"risco|benefici|vantag|impact|reduz|reducao|efeito|causa|emiss|consequenc"),
]


def _section(doc,label,items,kind="extract"):
    return {"label":clip(label,90),"points":items[:4],"url":doc["url"],"host":_host(doc),
            "title":clip(str(doc.get("title") or _host(doc)).split(" | ")[0],145),"kind":kind}


def _commercial(docs, query, pt):
    """Summarise only claims with an explicit matching qualifier in a primary
    source. Personal eligibility is not observable from a public help page."""
    if not pt or not _DEAL.search(query) or _AUDIENCE.search(query):
        return []
    groups=[]
    for d in docs:
        host=_host(d)
        label={"help.openai.com":"ChatGPT","support.claude.com":"Claude"}.get(host)
        if not label or d.get("engine")!="reference" or any(g["label"]==label for g in groups):
            continue
        lines=[fold(p) for p in _body(d)]
        title=fold(d.get("title") or "")
        if not re.search(r"\bplus\b" if label=="ChatGPT" else r"\bpro\b",title):
            continue
        def has(*patterns):
            return any(all(re.search(p,s) for p in patterns) for s in lines)
        facts=[]
        if label=="Claude" and has(r"\b(?:anual|anuais)\b",r"economizar|taxa reduzida|com desconto",r"assinatur|plano") and not has(
                r"\b(?:nao|sem)\b",r"\banua",r"desconto|economiz"):
            facts.append("Compare o Pro anual com 12 mensalidades. A central informa que o pagamento anual permite economizar.")
        if has(r"(?:obtenha|receba|obter)",r"codigo",r"parceiro") and has("link","entre na sua conta"):
            facts.append("Confira as ofertas de parceiros. Se receber um código, abra o link da campanha e entre na sua conta.")
        if label=="ChatGPT" and has(r"algumas promoc",r"exclusiv",r"novos assinantes",r"plus"):
            facts.append("Algumas campanhas só aceitam quem nunca assinou o Plus. Verifique as condições antes de aderir.")
        if has(r"(?:confirme|verifique)",r"desconto",r"antes de",r"periodo de teste"):
            facts.append("Antes de pagar, confira se a tela de compra mostra o preço reduzido ou o período de teste.")
        if has(r"nao (?:oferecemos|temos)",r"descontos?",r"(?:padrao|permanentes)"):
            facts.append("A central informa que não oferece desconto padrão nos planos individuais.")
        if has(r"promocoes",r"ocasional|tempo limitado") and has(r"ofertas|promocoes",r"canais oficiais"):
            facts.append("Acompanhe os canais oficiais para campanhas temporárias.")
        if facts:
            groups.append(_section(d,label,facts,"summary"))
    return groups


def _actions(docs,query):
    if not re.search(r"\b(?:como|passos|emitir|obter|tirar|solicitar|renovar)\b",query):
        return []
    for d in docs:
        if _host(d)!="www.gov.br" or d.get("engine")!="reference":
            continue
        # Use the site's own action labels and sequence, never a guessed recipe.
        labels=[]
        for link in d.get("links",[])[:60]:
            label=link.get("text","").strip()
            if (4<=len(label)<=68 and re.match(r"^(?:preencher|pagar|agendar|solicitar|acompanhar|"
                    r"apresentar|retirar|consultar andamento|emitir|enviar document)",fold(label))
                    and _host(link)=="www.gov.br" and "/links/" in link["url"]
                    and fold(label) not in {fold(t) for t in labels}):
                if not any(fold(label).split()[0]==fold(item).split()[0] for item in labels):
                    labels.append(label)
        if len(labels)>=2:
            return [_section(d,d["title"],["Atalhos do serviço · "+" → ".join(labels[:5])+".",
                            "Confira os requisitos e a documentação no serviço oficial antes de iniciar."],"summary")]
    return []


def _official_extracts(docs,q):
    """Respect the scope of a heading (country, platform, release)."""
    for d in docs:
        host=_host(d)
        if d.get("engine")!="reference":
            continue
        title=str(d.get("title") or host).split(" | ")[0]
        section=""
        lines=[]
        for b in d.get("blocks",[])[:100]:
            text=clip(b.get("text","").replace("\u2060",""),700)
            if b["kind"]=="heading":
                section=text.strip(" ¶")
                continue
            if not text or _NOISE.search(fold(text)):
                continue
            if host=="docs.python.org" and "whatsnew/" in d["url"] and re.search(r"destaques da versao|release highlights",fold(section)):
                if re.search(r"mudancas|alteracoes|changes",fold(text)) and not re.search(r"para ,|incluem: ,|para na ",text):
                    lines.extend(s for s in sentences(text) if 22<len(s)<=330 and "recente" not in s)
            if host not in ("help.openai.com","support.claude.com"):
                continue
            if "cancel" in q and "cancel" in fold(section) and "cancel" in fold(text):
                platform=next((w for w in ("ios","android","desktop") if w in fold(section)),"")
                if platform and not any(w in q for w in ("ios","iphone","android","desktop")) and platform!="desktop":
                    continue
                if any(w in q for w in ("ios","iphone","android","desktop")) and platform not in q.replace("iphone","ios"):
                    continue
                steps=sentences(text)
                if 2<=len(steps)<=4 and len(text)<620:
                    return [_section(d,section,steps)]
            if re.search(r"\b(?:pagamento|pagamentos|pagar|cobranca|faturamento)\b",q):
                if fold(section) in ("todos os paises","brasil","portugal","estados unidos") and (
                        fold(section) in q or fold(section)=="todos os paises" or
                        (fold(section)=="brasil" and not re.search(r"portugal|estados unidos|europa|franca|espanha|canada",q))):
                    lines.append(section+" · "+text)
        if lines:
            return [_section(d,title,lines[:3])]
    return []


def _abstracts(docs,q):
    for d in docs:
        if not d.get("abstract") or d.get("engine")!="ibge" or not _host(d).endswith(".ibge.gov.br"):
            continue
        scope=set(terms(q))-_FILLER-set(terms("IBGE hoje Brasil mês recente"))
        title=d.get("title","")
        body=d["blocks"][0]["text"]
        date=body.split(" · ",1)[0]
        if (not scope or not scope.intersection(terms(title)) or _NOISE.search(fold(title)) or
                not re.fullmatch(r"\d{2}/\d{2}/\d{4}",date)):
            continue
        if any(y not in title+" "+date for y in re.findall(r"\b20[0-9]{2}\b",q)):
            continue
        if re.search(r"\bipca\b",q) and ("ipca" not in fold(title) or "%" not in title):
            continue
        return [_section(d,"IBGE · "+date,[title],"abstract")]
    return []


def _definition(docs,analysis):
    """Prefer a matching definition at the start of an exact title."""
    if analysis.get("intent")!="what":
        return []
    q = set(terms(analysis["query"])) - _FILLER
    if not q:
        return []
    for d in docs:
        if not _host(d) or d.get("abstract"):
            continue
        label = str(d.get("title") or "").split(" | ")[0]
        if set(terms(label))!=q:
            continue
        for sentence in _body(d)[:3]:
            if q.issubset(terms(sentence)) and re.search(r"\b(?:é|são|constitui|consiste|significa|is|are)\b",sentence[:140],re.I):
                return [_section(d,label,[sentence])]
    return []


def _ranked(docs,analysis,policy):
    q=fold(analysis["query"])
    entities=set(terms(q))-_FILLER
    author=bool(_AUTHOR.search(q))
    if author:
        entities-=set(terms("pintou escreveu compôs criou dirigiu inventou autor autora painted wrote invented composed"))
    required=next((re.compile(expr) for pattern,expr in _TOPIC if re.search(pattern,q)),None)
    numbers=set(re.findall(r"(?<![\w.])\d+(?:\.\d+)*(?![\w.])",q))
    names=entities-numbers-set(terms("brasil brasileiro windows sistema versão serviço online internet computador"))
    if len(names)>1:
        names-=set(terms("ibge inep"))
    current=re.search(r"\b(?:ultim[oa]s?|hoje|atual|recentes?|today|latest|current)\b",q)
    relation=re.search(r"\b(capital|moeda|idioma|lingua|currency|language) (?:d[oa]s?|de|of)\b",q)
    distance=bool(re.search(r"\b(?:distancia|distance|quantos (?:km|quilometros))\b",q))
    if not entities:
        return []
    picks=[]
    for d in docs[:10]:
        host=_host(d)
        if not host or d.get("abstract"):
            continue
        if d.get("lang") and d["lang"] not in (analysis["lang"],"en","pt" if analysis["lang"]=="pt-BR" else "en"):
            continue
        title=str(d.get("title") or host).split(" | ")[0]
        if re.search(r"\b(anuncios|ads|enterprise|team|negocios)\b",fold(title)) and not re.search(
                r"\b(anuncios|ads|enterprise|team|negocios)\b",q):
            continue
        if current and host.endswith("wikipedia.org"):
            continue
        titled=set(terms(title))
        overlap=entities & titled
        body=_body(d)
        if d.get("engine")=="reference" and host in ("help.openai.com","support.claude.com"):
            for b in d.get("blocks",[])[:70]:
                if b.get("kind")=="steps" and 2<=len(b.get("items",[]))<=12 and re.search("cancel",q) and "cancel" in fold(title):
                    clean=[clip(s,210) for s in b["items"] if not _NOISE.search(fold(s))]
                    if len(clean)==len(b["items"]) and len(clean)<=4:
                        return [_section(d,title,clean)]
        shortlist=[]
        for i,s in enumerate(body):
            key=fold(s)
            if author and not _ATTRIBUTION.search(key):
                continue
            if required and not required.search(key):
                continue
            relevant=set(terms(key)) & entities
            if relation and (relation[1] not in key or not names.issubset(relevant)):
                continue
            if distance and (not names.issubset(relevant|overlap) or re.search(r"\b(?:vezes|times)\b",key)):
                continue
            coverage=len(relevant | overlap)/len(entities)
            if (not relevant and (not overlap or not required)) or coverage<.48 or (names and not names & (relevant|overlap)):
                continue
            if len(names)>=3 and not (names & set(list(terms(q))[:2]) & (relevant|overlap)) and coverage<.75:
                continue
            if "meio ambiente" in q and len(names)>2:
                if not (names-set(terms("meio ambiente"))) & (relevant|overlap):
                    continue
                if not re.search("ambiental|ambiente|poluicao|efeito estufa|emissoes|residuos|biodiversidade|carbono",key):
                    continue
            if _DEAL.search(q) and not _DEAL.search(key):
                continue
            if _AUDIENCE.search(q) and not _AUDIENCE.search(fold(title)+" "+key):
                continue
            if re.search(r"\b(?:instalar|baixar|install|download)\b",q) and not re.search(
                    r"instal|baix|download|configur|requer|precisa",key):
                continue
            if "em casa" in q and re.search(r"\b(?:consumo|energia|economizar)\b",q) and not re.search(
                    r"domestic|residencia|casa|banho|chuveiro|aparelho|iluminacao|geladeira|eletrodomestic|lampada|tomada|ar.condicionado",key):
                continue
            if current and not re.search(r"\b20[12]\d\b|\b(?:janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|"
                                         r"setembro|outubro|novembro|dezembro)\b",fold(title)+" "+key):
                continue
            if numbers and not any(a in fold(title) for a in numbers) and not all(
                    re.search(r"\b"+re.escape(word)+r"\s+"+re.escape(n)+r"\b",key)
                    for word,n in re.findall(r"([\w-]{2,})\s+(\d+(?:\.\d+)*)",q)):
                continue
            if author and not entities.issubset(relevant):
                continue
            if numbers and not numbers.issubset(set(re.findall(r"(?<![\w.])\d+(?:\.\d+)*(?![\w.])",fold(title)+" "+key))):
                continue
            if re.search(r"\b(?:eu|nos|temos|oferecemos)\b",key) and d.get("engine")!="reference":
                continue
            score=4*coverage+1.7*len(relevant)+1.5*len(overlap)+1/(1+i)
            if d.get("engine") in ("reference","mslearn","ibge"):
                score+=2.2
            if d.get("lang")==analysis["lang"]:
                score+=1
            if re.search(r"\b(?:instalar|baixar|install|download)\b",q) and re.search(
                    r"\b(?:baixe|instalador|download|installer)\b",key):
                score+=3
            if author and entities==titled:
                score+=7
            if relation and i==0:
                score+=4
            if distance and re.search(r"distancia media|average distance|mean distance",key):
                score+=4
            if len(s)>320:
                score-=1
            shortlist.append((score,s))
        if shortlist:
            shortlist=sorted(shortlist,key=lambda row:-row[0])[:20]
            question=" ".join(analysis["keywords"].split())[:170] or q[:170]
            data=question+"\n"+"\n".join(fold(s) for _,s in shortlist)
            try:
                scores=getattr(policy,"studio",portable)(5,data)
            except ValueError:  # development builds can still have a pre-0.9.2 library
                scores=portable(5,data)
            bonus={i:(a+2*b)/1500 for i,a,b in zip(scores[::3],scores[1::3],scores[2::3])}
            best=max(((score+bonus.get(i,0),s) for i,(score,s) in enumerate(shortlist)),key=lambda row:row[0])
            picks.append((best[0],_section(d,title,[best[1]])))
    if not picks:
        return []
    # Rerank the shortlist using Studio's native byte overlap and centrality.
    data=fold(analysis["query"])[:180]+"\n"+"\n".join(fold(item["points"][0])[:450] for _,item in picks)
    ranks=getattr(policy,"studio",portable)(1,data)
    bonus={i:min(1,score/1000) for i,score in zip(ranks[::3],ranks[1::3])}
    ordered=sorted(enumerate(picks),key=lambda pair:-(pair[1][0]+bonus.get(pair[0],0)))
    out=[]
    for _,(score,item) in ordered:
        if any(a["host"]==item["host"] and a["title"]==item["title"] or
               fold(a["points"][0])==fold(item["points"][0]) for a in out):
            continue
        if score<ordered[0][1][0]*.7:
            continue
        out.append(item)
    return out[:1 if (relation or distance or author) else 3]


def brief(docs,analysis,trace,policy,lesson):
    if not trace.get("investigated") or lesson.get("conflicts"):
        return None
    if not docs:
        return {"sections":[],"type":"empty","note":""}
    pt=analysis["lang"]=="pt-BR"
    q=fold(analysis["query"])
    groups=_commercial(docs,q,pt)
    if not groups and pt:
        groups=_actions(docs,q)
    if groups:
        warning=""
        if _DEAL.search(q):
            missing=[s for s in trace.get("subjects",[]) if not any(
                     g["host"]=={"OpenAI":"help.openai.com","Anthropic":"support.claude.com"}.get(s) for g in groups)]
            warning=("Não encontrei confirmação suficiente para "+" e ".join(missing)+". " if missing else "")+(
                "As fontes explicam as condições gerais. Não consultei sua conta nem confirmei uma oferta ativa para você.")
        return {"sections":groups,"note":warning,"type":"summary"}
    if pt:
        extracts=_official_extracts(docs,q)
        if extracts:
            return {"sections":extracts,"type":"extract","note":""}
        abstract=_abstracts(docs,q)
        if abstract:
            return {"sections":abstract,"type":"abstract",
                    "note":"Consultei o resumo datado da API do IBGE. A notícia completa não abriu."}
    current = re.search(r"\b(?:hoje|atual|ultim[oa]s?|recentes?|noticias|latest|current|today)\b",q)
    if not current:
        definition=_definition(docs,analysis)
        if definition:
            return {"type":"extract","sections":definition,"note":""}
    if lesson.get("steps") and not lesson.get("weak") and not (_AUTHOR.search(q) or current or trace.get("subjects")):
        return None
    if not (current or any(d.get("abstract") for d in docs) or lesson.get("weak") or not lesson or _AUTHOR.search(q) or trace.get("subjects")
            or any(re.search(p,q) for p,_ in _TOPIC) or re.search(r"\b(?:versus|diferenca|comparar|compare|vs|mudou|novidades)\b",q)):
        return None
    groups=_ranked(docs,analysis,policy)
    if not groups:
        # A relevant entry point is useful when no passage answers the
        # question. Do not pass this suggestion off as a verified finding.
        hints=[]
        for d in docs:
            if d.get("abstract") or not _host(d) or d.get("engine")!="reference":
                continue
            title=(d.get("title") or "").split(" | ")[0]
            if not ((set(terms(q))-_FILLER) & set(terms(title))) or _NOISE.search(fold(title)):
                continue
            hints.append(_section(d,title,[],"reference"))
        if hints:
            return {"sections":hints[:2],"type":"reference","note":(
                "Encontrei documentação relacionada, mas sem um trecho que confirme a resposta. Posso buscar outras fontes." if pt
                else "This documentation may help, but it doesn't confirm the answer. I can try other sources.")}
        return {"sections":[],"type":"empty","note":""}
    note=("Estes trechos cobrem parte do pedido. Não encontrei um passo a passo completo." if pt else
          "These are partial findings. I could not verify a complete procedure.") if (
              analysis.get("intent")=="howto" and not re.search(r"como funciona|how does",q)) else ""
    if pt and any(s["host"]=="en.wikipedia.org" for s in groups):
        note=(note+" A referência em inglês está no idioma original.").strip()
    return {"sections":groups,"note":note,"type":"extract"}


def render(report):
    return "\n\n".join([f"{s['label']} [{n}]\n"+"\n".join(s["points"])
                         for n,s in enumerate(report["sections"],1)] +
                        ([report["note"]] if report.get("note") else []) +
                        [f"[{n}] {s['url']}" for n,s in enumerate(report["sections"],1)])
