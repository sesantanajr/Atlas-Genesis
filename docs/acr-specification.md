# Atlas Cognitive Representation (ACR) — Specification v0.1

| | |
|---|---|
| **Status** | Normative for `atlas_genesis` 0.1.x |
| **Reference implementation** | `atlas_genesis/representation/` (`types.py`, `expr.py`, `operators.py`, `interpreter.py`), `atlas_genesis/sandbox/limits.py`, `atlas_genesis/compiler/` (`abstraction.py`, `library.py`) |
| **Conformance** | An implementation conforms if, for every expression, it accepts and prints the syntax of §5, assigns the types of §6, and produces the same values (or fails) as §7 and §10 prescribe. |
| **Related** | [Architecture](architecture.md) · [Runtime](runtime.md) · [ADR 0003 — ACR as typed combinators](adr/0003-acr-typed-combinators.md) |

---

## 1. Purpose and design goals

ACR is the internal representation in which Atlas Genesis reasons. Problems
are given as ACR values. Hypotheses, solutions, learned concepts
(abstractions) and world-model action effects are ACR expressions. As spec §6
requires, ACR is not compressed natural language, not JSON and not a token
sequence: it is a small, typed, executable combinator language.

Design goals, in priority order:

1. **Executable and total.** Every expression can be run, and every run
   terminates within bounded values (§7, §12).
2. **Typed and polymorphic.** A first-order polymorphic type system lets one
   operator, or one learned abstraction, apply to integers, strings and
   grids alike. This is what makes cross-domain reuse possible.
3. **Uniform.** A learned abstraction is an operator of the same kind as a
   primitive. The reasoning engine does not distinguish innate from acquired
   knowledge.
4. **Content-addressed.** Identity derives from a canonical text form (§9).
5. **Cheap in the hot loop.** Expressions are nested Python tuples (hashed
   and compared in C), and evaluation uses closures compiled once (§7).

Coverage of the representation features that spec §6 asks to investigate:

