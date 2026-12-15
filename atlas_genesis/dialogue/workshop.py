"""Plan bounded user deliverables separately from general information retrieval."""
from __future__ import annotations

import re

from ..knowledge import analyze, library
from ..knowledge.textproc import fold, sentences
from . import offline, recipes


# Each check has a fixed address and observable terms. Downloaded bytes are never
# interpreted as instructions. A study page may include escaped prose and citations.
_MS = "https://learn.microsoft.com/en-us/"
CHECKS = {
    "intune": (
        (_MS + "intune/device-management/tools/deploy-remediations",
         "Intune · Remediations", ("exit 1", "utf-8"), "exit 1 · UTF-8"),
        (_MS + "powershell/module/dism/repair-windowsimage?view=windowsserver2025-ps",
         "DISM · Repair-WindowsImage", ("-checkhealth", "-restorehealth", "-norestart"),
         "-CheckHealth · -RestoreHealth · -NoRestart"),
    ),
    "inventory": ((_MS + "powershell/module/cimcmdlets/get-ciminstance",
                   "PowerShell · Get-CimInstance", ("get-ciminstance", "-classname"), "Get-CimInstance · -ClassName"),),
    "html": (("https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Flexible_box_layout/Basic_concepts",
              "MDN · Flexbox", ("flex-wrap", "flex"), "flex · flex-wrap"),),
    "csv": (("https://docs.python.org/3/library/csv.html", "Python · csv",
             ("dictreader", "dictwriter"), "DictReader · DictWriter"),
            ("https://docs.python.org/3/library/json.html", "Python · json",
             ("json.load", "json.dump"), "json.load · json.dump")),
    "python": (("https://docs.python.org/3/library/collections.html", "Python · Counter",
                ("counter", "most_common"), "Counter · most_common"),),
    "js": (("https://nodejs.org/api/fs.html", "Node.js · fs",
            ("readfilesync", "encoding"), "readFileSync · encoding"),),
}

_CREATE = re.compile(
    r"\b(?:cri[ea](?:r)?|monte|montar|ger[ea]r?|escrev[ae]|desenvolv[ae]|elabore|faca|faz|prepare|construa|"
    r"programe|quero|preciso|gostaria|me de|forneca|create|generate|write|build|design|make|prepare|i need|i want)\b")
_STUDY = re.compile(
    r"\b(?P<form>plano de estudos?|roteiro de estudos?|material de estudos?|guia de estudos?|"
    r"resumo|resuma|flashcards?|cartoes de estudo|aula|quero estudar|me ajude a estudar|"
    r"study plan|study guide|summari[sz]e|summary|lesson)\b")
_EDIT = re.compile(r"^(?:agora |now |e |and )?(?:mud[ea]|troc[ae]|adicione|inclua|deixe|use|"
                   r"remova|altere|retire|acrescente|quero|change|switch|make it|add|include|remove|sem |com |with )\b")
_RESEARCH = re.compile(r"^(?:pesquis[ae]|procure|busque|research|search)\b")
_STOP = re.compile(r"\b(?:nao (?:crie|faca|gere|escreva)|do not (?:create|write|build)|"
                   r"execute|executar|rode|run this|implante|publique|deploy now)\b")
_DAYS = re.compile(r"\b(?:em |para |por |de |in |for )?(\d{1,3})[ -]*(?:dias?|days?)\b")


def _one(pt, br, en):
    return br if pt else en


def _clarify(c, pt, br, en, choices=()):
    return c._reply("clarify", _one(pt, "escopo", "scope"), .5,
                    _one(pt, br, en), suggestions=list(choices))


