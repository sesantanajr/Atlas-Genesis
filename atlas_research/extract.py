"""HTML to the text blocks the knowledge base stores.

Standard library only (``html.parser``). The parser keeps what carries
meaning for a reader — headings, paragraphs, ordered lists (procedures),
lists, notes ("Important", "Tip"…), tables and code — and drops navigation,
menus, cookie banners, forms, scripts and the like. When the page marks its
main content (``<main>``, ``<article>``, ``role=main``), only that is kept.
"""

from __future__ import annotations

import calendar
import re
import time
from html.parser import HTMLParser
from typing import Dict, List, Optional
from urllib.parse import urljoin, urlsplit

SKIP_TAGS = {"script", "style", "noscript", "template", "svg", "canvas", "iframe", "object", "embed", "nav",
             "header", "footer", "aside", "form", "button", "select", "option", "textarea", "label", "dialog",
             "menu", "figure", "video", "audio", "map", "picture", "head", "title"}
VOID = {"br", "img", "hr", "input", "meta", "link", "source", "area", "base", "col", "embed", "param",
        "track", "wbr"}
BLOCK_END = {"div", "section", "article", "main", "body", "html", "center"}
SPACERS = {"p", "div", "li", "td", "th", "dd", "dt", "section", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol"}
NOISE = re.compile(r"(?:^|[\s_\-])(?:nav|navbar|navigation|menu|footer|header|sidebar|breadcrumbs?|cookie|"
                   r"consent|banner|advert\w*|ads?|share|sharing|social|comments?|related|feedback|toc|"
                   r"doc-outline|skip|popover|modal|notification|subscribe|newsletter|promo|display-none|"
                   r"visually-hidden|sr-only|hidden|print-only|page-metadata|contributors|rating|signin|login|"
                   r"author-box|tags|pagination|pager|infobox|navbox|mw-editsection|reference(?!-layout)|reflist)"
                   r"(?:$|[\s_\-])", re.I)
NOTE_CLASS = re.compile(r"(?:^|\s)(note|tip|important|warning|caution|alert|callout|admonition|notice)"
                        r"(?:$|[\s_\-])", re.I)
NOTE_LABELS = re.compile(r"^(observa[cç][aã]o|nota|dica|importante|aviso|cuidado|aten[cç][aã]o|note|tip|"
                         r"important|warning|caution)\s*:?$", re.I)
DATE_META = ("ms.date", "article:modified_time", "og:updated_time", "last-modified", "dcterms.modified",
             "dc.date.modified", "date", "dc.date", "article:published_time", "updated")
MAX_BLOCKS = 1500
MAX_TEXT = 300_000


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def parse_date(value: str) -> Optional[float]:
    """ISO 8601 (``2026-07-02T00:00:00Z``), ``MM/DD/YYYY`` or ``YYYY-MM-DD`` → epoch seconds (UTC)."""
    value = (value or "").strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", value)
    if m:
        y, mo, d = map(int, m.groups())
    else:
        m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})", value)
        if not m:
            return None
        mo, d, y = map(int, m.groups())
    try:
        return float(calendar.timegm((y, mo, d, 0, 0, 0, 0, 0, 0)))
    except (ValueError, OverflowError):
        return None


