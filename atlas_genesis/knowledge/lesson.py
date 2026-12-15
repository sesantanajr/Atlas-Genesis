"""From a question to a lesson, by selection and citation, not generation.

``analyze`` reads what is being asked (a procedure, a definition, a reason,
a list, a comparison) and what it is about. ``compose`` picks, from what the
knowledge base holds, the passages that answer it best and arranges them as a
lesson: a short summary, what is needed first, the steps, what to watch out
for, corrections the user taught, and numbered sources. Every sentence comes
from a source and says which one; nothing is invented.
"""

from __future__ import annotations

import re
import time
from typing import Dict, List, Optional, Sequence

from .base import KnowledgeBase, USER_DOMAIN
from .textproc import GENERIC, clip, content_words, expand, fold, jaccard, sentences, stem, terms, topic_key

INTENTS = ("howto", "what", "why", "compare", "list", "overview")

_INTENT_RULES = (
    ("howto", r"\b(como (?:eu |se |a gente |posso |devo |faco |faz |fazer |)?(?:\w+ar|\w+er|\w+ir|faco|faz|fazer|"
              r"posso|devo|funciona)|passo a passo|tutorial|me ensin\w* (?:a|como)|ensin\w* (?:a|como)|"
              r"how (?:to|do i|can i|should i|do you)|step by step|walk me through)\b"),
    ("compare", r"\b(diferenc\w*|compar\w*|versus|vs\.?|differences?|which is better|qual (?:e )?melhor)\b"),
    ("why", r"\b(por que|porque|pra que|para que serve|por qual motivo|why|what for|what is the purpose)\b"),
    ("what", r"\b(o que (?:e|eh|sao|significa|faz)|que e|defin\w*|significado|what (?:is|are|does)|meaning of|"
             r"quem (?:e|foi|sao))\b"),
    ("list", r"\b(quais|liste|listar|lista de|exemplos de|which|list (?:of|the)|examples? of|tipos de|types of)\b"),
)

# Request phrasing removed before searching (folded text).
_COMMAND = [
    r"^\s*(?:ei |oi |ola |hey |hi )?(?:atlas)[,:!]?\s*",
    r"\b(?:por favor|pfv|pls|please|por gentileza)\b",
    r"\b(?:voce )?(?:pode|poderia|consegue|conseguiria|could you|can you|would you)\b",
    r"\b(?:eu )?(?:quero|queria|gostaria de|preciso|want to|would like to|need to)\s+(?:saber|aprender|entender|"
    r"know|learn|understand)\b(?:\s+(?:sobre|about|mais sobre|more about))?",
    r"\b(?:pesquis\w*|procur\w*|busqu\w*|busca\w*|investig\w*|descubr\w*|estud\w*|aprend\w*|"
    r"research(?:es)?|search(?:es)?|look up|find out|study|learn)\b(?:\s+(?:na internet|na web|online|on the web))?"
    r"(?:\s+(?:sobre|a respeito de|acerca de|about|on|for|mais sobre|more about))?",
    r"\b(?:e\s+)?(?:me\s+)?(?:ensin\w*|expli\w*|mostr\w*|diga|diz|fale|conte|teach|explain|show|tell)"
    r"(?:\s*-?\s*me)?\b(?:\s+(?:sobre|about|a respeito de))?",
    r"\b(?:passo a passo|step by step|tutorial|um guia|a guide)\b",
]

_DEF_CUE = re.compile(r"\b(e um|e uma|sao|refere-se|significa|consiste|permite|is an?|are|refers to|means|"
                      r"lets you|allows|enables|helps)\b")
_PREREQ = re.compile(r"(pre-?requisit|requisit|antes de comecar|antes de iniciar|before you begin|"
                     r"prerequisite|requirement|licen[cs]|o que voce precisa|what you need)")
_VERB_HINT = re.compile(r"(criar|crie|configur|adicion|instal|ativ|habilit|defin|implant|atribu|registr|"
                        r"create|configur|add|install|enable|set up|setup|deploy|assign|enroll)")