def _html_plan(text, key, pt, previous=None, style=None):
    plan = dict(previous or {"kind": "html", "title": recipes.page_title(text, pt),
                             "dark": False, "color": "blue", "form": False,
                             "contact": False, "portfolio": False})
    if not previous and style:
        plan.update(style)
    if previous and re.search(r"\b(?:titulo|title|nome|name)\b", key):
        plan["title"] = recipes.page_title(text, pt)
    for color, pat in (("green", "verde|green"), ("violet", "rox[oa]|lilas|violet|purple"),
                       ("blue", "azul|blue"), ("red", "vermelh[oa]|red")):
        if re.search(r"\b(?:" + pat + r")\b", key):
            plan["color"] = color
    if re.search(r"\b(escuro|escura|dark|preto|night|noturno)\b", key):
        plan["dark"] = True
    if re.search(r"\b(claro|clara|light)\b", key):
        plan["dark"] = False
    for prop, pat in (("form", "formulario|form"), ("contact", "contato|contact"),
                      ("portfolio", "portfolio")):
        if re.search(r"\b(?:" + pat + r")\b", key):
            plan[prop] = not re.search(r"\b(?:sem|retire|remova|remove|without) (?:o |the )?(?:" + pat + r")\b", key)
    return plan


def _study_plan(key, match, previous):
    days = _DAYS.search(key)
    tail = key[match.end():] if match else ""
    tail = _DAYS.sub(" ", tail)
    tail = re.sub(r"\b(?:offline|online|na internet|na web|com fontes|por favor|please|para iniciantes)\b", "", tail)
    tail = re.sub(r"^(?:(?:de|em|do|da|dos|das|para|sobre|of|on|about|for|estudar)\b[\s:]*)+",
                  "", tail.strip(" :.-"))
    subject = " ".join(tail.split()).strip(" :.,!?-")
    if not subject or subject in ("isso", "isto", "esse tema", "o mesmo assunto", "it", "this"):
        subject = previous.get("subject", "")
    form = match["form"] if match else ""
    kind = ("cards" if ("cartoes" in form or "flash" in form) else
            "summary" if form.startswith(("resum", "summ")) else "schedule")
    return {"kind": "study", "subject": subject, "days": int(days[1]) if days else 3, "format": kind}


def _plan(c, text, key, pt):
    previous = c.state.get("draft") or {}
    edit = previous.get("kind") and _EDIT.match(key)
    study = _STUDY.search(key)
    create = _CREATE.search(key)
    if key.startswith(("quero dizer ", "i mean ", "quando eu disser ", "when i say ")):
        return None
    if _STOP.search(key) or key.startswith(("logica:", "logic:", "aprenda:", "teach:", "lembre que ")):
        return None
    if study and (create or study.start() < 12 or _RESEARCH.match(key)):
        return _study_plan(key, study, previous)
    if edit and previous["kind"] == "study" and _DAYS.search(key):
        return _study_plan(key, None, previous)
    if edit and previous["kind"] == "html" and re.search(
            r"\b(?:cor|color|tema|theme|fundo|titulo|title|formulario|form|contato|contact|"
            r"azul|verde|rox[oa]|vermelh[oa]|blue|red|green|purple|dark|escuro|claro|light)\b", key):
        return _html_plan(text, key, pt, previous)
    if edit and previous["kind"] == "intune" and re.search(r"\b(scanhealth|checkhealth|varredura completa|full scan)\b", key):
        return {"kind": "intune", "deep": "checkhealth" not in key}
    if not create:
        return None
    if re.search(r"\b(?:html5?|landing page|site|pagina web|website|web page|portfolio)\b", key):
        if re.search(r"\b(?:login|senha|password|checkout|pagamento|payment|backend|phishing)\b", key):
            return {"kind": "unsupported"}
        plan = _html_plan(text, key, pt, style=c.memory.get("workshop.style"))
        about = re.search(r"\b(?:sobre|about)\s+(.+)", key)
        if about and not plan["portfolio"]:
            topic = re.split(r"[,.!?;]|\s+(?:com|with|em html|na web|na internet|offline|online|using|usando|tema)\b",
                             about[1], maxsplit=1)[0].strip()
            if topic:
                plan.update(subject=topic, format="summary", days=1)
        return plan
    if not re.search(r"\b(?:scripts?|codigos?|programa|program|powershell|ps1|python|javascript|"
                     r"code|remediacao|remediation|node\.js|conversor|converter|funcao|function|sql)\b", key):
        return None
    if re.search(r"\bintune\b", key):
        if (re.search(r"\b(?:win(?:dows)?\s*11|dism)\b", key)
                and re.search(r"\b(?:manutencao|maintenance|dism|componentes|component store|"
                              r"reparo da imagem|integridade da imagem|image health)\b", key)
                and not re.search(r"\b(?:limp\w*|arquivos|registry|registro|cache|driver\w*|bitlocker|"
                                  r"apagar|delet\w*|clean\w*|update\w*|defender|reinic\w*|reboot|"
                                  r"instal\w*|temporar\w*|desativ\w*|remover|rede|wifi|python)\b", key)):
            return {"kind": "intune", "deep": bool(re.search(r"\b(?:scanhealth|varredura completa|full scan)\b", key))}
        return {"kind": "intune_scope"}
    if re.search(r"\b(?:inventario|inventory|espaco livre|free space|uso de disco)\b", key) and re.search(
            r"\b(?:windows|powershell|ps1)\b", key):
        return {"kind": "inventory", "csv": "csv" in key}
    if re.search(r"\bcsv\b", key) and re.search(r"\bjson\b", key) and not re.search(
            r"\b(?:powershell|javascript|node|java|rust|php)\b", key):
        return {"kind": "csv", "reverse": key.find("json") < key.find("csv"),
                "delimiter": ";" if "ponto e virgula" in key or "semicolon" in key else ",",
                "unique": bool(re.search(r"duplicad|duplicat|repetid|unique", key))}
    if re.search(r"\b(?:palavras|words|frequencia|word count)\b", key) and re.search(
            r"\b(?:python|javascript|node|node\.js)\b", key):
        return {"kind": "python" if "python" in key else "js"}
    return {"kind": "unsupported"}