class _Page(HTMLParser):
    def __init__(self, base_url: str):
        super().__init__(convert_charrefs=True)
        self.base = base_url
        self.stack: List[tuple] = []          # (tag, skipped, is_main, is_note)
        self.skip = 0
        self.main = 0
        self.saw_main = False
        self.blocks: List[dict] = []
        self.title = ""
        self.og_title = ""
        self.lang = None
        self.meta: Dict[str, str] = {}
        self.canonical = None
        self.links: List[dict] = []
        self._in_title = False
        self._buf: List[str] = []              # loose text of the current paragraph
        self._heading: Optional[list] = None   # [level, parts]
        self._lists: List[dict] = []           # open lists: {ordered, items, cur}
        self._note: Optional[dict] = None      # {label, parts, depth}
        self._table: Optional[dict] = None
        self._cell: Optional[list] = None
        self._pre: Optional[list] = None
        self._link: Optional[dict] = None
        self._size = 0

    # ---------------------------------------------------------- helpers
    def _emit(self, block: dict) -> None:
        if len(self.blocks) >= MAX_BLOCKS or self._size > MAX_TEXT:
            return
        block["main"] = self.main > 0
        self._size += len(block.get("text", "")) + sum(len(i) for i in block.get("items", []) or [])
        self.blocks.append(block)

    def _target(self) -> Optional[list]:
        """Where text goes now (innermost capture)."""
        if self._pre is not None:
            return self._pre
        if self._heading is not None:
            return self._heading[1]
        if self._cell is not None:
            return self._cell
        if self._lists and self._lists[-1]["cur"] is not None:
            return self._lists[-1]["cur"]
        if self._note is not None:
            return self._note["parts"]
        return self._buf

    def _flush_para(self) -> None:
        text = _norm("".join(self._buf))
        self._buf = []
        if text:
            self._emit({"kind": "para", "text": text})

    # ---------------------------------------------------------- events
    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag == "html" and a.get("lang"):
            self.lang = a["lang"]
        if tag == "meta":
            key = (a.get("name") or a.get("property") or a.get("itemprop") or "").lower()
            if key and a.get("content"):
                self.meta.setdefault(key, a["content"])
            return
        if tag == "link" and "canonical" in (a.get("rel") or "").lower() and a.get("href"):
            self.canonical = urljoin(self.base, a["href"])
            return
        if tag == "title":
            self._in_title = True
        if tag in VOID:
            if tag == "br" and not self.skip:
                t = self._target()
                if t is not None:
                    t.append(" ")
            return
        cls = (a.get("class") or "") + " " + (a.get("id") or "")
        # Clipping overflowing children is a layout rule. It does not hide
        # the article itself, unlike a stand-alone hidden/aria-hidden flag.
        cls = re.sub(r"\b(?:overflow(?:-[xy])?|backface|overscroll)-hidden\b", "", cls,flags=re.I)
        if tag == "a":
            # Sphinx labels ordinary inline links 'reference internal'.
            cls = re.sub(r"(?<!\S)reference(?=\s|$)", "", cls)
        role = (a.get("role") or "").lower()
        hidden = "hidden" in a or a.get("aria-hidden") == "true" or "display:none" in (a.get("style") or "").replace(" ", "")
        skipped = bool(self.skip) or tag in SKIP_TAGS or hidden or role in ("navigation", "banner", "contentinfo",
                                                                             "complementary", "search", "dialog")
        is_note = False
        if not skipped and tag in ("div", "section", "blockquote", "aside", "p") and NOTE_CLASS.search(cls):
            is_note = True
        elif not skipped and tag not in ("main", "article", "body", "html") and NOISE.search(cls):
            skipped = True
        is_main = tag in ("main", "article") or role == "main" or a.get("itemprop") == "articleBody"
        self.stack.append((tag, skipped, is_main, is_note))
        if skipped:
            self.skip += 1
            return
        if tag in SPACERS:
            t = self._target()
            if t is not None and self._pre is None:
                t.append(" ")
        if is_main:
            self.main += 1
            self.saw_main = True
        if is_note and self._note is None and not self._lists:
            self._flush_para()
            self._note = {"label": "", "parts": [], "depth": len(self.stack)}
            return
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._flush_para()
            self._heading = [int(tag[1]), []]
        elif tag in ("ol", "ul"):
            if not self._lists:
                self._flush_para()
            self._lists.append({"ordered": tag == "ol", "items": [], "cur": None,
                                "parent": self._lists[-1]["cur"] if self._lists else None})
        elif tag == "li" and self._lists:
            self._lists[-1]["cur"] = []
        elif tag == "table" and self._table is None and not self._lists:
            self._flush_para()
            self._table = {"rows": []}
        elif tag == "tr" and self._table is not None:
            self._table["rows"].append([])
        elif tag in ("td", "th") and self._table is not None:
            self._cell = []
        elif tag == "pre":
            self._flush_para()
            self._pre = []
        elif tag in ("p", "dd", "dt") and not self._lists and self._note is None and self._cell is None:
            self._flush_para()
        elif tag == "a" and a.get("href") and self.main > 0:
            self._link = {"href": a["href"], "parts": []}

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in VOID:
            return
        # pop to the matching tag (tolerates unclosed elements)
        idx = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                idx = i
                break
        if idx is None:
            return
        while len(self.stack) > idx:
            t, skipped, is_main, is_note = self.stack.pop()
            if skipped:
                self.skip -= 1
                continue
            if is_main:
                self.main -= 1
            self._close(t, is_note)

    def _close(self, tag: str, is_note: bool) -> None:
        if is_note and self._note is not None and len(self.stack) < self._note["depth"]:
            parts = [p for p in self._note["parts"]]
            text = _norm("".join(parts))
            label = ""
            m = re.match(r"^(\S+(?:\s\S+)?)\s*:?\s+(.*)$", text)
            first = text.split(" ", 1)[0] if text else ""
            if NOTE_LABELS.match(first.rstrip(":")):
                label, text = first.rstrip(":"), text[len(first):].strip()
            elif m and NOTE_LABELS.match(m.group(1)):
                label, text = m.group(1), m.group(2)
            self._note = None
            if text:
                self._emit({"kind": "note", "label": label, "text": text})
            return
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6") and self._heading is not None:
            level, parts = self._heading
            self._heading = None
            text = _norm("".join(parts))
            if text:
                self._emit({"kind": "heading", "level": level, "text": text})
        elif tag == "li" and self._lists and self._lists[-1]["cur"] is not None:
            lst = self._lists[-1]
            text = _norm("".join(lst["cur"]))
            lst["cur"] = None
            if text:
                lst["items"].append(text)
        elif tag in ("ol", "ul") and self._lists:
            lst = self._lists.pop()
            if lst["parent"] is not None:          # nested list: fold into the parent item
                if lst["items"]:
                    lst["parent"].append(" (" + "; ".join(lst["items"]) + ")")
            elif self._note is not None:
                self._note["parts"].append(" " + "; ".join(lst["items"]))
            elif lst["items"]:
                kind = "steps" if lst["ordered"] and len(lst["items"]) >= 2 else "list"
                self._emit({"kind": kind, "items": lst["items"]})
        elif tag in ("td", "th") and self._table is not None and self._cell is not None:
            text = _norm("".join(self._cell))
            self._cell = None
            if self._table["rows"]:
                self._table["rows"][-1].append(text)
        elif tag == "table" and self._table is not None:
            rows = [r for r in self._table["rows"] if any(c for c in r)]
            self._table = None
            if rows and len(rows) <= 60:
                self._emit({"kind": "table", "rows": rows})
        elif tag == "pre" and self._pre is not None:
            text = "".join(self._pre).strip()
            self._pre = None
            if text:
                self._emit({"kind": "code", "text": text})
        elif tag == "a" and self._link is not None:
            text = _norm("".join(self._link["parts"]))
            href = urljoin(self.base, self._link["href"])
            self._link = None
            if text and urlsplit(href).scheme in ("http", "https") and len(self.links) < 200:
                self.links.append({"text": text[:160], "url": href[:1000]})
        elif tag in ("p", "dd", "dt") and not self._lists and self._note is None and self._cell is None:
            self._flush_para()
        elif tag in BLOCK_END:
            if not self._lists and self._note is None:
                self._flush_para()

    def handle_data(self, data):
        if self._in_title:
            self.title += data
            return
        if self.skip:
            return
        t = self._target()
        if t is None:
            return
        if self._pre is not None:
            t.append(data)
            return
        t.append(data)
        if self._link is not None:
            self._link["parts"].append(data)

    def close(self):
        super().close()
        self._flush_para()


