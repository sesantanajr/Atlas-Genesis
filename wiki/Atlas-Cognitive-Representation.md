# Atlas Cognitive Representation (ACR)

> Source: [`atlas_genesis/representation/`](https://github.com/sesantanajr/Atlas-Genesis/tree/main/atlas_genesis/representation) and [`atlas_genesis/sandbox/limits.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/sandbox/limits.py) · Formal specification: [`docs/acr-specification.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/acr-specification.md)

The ACR is the internal language in which Atlas Genesis represents problems, hypotheses, solutions and learned abstractions. It is not compressed natural language, not JSON and not a sequence of tokens: it is a small, **typed, executable** intermediate representation. Every hypothesis the system considers is an ACR program that can be run, checked against evidence, stored, compared and compiled. Language is only used at the boundary, to read requests and to explain results.

## Design goals

- **Executable** — every expression has an operational meaning.
- **Typed** — search only builds well-typed programs, and types make learned abstractions polymorphic.
- **Domain-general** — the same operators act on integer lists, strings (lists of characters) and grids (lists of lists), which is what makes cross-domain transfer possible at all.
- **Safe and terminating** — no recursion, no I/O, no escape into the host language, bounded values.
- **Content-addressed** — identical structures have identical persistent identifiers.

## Values

| ACR type | Runtime value | Written in requests as |
|---|---|---|
| `int` | integer, \|n\| ≤ 10⁹ | `42` |
| `bool` | boolean | `True` (printed `#t` inside programs) |
| `char` | one-character string | `'a'` |
| `[T]` | tuple | `[3, 1, 2]` |
| `[char]` — strings | tuple of characters | `"abc"` or `'abc'` |
| `[[int]]` — grids | tuple of tuples | `[[1, 2], [3, 4]]` |
| `A -> B` | unary function value (exists only inside programs) | `&square` |

User-facing values are normalised: lists become tuples and strings become lists of characters (`normalize_value`). A one-character string is ambiguous and is resolved per position across the examples (`normalize_column`): if any example has a longer (or empty) string in the same input slot or in the output, it is read as a one-letter string; otherwise it is a `char`. Inside a single list, one longer string makes every string element a string.

## Types

```
T ::= int | bool | char | [T] | T -> T | a | b | ...      (lower-case identifiers other than base types are type variables)
```

Internally, types are hashable Python values: `'int'`, `('list', T)`, `('fn', A, B)`, `('var', name)`. The type system is first-order polymorphic, with Hindley–Milner-style unification (including the occurs check) and without let-polymorphism. It also implements **anti-unification of types** (least general generalisation), which the compiler uses to infer the polymorphic signature of a learned abstraction from the concrete types at its use sites.

**First-order discipline.** Function types may only appear in parameter positions explicitly declared as functions (the first argument of `map`, `filter`, `count`, …), never inside lists, and a function-typed result may neither take nor return functions. This keeps the space of programs of each size finite.

A task's input and output types are inferred from all of its examples; type variables that remain unresolved (for example, from empty lists) default to `int`. A task's **type signature** is written `([int]) -> [int]` or, with two inputs, `(int, [int]) -> [int]`.

## Expressions

| Form | Encoding | Printed as | Meaning |
|---|---|---|---|
| Input | `('$x', i)` | `x0`, `x1`, … | the i-th task input |
| Constant | `('$c', v)` | `3`, `#t`, `'a'` | a literal |
| Function value | `('$f', name)` | `&square` | a unary operator used as a value |
| Hole | `('$h', i)` | `?0`, `?1`, … | a parameter of a template or abstraction body |
| Application | `(name, a1, …, ak)` | `(name a1 … ak)` | operator `name` applied to k arguments |

Expressions are immutable nested tuples, so they hash and compare natively — important both in the enumerator's hot loop and in the compiler's pattern matching. The **size** of an expression is its number of nodes; size is the cost measure of the search.

### Concrete syntax

```
expr   ::= input | const | fvalue | hole | "(" name expr* ")"
input  ::= "x" digits
const  ::= integer | "#t" | "#f" | char
char   ::= "'" c "'"                 escapes: '\'' and '\\'
fvalue ::= "&" name
hole   ::= "?" digits
```

Examples (hand-written, valid ACR; outputs checked with the interpreter):

| Program | Size | Meaning |
|---|---|---|
| `(reverse (sort x0))` | 3 | sort in descending order |
| `(inc (square x0))` | 3 | n² + 1 |
| `(count (gt_k 2) x0)` | 4 | how many elements are greater than 2 |
| `(map &reverse (transpose x0))` | 4 | rotate a grid 90° clockwise |
| `(map &upper (filter &is_alpha x0))` | 5 | keep the letters, upper-cased |
| `(map (mapf (plus_k 2)) x0)` | 5 | add 2 to every cell of a grid |
| `(sum (map &square (filter &is_pos x0)))` | 6 | sum of the squares of the positive elements |
| `(take 2 (reverse (sort (map &square x0))))` | 7 | the two largest squares |
| `(map (plus_k x0) x1)` | 4 | add the first input to every element of the second |

### Persistent identifiers

`concept_id(expr, kind)` is the first 16 hexadecimal digits of SHA-1 over `"<kind>:<s-expression>"`. It is stable across runs and machines, so memory refers to programs (`prog:<id>`) and abstractions (named `abs_` + 6 hexadecimal digits of their content identifier) by content.

## The innate operators (61)

These are the primitives every Atlas Genesis instance is born with ([`operators.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/representation/operators.py)). Each has a polymorphic signature, a pure implementation and an English gloss used for explanations.

### Integer arithmetic (14)

| Operators | Type | Notes |
|---|---|---|
| `add`, `sub`, `mul` | `int, int -> int` | result checked against the integer bound |
| `div`, `mod` | `int, int -> int` | floor division and Python modulo; error on zero |
| `max2`, `min2` | `int, int -> int` | |
| `inc`, `dec`, `double`, `square` | `int -> int` | result checked against the integer bound |
| `halve` | `int -> int` | floor division by 2 |
| `negate`, `abs` | `int -> int` | |

### Predicates and logic (11)

| Operators | Type | Notes |
|---|---|---|
| `is_even`, `is_odd`, `is_pos`, `is_neg`, `is_zero` | `int -> bool` | |
| `eq` | `a, a -> bool` | polymorphic equality, including lists |
| `lt`, `gt` | `int, int -> bool` | |
| `not` | `bool -> bool` | |
| `and`, `or` | `bool, bool -> bool` | |

### Sequences — polymorphic over integers, strings and grids (18)

| Operators | Type | Notes |
|---|---|---|
| `length` | `[a] -> int` | |
| `reverse`, `sort`, `unique` | `[a] -> [a]` | `unique` keeps first occurrences, in order |
| `head`, `last` | `[a] -> a` | error on an empty list |
| `tail`, `init` | `[a] -> [a]` | error on an empty list |
| `take`, `drop` | `int, [a] -> [a]` | error on a negative count |
| `append` | `[a], [a] -> [a]` | length checked |
| `cons` | `a, [a] -> [a]` | length checked |
| `sum`, `maximum`, `minimum` | `[int] -> int` | `maximum` / `minimum` error on an empty list |
| `range` | `int -> [int]` | `0 … n−1`, requires 0 ≤ n ≤ 64 |
| `flatten` | `[[a]] -> [a]` | length checked |
| `transpose` | `[[a]] -> [[a]]` | requires a non-empty rectangular grid |

### Higher-order operators and function constructors (11)

| Operators | Type |
|---|---|
| `map` | `(a -> b), [a] -> [b]` |
| `filter` | `(a -> bool), [a] -> [a]` |
| `count` | `(a -> bool), [a] -> int` |
| `compose` | `(b -> c), (a -> b) -> (a -> c)` |
| `plus_k`, `times_k` | `int -> (int -> int)` |
| `eq_k` | `a -> (a -> bool)` |
| `gt_k`, `lt_k` | `int -> (int -> bool)` |
| `not_f` | `(a -> bool) -> (a -> bool)` |
| `mapf` | `(a -> b) -> ([a] -> [b])` |

### Characters (7)

| Operators | Type |
|---|---|
| `upper`, `lower` | `char -> char` |
| `is_upper`, `is_lower`, `is_digit`, `is_alpha`, `is_space` | `char -> bool` |

**Leaves.** Every search can use the task inputs, the integer constants `0`, `1`, `2`, `3`, the space character `' '`, and every unary operator as a function value (`&name`) at the types relevant to the task.

**Learned abstractions are operators too.** An abstraction carries its ACR body, a polymorphic signature and a compiled closure, and the engine treats it exactly like an innate operator, at cost 1. An abstraction without parameters behaves as a lazily evaluated, cached constant; a unary abstraction can be passed as a function value (`&abs_…`) to `map`, `filter` or `count` — which is how an abstraction learned on lists can act on the rows of a grid (see [Adaptive Cognitive Compilation](https://github.com/sesantanajr/Atlas-Genesis/wiki/Adaptive-Cognitive-Compilation)).

## Semantics and the sandbox

An expression is compiled once into nested Python closures built only from whitelisted operator implementations — no `eval`, no `exec`, no access to the host (enforced by static tests). The compiled closure is reused for every example, for validation, for reuse and for simulation.

| Limit | Value | Enforced by |
|---|---|---|
| `MAX_INT` | \|n\| ≤ 10⁹ | arithmetic that can grow a value (`add`, `sub`, `mul`, `inc`, `dec`, `double`, `square`, `sum`, `plus_k`, `times_k`) |
| `MAX_LEN` | 256 elements | operators that can lengthen a list (`append`, `cons`, `flatten`) |
| `MAX_RANGE` | 64 | `range` |

Exceeding a limit, or applying a partial operation outside its domain (`head` of an empty list, division by zero, `transpose` of a ragged grid, a case mapping that is not one character), raises `EvalError`. The enumerator treats such a candidate as non-existent.

**Termination.** The ACR has no recursion, no loops other than `map`, `filter` and `count` over finite lists, and function values are built only from terminating operators. Every evaluation therefore terminates, either with a value or with `EvalError`.

## Expressiveness limits (v0.1)

The specification asks for the limits of the representation to be assessed explicitly. In v0.1 they are:

- **No lambda abstraction or variable binding.** Function values come only from unary operators and the constructors above. A function that refers to two inputs at once — "add the corresponding element of the other list" — cannot be built.
- **No folds, scans, zips or index-based combinators.** Prefix sums, element-wise operations on two lists and sorting by a key are not expressible for lists of arbitrary length.
- **No general recursion** and no iteration to a fixed point.
- **No sharing.** A repeated sub-expression is written, evaluated and counted twice: `(append ?0 (reverse ?0))` pays for both occurrences unless it is compiled into an abstraction.
- **Three base types only.** No reals, records, maps, sets, symbols or probability distributions. Uncertainty lives outside the ACR, in memory (confidence, epistemic status).
- **No natural-language nuance.** Requests reach the ACR only as examples in a controlled syntax.

These restrictions keep the language small, total and fast to enumerate. Lifting them — lambdas or folds, richer types, canonicalisation with e-graphs — is the ACR v0.2 agenda in the [Roadmap](https://github.com/sesantanajr/Atlas-Genesis/wiki/Roadmap), to be justified by measurement like any other change.