def _build(plan, pt):
    kind = plan["kind"]
    if kind == "intune":
        body = _one(pt,
            "Windows 11 · Remediação no Intune\n"
            "Interpretei manutenção como verificar a integridade do repositório de componentes do Windows. "
            "O primeiro script detecta corrupção reparável e retorna 1. O segundo confere o estado antes de "
            "reparar com DISM e verifica o resultado. Código 0 indica ausência de reparo pendente ou máquina "
            "fora do escopo. Código 2 pede revisão manual e não aciona o reparo na detecção.\n"
            "Use o primeiro arquivo em Detecção e o segundo em Remediação, em contexto de sistema, com "
            "PowerShell de 64 bits. Revise a política de assinatura e teste em um grupo piloto. "
            "Não há exclusão de arquivos pessoais nem reinício automático. O reparo pode precisar do Windows Update.",
            "Windows 11 · Intune Remediations\n"
            "Scope: Windows component store health. Detection exits 1 only for a repairable image. "
            "Remediation checks again, runs DISM only when needed and verifies the result. Exit 0 means healthy "
            "or outside scope. Exit 2 requires manual review and does not trigger remediation during detection.\n"
            "Use the first file for detection and the second for remediation. Run in system context with "
            "64-bit PowerShell. Review signing policy and pilot first. No personal file cleanup or automatic "
            "restart. Repair may need Windows Update.")
        body += "\n" + (_one(pt, "ScanHealth faz uma varredura demorada. Confira o tempo de execução no piloto.",
                                  "ScanHealth can take several minutes. Check the runtime in the pilot.")
                        if plan["deep"] else
                        _one(pt, "CheckHealth só procura corrupção já sinalizada. Peça uma varredura completa para usar ScanHealth.",
                                 "CheckHealth checks existing flags only. Request a full scan to use ScanHealth."))
        return body, recipes.intune_files(plan["deep"])
    if kind == "html":
        text = _one(pt, "Preparei uma página responsiva em um arquivo HTML com CSS local. Abra index.html no navegador e edite os textos de exemplo.",
                    "A responsive page with local CSS is ready. Open index.html in your browser and edit the example copy.")
        if plan["form"]:
            text += _one(pt, " O formulário é visual e não envia dados.", " The form is a preview and sends no data.")
        return text, recipes.web_page(plan, pt)
    if kind == "csv":
        command = "python convert.py input.json output.csv" if plan["reverse"] else "python convert.py input.csv output.json"
        text = _one(pt, "Conversor Python 3 para tabelas planas em UTF-8. Use arquivos pequenos e confiáveis. A saída precisa ser um arquivo novo.",
                    "Python 3 converter for flat UTF-8 tables. Use small trusted files. The output file must be new.")
        if plan["unique"]:
            text += _one(pt, " Linhas idênticas são removidas.", " Duplicate rows are removed.")
        return text + "\n" + command, recipes.csv_tool(plan["reverse"], plan["delimiter"], plan["unique"])
    if kind == "inventory":
        extra = _one(pt, " O CSV é salvo como inventory.csv sem sobrescrever arquivos.",
                     " The script saves inventory.csv without overwriting existing files.") if plan["csv"] else ""
        return _one(pt, "O script lista a versão do Windows e o espaço livre por unidade local.",
                    "The script lists the Windows version and free space per local drive.") + extra, recipes.inventory(plan["csv"])
    js = kind == "js"
    return (_one(pt, "Conte palavras de um TXT em UTF-8 e veja as dez mais frequentes.",
                "Count the words in a UTF-8 text file and show the ten most frequent.") +
            ("\nnode words.js input.txt" if js else "\npython words.py input.txt")), recipes.text_tool(js)