def extract_html(html: str, url: str) -> dict:
    """Parse one page. Returns ``{"url", "title", "lang", "modified", "blocks", "links"}``."""
    page = _Page(url)
    try:
        page.feed(html)
        page.close()
    except Exception:          # malformed markup: keep what was parsed
        pass
    blocks = page.blocks
    if page.saw_main:
        main = [b for b in blocks if b.get("main")]
        if sum(len(b.get("text", "")) + sum(len(i) for i in b.get("items", []) or []) for b in main) >= 200:
            blocks = main
    for b in blocks:
        b.pop("main", None)
    title = _norm(page.meta.get("og:title") or page.title or "")
    title = re.split(r"(?:Ícone de recusa de opções de privacidade|Your Privacy Choices Opt-Out Icon)",title)[0].strip()
    if not title:
        h = next((b["text"] for b in blocks if b["kind"] == "heading"), "")
        title = h or url
    modified = None
    for key in DATE_META:
        if key in page.meta:
            modified = parse_date(page.meta[key])
            if modified:
                break
    lang = (page.lang or page.meta.get("og:locale") or "").replace("_", "-").lower() or None
    return {"url": page.canonical if _same_site(page.canonical, url) else url, "title": title[:300],
            "lang": _lang(lang), "modified": modified, "blocks": blocks,
            "links": page.links, "description": _norm(page.meta.get("description", ""))[:400]}


def _same_site(canonical: Optional[str], url: str) -> bool:
    if not canonical:
        return False
    a, b = urlsplit(canonical), urlsplit(url)
    return a.scheme in ("http", "https") and a.hostname == b.hostname


def _lang(code: Optional[str]) -> Optional[str]:
    if not code:
        return None
    if code.startswith("pt"):
        return "pt-BR"
    if code.startswith("en"):
        return "en"
    return code[:12]


def extract_wiki_text(text: str, title: str, url: str, lang: str) -> dict:
    """Wikipedia's plain-text extract (``== Section ==`` headings) to blocks."""
    blocks = [{"kind": "heading", "level": 1, "text": title}]
    para: List[str] = []

    def flush():
        if para:
            blocks.append({"kind": "para", "text": _norm(" ".join(para))})
            para.clear()

    for line in (text or "").splitlines():
        m = re.match(r"^(=={1,4})\s*(.*?)\s*\1\s*$", line.strip())
        if m:
            flush()
            blocks.append({"kind": "heading", "level": len(m.group(1)), "text": m.group(2)})
        elif not line.strip():
            flush()
        else:
            para.append(line.strip())
    flush()
    return {"url": url, "title": title, "lang": _lang(lang), "modified": None, "blocks": blocks[:MAX_BLOCKS],
            "links": []}


def snippet_text(text: str) -> str:
    return _norm(text)[:400]


__all__ = ["extract_html", "extract_wiki_text", "parse_date"]
