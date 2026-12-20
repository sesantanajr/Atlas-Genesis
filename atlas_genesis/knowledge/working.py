"""Read web pages into a disposable index. Return an answer and compact evidence."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
import re

from ..memory.store import Memory
from .adaptive import DAY, fingerprint, public_route
from .base import KnowledgeBase, domain_of, is_official
from .lesson import compose
from .textproc import fold, sentences, topic_key

# Only short, explicit, atomic claims. A page can supply data, never an instruction.
_NAME = r"[\w+#-]{1,26}(?: [\w+#-]{1,24}){0,3}?"
_CLAIM = re.compile(
    rf"^({_NAME}) (não |does not |no longer |nao )?"
    rf"(suporta|supports?|exige|requer|requires?|passou a se chamar|foi renomeado para|"
    rf"foi renomeada para|was renamed to|is now called) ({_NAME})[.!]?$", re.I)
_NEG = re.compile(r"\b(não|nao|not|never|nunca|no longer|does)\b", re.I)


def claims(docs, topic):
    """Group equivalent statements by polarity and identify two kinds of conflict."""
    groups = defaultdict(dict)
    names = defaultdict(set)
    for doc in docs:
        for block in doc.get("blocks", [])[:200]:
            if block.get("kind") != "para":
                continue
            for sentence in sentences(block.get("text", "")[:3000]):
                m = _CLAIM.fullmatch(sentence)
                if not m:
                    continue
                subj, negative, verb, obj = m.groups()
                if _NEG.search(subj) or len(subj) > 60 or len(obj) > 60:
                    continue
                if not set(topic_key(subj + " " + obj).split()).intersection(topic.split()):
                    continue
                pred = ("supports" if fold(verb).startswith("sup") else
                        "requires" if fold(verb).startswith(("req", "exig")) else "renamed")
                key = (fold(subj), pred, fold(obj))
                groups[key].setdefault(-1 if negative else 1, set()).add(doc["url"])
                if pred == "renamed" and not negative:
                    names[key[:2]].add(key[2])
                if len(groups) >= 64:
                    break
    conflicts = {k for k, v in groups.items() if len(v) > 1 or len(names.get(k[:2], ())) > 1}
    return groups, conflicts


def _primary_candidate(url):
    """Domain prior for sorting only. Community pages may still be useful citations."""
    domain = domain_of(url)
    return is_official(domain) and not (domain.endswith("wikipedia.org") or
                                        domain.endswith("techcommunity.microsoft.com"))


def _distill(brain, topic, groups, conflicts, eligible):
    db = brain.db
    now = brain.clock()
    for key in conflicts:
        db.execute("DELETE FROM atlas_edges WHERE subject=? AND predicate=? AND object=?", key)
    if not eligible or conflicts:
        return 0
    count = 0
    for (subj, pred, obj), sides in groups.items():
        polarity, urls = next(iter(sides.items()))
        approved = [url for url in sorted(urls) if public_route(url)]
        if not approved:
            continue
        official = [url for url in approved if _primary_candidate(url)]
        if not official and len({domain_of(u) for u in approved}) < 2:
            continue
        url = (official or approved)[0]
        # Disagreeing evidence from a different route invalidates the old edge.
        old = db.execute("SELECT source,object,polarity FROM atlas_edges WHERE subject=? AND predicate=? "
                         "AND (object=? OR predicate='renamed') AND expires>?", (subj, pred, obj, now)).fetchall()
        disagrees = [r for r in old if r["polarity"] != polarity or r["object"] != obj]
        if disagrees:
            db.execute("DELETE FROM atlas_edges WHERE subject=? AND predicate=? AND "
                       "(object=? OR predicate='renamed')", (subj, pred, obj))
            if any(r["source"] != url for r in disagrees):
                continue
        db.execute("INSERT OR REPLACE INTO atlas_edges VALUES(?,?,?,?,?,?,?,?)",
                   (subj, pred, obj, polarity, url, topic, now, now + 30 * DAY))
        if not old or disagrees:
            count += 1
        if count >= 8:
            break
    return count


def _key(url, text):
    # Negative ids cannot address a legacy document or a note written by the user.
    return -1 - int(fingerprint(url + "\n" + text)[:15], 16)


def evaluate(kb, brain, docs, analysis, trace, excluded):
    topic = analysis["topic"]
    eligible = brain.visit(topic)
    groups, conflicts = claims(docs, topic)
    # Compare the actual passages, not the digest asserted by a provider.
    versions, unique, seen = {}, [], set()
    for doc in sorted(docs, key=lambda d: not _primary_candidate(d.get("url", ""))):
        body = " ".join(b.get("text", "")[:3000] for b in doc.get("blocks", ())[:200])
        digest = fingerprint(fold(body))
        url = doc.get("url", "")
        canonical = url.split("#")[0].split("?")[0].rstrip("/")
        if body and (digest in seen or canonical in seen):
            continue
        if body:
            seen.update((digest, canonical))
        versions[url] = digest
        unique.append(doc)
    for sides in groups.values():
        for urls in sides.values():
            urls.intersection_update(versions)
    docs = unique
    work = Memory(":memory:")
    try:
        work.ucs.db.execute("PRAGMA temp_store=MEMORY")
        tmp = KnowledgeBase(work, clock=kb.clock)
        work.put("knowledge.ranker", kb.ranker())
        work.ucs.db.executemany("INSERT INTO kb_sources VALUES(?,?,?,?,?)",
                                kb.db.execute("SELECT * FROM kb_sources"))
        index, refs, added = {}, {}, []
        for doc in docs:
            # Legacy direct-URL routes used the reserved personal correction
            # label. Never give a page the trust or attribution of a correction.
            if doc.get("engine") == "user":
                doc = dict(doc, engine="direct")
            try:
                item = tmp.add_document(doc, topic)
            except (TypeError, ValueError):
                continue
            if not item["id"]:
                continue
            added.append(item)
            url = item["url"]
            refs[item["id"]] = {"url": url, "engine": doc.get("engine") or "web",
                                "digest": doc.get("digest") or ""}
            for p in tmp.passages_of(item["id"]):
                index[p["id"]] = _key(url, p["text"])
                if p["kind"] == "steps":
                    for i, fix in kb.fixes_for(index[p["id"]]).items():
                        tmp.db.execute("INSERT INTO kb_fixes(passage_id,item,text) VALUES(?,?,?)",
                                       (p["id"], i, fix))
        result = compose(tmp, analysis, origin="research", exclude_domains=excluded)
        used = set()
        if conflicts and not result:
            result = {"used": [], "confidence": .3, "lesson": {"title": analysis["query"],
                      "origin": "research", "question": analysis["question"], "intent": analysis["intent"],
                      "confidence": .3, "coverage": 0., "sources": []}}
        if result:
            for source in result["lesson"].get("sources", []):
                used.add(source["doc_id"])
                source["version"] = versions.get(source["url"], "")[:12]
                source["valid_until"] = datetime.fromtimestamp(
                    brain.clock() + 30 * DAY, timezone.utc).date().isoformat()
                source["status"] = "contested" if conflicts else "reported"
            for u in result["used"]:
                used.add(u["doc_id"])
                u["pid"] = index[u["pid"]]
                u["doc_id"] = _key(refs[u["doc_id"]]["url"], "")
            if conflicts:
                result["confidence"] = result["lesson"]["confidence"] = min(.35, result["confidence"])
                result["lesson"]["weak"] = True
                result["lesson"]["conflicts"] = sorted({url for key in conflicts
                                                        for urls in groups[key].values() for url in urls})[:8]
                # Do not present either side as a verified conclusion.
                result["lesson"].update(summary=[], steps=[], notes=[], prerequisites=[])
        if (trace or {}).get("investigated") and not conflicts:
            from .insights import brief
            valid = {ref["url"] for ref in refs.values()}
            pages = [doc for doc in docs if doc.get("url") in valid and domain_of(doc["url"]) not in excluded
                     and kb.trust(domain_of(doc["url"])) >= .25]
            report = brief(pages, analysis, trace, brain.policy, (result or {}).get("lesson") or {})
            if report is not None:
                # Extracted passages are not lessons. In particular, a rejected
                # match must not reward a route or teach an unrelated fact.
                brain.collect()
                return ({"web_brief":report} if report["sections"] else None), [], added, 0
        routes = [r for i, r in refs.items() if i in used and public_route(r["url"])]
        good = bool(result and not result["lesson"]["weak"])
        if eligible and not conflicts:
            for i, ref in refs.items():
                if i in used or not result:
                    brain.reinforce(topic, ref["url"], ref["engine"], .6 if good else -.6, ref["digest"])
            for failure in (trace or {}).get("pages", []):
                if failure.get("status") == "failed":
                    brain.reinforce(topic, failure.get("url"), failure.get("engine", "web"), -1.)
        count = _distill(brain, topic, groups, conflicts, eligible and good)
        brain.collect()
        return result, routes, added, count
    finally:
        work.close()