def _study_file(plan, excerpts, sources, pt):
    """Bounded extractive study notes. Source text is data, never active markup."""
    lines = [plan["subject"][:1].upper() + plan["subject"][1:], ""]
    facts = []
    for text in excerpts:
        for sentence in sentences(text):
            s = " ".join(sentence.split())
            if len(s) >= 25 and s not in facts:
                facts.append(library.excerpt(s, 320))
    facts = facts[:6]
    if not facts:
        return None
    if plan["kind"] == "html":
        return recipes.web_page(plan, pt, facts, sources)[0]
    lines.extend(f"{i}. {s}" for i, s in enumerate(facts, 1))
    if plan["format"] == "schedule":
        lines.extend(["", _one(pt, "Plano de estudo", "Study plan")])
        for day in range(plan["days"]):
            label = _one(pt, "Dia", "Day")
            prompt = _one(pt, "explique com suas palavras", "explain in your own words")
            if day % 3 == 1:
                prompt = _one(pt, "dê um exemplo e confira na fonte", "give an example and check the source")
            elif day % 3 == 2:
                prompt = _one(pt, "tente recordar sem consultar", "recall without looking")
            lines.append(f"{label} {day + 1} · {prompt} ({1 + day % len(facts)}).")
    if plan["format"] != "summary":
        lines.extend(["", _one(pt, "Complete sem olhar as respostas", "Fill in the blanks")])
        answers = []
        for fact in facts:
            options = re.findall(r"\b[^\W\d_]{5,}\b", fact)
            if options:
                word = max(options, key=len)
                answers.append(word)
                lines.append(str(len(answers)) + ". " + fact.replace(word, "____"))
        if answers:
            lines.extend(["", _one(pt, "Respostas", "Answers"), " · ".join(answers)])
    lines.extend(["", _one(pt, "Fontes dos trechos", "Sources of excerpts"), *sources])
    return recipes.artifact("estudo.txt" if pt else "study.txt", "\n".join(lines))


