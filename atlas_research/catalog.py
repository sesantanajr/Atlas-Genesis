"""Read public Product offers only. No cookies, account, order or external model."""
from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from urllib.parse import urlsplit

from .net import Blocked, FetchError


class _Metadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.recording = False
        self.chunks = []
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        self.recording = tag == "script" and dict(attrs).get("type") == "application/ld+json"
        if self.recording:
            self.chunks = []

    def handle_data(self, data):
        if self.recording:
            self.chunks.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.recording:
            self.recording = False
            block = "".join(self.chunks)
            if len(block) <= 600_000 and len(self.scripts) < 24:
                self.scripts.append(block)


def product_url(url):
    return (isinstance(url, str) and len(url) <= 450 and
            re.fullmatch(r"https://www\.kabum\.com\.br/produto/[0-9]{1,14}(?:/[-a-zA-Z0-9_%]+)?/?", url))


def _products(block, level=0):
    if level > 5:
        return
    if isinstance(block, list):
        for item in block[:100]:
            yield from _products(item, level+1)
    elif isinstance(block, dict):
        if block.get("@type") == "Product":
            yield block
        for key in ("@graph", "itemListElement", "item"):
            if key in block:
                yield from _products(block[key], level+1)


def _cents(value):
    parts = re.fullmatch(r"([0-9]{1,7})(?:\.([0-9]{1,2}))?", str(value))
    return int(parts[1])*100 + int((parts[2] or "").ljust(2, "0")) if parts else 0


def extract(text):
    parser = _Metadata()
    parser.feed(text)
    parser.close()
    seen, rows = set(), []
    for script in parser.scripts:
        try:
            data = json.loads(script)
        except (ValueError, RecursionError):
            continue
        for product in _products(data):
            name = product.get("name")
            offer = product.get("offers")
            if not isinstance(name, str) or len(name) > 320 or not isinstance(offer, dict):
                continue
            name = " ".join(name.split())
            if not name or re.search(r"[<>\x00-\x1f\ud800-\udfff\u202a-\u202e\u2066-\u2069]", name):
                continue
            if offer.get("@type") != "Offer" or offer.get("priceCurrency") != "BRL":
                continue
            if offer.get("availability") and str(offer["availability"]).rsplit("/", 1)[-1] != "InStock":
                continue
            url = offer.get("url")
            cents = _cents(offer.get("price"))
            if not cents or not product_url(url):
                continue
            sku = url.split("/")[4]
            if sku in seen:
                continue
            seen.add(sku)
            rows.append(dict(title=name, url=url, cents=cents))
            if len(rows) == 60:
                return rows
    return rows


def search(fetcher, request, progress):
    # The query was generated from a small allowlist of product families and
    # attributes. No raw question, location, budget or private context leaves.
    slug = request["shopping"]["slug"]
    if not re.fullmatch("[a-z0-9-]{2,90}", slug):
        raise ValueError("Invalid product query")
    url = "https://www.kabum.com.br/busca/" + slug
    progress("search", "KaBuM!", 0, 1)
    try:
        response = fetcher.get(url, check_robots=True)
        if urlsplit(response.url).netloc != "www.kabum.com.br" or not response.url.startswith("https://"):
            raise Blocked("Unexpected catalogue origin")
        progress("read", "KaBuM!", 1, 1)
        items = extract(response.text())
    except (FetchError, Blocked, ValueError, OSError):
        return [], {"catalogue": "unavailable"}
    return items, {"catalogue": "ok" if items else "no_data"}
