"""Bounded offline conversation. Article text is returned as data and never re-dispatched."""
import re

from ..knowledge import library
from ..knowledge.notebook import Notebook, listing, weights, private, DAY
from ..knowledge.textproc import fold

TEACH = re.compile(r"^(aprenda|ensine|observacao|fixe|teach|observe|pin)\s*:\s*(.*)$", re.S)
DEFINE = re.compile(r"^(?:o que (?:e|sao|significa)|quem (?:e|foi)|defina|explique|me fale sobre|"
                    r"como funciona|para que serve|resuma|onde fica|fale sobre|o que voce sabe sobre|"
                    r"what is|who is|who was|define|explain|tell me about)\s+(.+)$")
EXPLICIT = re.compile(r"^(?:offline|biblioteca|library|enciclopedia)\s*:\s*(.*)$", re.S)
PAIR = re.compile(r"^(.{1,120}?)\s+(depende de|usa|utiliza|fica em|requer)\s+(.{1,200})$", re.I)


def _answer(c, text, **kw):
    return c._reply("notebook", "SQLite", 1., text, **kw)


def _result(c, item, pt):
    if item["alternative"] is not None:
        return _answer(c, "Há versões conflitantes. Escolha uma na Biblioteca antes de usar essa lembrança."
                       if pt else "Conflicting versions. Review them in the Library first.", review=True)
    status = {"trial": ("Provisório", "Tentative"), "learned": ("Consolidado", "Consolidated"),
              "pinned": ("Fixado", "Pinned")}[item["state"]][int(not pt)]
    return _answer(c, f"{item['title']} — {item['value']}\n{status} · " +
                   ("memória pessoal" if pt else "personal memory"), note_id=item["id"])


def _report(c, title, value, pin, pt):
    result = Notebook(c.brain).report(title, value, pin=pin)
    state = result["status"]
    if state == "trial":
        days = round((result["until"] - c.clock()) / DAY)
        msg = (f"Observação provisória por {days} dias. Confirme após 24 horas ou fixe na Biblioteca." if pt
               else f"Tentative for {days} days. Confirm after 24 hours or pin it in the Library.")
    else:
        msg = {
            "review": ("Há duas versões. Suspendi a resposta até você decidir na Biblioteca.",
                       "Two versions. Decide in the Library before using this answer."),
            "pinned": ("Fixei na memória pessoal, sem prazo de validade.", "Pinned in personal memory without expiry."),
            "learned": ("Consolidei por 120 dias após confirmações espaçadas.",
                        "Consolidated for 120 days after spaced confirmations."),
            "invalid": ("Use um título curto e um valor sem dados sensíveis.",
                        "Use a short title and a value without secrets."),
            "capacity": ("A fila de observações está cheia.", "The observation queue is full."),
        }[state][int(not pt)]
    return _answer(c, msg, retention=result, review=state == "review")


def commands(c, text, folded, lang):
    pt, book = lang == "pt-BR", Notebook(c.brain)
    key = folded.strip(" .!?")
    recent = c.state.pop("offline_vote", None)
    positive = ("ajudou", "it helped", "certo", "correto", "foi util", "helpful", "👍")
    negative = ("esta errado", "outra resposta", "that's wrong", "nao ajudou", "nao era isso", "errado", "👎")
    if recent and key in positive + negative:
        good = key in positive
        book.vote(recent["q"], recent["id"], good)
        msg = ("Vou priorizar esta referência." if good else "Vou evitar esta referência para a mesma consulta.")
        if not pt:
            msg = "I will favor this reference." if good else "I will avoid this result for this query."
        return _answer(c, msg, suggestions=[] if good else ["offline: " + recent["q"]])
    taught = TEACH.match(folded)
    if taught:
        payload = text.split(":", 1)[1].strip()
        pair = PAIR.fullmatch(payload.rstrip("."))
        if "=" in payload:
            title, value = payload.split("=", 1)
        elif pair:
            title, value = pair[1] + " " + pair[2].lower(), pair[3]
        else:
            return _answer(c, "Use “aprenda: título = resposta” ou “observação: título = resposta”." if pt
                           else "Use “teach: title = answer” or “observe: title = answer”.")
        return _report(c, title, value, taught[1] not in ("observacao", "observe"), pt)
    # Only unambiguous, first-person project declarations become implicit observations.
    if re.match(r"^(?:meu|minha) (?:projeto|equipe|aplicativo|empresa|sistema|servidor) ", key) and "?" not in text:
        pair = PAIR.fullmatch(text.rstrip("."))
        if pair and not re.search(r"\b(nao|talvez|provavelmente|se|acho|pode|deveria)\b", key):
            return _report(c, pair[1] + " " + pair[2].lower(), pair[3], False, pt)
    if re.match(r"^(dependencias|dependencies)\s*:", folded):
        name = text.split(":", 1)[1].strip(" .!?")
        path, stop = book.chain(name)
        msg = {"pending": ("Parei antes de um vínculo provisório ou em revisão.", "Unverified link. Stopped."),
               "cycle": ("Encontrei um ciclo.", "Cycle detected."),
               "limit": ("Limite de 12 relações.", "Limit of 12 relations."),
               "end": ("Fim das dependências conhecidas.", "End of known dependencies.")}[stop][int(not pt)]
        return _answer(c, " → ".join(path) + "\n" + msg, chain=path)
    if re.match(r"^(?:minhas notas|notas|my notes|memoria pessoal)\s*:", folded):
        query = text.split(":", 1)[1].strip()
        rows = listing(book.db, c.clock(), query, 6)
        if len(rows) == 1:
            return _result(c, book.recall(rows[0]["title"]), pt)
        return _answer(c, "\n".join("• " + r["title"] for r in rows) if rows else
                       ("Não encontrei essa nota." if pt else "No matching note."))
    if re.match(r"^(?:esqueca a nota|forget note)\s*:", folded):
        row = book.lookup(text.split(":", 1)[1])
        if not row:
            return _answer(c, "Nota não encontrada." if pt else "Note not found.")
        book.decide(row["id"], row["revision"], "delete")
        return _answer(c, "Nota excluída. As conversas ficam no histórico." if pt
                       else "Note deleted. Chat history is separate.")
    local_search = re.match(r"^(?:pesquise|busque|consulte|procure|search) offline\s*:?\s+(.+)$", folded)
    if local_search:
        local_text = "offline: " + local_search[1]
        return reference(c, local_text, local_text, lang)
    if EXPLICIT.match(folded):
        return reference(c, text, folded, lang)
    return None


