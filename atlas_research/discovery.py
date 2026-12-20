"""Bounded public discovery. No model, subscription, login or page execution."""
from __future__ import annotations

import re
from urllib.parse import urlsplit

from atlas_genesis.knowledge.textproc import content_words, fold, terms
from .engines import SearchResult
from .extract import extract_html
from .net import Blocked, FetchError

# Only a taxonomy term is passed to a vendor. Never include the other
# vendor, a personal question, an organisation name, or a conversation.
_CENTRES = (
    (r"\b(?:chat ?gpt|openai|codex)\b","OpenAI","help.openai.com","pt-br"),
    (r"\b(?:claude|anthropic)\b","Anthropic","support.claude.com","pt"),
)
_TOPICS = (
    (r"descont|promoc|cupom|cupons|economiz|mais barato|discount|coupon|promotion","desconto","discount"),
    (r"reembolso|refund","reembolso","refund"),
    (r"cancel","cancelar assinatura","cancel subscription"),
    (r"privacidade|privacy|dados pessoais","privacidade","privacy"),
    (r"memoria|memory|lembrar","memória","memory"),
    (r"compartilh|share","compartilhar","share"),
    (r"limites?|uso de mensagens|usage","limites de uso","usage limits"),
    (r"plano|preco|custa|assinatura|mensalidade|pricing|subscription|plans?","planos","plans"),
    (r"pagamento|cobranca|billing|payment","pagamento","payment"),
    (r"pesquis|navegar|search","pesquisa","search"),
    (r"arquivos?|anexos?|uploads?|files?","arquivos","files"),
    (r"export","exportar dados","export data"),
    (r"contas?|login|acesso|account","conta","account"),
)
# These are starting points, never a database of answers. Content must
# be downloaded, attributed and checked each time, even on a repeat visit.
_GUIDES = (
    (r"\bbitlocker\b",r"ativar|habilitar|ligar|ativacao|enable|turn on","Microsoft",
     "https://support.microsoft.com/pt-br/windows/security/encryption/bitlocker-drive-encryption"),
    (r"\benem\b",r"cronograma|calendario|data|inscri|prova|horario","Inep",
     "https://www.gov.br/inep/pt-br/areas-de-atuacao/avaliacao-e-exames-educacionais/enem"),
    (r"\b(?:energia|conta de luz)\b",r"economizar|poupar|reduzir (?:o )?consumo","Inmetro",
     "https://www.gov.br/inmetro/pt-br/centrais-de-conteudo/noticias/2026/"
     "dia-mundial-da-eficiencia-energetica-inmetro-da-dicas-para-reduzir-o-consumo-e-economizar-na-conta-de-luz/"),
    (r"\bpassaport\w*\b",r"\b(?:brasil\w*|renovar|pedir|fazer|emitir|tirar|solicitar|obter|documentos?)\b",
     "Serviços do Brasil","https://www.gov.br/pt-br/servicos/obter-passaporte-comum-para-brasileiro"),
    (r"\bpython\b",r"instal|baixar|download|versao mais recente|latest",
     "Python","https://www.python.org/downloads/"),
    (r"\brust\b",r"instal|baixar|download|rustup",
     "Rust","https://rust-lang.org/tools/install/"),
    (r"\b(?:git|github)\b",r"\b(?:clonar|clone)\b",
     "GitHub","https://docs.github.com/pt/repositories/creating-and-managing-repositories/cloning-a-repository"),
    (r"\b(?:github|git)\b",r"\b(?:criar|crio|cria|create)\b.*\brepositori",
     "GitHub","https://docs.github.com/pt/repositories/creating-and-managing-repositories/creating-a-new-repository"),
)
PUBLIC_ENGINES = ("mwmbl","crossref","ibge")
_INDEX = {
    "desconto":("10492689-chatgpt-plus-promotions-and-referrals","8325606-what-is-the-pro-plan"),
    "cancelar assinatura":("7232927-canceling-your-chatgpt-subscription","8325617-cancel-your-pro-max-or-ultra-subscription"),
    "planos":("6950777-what-is-chatgpt-plus","8325606-what-is-the-pro-plan"),
    "pagamento":("10421635-multicurrency-billing","8325618-paid-plan-billing-faqs"),
}
SCIENCE = re.compile(r"\b(?:artigos?|pesquisas? cientificas?|estudos?|evidencias?|ciencia|impactos?|efeitos?|"
                     r"research papers?|studies|evidence|scientific|literatura|academi\w+|meta-analise)\b")
