"""Built-in verbs: words that name a base operator of the library.

"inverta [1, 2, 3]" or "sort [3, 1, 2]" needs no search: the verb names a
program directly. Each verb has candidate programs in ACR syntax, tried in
order until one runs on the given input (``reverse`` works on lists and text;
``double`` on numbers, ``(map &double x0)`` on lists of numbers).

Verbs the user teaches by example (skills) are kept by the conversation and
take precedence over these: the user's own language wins.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

# (folded phrases, candidate programs, English gloss, Portuguese gloss)
VERBS: List[Tuple[Tuple[str, ...], Tuple[str, ...], str, str]] = [
    (("inverta", "inverter", "inverte", "reverta", "de tras para frente", "ao contrario",
      "reverse", "invert", "flip"),
     ("(reverse x0)",), "reverse", "inverter"),
    (("ordene", "ordenar", "ordena", "organize em ordem", "coloque em ordem", "sort", "order"),
     ("(sort x0)",), "sort", "ordenar"),
    (("some", "somar", "soma", "a soma de", "total de", "sum", "add up", "total"),
     ("(sum x0)",), "sum", "somar"),
    (("o maior de", "o maior", "maior valor", "maximo de", "maximo", "max", "maximum", "largest",
      "biggest"),
     ("(maximum x0)",), "maximum", "maior valor"),
    (("o menor de", "o menor", "menor valor", "minimo de", "minimo", "min", "minimum", "smallest"),
     ("(minimum x0)",), "minimum", "menor valor"),
    (("tamanho de", "tamanho", "comprimento de", "comprimento", "quantos elementos tem",
      "quantos itens tem", "conte os elementos de", "length of", "length", "how many items in",
      "size of"),
     ("(length x0)",), "length", "tamanho"),
    (("maiusculas", "em maiusculas", "caixa alta", "upper case", "uppercase", "upper",
      "capitalize all"),
     ("(map &upper x0)",), "upper case", "maiúsculas"),
    (("minusculas", "em minusculas", "caixa baixa", "lower case", "lowercase", "lower"),
     ("(map &lower x0)",), "lower case", "minúsculas"),
    (("sem repetidos", "remova os repetidos", "remova repetidos", "remova duplicados",
      "sem duplicados", "unicos", "deduplique", "unique", "dedupe", "remove duplicates",
      "distinct"),
     ("(unique x0)",), "unique", "sem repetidos"),
    (("o primeiro de", "primeiro elemento de", "primeiro", "first of", "first", "head of"),
     ("(head x0)",), "first", "primeiro"),
    (("o ultimo de", "ultimo elemento de", "ultimo", "last of", "last"),
     ("(last x0)",), "last", "último"),
    (("dobre", "dobro de", "o dobro de", "duplique", "double", "twice"),
     ("(double x0)", "(map &double x0)"), "double", "dobro"),
    (("metade de", "a metade de", "halve", "half of"),
     ("(halve x0)", "(map &halve x0)"), "half", "metade"),
    (("eleve ao quadrado", "quadrado de", "o quadrado de", "square of", "square"),
     ("(square x0)", "(map &square x0)"), "square", "quadrado"),
    (("transponha", "transposta de", "transpose"),
     ("(transpose x0)",), "transpose", "transpor"),
    (("achate", "achatar", "planifique", "flatten"),
     ("(flatten x0)",), "flatten", "achatar"),
    (("os pares de", "so os pares", "apenas os pares", "filtre os pares", "pares de", "evens of",
      "even numbers of", "keep the even"),
     ("(filter &is_even x0)",), "even numbers", "pares"),
    (("os impares de", "so os impares", "apenas os impares", "filtre os impares", "impares de",
      "odds of", "odd numbers of", "keep the odd"),
     ("(filter &is_odd x0)",), "odd numbers", "ímpares"),
    (("sem o primeiro", "tire o primeiro", "remova o primeiro", "without the first", "tail of"),
     ("(tail x0)",), "without the first", "sem o primeiro"),
    (("sem o ultimo", "tire o ultimo", "remova o ultimo", "without the last"),
     ("(init x0)",), "without the last", "sem o último"),
]


def verb_table() -> Dict[str, Tuple[Tuple[str, ...], str, str]]:
    """Folded phrase -> (programs, English gloss, Portuguese gloss), longest first."""
    table: Dict[str, Tuple[Tuple[str, ...], str, str]] = {}
    for phrases, programs, en, pt in VERBS:
        for p in phrases:
            table.setdefault(p, (programs, en, pt))
    return dict(sorted(table.items(), key=lambda kv: -len(kv[0])))


TABLE = verb_table()
