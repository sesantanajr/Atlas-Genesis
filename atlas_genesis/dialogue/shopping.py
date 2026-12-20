"""Conversation-scoped shopping. Only the host can fetch the agreed catalogue."""
from __future__ import annotations

import re
import time

from ..knowledge import analyze
from ..reasoning.studio import portable
from .text import fold

_FAMILIES = {
    "tv": r"tvs?|televis(?:ao|oes|or|ores)|smart ?tvs?",
    "monitor": r"monitor(?:es)?",
    "notebook": r"notebooks?|laptops?",
    "smartphone": r"smartphones?|celular(?:es)?|iphones?|galaxy (?=[as]\d)|redmi (?=\d)",
    "tablet": r"tablets?",
    "ssd": r"ssds?",
    "headset": r"headsets?",
    "teclado": r"teclados?",
    "mouse": r"mouses?",
}
_SHOP = re.compile(r"\b(?:cust[oa]s?|beneficio|barat\w+|compr(?:a|ar|e)|recomend\w+|indic[ae]\w*|sugir\w*|sugest\w+|"
                   r"escolh\w+|melhor\w*|pesquis\w*|compar\w*|quero|procur\w*|busc\w*|busqu\w+|ofertas?|"
                   r"precos?|valor(?:es)?|encontr\w+|opcoes|ate|reais|promocoes|mais em conta)\b|r\$")
_TECH = r"\b(8k|4k|uhd|qled|oled|mini led|full hd|1440p|1080p|ips|amoled|wifi|wi-fi|(?:60|75|90|100|120|144|165|180|240) ?hz|(?:[1-9]\d{0,3}) ?(?:gb|tb))\b"
_INCH = re.compile(r'(?<![\d,.])(\d{1,3})\s*(?:pol(?:egadas?)?\b|["″]|inch(?:es)?\b)')
_BUDGET = re.compile(r"(?:\b(?:ate|orcamento (?:de |e de )?|no maximo|limite de|por menos de|abaixo de)\s*(?:r\$\s*)?|r\$\s*)"
                     r"(\d{1,3}(?:\.\d{3})+|\d{1,6})(?:,(\d\d?))?(?![\d.,]\d)\s*(mil\b|k\b)?")
_BRAND = re.compile(r"\b(samsung|lg|tcl|philips|philco|aoc|hisense|aiwa|toshiba|sony|haier|asus|lenovo|dell|"
                    r"acer|apple|iphone|motorola|xiaomi|logitech|kingston|sandisk|positivo|razer|hyperx|jbl)\b")
_ACCESSORY = re.compile(r"\b(?:capas?|suportes?|cabos?|controle[s]? remoto[s]?|peliculas?|adaptadores?|"
                        r"placas?|consert\w*|repar\w*|defeito|erros?|configur\w+|instal\w+|problema|nao liga|"
                        r"como (?!escolher|comprar)|o que e|historia|tutoria\w+|pecas para)\b")
_RECENT = re.compile(r"^(?:e |mas |agora |entao |ok |por favor |quero |prefiro |so |apenas |de |qualquer marca|"
                     r"das |dos |para |pra |ate |no maximo |tem |pode ser |ou |com |sem |uma |r\$|\d)")
_RERUN = re.compile(r"(?:pesquise|procure|busque|consulte|atualize)(?: (?:os )?(?:precos|ofertas|a pesquisa))?"
                    r"(?: novamente| de novo| outra vez)?")
_LOCAL = re.compile(r"^(?:e )?(?:qual (?:delas |deles |voce |dessas |desses )?(?:e |tem )?(?:vale |compensa|"
                    r"recomenda|compraria|escolheria|voce compraria|mais |melhor|[ao] mais|[ao] melhor|a diferenca)|"
                    r"(?:compare|compara|mostre) (?:(?:as|os) )?(?:duas|dois|tres|primeir|opcoes|mais barat)|"
                    r"so (?:as|os) mais |a mais barata|o mais barato|quanto sobra|vale a pena|por que essa|por que esse)")
_USE = re.compile(r"\b(?:para |pra |uso (?:em |com )?|prefiro |quero )(?:assistir (?:a )?|ver )?"
                  r"(jogos|jogar|games|ps5|xbox|filmes|cinema|series|streaming)\b")