def recall(c, folded, lang):
    clean = folded.strip(" .!?")
    if re.match(r"^(pesquise|procure|research|search|logica:|logic:|aprenda com)\b", clean):
        return
    book = Notebook(c.brain)
    m = DEFINE.match(clean)
    titles = [clean] + ([m[1]] if m else [])
    for pattern, suffix in ((r"de que (.+) depende", " depende de"), (r"onde fica (.+)", " fica em"),
                            (r"o que (.+) (usa|utiliza|requer)", "")):
        match = re.fullmatch(pattern, clean)
        if match:
            titles.append(match[1] + (suffix or " " + match[2]))
    for title in titles:
        row = book.recall(title)
        if row:
            return _result(c, row, lang == "pt-BR")


def find(c, query, direct):
    scores = weights(c.brain.db, query, c.clock(), c.brain.policy)
    found = library.search(query, getattr(c.atlas, "library_path", None), weights=scores, direct=direct)
    if direct:
        found = [r for r in found if r["exact"] or scores.get(r["id"], 0) >= 1.]
    return found


def reference(c, text, folded, lang):
    pt = lang == "pt-BR"
    explicit = EXPLICIT.match(folded)
    body = text.split(":", 1)[1].strip() if explicit else text
    clean = fold(body.strip(" .!?"))
    request = DEFINE.match(clean)
    compare = re.fullmatch(r"(?:compare|comparar)\s+(.+?)\s+(?:com|e|with|and|vs\.?)\s+(.+)", clean)
    if not explicit and not (request or compare):
        return
    if private(body) or len(body) > 230:
        return _answer(c, "Use uma consulta curta, sem dados sensíveis." if pt else "Use a short, non-sensitive query.")
    query = request[1] if request else clean
    rows = []
    if compare:
        for part in compare.groups():
            hits = find(c, part, True)
            if hits:
                rows.append(hits[0])
        if len(rows) != 2:
            rows = []
    else:
        hits = find(c, query, not explicit)
        if not hits and request:
            short = re.sub(r"^(?:o|a|um|uma|an?|the) ", "", query)
            if short != query:
                query, hits = short, find(c, short, not explicit)
        rows = hits[:1]
    if not rows:
        if not explicit:
            return
        available = library.describe(getattr(c.atlas, "library_path", None))["entries"]
        if not available:
            return _answer(c, "A biblioteca está ausente ou indisponível. A memória pessoal continua ativa." if pt
                           else "Reference library unavailable. Personal memory still works.")
        return _answer(c, "Sem resultado local. Tente termos diferentes ou ensine com “aprenda: título = resposta”."
                       if pt else "No local result. Try different terms or teach an answer.")
    blocks, refs = [], []
    for row in rows:
        blocks.extend((row["title"], library.excerpt(row["body"], 360 if compare else 540)))
        refs.append({k: row[k] for k in ("id", "title", "url", "credit")})
    if compare:
        common = library.compare(*rows)
        if common:
            blocks.append(("Termos em comum · " if pt else "Shared terms · ") + ", ".join(common))
    else:
        c.state["offline_vote"] = {"q": query, "id": rows[0]["id"]}
    blocks.append(library.ATTRIBUTION + (" · trechos adaptados" if pt else " · adapted excerpts"))
    if not compare and not rows[0]["exact"]:
        blocks.insert(0, "Referência relacionada" if pt else "Related reference")
    return c._reply("library", "FTS5", .9 if all(r["exact"] for r in rows) else .55,
                    "\n".join(blocks), references=refs, vote_query=None if compare else query,
                    suggestions=[] if compare else ["offline: " + h["title"] for h in hits[1:4]])