_IMPORTANT = re.compile(r"(importante|aviso|cuidado|atencao|important|warning|caution)")
_SUFFIX = re.compile(r"\s+[-|–—]\s+(?:microsoft\s+\w+|wikip[eé]dia.*|.*\bdocs?\b.*|.*\blearn\b.*)$", re.I)


def detect_intent(folded: str) -> str:
    for name, pattern in _INTENT_RULES:
        if re.search(pattern, folded):
            return name
    return "overview"


def _strip_commands(text: str) -> str:
    """Remove request phrasing from the original text, keeping its accents."""
    chars = list(text)
    folded = "".join((fold(c) or " ")[0] for c in chars)   # one folded char per original char
    keep = [True] * len(chars)
    for pattern in _COMMAND:
        for m in re.finditer(pattern, folded):
            for i in range(m.start(), m.end()):
                keep[i] = False
    out = "".join(c if k else " " for c, k in zip(chars, keep))
    return _trim_edges(re.sub(r"\s+", " ", out).strip())


def _trim_edges(text: str) -> str:
    words = text.split()
    while words and fold(words[0]).strip(",;:.!?-") in ("", "e", "and", "entao", "then", "sobre", "about", "que", "me"):
        words.pop(0)
    while words and fold(words[-1]).strip(",;:.!?-") in ("", "e", "and", "por", "favor", "me"):
        words.pop()
    return " ".join(words).strip(" ,;:.!")


def analyze(question: str, lang: str = "pt-BR") -> dict:
    """What is asked (intent) and what it is about (query, words, topic key)."""
    folded = fold(question)
    intent = detect_intent(folded)
    query = _strip_commands(question) or question.strip()
    words = [w for w in content_words(query)]
    core = [w for w in words if w not in GENERIC]
    return {"question": question.strip(), "intent": intent, "query": query.strip(" ?!."),
            "keywords": " ".join(core), "words": words, "core": core, "topic": topic_key(query), "lang": lang}


# ================================================================ compose
def _clean_title(title: str) -> str:
    title = (title or "").strip()
    t = _SUFFIX.sub("", title)
    return t or title


def _date(ts) -> Optional[str]:
    if not ts:
        return None
    return time.strftime("%Y-%m-%d", time.gmtime(float(ts)))


def _focused(candidates, query):
    """Require evidence near the selected passage, not scattered across an entire site."""
    groups = {stem(w): {s for s, _ in expand([w])} for w in query if w not in GENERIC}
    if not groups:
        return candidates
    # Product-specific terms may never be supplied by a neighbouring, unrelated article.
    anchors = [{stem("intune")}] if "intune" in query else []
    if any(w.startswith("remedia") for w in query):
        anchors.append(set(terms("remediação remediações remediation remediations")))
    ranked = []
    for candidate in candidates:
        if candidate["engine"] == "user":
            ranked.append(candidate)
            continue
        head = (candidate.get("doc_title") or "") + " " + (candidate.get("heading") or "")
        body = (candidate.get("text") or "") + " " + " ".join(candidate.get("items") or [])
        near = set(terms(head + " " + body[:3500]))
        overlap = sum(bool(near & group) for group in groups.values()) / len(groups)
        if anchors:
            if any(not near.intersection(required) for required in anchors):
                continue
            # The index can merge consecutive paragraphs into a single passage.
            head_terms = set(terms(head))
            units = (head_terms | set(terms(s)) for s in sentences(body[:3500]) or [""])
            if not any(all(unit & required for required in anchors) for unit in units):
                continue
        if len(groups) >= 3 and overlap < .40:
            continue
        coverage = min(candidate["coverage"], overlap)
        ranked.append(dict(candidate, coverage=coverage, score=candidate["score"] * (.55 + .45 * overlap)))
    return sorted(ranked, key=lambda c: -c["score"])