STATISTICS = re.compile(r"\b(?:ibge|pib|ipca|inflacao|desemprego|censo|populacao|economia|renda|estatisticas?)\b")


def subjects(query):
    key = fold(query)
    topic = next((entry for entry in _TOPICS if re.search(entry[0],key)), None)
    if not topic:
        return []
    return [(name,host,locale,topic[1],topic[2]) for pattern,name,host,locale in _CENTRES if re.search(pattern,key)]


def guides(query, lang):
    key = fold(query)
    links = [SearchResult(label,url,"","reference") for thing,need,label,url in _GUIDES
             if re.search(thing,key) and re.search(need,key)]
    if lang=="pt-BR":
        links = [r._replace(url=r.url.replace("rust-lang.org/tools/","rust-lang.org/pt-BR/tools/")) for r in links]
    version = re.search(r"\bpython (3\.(?:[6-9]|1[0-9]))\b",key)
    if version and re.search(r"novo|novidade|mudanc|mudou|what.s new",key):
        loc = "pt-br/" if lang=="pt-BR" else ""
        links.insert(0,SearchResult("Python "+version[1],
                 f"https://docs.python.org/{loc}3/whatsnew/{version[1]}.html","","reference"))
    return links


def centre(fetcher, subject, query, lang):
    name,host,locale,pt_label,en_label = subject
    lang_prefix = locale if lang=="pt-BR" else "en"
    base = f"https://{host}/{lang_prefix}/"
    label = pt_label if lang=="pt-BR" else en_label
    choices = []
    if pt_label in _INDEX and not re.search(r"\b(?:enterprise|team|business|codex|api|nonprofit|sem fins lucrativos|"
                                             r"estudantes?|alun[oa]s?|students?|professores?|professor|equipes?|empresas?)\b",fold(query)):
        # Evergreen information on eligibility, not individual campaigns.
        slug = _INDEX[pt_label][int(name=="Anthropic")]
        choices.append((12,SearchResult(name,base+"articles/"+slug,"","reference")))
        if pt_label=="desconto":
            return [choices[0][1]]
    try:
        response = fetcher.get(base,params={"q":label},check_robots=True)
        if urlsplit(response.url).hostname!=host:
            return [r for _,r in choices]
        links = extract_html(response.text(),response.url)["links"]
    except (Blocked, FetchError, OSError, ValueError, KeyError, TypeError):
        if choices:
            return [r for _,r in choices]
        raise
    want = set(terms(query)) | set(terms(label))
    for i,link in enumerate(links[:36]):
        url = link["url"].split("?")[0].split("#")[0]
        if not url.startswith(base+"articles/") or not re.match(r"^\d+-",url.split("/")[-1]):
            continue
        title = link["text"][:120]
        score = len(want & set(terms(title))) + 1/(i+1)
        if pt_label=="desconto":
            if re.search("estudant|student|business|team|plugin|credito|parceir|go |max ",fold(title)) and not (
                    set(terms(query)) & set(terms(title)) - {"chatgpt","claud","descont"}):
                score -= 3
            if ("10492689-" in url or "8325606-" in url):
                continue
        if score>0:
            choices.append((score,SearchResult(title,url,"","reference")))
    return [r for _,r in sorted(choices,key=lambda p:-p[0])[:3]]


def _public_link(url):
    if not isinstance(url,str) or len(url)>800 or re.search(r"[\s\\<>]",url):
        return False
    try:
        u = urlsplit(url)
        return u.scheme in ("https","http") and bool(u.hostname) and not u.username and not u.password
    except ValueError:
        return False


def _items(data,key):
    if not isinstance(data,dict) or not isinstance(data.get(key),list):
        return []
    return [r for r in data[key][:15] if isinstance(r,dict)]


def mwmbl(fetcher,query,lang):
    response = fetcher.get("https://api.mwmbl.org/api/v2/search/",params={"q":query[:200]},
                           accept="application/json",check_robots=True)
    return [SearchResult(str(r.get("title") or "")[:220],r["url"],str(r.get("content") or "")[:280],"mwmbl")
            for r in _items(response.json(),"results") if _public_link(r.get("url"))][:8]


