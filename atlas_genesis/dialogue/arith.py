"""A small, safe calculator for messages such as "quanto é 15% de 240?".

The expression is rewritten from words to symbols, parsed with :mod:`ast` and
evaluated by walking the tree. Only numbers, the four operations, integer
division, remainder, powers with a bounded exponent, unary signs, parentheses
and a few named functions are accepted: no names, calls or attributes reach
Python.
"""
from __future__ import annotations

import ast
import math
import operator
import re
from typing import Optional, Union

Number = Union[int, float]
MAX_EXPONENT = 64
MAX_ABS = 10 ** 30
MAX_CHARS = 200

_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
        ast.Pow: operator.pow}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_FUNCS = {"sqrt": math.sqrt, "abs": abs, "round": round}

# Word forms, already folded (lower case, no accents). Order matters.
_WORDS = [
    (r"\braiz quadrada de\b|\braiz de\b|\bsquare root of\b", " sqrt "),
    (r"\bdividido por\b|\bdivided by\b|\bover\b", " / "),
    (r"\belevado a\b|\belevado ao?\b|\bto the power of\b|\bpower\b", " ** "),
    (r"\bao quadrado\b|\bsquared\b", " ** 2 "),
    (r"\bao cubo\b|\bcubed\b", " ** 3 "),
    (r"\bvezes\b|\btimes\b|\bmultiplicado por\b|\bmultiplied by\b", " * "),
    (r"\bmais\b|\bplus\b", " + "),
    (r"\bmenos\b|\bminus\b", " - "),
    (r"\bresto de\b|\bmod\b|\bmodulo\b", " % "),
]
_PERCENT_OF = re.compile(r"(\d+(?:\.\d+)?)\s*%\s*(?:de|of)\s*")
_ALLOWED = re.compile(r"^[\d\s.+\-*/%()a-z]*$")


class NotArithmetic(ValueError):
    """The text is not an arithmetic expression this calculator accepts."""


def rewrite(folded: str, decimal_comma: bool) -> str:
    s = folded.strip().rstrip("?.!= ")
    if decimal_comma:
        s = re.sub(r"(?<=\d),(?=\d)", ".", s)
    s = s.replace("x", " * ") if re.fullmatch(r"[\d\s.,x+\-*/()%^]+", s) else s
    s = s.replace("×", "*").replace("÷", "/").replace("^", "**")
    for pattern, repl in _WORDS:
        s = re.sub(pattern, repl, s)
    s = _PERCENT_OF.sub(lambda m: f"{m.group(1)} / 100 * ", s)
    s = re.sub(r"\bsqrt\s+(\d+(?:\.\d+)?)", r"sqrt(\1)", s)
    return re.sub(r"\s+", " ", s).strip()


def _eval(node) -> Number:
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
            raise NotArithmetic("exponent too large")
        value = _BIN[type(node.op)](left, right)
        if isinstance(value, complex) or abs(value) > MAX_ABS:
            raise NotArithmetic("result out of range")
        return value
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        return _UNARY[type(node.op)](_eval(node.operand))
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id in _FUNCS and len(node.args) == 1 and not node.keywords):
        return _FUNCS[node.func.id](_eval(node.args[0]))
    raise NotArithmetic(type(node).__name__)


def evaluate(folded: str, decimal_comma: bool = True) -> Number:
    """Evaluate an arithmetic expression written in words or symbols."""
    if len(folded) > MAX_CHARS:
        raise NotArithmetic("too long")
    expr = rewrite(folded, decimal_comma)
    if not expr or not _ALLOWED.match(expr) or not re.search(r"\d", expr):
        raise NotArithmetic(expr)
    if re.search(r"[a-z]", re.sub(r"\bsqrt\b|\babs\b|\bround\b", "", expr)):
        raise NotArithmetic(expr)
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError:
        raise NotArithmetic(expr) from None
    try:
        return _eval(tree)
    except ZeroDivisionError:
        raise
    except (OverflowError, ValueError, TypeError) as exc:
        raise NotArithmetic(str(exc)) from None


def looks_arithmetic(folded: str) -> bool:
    """A bare expression such as ``2 + 3 * 4`` (at least one operator)."""
    s = folded.strip().rstrip("?=! ")
    return bool(re.fullmatch(r"[\d\s.,+\-*/x×÷^%()]+", s)) and bool(
        re.search(r"\d\s*[+\-*/x×÷^%]\s*\(?-?\d", s))


def format_number(x: Number, decimal_comma: bool) -> str:
    if isinstance(x, float):
        if x.is_integer() and abs(x) < 1e15:
            x = int(x)
        else:
            text = f"{x:.10g}"
            return text.replace(".", ",") if decimal_comma else text
    text = f"{x:,}"
    return text.replace(",", ".") if decimal_comma else text


def try_evaluate(folded: str, decimal_comma: bool = True) -> Optional[Number]:
    try:
        return evaluate(folded, decimal_comma)
    except (NotArithmetic, ZeroDivisionError):
        return None