def money(cents):
    return "R$ " + f"{cents//100:,}".replace(",", ".") + f",{cents%100:02d}"


def totals(conv, amounts):
    source = "\n".join(f"{price},{count},{shipping}" for price, count, shipping in amounts)
    try:
        data = getattr(conv.brain.policy, "studio", portable)(4, source)
    except ValueError:
        # Older installations may have the first three operations only.
        data = portable(4, source)
    return list(zip(data[::3], data[1::3], data[2::3]))


_UNITS = {w:i for i,w in enumerate("zero um dois tres quatro cinco seis sete oito nove dez onze doze treze "
                                  "quatorze quinze dezesseis dezessete dezoito dezenove".split())}
_UNITS.update(uma=1,duas=2,catorze=14)
_TENS = {w:i*10 for i,w in enumerate("vinte trinta quarenta cinquenta sessenta setenta oitenta noventa".split(),2)}
_SPELLED = re.compile(r"\b(?:("+"|".join(_TENS)+r")(?: e (um|uma|dois|duas|tres|quatro|cinco|seis|sete|oito|nove))?"
                      r"|("+"|".join(_UNITS)+r"))(?= (?:polegadas?|pol|mil|reais|gb|tb|hz)\b)")


def _measurements(s):
    # Only interpret numbers directly preceding a recognised measurement.
    def number(m):
        return str(_UNITS[m[3]] if m[3] else _TENS[m[1]] + _UNITS.get(m[2],0))
    s = _SPELLED.sub(number,s)
    s = re.sub(r"\b(ate|no maximo|limite de|orcamento de|menos de) mil\b",r"\1 1000",s)
    return re.sub(r"(?<!\d )\bmil reais\b", "1000 reais", s)


def _size(s, family, previous):
    if family not in ("tv", "monitor"):
        return None
    m = _INCH.search(s) or re.search(r"\b(?:tvs?|monitor(?:es)?|uma? de|ou de|e de|de|para)\s+(\d{2,3})(?!\d|[.,]\d)\b(?!\s*(?:reais|hz|mil|gb|tb))", s)
    if not m and previous:
        m = re.fullmatch(r"(?:e )?(\d{2,3})", s)
    if m and 12 <= int(m[1]) <= 120:
        return int(m[1])
    return None


def _cap(s):
    match = _BUDGET.search(s) or re.search(r"\b(\d{3,6})(?:,(\d\d?))?\s*(mil)?\s*reais\b", s)
    if match and not re.match(r"\s*(?:polegadas|pol\b|hz|gb|tb|\")", s[match.end():]):
        # "TV de até 4K" commonly describes resolution, not money.
        if match[3] == "k" and match[1] in ("4", "8") and "r$" not in match[0]:
            return None
        amount = (int(match[1].replace(".", ""))*100 + int((match[2] or "").ljust(2,"0")))
        return amount * (1000 if match[3] else 1)
    return None


def _attr(text):
    return {t.replace(" ", "").replace("-", "").replace("uhd", "4k") for t in re.findall(_TECH, text)}


