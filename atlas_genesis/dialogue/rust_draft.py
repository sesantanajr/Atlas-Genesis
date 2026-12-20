"""Infer a compilable Rust data model from bounded JSON examples. Never run it."""
from __future__ import annotations

import json
import math
import re

from .text import fold

_RESERVED = set(("as break const continue crate else enum extern false fn for if impl in let loop match "
                 "mod move mut pub ref return self static struct super trait true type unsafe use where "
                 "while async await dyn abstract become box do final gen macro override priv try typeof "
                 "unsized virtual yield union raw safe").split())


def _object(fields):
    if len(fields) != len(dict(fields)):
        raise ValueError("duplicate keys")
    return dict(fields)


def _field(key):
    name = re.sub(r"[^a-z0-9]+", "_", fold(re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", key))).strip("_")
    if not name or len(name) > 60:
        raise ValueError("unsupported key")
    return "field_" + name if name[0].isdigit() or name in _RESERVED else name


def generate(text):
    sample = json.loads(text, object_pairs_hook=_object)
    rows = sample if isinstance(sample, list) else [sample]
    if not 1 <= len(rows) <= 100 or not all(isinstance(x, dict) for x in rows):
        raise ValueError("expected objects")
    structs, names = [], set()

    def infer(values, name, depth):
        if depth > 6:
            raise ValueError("depth")
        present = [x for x in values if x is not None]
        kinds = set(map(type, present))
        if not kinds:
            raise ValueError("need a non-null example")
        if kinds == {dict}:
            if name in names or len(names) == 24:
                raise ValueError("ambiguous or excessive types")
            names.add(name)
            keys = sorted({k for d in present for k in d})
            fields = [_field(k) for k in keys]
            if not 1 <= len(keys) <= 48 or len(fields) != len(set(fields)):
                raise ValueError("ambiguous or excessive fields")
            body = []
            for key, field in zip(keys, fields):
                suffix = "".join(p.capitalize() for p in field.split("_"))
                typ = infer([d.get(key) for d in present], name + suffix, depth+1)
                body.append(f"    pub {field}: {typ},")
            structs.append("#[derive(Debug, Clone)]\npub struct " + name + " {\n" + "\n".join(body) + "\n}")
            result = name
        elif kinds == {list}:
            child = infer([item for group in present for item in group], name + "Item", depth+1)
            result = f"Vec<{child}>"
        elif kinds == {str}:
            result = "String"
        elif kinds == {bool}:
            result = "bool"
        elif kinds == {int} and min(present) >= -(2**63) and max(present) < 2**63:
            result = "i64"
        elif float in kinds and kinds <= {int, float} and all(math.isfinite(x) for x in present):
            result = "f64"
        else:
            raise ValueError("inconsistent type")
        return f"Option<{result}>" if len(present) < len(values) else result

    infer(rows, "Record", 0)
    return "\n\n".join(structs) + "\n"