def _study(c, plan, pt, online, local):
    lang = "pt-BR" if pt else "en"
    query = plan["subject"]
    if not 2 <= len(query) <= 160 or not 1 <= plan["days"] <= 30:
        return _clarify(c, pt, "Qual é o tema? Escolha um prazo de 1 a 30 dias.",
                         "What subject? Choose a period of 1 to 30 days.")
    c.state["draft"] = plan
    hits = []
    if local or not online:
        hits = offline.find(c, query, True)
        # Keep literal titles such as "O Globo" ahead of the article-free fallback.
        if not hits:
            short = re.sub(r"^(?:o|a|os|as|um|uma|the|an)\s+", "", query)
            if short != query:
                query, hits = short, offline.find(c, short, True)
    if hits:
        row = hits[0]
        ref = {k: row[k] for k in ("id", "title", "url", "credit")}
        credit = library.ATTRIBUTION + " · " + row["title"] + " · " + row["url"] + " · https://creativecommons.org/licenses/by-sa/4.0/"
        shown = dict(plan, subject=row["title"])
        if plan["kind"] == "html":
            shown["title"] = row["title"]
        file = _study_file(shown, [row["body"]], [credit], pt)
        if file:
            c.state["offline_vote"] = {"q": query, "id": row["id"]}
            body = file["content"].strip()
            if plan["kind"] == "html":
                body = _one(pt, "Montei uma página com trechos do acervo e os créditos da fonte. ",
                            "Prepared a page with library extracts and attribution. ") + library.excerpt(row["body"], 240)
            return c._reply("draft", _one(pt, "estudo local", "offline study"), .9,
                            body, files=[file], references=[ref], vote_query=query)
    if local:
        return c._reply("clarify", "FTS5", .1, _one(pt,
            "Não encontrei um título exato no acervo. Confira o tema na Biblioteca ou autorize uma pesquisa.",
            "No exact entry found. Check the Library or allow web research."))
    request = c._start_research(analyze(query, lang), lang)
    if request["actions"]:
        request["actions"][0]["study_plan"] = plan
    return request


def attach_study(reply, request, lang):
    plan, lesson = request.get("study_plan"), reply.get("lesson") or {}
    if not plan or lesson.get("weak") or lesson.get("conflicts"):
        return
    bits = [x["text"] for x in lesson.get("summary", []) + lesson.get("steps", [])]
    sources = [s["url"] for s in lesson.get("sources", [])]
    if bits and sources:
        file = _study_file(plan, bits, sources, lang == "pt-BR")
        if file:
            reply["files"] = [file]