def compose(kb: KnowledgeBase, analysis: dict, *, origin: str = "memory",
            exclude_domains: Sequence[str] = ()) -> Optional[dict]:
    """Build a lesson from the knowledge base, or ``None`` if it knows nothing
    relevant. The result has ``lesson`` (for display), ``used`` (passages and
    their features, for learning from feedback) and ``confidence``."""
    lang = analysis.get("lang") or "pt-BR"
    intent = analysis["intent"]
    words = analysis["words"]
    if not words:
        return None
    cands = kb.search(words, lang=lang, intent=intent, topic=analysis["topic"], limit=80,
                      exclude_domains=exclude_domains)
    cands = _focused(cands, analysis["core"])
    if not cands:
        return None
    core_stems = [stem(w) for w in analysis["core"]] or [stem(w) for w in words]
    query_stems = {s for s, _ in expand(words)}

    # ------------------------------------------------- documents and the primary one
    docs: Dict[int, dict] = {}
    for c in cands:
        d = docs.setdefault(c["doc_id"], {"doc_id": c["doc_id"], "title": c["doc_title"], "url": c["url"],
                                          "domain": c["domain"], "engine": c["engine"], "fetched": c["fetched"],
                                          "modified": c["modified"], "coverage": c["coverage"],
                                          "trust": c["features"]["trust"], "doc_status": c.get("doc_status"),
                                          "scores": [], "cands": []})
        d["coverage"] = max(d["coverage"], c["coverage"])
        d["scores"].append(c["score"])
        d["cands"].append(c)
    for d in docs.values():
        s = sorted(d["scores"], reverse=True)
        d["rank"] = s[0] + 0.3 * (s[1] if len(s) > 1 else 0) + 0.6 * d["coverage"] + 0.2 * d["trust"]
    user_docs = [d for d in docs.values() if d["engine"] == "user" and d["coverage"] >= 0.5]
    web_docs = [d for d in docs.values() if d["engine"] != "user"]
    if not web_docs and not user_docs:
        return None

    steps_c = None
    if intent in ("howto", "list", "overview"):
        best = None
        for c in cands:
            if c["kind"] != "steps" or c["engine"] == "user" or c["coverage"] < 0.5:
                continue
            head = fold((c.get("heading") or "") + " " + (c.get("doc_title") or ""))
            s = c["score"] + 0.35 * bool(_VERB_HINT.search(head)) + 0.25 * c["coverage"]
            s += 0.15 * len(set(terms(c.get("heading") or "")) & query_stems) / max(1, len(core_stems))
            if best is None or s > best[0]:
                best = (s, c)
        if best is not None and (intent == "howto" or best[0] >= 0.9):
            steps_c = best[1]
    if steps_c is not None:
        primary = docs[steps_c["doc_id"]]
    else:
        primary = max(web_docs or user_docs, key=lambda d: d["rank"])
    if primary["engine"] == "user":
        primary_passages = []
    else:
        primary_passages = kb.passages_of(primary["doc_id"])

    sources: List[dict] = []

    def source_no(d: dict) -> int:
        for s in sources:
            if s["doc_id"] == d["doc_id"]:
                return s["n"]
        n = len(sources) + 1
        sources.append({"n": n, "doc_id": d["doc_id"], "title": _clean_title(d["title"]), "url": d["url"],
                        "domain": d["domain"], "date": _date(d["modified"] or d["fetched"]),
                        "read": _date(d["fetched"]), "trust": round(kb.trust(d["domain"]), 2),
                        "engine": d["engine"]})
        return n

    used: List[dict] = []

    def use(c: dict, role: str) -> None:
        if any(u["pid"] == c["id"] and u["role"] == role for u in used):
            return
        used.append({"pid": c["id"], "doc_id": c["doc_id"], "domain": c["domain"], "role": role,
                     "features": c.get("features"), "score": c.get("score")})

    # ------------------------------------------------- steps
    steps: List[dict] = []
    steps_heading = None
    if steps_c is not None:
        n = source_no(primary)
        fixes = kb.fixes_for(steps_c["id"])
        for i, item in enumerate((steps_c.get("items") or [])[:16]):
            fixed = fixes.get(i)
            steps.append({"text": clip(fixed if fixed else item, 420), "source": n, "fixed": bool(fixed)})
        steps_heading = steps_c.get("heading") or None
        use(steps_c, "steps")

    # ------------------------------------------------- summary (extractive: greedy, no near-duplicates)
    pool = []
    para_cands = [c for c in cands if c["kind"] in ("para", "note") and c["engine"] != "user"
                  and c["coverage"] >= 0.4 and c["score"] >= 0.5 * cands[0]["score"]]
    matched_passages = {c["id"] for c in cands}
    intro = [p for p in primary_passages if p["kind"] == "para" and p["id"] in matched_passages][:3]
    for p in intro:
        p = dict(p, doc_id=primary["doc_id"], domain=primary["domain"], score=primary["rank"] / 2,
                 features=None, doc_title=primary["title"])
        para_cands.append(p)
    for c in para_cands:
        for k, s in enumerate(sentences(c["text"])[:6]):
            if not (15 <= len(s) <= 420) or s.endswith(":"):
                continue
            st = set(terms(s))
            overlap = len(st & query_stems) / max(1, len(core_stems))
            fs = fold(s)
            if len(s) < 40 and (not overlap or not _DEF_CUE.search(fs)):
                continue
            if intent == "what" and not overlap and not _DEF_CUE.search(fs):
                continue
            score = (0.45 * min(1.0, overlap) + 0.2 * bool(_DEF_CUE.search(fs)) + 0.1 / (1 + k)
                     + 0.15 * (c["doc_id"] == primary["doc_id"]) + 0.1 * min(1.0, c.get("score") or 0))
            if intent == "what" and _DEF_CUE.search(fs) and overlap > 0:
                score += 0.2
            pool.append((score, s, st, c))
    pool.sort(key=lambda x: -x[0])
    summary: List[dict] = []
    chosen_terms: List[set] = []
    limit_sent = 2 if steps else 3
    for score, s, st, c in pool:
        if len(summary) >= limit_sent or sum(len(x["text"]) for x in summary) > 650:
            break
        if score < 0.25 or any(jaccard(st, o) > 0.5 for o in chosen_terms):
            continue
        d = docs.get(c["doc_id"]) or primary
        summary.append({"text": s, "source": source_no(d)})
        chosen_terms.append(st)
        if c.get("features") is not None:
            use(c, "summary")

    # ------------------------------------------------- prerequisites, notes, next steps (primary doc)
    prereq: List[dict] = []
    notes: List[dict] = []
    related: List[dict] = []
    pn = source_no(primary) if (steps or summary) else None
    for p in primary_passages:
        head = fold(p.get("heading") or "")
        if _PREREQ.search(head) and len(prereq) < 4:
            items = p.get("items")
            if items:
                short = sorted(len(i) for i in items)[len(items) // 2] < 32
                if short and len(items) >= 4:          # an enumeration: one line
                    items = [", ".join(items)]
            else:                                       # prose: real sentences only, not labels
                items = [s for s in sentences(p["text"]) if len(s) >= 60 and s[-1:] in ".!?:"][:2]
            for it in items[: 4 - len(prereq)]:
                prereq.append({"text": clip(it, 240), "source": pn})
        if p["kind"] == "note" and len(notes) < 3:
            st = set(terms(p["text"]))
            rel = len(st & query_stems) / max(1, len(core_stems))
            label = p.get("label") or ""
            if rel >= 0.25 or _IMPORTANT.search(fold(label)):
                notes.append({"label": label, "text": clip(p["text"], 320), "source": pn, "rel": rel,
                              "important": bool(_IMPORTANT.search(fold(label)))})
    notes.sort(key=lambda n: (-n["important"], -n["rel"]))
    notes = [{k: v for k, v in n.items() if k != "rel"} for n in notes[:2]]
    # A warning shown under "watch out" is not repeated as a prerequisite.
    said = [fold(n["text"])[:60] for n in notes]
    prereq = [p for p in prereq if not any(x.startswith(fold(p["text"])[:40]) for x in said)]
    cited = {s["doc_id"] for s in sources}
    others = sorted((d for d in web_docs if d["doc_id"] != primary["doc_id"] and d["doc_id"] not in cited
                     and d["coverage"] >= 0.5), key=lambda d: -d["rank"])[:3]
    for d in others:
        related.append({"title": _clean_title(d["title"]), "url": d["url"], "domain": d["domain"]})

    # ------------------------------------------------- what the user taught
    taught = []
    for d in sorted(user_docs, key=lambda d: -d["rank"])[:2]:
        c = d["cands"][0]
        text = c["text"]
        taught.append({"text": clip(text, 500), "date": _date(d["fetched"])})
        use(c, "correction")

    if not (steps or summary or taught):
        return None

    # ------------------------------------------------- confidence (honest, from evidence)
    top = cands[0]["score"]
    has_core = (bool(steps) if intent == "howto" else bool(summary))
    confidence = 0.45 * primary["coverage"] + 0.25 * min(1.0, top) + 0.15 * primary["trust"] + 0.15 * has_core
    if taught:
        confidence = max(confidence, 0.75)
    if not taught and (primary["coverage"] < .5 or not has_core):
        confidence = min(confidence, .44)
    # Selection is not proof: without the user's confirmation it never claims more than 0.9.
    confirmed = any((c.get("helpful") or 0) > (c.get("wrong") or 0) for c in cands[:3])
    confidence = round(max(0.0, min(0.95 if confirmed else 0.9, confidence)), 2)

    title = _clean_title(primary["title"]) if primary["engine"] != "user" else analysis["query"]
    if steps_heading and intent == "howto":
        last = steps_heading.split(" › ")[-1]
        last_terms = set(terms(last))
        if last_terms and len(last_terms & set(terms(title))) / len(last_terms) < 0.5:
            title = f"{title} — {last}"
    lesson = {
        "title": clip(title, 160), "question": analysis["question"], "query": analysis["query"],
        "intent": intent, "summary": summary, "prerequisites": prereq, "steps": steps,
        "notes": notes, "taught": taught, "related": related, "sources": sources,
        "confidence": confidence, "coverage": round(primary["coverage"], 2), "origin": origin,
        "weak": confidence < 0.45 or primary["coverage"] < 0.5,
        "studied": min((s["read"] for s in sources if s.get("read")), default=None),
        "stale": primary.get("doc_status") == "stale",
    }
    return {"lesson": lesson, "used": used, "confidence": confidence}


# ================================================================== text
_T = {
    "pt-BR": {"before": "Antes de começar:", "steps": "Passo a passo", "from": "fonte", "watch": "Atenção:",
              "taught": "Você me ensinou:", "sources": "Fontes:", "updated": "atualizado em", "fixed": "corrigido por você",
              "also": "Leia também:", "weak": "Encontrei pouco sobre isso; confira nas fontes."},
    "en": {"before": "Before you start:", "steps": "Step by step", "from": "source", "watch": "Watch out:",
           "taught": "You taught me:", "sources": "Sources:", "updated": "updated", "fixed": "corrected by you",
           "also": "Read also:", "weak": "I found little about this; check the sources."},
}


def lesson_text(lesson: dict, lang: str = "pt-BR") -> str:
    """The lesson as plain text (history, terminal, read-aloud)."""
    t = _T["pt-BR" if lang == "pt-BR" else "en"]
    out = [lesson["title"]]
    if lesson.get("taught"):
        out.append(t["taught"])
        out += [f"• {x['text']}" for x in lesson["taught"]]
    if lesson.get("summary"):
        out.append(" ".join(f"{s['text']} [{s['source']}]" for s in lesson["summary"]))
    if lesson.get("prerequisites"):
        out.append(t["before"])
        out += [f"• {p['text']}" for p in lesson["prerequisites"]]
    if lesson.get("steps"):
        src = lesson["steps"][0]["source"]
        out.append(f"{t['steps']} ({t['from']} [{src}]):")
        for i, s in enumerate(lesson["steps"], 1):
            out.append(f"{i}. {s['text']}" + (f" ({t['fixed']})" if s.get("fixed") else ""))
    if lesson.get("notes"):
        out.append(t["watch"])
        out += [f"• {(n['label'] + ': ') if n.get('label') else ''}{n['text']}" for n in lesson["notes"]]
    if lesson.get("weak"):
        out.append(t["weak"])
    if lesson.get("sources"):
        out.append(t["sources"])
        for s in lesson["sources"]:
            date = f" ({t['updated']} {s['date']})" if s.get("date") else ""
            out.append(f"[{s['n']}] {s['title']} — {s['domain']}{date}")
    return "\n".join(out)


__all__ = ["analyze", "compose", "lesson_text", "detect_intent", "INTENTS"]
