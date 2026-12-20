"""Portable specification of native/studio.rs. Inputs are bounded by the caller."""
from __future__ import annotations


def _grams(text):
    data = text.encode("utf-8")
    return {data[i:i+3] for i in range(len(data) - 2)}


def _rank(text):
    query, *rows = text.split("\n")
    n = len(rows)
    if not 1 <= n <= 96 or not all(rows):
        return []
    q = _grams(query)
    sets = [_grams(line) for line in rows]
    edges = [[0] * n for _ in rows]
    coverage = []
    for i, a in enumerate(sets):
        coverage.append(0 if not query else 1000 if query in rows[i] else
                        1000 * len(q & a) // max(1, len(q)))
        for j in range(i):
            b = sets[j]
            edges[i][j] = edges[j][i] = (1000 if rows[i] == rows[j] else
                                         2000 * len(a & b) // max(1, len(a) + len(b)))
    central = [sum(r) // max(n - 1, 1) for r in edges]
    redundancy = [0] * n
    order = []
    for _ in rows:
        possible = (i for i in range(n) if redundancy[i] < 900 and (not query or coverage[i] >= 220))
        best = max(possible, key=lambda i: 4 * coverage[i] + 2 * central[i] - redundancy[i], default=None)
        if best is None:
            break
        order.extend((best, coverage[best], central[best]))
        redundancy = list(map(max, redundancy, edges[best]))
        redundancy[best] = 1000
    return order


def _remix(text, seed):
    index, starts = {}, [0]
    for i in range(1, len(text)):
        if i >= 4:
            index.setdefault(text[i-4:i], []).append(i)
        if text[i-1] == "\n":
            starts.append(i)

    def draw(n):
        nonlocal seed
        seed = (seed * 1664525 + 1013904223) & 0xffffffff
        return seed % n

    for _ in range(12):
        start = starts[draw(len(starts))]
        out = text[start:start+6].split("\n")[0]
        if len(out) < 6:
            continue
        while len(out) < 360:
            limit = 6 if out.endswith(" ") else 12
            best, choices = 4, []
            for i in index.get(out[-4:], [])[:128]:
                k = 4
                while k < min(limit, len(out), i) and out[-1-k] == text[i-1-k]:
                    k += 1
                if k > best:
                    best, choices = k, []
                if k == best:
                    choices.append(text[i])
            if not choices:
                break
            char = choices[draw(len(choices))]
            if char == "\n":
                break
            out += char
        if len(out) < 360 and len(out.encode("utf-8")) >= 24 and out not in text:
            return list(map(ord, out))
    return []


def _evidence(text):
    query, *rows = text.split("\n")
    if not query or len(query.encode("utf-8"))>1024 or len(rows)>96 or not all(rows):
        return []
    wanted = _grams(query)
    out = []
    for i, row in enumerate(rows):
        if not wanted:
            score = 1000 * (query in row)
            out.extend((i,score,score))
            continue
        data = row.encode("utf-8")
        seen, active = set(), {}
        peak = 0
        for j in range(len(data)-2):
            old = data[j-110:j-107] if j>=110 else None
            if old in active:
                active[old] -= 1
                if not active[old]:
                    del active[old]
            triple = data[j:j+3]
            if triple in wanted:
                seen.add(triple)
                active[triple] = active.get(triple,0)+1
                peak = max(peak,len(active))
        out.extend((i,1000*len(seen)//len(wanted),1000*peak//len(wanted)))
    return out


def portable(op, text, seed=0):
    if not 0 < len(text.encode("utf-8")) <= 131072:
        raise ValueError("invalid Studio input")
    if op == 1:
        return _rank(text)
    if op == 2:
        return _remix(text, seed)
    if op == 5:
        return _evidence(text)
    if op == 4:
        rows = []
        for idx, line in enumerate(text.splitlines()):
            parts = line.split(",")
            if idx >= 60 or len(parts) != 3 or not all(p.isascii() and p.isdecimal() for p in parts):
                raise ValueError("invalid amounts")
            price, count, shipping = map(int, parts)
            total = price*count + shipping
            if not price or not 1 <= count <= 120 or total > 0xffffffff:
                raise ValueError("invalid total")
            rows.append((total, idx))
        rows.sort()
        return [value for total, idx in rows for value in (idx, total, total - rows[0][0])]
    if op == 3:
        w, *rows = [list(map(int, line.split(","))) for line in text.splitlines()]
        if not (2 <= len(w) <= 12 and 2 <= len(rows) <= 20 and min(w) > 0 and max(w) <= 100
                and all(len(r) == len(w) and min(r) >= 0 and max(r) <= 100 for r in rows)):
            raise ValueError("invalid matrix")
        values = []
        for row in rows:
            products = [v * k for v, k in zip(row, w)]
            total = sum(products)
            values.extend([total, *(total - v for v in products)])
        return values
    raise ValueError("invalid Studio input")