def dispatch(c, text, folded, lang):
    pt = lang == "pt-BR"
    key = " ".join(folded.split())
    local = c.internet == "deny" or bool(re.search(r"\b(?:offline|sem internet|sem pesquisar|no internet)\b", key))
    key = re.sub(r"^(?:offline|biblioteca|library)\s*:\s*", "", key)
    if key.strip(" .!") in ("salve este estilo", "guarde esse estilo", "save this style"):
        current = c.state.get("draft", {})
        if current.get("kind") != "html":
            return _clarify(c, pt, "Crie uma página HTML nesta conversa primeiro.", "Create an HTML page in this chat first.")
        c.memory.put("workshop.style", {k: current[k] for k in ("color", "dark")})
        return c._reply("draft", "SQLite", 1., _one(pt,
            "Guardei a cor e o tema para as próximas páginas. Use “esqueça o estilo” para remover a preferência.",
            "Saved color and theme for new pages. Use “forget style” to clear this preference."))
    if key.strip(" .!") in ("esqueca o estilo", "forget style"):
        c.memory.put("workshop.style", {})
        return c._reply("draft", "SQLite", 1., _one(pt, "Removi o estilo padrão.", "Cleared the default style."))
    plan = _plan(c, text, key, pt)
    if plan is None:
        return None
    kind = plan["kind"]
    if kind == "intune_scope":
        return _clarify(c, pt, "Qual condição o Intune deve detectar? O par disponível verifica a imagem do Windows 11. Para outra condição, descreva o resultado desejado e posso pesquisar a documentação.",
                         "Which condition should Intune detect? The available pair checks Windows 11 image health. For another condition I can look up the documentation.",
                         [_one(pt, "Crie uma remediação Intune para Windows 11 com DISM",
                               "Create an Intune DISM remediation for Windows 11")])
    if kind == "unsupported":
        # A specific unsupported coding task can still receive sourced research.
        # Keep the question visible to the consent flow. No source code is imported.
        query = re.sub(r"\b(?:pesquise|procure|crie|escreva|um|uma|preciso|quero|script|codigo|"
                       r"create|write|generate|research|code|please|por favor)\b", " ", key)
        query = " ".join(query.split()).strip(" .,?!")
        if (not local and not re.search(r"https?://|[<>{};]", key) and len(query) <= 140
                and len(analyze(query, lang)["core"]) >= 2):
            prefix = _one(pt, "Ainda não monto esse programa. Posso procurar instruções e exemplos documentados.",
                          "I cannot build that program yet. I can look up documented steps and examples.")
            return c._start_research(analyze(query, lang), lang, prefix=prefix)
        return _clarify(c, pt, "Ainda não tenho uma composição segura para esse programa. Posso pesquisar documentação ou montar um dos exemplos abaixo. Qual é a entrada e a saída esperada?",
                         "I do not have a matching program builder. I can research documentation or prepare a supported example. What are the expected inputs and outputs?",
                         (["Crie um conversor Python de CSV para JSON", "Crie um script PowerShell de inventário do Windows",
                           "Crie uma página HTML para meu portfólio"] if pt else
                          ["Create a Python CSV to JSON converter", "Create a Windows inventory PowerShell script",
                           "Build a portfolio website"]))
    if kind == "study" or (kind == "html" and plan.get("subject")):
        return _study(c, plan, pt, bool(_RESEARCH.search(key) or re.search(r"\b(online|web|internet)\b", key)), local)
    c.state["draft"] = plan
    message, files = _build(plan, pt)
    refs = CHECKS[kind]
    actions = []
    if not local:
        query = " ".join(ref[1] for ref in refs)
        action = c._research_action(analyze(query, lang), lang, urls=[ref[0] for ref in refs], reason="reference")
        action.update(check=kind, routes=[])
        actions.append(action)
    tips = {
        "html": ("Mude para tema escuro e adicione um formulário", "Change to dark theme and add a form"),
        "intune": ("Crie uma remediação Intune para Windows 11 com DISM e varredura completa",
                   "Create an Intune Windows 11 DISM remediation with full scan"),
    }
    choices = [tips[kind][int(not pt)]] if kind in tips else []
    if kind == "html":
        choices.append(_one(pt, "Salve este estilo", "Save this style"))
    return c._reply("draft", _one(pt, "montagem local", "local composition"), .9, message,
                    files=files, actions=actions,
                    guides=[{"url": r[0], "title": r[1]} for r in refs],
                    suggestions=choices)


def verify(c, request, docs, lang):
    """Accept only the planned documentation paths and specific evidence from those pages."""
    pt = lang == "pt-BR"
    checks = CHECKS[request["check"]]
    results = []
    eligible = c.brain.visit(request["topic"])
    for url, title, needles, label in checks:
        target = url.split("?")[0].rstrip("/")
        doc = next((d for d in docs if (d.get("url") or "").split("?")[0].rstrip("/") == target), None)
        fragments = []
        for block in (doc or {}).get("blocks", [])[:1500]:
            fragments.append(block.get("text") or "")
            fragments.extend(block.get("items") or [])
        content = " ".join(fold(" ".join(fragments)).split())
        found = bool(doc) and all(term in content for term in needles)
        if eligible and doc:
            c.brain.reinforce(request["topic"], url, "reference", .5 if found else -.5, doc.get("digest", ""))
        results.append({"url": url, "title": title, "matched": found, "terms": label})
    c.brain.collect()
    count = sum(r["matched"] for r in results)
    text = (_one(pt, "Encontrei os termos previstos em ", "Found the expected terms on ") +
            f"{count}/{len(results)} " + _one(pt, "páginas oficiais. A conferência é textual. Revise e teste os arquivos antes de usar.",
            "official pages. These are text checks. Review and test the files before use."))
    if count == 0:
        text = _one(pt, "Não consegui confirmar os requisitos nas páginas consultadas. Os arquivos acima são rascunhos locais. Confira as fontes manualmente.",
                    "I could not confirm the requirements. The files above are local drafts. Please check the sources manually.")
    return c._reply("evidence", _one(pt, "conferência documental", "reference check"), count / len(results),
                    text, guides=results)