def _criteria(s, prior):
    family = next((k for k, pat in _FAMILIES.items() if re.search(r"\b(?:"+pat+r")\b", s)), None)
    if not family and not prior:
        return None
    if family and not prior and re.search(r"^(?:explique|fale sobre|para que|quando|quem|por que|onde fica|"
                                          r"meu |minha |a minha |o meu |o que |qual a diferenca)",s):
        return None
    if family and not (_SHOP.search(s) or _INCH.search(s) or _attr(s) or (prior and _RECENT.search(s))):
        return None
    if not family and not (_RECENT.search(s) or _BRAND.fullmatch(s) or _RERUN.fullmatch(s) or
                            _LOCAL.search(s) or _USE.search(s) or _attr(s) or _INCH.search(s)):
        return None
    if prior and (not family or (family == prior["family"] and _RECENT.search(s))):
        spec = dict(prior)
    else:
        spec = dict(family=family, specs=[], brands=[], inches=None, limit=None)
    size, budget, brands, attrs = _size(s, spec["family"], bool(prior)), _cap(s), _BRAND.findall(s), _attr(s)
    purpose = _USE.search(s) if spec["family"] in ("tv","monitor") else None
    if not family and not (size or budget or attrs or brands or _RERUN.fullmatch(s) or _LOCAL.search(s) or purpose
                           or re.search(r"sem (?:limite|teto|filtro)|qualquer marca", s)):
        return None
    if purpose:
        spec["use"] = "games" if purpose[1] in ("jogos","jogar","games","ps5","xbox") else "movies"
    if size:
        spec["inches"] = size
    if budget:
        spec["limit"] = budget
    if "sem limite" in s or "sem teto" in s or "sem filtro" in s:
        spec["limit"] = None
    if brands or "qualquer marca" in s or "sem filtro" in s:
        spec["brands"] = sorted(set(brands))[:4]
    model = re.search(r"\b(iphone|galaxy|redmi|moto)\s+([a-z]?\d{1,3})(?:\s+(pro max|pro|plus|ultra|mini))?\b",s)
    if model:
        spec["model"] = model[0]
    elif brands or "qualquer marca" in s or "sem filtro" in s:
        spec.pop("model",None)
    if attrs:
        current = set(spec["specs"])
        for group in ({"4k","8k","fullhd","1080p","1440p"}, {"qled","oled","miniled","ips","amoled"}):
            if attrs & group:
                current -= group
        for suffix in ("hz", "gb", "tb"):
            if any(a.endswith(suffix) for a in attrs):
                current = {a for a in current if not a.endswith(suffix)}
        spec["specs"] = sorted(current | attrs)[:6]
    words = [spec["family"]]
    if spec.get("model"):
        words = spec["model"].split()
    if spec["inches"]:
        words.append(str(spec["inches"]))
    words += spec["specs"]
    spec["slug"] = "-".join(words)
    spec["label"] = " ".join([spec.get("model","TV" if words[0]=="tv" else words[0].capitalize())] +
                             ([f'{spec["inches"]}″'] if spec["inches"] else []) +
                             [t.upper() for t in spec["specs"]])
    return spec


def _match(row, spec):
    name = fold(row["title"])
    if not re.search(r"\b(?:"+_FAMILIES[spec["family"]]+r")\b", name):
        return False
    if re.search(r"^(?:kit |capa |suporte |controle |cabo |placa |pelicula |base |fonte |adaptador |"
                 r"carregador |tela para |bolsa |bateria )|\b(?:usado|recondicionad[oa]|open box)\b", name):
        return False
    if spec["inches"]:
        inches = _INCH.search(name)
        if inches:
            if int(inches[1]) != spec["inches"]:
                return False
        elif not re.search(r"\b"+str(spec["inches"])+r"\b(?!\s*(?:hz|w\b|gb|kg))",name):
            return False
    if not set(spec["specs"]).issubset(_attr(name)):
        return False
    if spec.get("model") and not re.search(r"\b"+re.escape(spec["model"])+r"\b",name):
        return False
    return not spec["brands"] or bool(set(spec["brands"]) & set(_BRAND.findall(name)))


def _label(spec):
    result = spec["label"]
    if spec["brands"] and not spec.get("model"):
        result += " · " + " ou ".join(t.upper() for t in spec["brands"])
    if spec["limit"]:
        result += " · até " + money(spec["limit"])
    return result


def _tip(family):
    return {"tv": "Para filmes, compare contraste e brilho. Para jogos, confira a frequência nativa e as portas HDMI.",
            "monitor": "Compare o tipo de painel, a resolução e a frequência nativa.",
            "notebook": "Compare a geração do processador, a memória e a possibilidade de expansão.",
            "smartphone": "Confira armazenamento, autonomia e prazo de atualizações."}.get(
                family, "Confira compatibilidade, garantia e custo do frete.")


def _features(row):
    name = fold(row["title"]).replace("wi fi","wi-fi").replace("wifi","wi-fi")
    return [key for key in ("OLED", "Mini LED", "QLED", "120 Hz", "144 Hz", "165 Hz", "240 Hz", "VRR",
                            "Dolby Vision", "Google TV", "Roku TV", "HDR10", "IPS", "Wi-Fi", "Bluetooth", "AMOLED")
            if re.search(r"\b"+key.lower().replace(" ",r"\s*")+r"\b",name)]


