"""Offline retrieval. The edition lives beside the code and is always opened read-only."""
from __future__ import annotations

from contextlib import closing
from pathlib import Path
import re
import sqlite3
import time
import unicodedata
import zlib

from .textproc import STOPWORDS

EDITION = Path(__file__).with_name("ptwiki.sqlite3")
WORD = re.compile(r"[^\W_]+")
# Common Portuguese aliases missing from the article-only export (redirect pages are omitted).
ALIASES = {
    "fisica quantica": "mecanica quantica", "energias renovaveis": "energia renovavel",
    "bancos de dados": "banco de dados", "ia": "inteligencia artificial",
    "machine learning": "aprendizado de maquina", "fotossintese das plantas": "fotossintese",
    "pc": "computador pessoal", "sistemas operacionais": "sistema operacional",
    "redes neurais": "rede neural artificial", "sistemas solares": "sistema solar",
}
ATTRIBUTION = "Wikipédia · PT · 01/11/2023 · CC BY-SA 4.0"


def normalize(text):
    plain = unicodedata.normalize("NFD", " ".join(text.split()).casefold())
    return "".join(c for c in plain if not 0x300 <= ord(c) <= 0x36f).strip(" .?!")


def terms(text):
    return list(dict.fromkeys(w for w in WORD.findall(normalize(text))
                              if len(w) >= 2 and w not in STOPWORDS))


def excerpt(text, size=450):
    if len(text) <= size:
        return text
    end = text.rfind(". ", 100, size)
    return text[:end + 1] if end > 0 else text[:size].rsplit(" ", 1)[0] + "…"


def open_index(path=None):
    path = Path(path or EDITION)
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True, timeout=.3)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA query_only=ON")
    db.execute("PRAGMA cache_size=-4096")
    until = time.monotonic() + 1.4
    db.set_progress_handler(lambda: time.monotonic() > until, 5000)
    return db


def describe(path=None):
    path = Path(path or EDITION)
    try:
        with closing(open_index(path)) as db:
            row = db.execute("SELECT * FROM edition WHERE format=1").fetchone()
            if row:
                return {"entries": row["entries"], "date": row["snapshot"], "bytes": path.stat().st_size}
    except (OSError, sqlite3.Error):
        pass
    return {"entries": 0, "bytes": 0, "date": None}


def _read(row, exact=False):
    # The builder limits each record to 1800 Unicode characters.
    decoder = zlib.decompressobj()
    body = decoder.decompress(row["body"], 8000).decode("utf8")
    if not decoder.eof:
        raise ValueError("Damaged introduction")
    return {"id": row["id"], "title": row["title"], "body": body, "exact": exact,
            "credit": ATTRIBUTION, "url": "https://pt.wikipedia.org/?curid=" + str(row["id"])}


def search(query, path=None, *, weights=None, limit=6, direct=False):
    """Use the title index first. FTS query operators never come from the user."""
    key = normalize(query)
    if not key or len(key) > 180:
        return []
    weights = weights or {}
    found = {}

    def take(row, weight, exact=False):
        rid = row["id"]
        if rid not in found and weights.get(rid, 0) > -1.0:
            found[rid] = (weight + weights.get(rid, 0), _read(row, exact))

    try:
        with closing(open_index(path)) as db:
            for row in db.execute("SELECT * FROM articles WHERE lookup=? LIMIT 5", (key,)):
                take(row, 10 if row["title"].casefold() == query.casefold() else 9, True)
            if not found and key in ALIASES:
                for row in db.execute("SELECT * FROM articles WHERE lookup=? LIMIT 3", (ALIASES[key],)):
                    take(row, 9, True)
            for rid, score in weights.items():
                if score > 0 and rid not in found:
                    row = db.execute("SELECT * FROM articles WHERE id=?", (rid,)).fetchone()
                    if row:
                        take(row, 8)
            if not direct or not found:
                words = terms(key)[:7]
                match = " AND ".join('"' + w + '"' for w in words)
                if match:
                    for title_only in (True, False):
                        if not title_only and (direct or len(found) >= limit or len(words) < 2):
                            break
                        exp = "title: (" + match + ")" if title_only else match
                        ids = db.execute("SELECT rowid FROM lookup_text WHERE lookup_text MATCH ? "
                                         "ORDER BY rank LIMIT 28", (exp,)).fetchall()
                        for i, r in enumerate(ids):
                            row = db.execute("SELECT * FROM articles WHERE id=?", (r[0],)).fetchone()
                            if row and r[0] not in found:
                                overlap = set(words).intersection(terms(row["title"]))
                                closeness = len(overlap) / max(1, len(set(terms(row["title"])) | set(words)))
                                take(row, (3 if title_only else 0) + 3 * closeness - i * .045)
    except (sqlite3.Error, OSError, ValueError, zlib.error, UnicodeError):
        # An absent edition or an interrupted broad search does not disable personal memory.
        pass
    return [item for _, item in sorted(found.values(), key=lambda p: -p[0])[:limit]]


def compare(left, right):
    """Lexical evidence, never a claim of entailment or causality."""
    skip = set(terms(left["title"] + " " + right["title"])) | {"tambem", "mais", "ainda", "assim"}
    a = [w for w in terms(left["body"]) if len(w) >= 4 and w not in skip]
    b = [w for w in terms(right["body"]) if len(w) >= 4 and w not in skip]
    shared = set(b)
    return [w for w in a if w in shared][:6]