def crossref(fetcher,query,lang):
    response = fetcher.get("https://api.crossref.org/works",params={"query.bibliographic":query[:180],
                           "rows":6,"select":"title,URL,DOI"},accept="application/json",check_robots=True)
    data = response.json()
    results = []
    for r in _items(data.get("message") if isinstance(data,dict) else None,"items"):
        if not isinstance(r.get("title"),list) or not r["title"]:
            continue
        url = r.get("URL","")
        if _public_link(url) and url.startswith("https://doi.org/10."):
            results.append(SearchResult(str(r["title"][0])[:220],url,"","crossref"))
    return results


def ibge(fetcher,query,lang):
    key = STATISTICS.search(fold(query))
    subject = key[0] if key and key[0] != "ibge" else query[:100]
    response = fetcher.get("https://servicodados.ibge.gov.br/api/v3/noticias/",
                           params={"busca":subject,"qtd":6},accept="application/json",check_robots=True)
    return [SearchResult(str(r.get("titulo") or "")[:220],r["link"].replace("http://","https://",1),
                         str(r.get("data_publicacao") or "")[:10]+" · "+str(r.get("introducao") or "")[:500],"ibge")
            for r in _items(response.json(),"items") if _public_link(r.get("link")) and
            (urlsplit(r["link"]).hostname or "").endswith(".ibge.gov.br")]


def international(query):
    """Only reuse short, public technology names that work in both languages."""
    key = fold(query)
    matched = re.search(r"\b(?:wi-?fi|bluetooth|usb|hdmi|http|ipv[46]?|thunderbolt|pcie)\s*\d+(?:\.\d+)?\b",key)
    if matched:
        return matched[0].replace("wifi","wi-fi")
    topic = re.search(r"\b(ssd|hdd|ram|cpu|gpu|dns|tcp/ip|vpn|sql|html|css|javascript|typescript|docker|kubernetes)\b",key)
    if topic:
        return topic[0]+(" failure" if re.search("defeito|sintoma|problema|falha",key) else "")
    return ""


def alternatives(query,keywords,lang):
    """Reduce a failed question to its subject, then split true comparisons."""
    key = fold(query)
    reduced = re.sub(r"\b(?:atualizad[ao]s?|principais|melhores|ultimas|ultimos|hoje|pesquisa|pesquisar|"
                     r"explicar|informacoes|funciona|detalhes|completo|fontes|recentes|noticias|artigos|"
                     r"estudos|cientificos|please|explain|research|current|latest)\b"," ",fold(keywords))
    reduced = " ".join(reduced.split()[:9])
    parts = re.split(r"\s+(?:versus|vs\.?|e|ou|and|or)\s+",key)
    variants = []
    specific = re.match(r"^(?:quem|who) (pintou|escreveu|compos|dirigiu|painted|wrote) (?:[ao] |the )?(.+)",key)
    if specific:
        label = {"pintou":"pintura","escreveu":"livro","compos":"musica","dirigiu":"filme",
                 "painted":"painting","wrote":"book"}[specific[1]]
        variants.append(specific[2].strip("?.!") + " " + label)
    plant = re.search(r"\b(?:cultivar|plantar) (?:[ao] )?(.+?)(?: em | no | na |$)",key)
    if plant:
        variants.append(plant[1].strip("?.!")+" cultivo")
    if len(parts)==2 and (re.search(r"\b(?:diferenc\w*|compar\w*|versus|vs|entre|between|better|melhor)\b",key)
                          or len(subjects(query))>1):
        first = []
        for part in parts:
            part = re.sub(r"\b(?:diferenca|diferencas|compare|comparar|entre|versus|between|difference|melhor)\b","",part)
            words = [w for w in content_words(part) if len(w)>1]
            if len(words)==1 and len(first)==2 and not subjects(query):
                variants.append(first[0]+" "+words[0])
            first = words
            if words:
                variants.append(" ".join(words[-4:]))
    if reduced:
        variants.append(reduced)
        words = reduced.split()
        if len(words)>=3:
            variants.append(" ".join(words[:2]))
            variants.append(" ".join(words[-2:]))
    return list(dict.fromkeys(v for v in variants if len(v)>=3 and fold(v)!=key))[:4]