def _preference(use, shown):
    games = use == "games"
    features = ({"120 Hz","144 Hz","165 Hz","240 Hz","VRR"} if games else
                {"OLED","Mini LED","Dolby Vision","HDR10"})
    lead = "Para jogos" if games else "Para filmes e séries"
    check = ("Confirme a frequência nativa, o atraso de entrada e as conexões do seu aparelho."
             if games else "Confira contraste, brilho e quais formatos de HDR a tela reproduz.")
    for i, row in enumerate(shown,1):
        evidence = [item for item in row["features"] if item in features]
        if evidence:
            extra = row["cents"]-shown[0]["cents"]
            cost = f" Custa {money(extra)} a mais que a primeira." if extra else " Está no menor preço da lista."
            return f"{lead}, eu verificaria a opção {i} primeiro. O anúncio cita {' e '.join(evidence)}."+cost, check
    return f"{lead}, os títulos dos anúncios não trazem dados suficientes para indicar uma opção com segurança.", check


def _render(conv, spec, rows, stamp, subset=False):
    matches = [r for r in rows if _match(r, spec)]
    if matches:
        order = totals(conv, [(item["cents"], 1, 0) for item in matches])
        matches = [matches[idx] for idx, _, _ in order]
    valid = [r for r in matches if not spec["limit"] or r["cents"] <= spec["limit"]]
    if not valid:
        if matches:
            diff = matches[0]["cents"] - spec["limit"]
            note = (f"Nenhuma oferta de {_label(spec)} ficou dentro do orçamento. A mais barata que encontrei "
                    f"custa {money(matches[0]['cents'])}, {money(diff)} acima do limite.")
        else:
            note = f"Nenhum anúncio trouxe todos os dados para confirmar {_label(spec)}."
        return conv._reply("shopping","KaBuM!",.5,note+" "+_tip(spec["family"]),
                           suggestions=["Atualize os preços", "Sem limite de preço"] if spec["limit"] else
                           ["Atualize os preços", "Qualquer marca"])
    shown = valid[:2 if subset else 5]
    shown = [dict(row,features=_features(row)) for row in shown]
    cheapest = shown[0]
    first = f"Para {_label(spec)}, o menor preço que encontrei foi {money(cheapest['cents'])}."
    if len(shown) > 1:
        diff = shown[1]["cents"]-cheapest["cents"]
        first += (f" São {money(diff)} a menos que a segunda opção." if diff else " As duas primeiras opções empataram.")
    if spec["limit"]:
        first += f" Sobram {money(spec['limit']-cheapest['cents'])} do orçamento antes do frete."
    pick = ""
    for pos, row in enumerate(shown[1:],2):
        extras = [f for f in row["features"] if f not in cheapest["features"]]
        diff = row["cents"] - cheapest["cents"]
        if extras and diff * 100 <= cheapest["cents"] * 15:
            trade = f"por mais {money(diff)}" if diff else "pelo mesmo preço"
            pick = (f"Eu começaria pela opção 1 para economizar. A opção {pos} anuncia "
                    f"{' e '.join(extras[:2])} {trade}. Confira se a primeira também oferece esses recursos.")
            break
    note = "Comparei os preços anunciados na KaBuM! em "+stamp+". Confirme estoque, forma de pagamento e frete na loja."
    caution = _tip(spec["family"])+" O menor preço, por si só, não garante o melhor custo-benefício."
    if spec.get("use"):
        pick, caution = _preference(spec["use"],shown)
    lines = [f"{i}. {r['title']} — {money(r['cents'])}\n{r['url']}" for i,r in enumerate(shown,1)]
    return conv._reply("shopping","KaBuM!",.9,"\n\n".join(filter(None,[first,*lines,pick,caution,note])),
                       comparison=dict(heading=_label(spec),intro=first,items=shown,note=note,tip=caution,pick=pick),
                       suggestions=(["Compare as duas primeiras"] if len(shown)>2 else [])+
                       ([("E para filmes?" if spec.get("use")=="games" else "E para jogos?")]
                        if spec["family"] in ("tv","monitor") else [])+["Atualize os preços"])