| Spec §6 item | ACR v0.1 |
|---|---|
| Semantic identifiers | ✓ `concept_id` (content hash, §9) |
| References to persistent concepts | ✓ abstraction names (`abs_…`) resolve to entries of a versioned library |
| Logical operators | ✓ `not`, `and`, `or`, predicates, `not_f` |
| Symbolic expressions, hierarchical structures | ✓ nested expressions; abstractions defined in terms of other abstractions |
| Executable operations | ✓ every expression is executable |
| Relational representations | ✗ not in ACR. Relations live in the substrate (`edges`, `facts`; see [Architecture §7](architecture.md#7-persistence)). |
| Latent states | ✗ |
| Mathematical constraints | ✗ no constraint language; only the value limits of §3.3 |
| Probabilistic representations | ✗ confidence is metadata of a result, not part of an expression |

---

## 2. Types

### 2.1 Grammar

```ebnf
type      = atom , [ "->" , type ] ;          (* "->" associates to the right *)
atom      = "int" | "bool" | "char"
          | "[" , type , "]"                  (* homogeneous list *)
          | "(" , type , ")"
          | variable ;
variable  = ident ;                           (* any identifier other than int, bool, char *)
ident     = idchar , { idchar } ;
idchar    = letter | digit | "_" ;
```

The printer (`types.show`) puts parentheses around a function type only
when it is the argument of another arrow: `(a -> b) -> [a] -> [b]`.
`types.parse` accepts exactly what `show` prints, and the round trip is
tested.

### 2.2 Internal encoding

| Type | Python value |
|---|---|
| `int`, `bool`, `char` | the strings `'int'`, `'bool'`, `'char'` |
| `[T]` | `('list', T)` |
| `A -> B` | `('fn', A, B)`. Functions are unary; several inputs are expressed by operator arity, not by currying. |
| type variable `a` | `('var', 'a')` |

Types are hashable Python values. The enumerator uses them as dictionary
keys.

### 2.3 Unification

`unify(a, b, s)` extends a substitution `s` (a dict from variable names to
types) so that `a` and `b` become equal, or returns `None` if that is
impossible. It is syntactic first-order unification:

- `resolve` follows variable bindings.
- A variable unifies with any type that does not contain it (**occurs
  check**: `a` does not unify with `[a]`).
- Constructors unify component-wise when the tag and arity agree.
- Substitutions are copied on write, so a failed branch never corrupts the
  caller's substitution.

`substitute(t, s)` applies a substitution completely. Every *use* of a
polymorphic operator is instantiated with fresh variable names
(`Fresh.instantiate`), giving rank-1 (prenex) polymorphism without
`let`.

### 2.4 Anti-unification of types

`antiunify(a, b, table)` computes the least general generalisation of two
types:

- equal concrete types are kept;
- types with the same constructor and arity are generalised component-wise;
- any other pair `(a, b)` is replaced by a type variable. The variable is
  **shared through `table`**, so the same disagreement pair always maps to
  the same variable.

`generalize_signatures(sigs)` folds `antiunify` over a list of signatures
(tuples of types), with a fresh table at each step, then canonicalises the
variables. For first-order terms the iterated pairwise generalisation equals
the least general generalisation of the whole set, up to variable renaming.
Example: `([int] → [int])` and `([char] → [char])` generalise to
`([a] → [a])`, not to `([a] → [b])`.

### 2.5 Canonical variable names

`canonical_vars(types)` renames variables to `a, b, c, …` in order of
first appearance (pre-order over the tuple). From the 27th variable on,
names are `t26`, `t27`, …. Signatures are stored and printed in this
canonical form.

### 2.6 Types of values

`type_of_value(v)` infers the type of a runtime value:

| Value | Type |
|---|---|
| `True` / `False` (checked before `int`) | `bool` |
| Python `int` | `int` |
| string of length 1 | `char` |
| tuple | `[T]`, where `T` unifies the types of all elements. The empty tuple has type `[a]`; a heterogeneous tuple is a `TypeError`. |

A `Task` infers each input type and the output type by unifying the types
of the values in its examples (`unify_value_types`). Variables that stay
unresolved, for example from all-empty lists, default to `int`.

### 2.7 First-order discipline

Function types occur only in explicit function slots. When an operator is
applied (`Operator.match`; in the search also `Enumerator._first_order`):

1. a parameter declared as a function type `A -> B` may be instantiated
   only with a function whose domain and codomain contain no function
   type;
2. any other parameter must be instantiated with a type that contains no
   function type;
3. the result type must be concrete. A list result must not contain
   function types, and a function result must have a function-free domain
   and codomain.

Consequences: there are no lists of functions, no functions over functions
as values, and task inputs and outputs are never functions.

---

## 3. Values

### 3.1 Value domain

| ACR type | Runtime representation | Notes |
|---|---|---|
| `int` | Python `int` | exact integers; results of growing operations are bounded (§3.3) |
| `bool` | Python `bool` | distinct from `int` for typing purposes |
| `char` | `str` of length 1 | |
| `[T]` | `tuple` | immutable and hashable, so values can be keys in the observational-equivalence set |
| "string" | `[char]`, a tuple of 1-character strings | there is no separate string type |
| "grid" | `[[T]]`, a tuple of tuples | rectangularity is not part of the type; only `transpose` requires it |
| `A -> B` | Python callable | exists only during evaluation, as an operator argument or result |

### 3.2 Normalisation of user data

`core.task.normalize_value` maps user-facing data to ACR values. `bool` and
`int` are kept. Lists and tuples become tuples, recursively. A string of
length other than 1 becomes a tuple of characters. A string of length 1 is
ambiguous (a character, or a one-letter string), and is resolved by context:

- **Across examples** (`normalize_column`, used by `Task.from_pairs` and by
  the controlled-language parser): at each position — every input slot and
  the output — if any example has a string of length other than 1 there,
  every string at that position is read as a string; otherwise they are
  characters. `"abc" -> "cba"; "Q" -> "Q"` is a string task.
- **Inside one list**: if any element is a string of length other than 1,
  all string elements are read as strings, so `["hi", "a"]` is `[[char]]`.
- Otherwise a one-character string is a `char`.

### 3.3 Sandbox limits

| Constant | Value | Checked by | Applies to |
|---|---|---|---|
| `MAX_INT` | 10⁹ | `check_int` (values must lie in [−10⁹, 10⁹]) | results of `add`, `sub`, `mul`, `inc`, `dec`, `double`, `square`, `sum`, and of functions built by `plus_k` and `times_k` |
| `MAX_LEN` | 256 | `check_list` | results of `append`, `cons`, `flatten` |
| `MAX_RANGE` | 64 | `range` | the argument of `range` |

No other operator can leave these bounds when its arguments are within them.
Task inputs themselves are not checked. A violation raises `EvalError`.

---

## 4. Expressions (abstract syntax)

Expressions are immutable nested tuples:

| Form | Tuple | Printed as | Meaning |
|---|---|---|---|
| Input | `('$x', i)` | `x0`, `x1`, … | the i-th task input |
| Constant | `('$c', v)` | `3`, `-1`, `#t`, `#f`, `'a'` | an `int`, `bool` or `char` literal |
| Function value | `('$f', name)` | `&square` | a **unary** operator used as a value |
| Hole | `('$h', i)` | `?0`, `?1`, … | the i-th parameter of a template |
| Application | `(name, e1, …, ek)` | `(name e1 … ek)` | operator `name` applied to k ≥ 0 arguments (k = 0 only for closed abstractions) |

Operator names never start with `$` (`expr.app` raises `ValueError`). A
tuple is therefore a leaf exactly when `e[0][0] == '$'`.

- **Size** (`expr.size`): leaves count 1, and an application counts 1 plus
  the sizes of its arguments. Size is the *cost* the enumerator orders
  programs by, and a learned abstraction costs 1 like any operator.
- **Depth** (`expr.depth`): leaves have depth 1.
- A **program** contains inputs and no holes. A **template** contains holes
  and no inputs.

---

## 5. Concrete syntax

### 5.1 Grammar

```ebnf
expr        = input | hole | fvalue | constant | application ;
application = "(" , name , { ws , expr } , ")" ;
input       = "x" , digits ;
hole        = "?" , digits ;
fvalue      = "&" , name ;
constant    = integer | boolean | character ;
integer     = [ "-" ] , digits ;
boolean     = "#t" | "#f" ;
character   = "'" , plainchar , "'"            (* any character except ' and \ *)
            | "'" , "\" , anychar , "'" ;      (* escaped form *)
name        = namechar , { namechar } ;        (* must not start with "$" *)
namechar    = ? any character except whitespace, "(" and ")" ? ;
digits      = digit , { digit } ;
ws          = ? one or more whitespace characters ? ;
```

Tokenisation (`expr._tokenize`): a token is `(`, `)`, a character literal
(3 characters, or 4 with an escape), or a maximal run of characters that
are neither whitespace nor parentheses. Whitespace next to parentheses is
optional. An atom is classified in this order: character literal, `#t` or
`#f`, `&name`, `?digits`, `x` followed by digits, integer. Anything else is
an error. The first token after `(` is always the operator name.

The reference parser is permissive in a few edge cases (for example, it
accepts any token that Python's `int()` accepts as an integer). Conforming
producers emit only the canonical form below.

### 5.2 Canonical printing

`to_sexpr` prints exactly one space between elements, nothing after `(` or
before `)`, integers in decimal with a leading `-` for negatives, `#t`/`#f`
for booleans, and characters in single quotes. Only `'` and `\` are escaped
(`'\''` and `'\\'`). A nullary application prints as `(name)`.

Properties, both tested:
`parse_sexpr(to_sexpr(e)) == e` for every expression, and
`to_sexpr(parse_sexpr(s))` is the canonical form of `s`, so identity (§9)
does not depend on whitespace.

### 5.3 Examples

ACR has no comment syntax. The text after `;` below is annotation only.

```
(reverse (sort x0))
(map &upper (filter &is_alpha x0))
(filter (not_f (eq_k ' ')) (cons '\'' x0))     ; [char] -> [char]:  "a b" ↦ "'ab"
(count (gt_k -3) x0)                           ; [int] -> int:  [-5, 0, 2] ↦ 2
(and #t (eq x0 x1))
(take ?0 (reverse (sort ?1)))        ; a template
```

---

## 6. Typing rules

Let Γ be the task's input types `(τ0, …, τn−1)` and Δ the parameter types
of a template.

```
(Input)   Γ ⊢ xi : Γ(i)                    (Hole)   Δ ⊢ ?i : Δ(i)

(Const)   ⊢ n : int    (n an integer)      ⊢ #t, #f : bool      ⊢ 'c' : char

(FunVal)  f has arity 1 and signature p → r      (p', r') a fresh instance of (p, r)
          ──────────────────────────────────────────────────────────────────────
                                ⊢ &f : p' → r'

(App)     f : (p1, …, pk) → r      (p1', …, pk', r') a fresh instance
          Γ, Δ ⊢ ei : τi  (i = 1..k)        θ = mgu{ p1' = τ1, …, pk' = τk }
          ──────────────────────────────────────────────────────────────────────
                         Γ, Δ ⊢ (f e1 … ek) : θ(r')
```

Side conditions: the first-order discipline of §2.7 applies to every
`θ(pi')` and to `θ(r')`. In the search, `θ(r')` must also be concrete.

The rules have two implementations:

- **Bottom-up, concrete** (`Operator.match`, used by the enumerator): the
  argument types are already concrete, and the result is cached per tuple
  of argument types. A unary operator used as a value is instantiated
  (`Enumerator._instantiations`) at every *relevant type* of the task: `int`,
  `bool`, the input and output types, and their element types, recursively.
- **Constraint-based** (`compiler.abstraction.infer`, used for templates):
  holes get fresh type variables, and unification accumulates a
  substitution. This is how abstraction signatures are inferred (§8.4).

---

## 7. Evaluation semantics

### 7.1 Compilation to closures

`compile_program(e, lib)` returns `f(*inputs)`, and
`compile_template(body, lib)` returns `f(*args)`. Each node becomes one
Python closure, built once and reused for every evaluation. This matters
because the same program is evaluated many times: on examples, on hidden
examples, on probes, and during simulation. No `eval`, `exec` or
`compile` is used. A closure can only call implementations of operators
that exist in the library.

### 7.2 Rules

With ρ the tuple of inputs (for a program) or of arguments (for a template):

| Expression | Value | Compile-time errors |
|---|---|---|
| `xi` in a program, `?i` in a template | `ρ[i]` | a hole inside a program, or an input inside a template, raises `EvalError` |
| constant `c` | `c` | — |
| `&f` | the implementation of `f` | `EvalError` if `f` is not unary; `KeyError` if `f` is unknown |
| `(f e1 … ek)` | `impl_f(⟦e1⟧ρ, …, ⟦ek⟧ρ)` | `EvalError` on an arity mismatch; `KeyError` if `f` is unknown |

Evaluation is **strict** (call by value), and arguments are evaluated left
to right, each exactly once. `and` and `or` evaluate both arguments.
Function values at runtime are Python callables, which the higher-order
operators apply element-wise. An abstraction's implementation is its
compiled template. A nullary abstraction is a thunk evaluated once and
cached.

### 7.3 Failure

Partial operations and sandbox violations raise `EvalError`. The cases are
division or modulo by zero, an empty list where an element is needed,
negative `take`/`drop`, `range` outside [0, 64], empty, zero-width or ragged
grids in `transpose`, case mappings that do not yield one character, and the
limits of §3.3. Well-typed programs are not expected to raise other
exceptions, but evaluators treat *any* exception as failure:

- `run(e, inputs, lib)` raises;
- `safe_run(e, inputs, lib, default=None)` returns `default` on any
  exception;
- the enumerator treats a failing candidate as non-existent: it enters no
  bank, but it still counts as one evaluated candidate.

### 7.4 Totality

**Claim.** For every library that v0.1 can build and every well-formed
program, evaluation terminates, either with a value or with an exception.

*Sketch.*

1. Each base operator terminates on every argument. Each is a constant-time
   step or a single bounded pass over finite tuples (`sort` is
   O(n log n)), and higher-order operators call their function argument
   once per element.
2. Function values are either unary operators or values built by
   `plus_k`, `times_k`, `eq_k`, `gt_k`, `lt_k`, `not_f`, `mapf` and
   `compose`, which only wrap existing callables. By induction on their
   construction, applying them terminates.
3. An abstraction is compiled against the library *before* it is added, so
   its body can refer only to earlier operators. The "refers to" relation
   is acyclic (no recursion through names), and by induction along it every
   abstraction terminates.
4. Closures evaluate each sub-expression once, so evaluation terminates by
   structural induction.

The limits of §3.3 also bound the cost of each step. ∎

---

## 8. Templates and abstractions

### 8.1 From programs to templates

`to_template(e) = canonical_holes(replace_inputs_with_holes(e, start=10000))`.
Every distinct input becomes a distinct hole, so templates are closed. Holes
are then renumbered `?0 … ?k−1` in order of first pre-order appearance.

### 8.2 Valid templates

`valid_template(t)` requires that:

- `t` is an application with at least one argument;
- it has at most `MAX_HOLES = 3` distinct holes;
- it has a **non-hole size** (number of non-hole nodes) of at least 2.

### 8.3 Anti-unification, matching and rewriting

- `anti_unify(a, b, table)` is the least general generalisation of two
  expressions (Plotkin 1970, Reynolds 1970). Identical sub-expressions are
  kept. Applications with the same head and arity are generalised
  argument-wise. Any other pair becomes a hole, shared per disagreement
  pair. For example, `(take 2 (reverse (sort x0)))` and
  `(take 3 (reverse (sort x0)))` give `(take ?0 (reverse (sort ?1)))` after
  `to_template`.
- `match(template, e, binding)` is first-order matching. A repeated hole
  must bind to identical sub-expressions.
- `rewrite(e, template, name, arity)` replaces the outermost,
  non-overlapping instances of `template` with `(name args…)`, top-down,
  and recurses into the bound arguments. Rewriting preserves semantics
  (tested in `tests/test_compiler.py`).

### 8.4 Signature inference

The signature of a template is inferred from its **use sites**, not from
the template alone:

1. For each occurrence of the template in a corpus program,
   `occurrence_signature` infers the types of the bound arguments and of
   the result, given that task's input types.
2. `template_signature` generalises all use-site signatures with
   `generalize_signatures` (§2.4).
3. It checks that the body type-checks under the generalised signature, and
   canonicalises the variables.
4. It rejects the template if an occurrence is ill-typed, if the body fails
   that check, or if a parameter that is not a function type contains one
   (§2.7).

An abstraction learned on integer lists and character lists is therefore
polymorphic (`[a] -> [a]`), and it is later instantiated at grid rows.

### 8.5 Abstraction operators

`compiler.library.make_abstraction(body, params, ret, lib)` returns an
`Operator` with these fields:

| Field | Value |
|---|---|
| `kind` | `'abstraction'` |
| `name` | `'abs_' + concept_id(body, 'abstraction')[:6]` (§9.2) |
| `params`, `ret` | the inferred signature |
| `fn` | `compile_template(body, lib)`, or a cached thunk when there are no parameters |
| `body` | the template |
| `gloss` | `name({0}, …)`, used by the English renderer |
| `meta` | `gain` (MDL gain), `tasks` (up to 50 task names), `uses` (number of corpus programs it rewrote), `round` (consolidation round), `archived` |

A unary abstraction can also be used as a function value (`&abs_…`). An
archived abstraction is not offered to the search (`Library.operators()`),
but it stays resolvable, so stored programs that use it keep running.

---

## 9. Identity, versioning and serialisation

### 9.1 Concept identifiers

```
concept_id(e, kind="expr") = hex( SHA-1( kind ":" to_sexpr(e) ) )[0:16]
```

| Expression | Kind | `concept_id` |
|---|---|---|
| `(reverse (sort x0))` | `expr` | `6e804c104a7b4a49` |
| `(reverse (sort ?0))` | `abstraction` | `45e3c6783d9a134e` |
| `(append ?0 (reverse ?0))` | `abstraction` | `c1ae816b4b18b88c` |

Substrate node identifiers are built from these: `prog:<concept_id>` for
programs, `abs:<name>` for abstractions, and `task:<Task.signature()>` for
tasks.

`Task.signature()` is the first 20 hex characters of a SHA-1 over the input
type names, the output type name and the examples sorted by `repr`. It does
not depend on example order and changes with any value or type. It is the
key of exact episodic recall. `Task.type_signature()` is the string
`(τ1, …, τn) -> ρ`, which is the key of procedure reuse.

### 9.2 Abstraction names

Names are `abs_` followed by the first **6 hex characters** (24 bits) of the
abstraction's concept ID, for example `abs_45e3c6` and `abs_c1ae81`. A
collision between two different bodies is *detected*, not silent:
`Library` raises `ValueError("duplicate operator name")`. By the birthday
bound, the probability of any collision among 100 abstractions is about
3 × 10⁻⁴. Widening the prefix would rename every abstraction, which is a
breaking change (§13).

### 9.3 Library versions

```
version = "base"                                   if there are no abstractions
version = hex( SHA-1( ⨁ over abstractions sorted by name:
                       name ‖ to_sexpr(body) ‖ ("A" if archived else "-") ) )[0:12]
```

For example, the base library plus `abs_c1ae81` has version
`ae136091da4f`. The version covers names, bodies and archive flags. It does
**not** cover inferred signatures or metadata. Within one database a body is
never promoted twice, but two different databases can hold the same body
with different signatures under the same version string. Version strings are
therefore identifiers within a database, not complete fingerprints.

### 9.4 Serialisation

A library is serialised as an ordered list of records:

```json
{"name": "abs_c1ae81", "body": "(append ?0 (reverse ?0))",
 "params": ["[a]"], "ret": "[a]",
 "meta": {"gain": 9.0, "tasks": ["…"], "uses": 5, "round": 1}}
```

(The `meta` values above are illustrative.) Records are stored in creation
order in `library_versions.records`. `Library.from_records` recompiles each
body against the library built so far, so dependencies between
abstractions resolve. Programs are stored in episodes as canonical
s-expressions. Example values are stored as JSON lists, and
`Memory.task_from_row` restores them as tuples using the stored types.

---

## 10. Base operator reference

There are 61 base operators in 5 families. In the gloss column, A and B
stand for the first and second argument (`{0}` and `{1}` in the gloss
templates). In the signatures, `(p1, p2) -> r` lists the parameters of a
multi-argument operator. *Checked* means the result is tested against the
limits of §3.3.

### 10.1 Integer arithmetic (14)

| Operator | Signature | Gloss | Semantics and errors |
|---|---|---|---|
| `add` | `(int, int) -> int` | A plus B | checked |
| `sub` | `(int, int) -> int` | A minus B | checked |
| `mul` | `(int, int) -> int` | A times B | checked |
| `div` | `(int, int) -> int` | A divided by B | floor division; `EvalError` if B = 0 |
| `mod` | `(int, int) -> int` | A modulo B | Python `%` (the result has the sign of B); `EvalError` if B = 0 |
| `max2` | `(int, int) -> int` | the larger of A and B | |
| `min2` | `(int, int) -> int` | the smaller of A and B | |
| `inc` | `int -> int` | A plus one | checked |
| `dec` | `int -> int` | A minus one | checked |
| `double` | `int -> int` | twice A | checked |
| `halve` | `int -> int` | half of A | floor: `halve(-3) = -2` |
| `square` | `int -> int` | A squared | checked |
| `negate` | `int -> int` | minus A | |
| `abs` | `int -> int` | the absolute value of A | |

### 10.2 Predicates and logic (11)

| Operator | Signature | Gloss | Semantics and errors |
|---|---|---|---|
| `is_even` | `int -> bool` | A is even | |
| `is_odd` | `int -> bool` | A is odd | `A % 2 == 1`, which is true for negative odd numbers |
| `is_pos` | `int -> bool` | A is positive | A > 0 |
| `is_neg` | `int -> bool` | A is negative | A < 0 |
| `is_zero` | `int -> bool` | A is zero | |
| `eq` | `(a, a) -> bool` | A equals B | structural equality at any first-order type |
| `lt` | `(int, int) -> bool` | A is less than B | |
| `gt` | `(int, int) -> bool` | A is greater than B | |
| `not` | `bool -> bool` | not A | |
| `and` | `(bool, bool) -> bool` | A and B | both arguments are evaluated |
| `or` | `(bool, bool) -> bool` | A or B | both arguments are evaluated |

### 10.3 Sequences, polymorphic over integers, strings and grids (18)

| Operator | Signature | Gloss | Semantics and errors |
|---|---|---|---|
| `length` | `[a] -> int` | the length of A | |
| `reverse` | `[a] -> [a]` | A reversed | |
| `sort` | `[a] -> [a]` | A sorted | ascending: integers numerically, characters by code point (upper case before lower case), lists lexicographically, `#f < #t` |
| `head` | `[a] -> a` | the first element of A | `EvalError` on `[]` |
| `last` | `[a] -> a` | the last element of A | `EvalError` on `[]` |
| `tail` | `[a] -> [a]` | A without its first element | `EvalError` on `[]` |
| `init` | `[a] -> [a]` | A without its last element | `EvalError` on `[]` |
| `take` | `(int, [a]) -> [a]` | the first A elements of B | `EvalError` if A < 0; returns all of B if A ≥ length |
| `drop` | `(int, [a]) -> [a]` | B without its first A elements | `EvalError` if A < 0 |
| `append` | `([a], [a]) -> [a]` | A followed by B | length checked |
| `cons` | `(a, [a]) -> [a]` | A prepended to B | length checked |
| `unique` | `[a] -> [a]` | A without duplicates | keeps first occurrences, in order |
| `sum` | `[int] -> int` | the sum of A | checked; `sum [] = 0` |
| `maximum` | `[int] -> int` | the maximum of A | `EvalError` on `[]` |
| `minimum` | `[int] -> int` | the minimum of A | `EvalError` on `[]` |
| `range` | `int -> [int]` | the numbers from 0 below A | `[0, …, A−1]`; `EvalError` if A < 0 or A > 64 |
| `flatten` | `[[a]] -> [a]` | A flattened | concatenation of the rows; length checked |
| `transpose` | `[[a]] -> [[a]]` | A transposed | `EvalError` on empty, zero-width or ragged grids |

### 10.4 Higher-order operators and function builders (11)

| Operator | Signature | Gloss | Semantics |
|---|---|---|---|
| `map` | `(a -> b, [a]) -> [b]` | A applied to each element of B | |
| `filter` | `(a -> bool, [a]) -> [a]` | the elements of B for which A | |
| `count` | `(a -> bool, [a]) -> int` | how many elements of B satisfy A | |
| `compose` | `(b -> c, a -> b) -> (a -> c)` | A after B | `(compose f g)(y) = f(g(y))` |
| `plus_k` | `int -> (int -> int)` | add A | `y ↦ y + A`, checked |
| `times_k` | `int -> (int -> int)` | multiply by A | `y ↦ y · A`, checked |
| `eq_k` | `a -> (a -> bool)` | equal to A | `y ↦ (y = A)` |
| `gt_k` | `int -> (int -> bool)` | greater than A | `y ↦ (y > A)` |
| `lt_k` | `int -> (int -> bool)` | less than A | `y ↦ (y < A)` |
| `not_f` | `(a -> bool) -> (a -> bool)` | not (A) | `y ↦ ¬A(y)` |
| `mapf` | `(a -> b) -> ([a] -> [b])` | (A on every element) | `t ↦ map A t` |

### 10.5 Characters (7)

| Operator | Signature | Gloss | Semantics and errors |
|---|---|---|---|
| `upper` | `char -> char` | A in upper case | `EvalError` if the mapping is not one character (for example, `ß`) |
| `lower` | `char -> char` | A in lower case | same |
| `is_upper` | `char -> bool` | A is upper case | `str.isupper` |
| `is_lower` | `char -> bool` | A is lower case | `str.islower` |
| `is_digit` | `char -> bool` | A is a digit | `str.isdigit` |
| `is_alpha` | `char -> bool` | A is a letter | `str.isalpha` |
| `is_space` | `char -> bool` | A is a space | `str.isspace` |

### 10.6 Base constants

The search uses `BASE_CONSTANTS` as leaves: `int` → `0, 1, 2, 3`, and
`char` → `' '` (space). The space is offered only when `char` is a relevant
type of the task. The search has no Boolean constants, although `#t` and
`#f` are valid syntax. Parsed programs may contain any integer, Boolean or
character constant.

---

## 11. Worked examples

**1. Sort descending.**

```
task      [3, 1, 2] -> [3, 2, 1];  [5, 9, 1, 7] -> [9, 7, 5, 1]
program   (reverse (sort x0))                      size 3, depth 3
typing    x0 : [int];  sort : [a] -> [a] with θ = {a ↦ int} ⇒ (sort x0) : [int];  same for reverse
value     (3, 1, 2) ↦ (3, 2, 1)
identity  concept_id = 6e804c104a7b4a49  →  substrate node prog:6e804c104a7b4a49
English   "the input sorted reversed"
```

**2. Text filter.**

```
program   (map &upper (filter &is_alpha x0))       size 5, depth 3     [char] -> [char]
typing    &is_alpha : char -> bool;  &upper : char -> char (instantiated at relevant types)
value     "a1b c" ↦ "ABC"
English   "upper applied to each element of the elements of the input for which is alpha"
```

**3. Grid rotation, 90° clockwise.**

```
program   (transpose (reverse x0))                 size 3     [[int]] -> [[int]]
value     [[1, 2], [3, 4]] ↦ [[3, 1], [4, 2]]
note      (map &reverse (transpose x0)) is equivalent but has size 4, so smallest-first
          search finds the size-3 program first.
```

**4. Anti-unification.**

```
(take 2 (reverse (sort x0)))  ⊓  (take 3 (reverse (sort x0)))  =  (take ?0 (reverse (sort ?1)))
non-hole size 3, 2 holes → valid template
```

**5. An abstraction, and its use inside `map` (illustrative).** Suppose the
consolidation corpus holds the programs `(append x0 (reverse x0))` for two
integer-list tasks and one string task. Then:

```
template              (append ?0 (reverse ?0))
use-site signatures   ([int] -> [int]), ([char] -> [char])   ⇒ generalised: [a] -> [a]
name                  abs_c1ae81                    library version (base + it): ae136091da4f
record                {"name": "abs_c1ae81", "body": "(append ?0 (reverse ?0))", "params": ["[a]"], "ret": "[a]", …}
```

On the grid task "mirror every row", `[[1, 2], [3, 4]] → [[1, 2, 2, 1], [3, 4, 4, 3]]`:

```
with the abstraction   (map &abs_c1ae81 x0)                                       size 3
base library only      (transpose (append (transpose x0) (reverse (transpose x0))))  size 7
```

Here `&abs_c1ae81` is instantiated at `[int] -> [int]`, one grid row. The
test `test_abstraction_transfers_to_another_domain` checks that the base
library needs more than 10× the candidates of the richer library on this
task. The English rendering is "abs_c1ae81 applied to each element of the
input", and the body of `abs_c1ae81` renders as "A followed by A reversed".

---

## 12. Expressiveness and its limits

Spec §6 asks for a formal evaluation of ACR's expressive limits.

1. **Every program terminates** (§7.4). ACR is therefore *not*
   Turing-complete. General recursion, unbounded iteration, fixpoints and
   search cannot be expressed inside a program; the reasoning engine
   performs search *over* programs.
2. **There is no variable binding (no lambda).** The function values of the
   base library are unary operators and the results of the eight builders
   (`plus_k`, `times_k`, `eq_k`, `gt_k`, `lt_k`, `not_f`, `mapf`, `compose`).

   **Proposition.** Every base-library function value has the form
   `y ↦ h_m(…h_1(y)…)`, where each step `h_i` may depend on the task inputs
   but not on `y`. *Proof:* by induction on construction. Unary
   operators are single steps. The builders capture values computed from
   task inputs (for example `(plus_k (length x0))`) and use `y` once.
   `not_f` and `mapf` add one step, and `compose` concatenates two chains. ∎

   Consequently, a transformation that uses its argument twice, such as
   `r ↦ r ++ reverse(r)`, is **not** a base function value. `map`,
   `filter` and `count` can apply it only if it is learned as a unary
   abstraction (`&abs_c1ae81` above), or through a detour that avoids
   `map` when one exists (the 7-node program above). Library learning
   therefore does more than shorten programs: unary abstractions **extend
   the space of function values**.
3. **There are no binary function values,** so zips and general folds are
   not expressible. The only reductions are `sum`, `maximum`, `minimum`,
   `length`, `count`, `head` and `last`.
4. **The type system has no tuples, records, sum types or options.**
   Partiality is failure (`EvalError`), not a value. Strings are
   `[char]`, and grids are lists of lists with no rectangularity in the
   type.
5. **Bounded values.** Integers in [−10⁹, 10⁹] after checked operations,
   constructed lists of at most 256 elements, and `range` up to 64. There
   are no rationals and no floating point.
6. **Expressible is not the same as findable.** The resource profiles bound
   program size (`max_cost` 10–16) and candidates per task, so large
   programs are practically unreachable unless abstractions shorten them.
   Measured solve rates are in
   [`experiments/results/REPORT.md`](../experiments/results/REPORT.md).
7. **No natural-language semantics.** ACR does not represent the meaning of
   language. The controlled language only maps example syntax to values,
   and the English renderer composes operator glosses without bracketing,
   so nested programs can read ambiguously. For example, the 7-node detour
   renders as "the input transposed followed by the input transposed
   reversed transposed".
8. **Not representable in v0.1:** latent states, probabilistic expressions,
   constraints and relations (§1).

---

## 13. Versioning and compatibility policy

This specification is versioned with the package: ACR 0.1 ↔
`atlas_genesis` 0.1.x. The following rules apply to future changes, with
"breaking" meaning a minor-version bump before 1.0 and a major-version bump
after.

| Change | Classification | Required action |
|---|---|---|
| Canonical printing (§5.2) or the `concept_id` / abstraction-name / library-version definitions (§9) | **Breaking.** Identifiers and versions change. | Version bump, a migration that re-keys stored nodes and library versions, and a CHANGELOG entry |
| The semantics of an existing operator name | **Breaking**, and forbidden in place: stored programs would silently change meaning | Introduce a new name instead |
| Removing or renaming an operator | **Breaking** | Version bump and a migration of stored programs and libraries |
| Adding an operator or a base constant | Compatible for stored data, but the search space changes | Re-run the benchmark baselines; CHANGELOG entry |
| Sandbox limits (§3.3) | Compatible for typing; may change which programs evaluate | Treat as breaking for benchmark comparability; re-run the baselines |
| Typing relaxations (for example, lifting part of §2.7) | Compatible for stored data; large effect on the search space | ADR, then re-run the baselines |

Stored programs are canonical s-expressions and stored libraries are
s-expression records, so a database written by one version remains readable
for diagnosis by later ones, even when it is no longer executable.