def result(conv, rows, request, trace):
    spec = request["shopping"]
    if not rows:
        reason = ("Não consegui acessar o catálogo da KaBuM! agora." if trace.get("catalogue")=="unavailable" else
                  "Não encontrei anúncios com nome, preço em reais e link verificáveis na KaBuM!.")
        return conv._reply("shopping","KaBuM!",.3,reason+" "+_tip(spec["family"])+
                           " Se você tiver os preços, cole uma opção por linha para eu comparar.",
                           suggestions=["Atualize os preços"])
    stamp = time.strftime("%d/%m/%Y às %H:%M", time.localtime(conv.clock()))
    if not conv._delivery.get("delayed"):
        cache = getattr(conv.atlas, "_offer_cache", {})
        cache.pop(conv.thread, None)
        if len(cache) >= 10:
            cache.pop(next(iter(cache)))
        cache[conv.thread] = {"rows":rows[:30],"slug":spec["slug"],"stamp":stamp,"at":conv.clock()}
        conv.atlas._offer_cache = cache
    return _render(conv,spec,rows[:30],stamp)


def handle(conv,text,lang):
    if lang != "pt-BR" or len(text)>500 or any(x in text for x in ("\n",":","[","{","@","|")):
        return None
    s = _measurements(re.sub(r"^(?:ola|oi|atlas|por favor)[ ,!]+", "", fold(text).strip(" ?!.")))
    if _ACCESSORY.search(s) or re.search(r"\b(?:offline|em portugal|em euros|nos eua|na argentina|dolares|"
                                        r"nao quero|nao compre|nao me recomende|sem comprar|"
                                        r"minha senha|anote|lembre|salve|esqueca|abra|desligue|ligue|meta)\b",s):
        return None
    prior = conv.state.get("shop") if conv.state.get("turn",0)-conv.state.get("shop_turn",-20) <= 4 else None
    # A continuation must contain an actual filter or a comparison request.
    if prior and not re.search(r"\b(?:tv|monitor|notebook|tablet|celular|teclado|mouse|ssd|headset)\w*\b",s):
        if re.search(r"\b(?:sobre|como|quanto e|quem|pesquise (?!de novo|novamente)|outro assunto)\b",s):
            return None
    spec = _criteria(s,prior)
    if not spec:
        return None
    if re.search(r"\b(?:sem|exceto|menos(?! de )|nao quero) (?!limite|filtro|teto)",s) and (_BRAND.search(s) or _attr(s)):
        return conv._reply("clarify","local",1.,"Quais marcas e características você quer incluir na comparação?")
    if len({int(n) for n in _INCH.findall(s)})>1:
        return conv._reply("clarify","local",1.,"Posso comparar um tamanho por vez. Por qual deles quer começar?")
    conv.state.update(shop=spec,shop_turn=conv.state["turn"])
    cache=getattr(conv.atlas, "_offer_cache", {}).get(conv.thread, {})
    if (prior and cache.get("slug")==spec["slug"] and 0<=conv.clock()-cache["at"]<900
            and not _RERUN.fullmatch(s) and not re.search(r"\b(?:pesquis|atualiz|busqu|procur)",s)):
        return _render(conv,spec,cache["rows"],cache["stamp"],"primeir" in s or "duas" in s)
    if conv.internet=="deny":
        return conv._reply("shopping","local",1.,f"Entendi que você procura {_label(spec)}. A internet está desligada, "
                          "então não consigo conferir ofertas agora. "+_tip(spec["family"])+
                          " Você pode colar os preços aqui ou ativar a pesquisa em Conhecimento → Internet.")
    analysis=analyze(spec["slug"].replace("-"," "),lang)
    action=conv._research_action(analysis,lang,fresh=True,reason="catalogue")
    action.update(shopping=spec,routes=[],query=spec["slug"].replace("-"," "))
    intro=f"Posso comparar ofertas de {_label(spec)} e mostrar os preços e os links da loja."
    if not spec["limit"]:
        intro+=" Se tiver um orçamento, pode me dizer o limite agora ou depois da busca."
    return conv._reply("research","comparação de preços",.95,intro,actions=[action])
