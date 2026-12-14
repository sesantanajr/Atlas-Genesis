# ADR-0003: ACR as typed combinators without lambdas

**Status:** Accepted — 2026-12-14

## Context

The Atlas Cognitive Representation (ACR) is what Atlas Genesis reasons in,
remembers, compiles and explains. It has to be, at the same time:

- **executable and verifiable** — a hypothesis is accepted only if it
  reproduces the examples when run;
- **safe** — running a hypothesis must not be able to reach the host
  (files, network, processes) or run forever;
- **typed** — so the search does not waste effort on ill-formed programs and
  learned abstractions get signatures that say where they apply;
- **cheap to hash and compare** — the search keeps millions of values and
  programs in dictionaries and sets;
- **friendly to anti-unification** — the compiler generalises pairs of
  programs into templates ([ADR-0005](0005-mdl-antiunification-library-learning.md));
- **domain-general** — the same vocabulary must describe integer lists,
  strings, integers and grids, otherwise nothing learned in one domain can
  transfer to another.

## Decision

ACR programs are **typed combinator expressions encoded as immutable nested
Python tuples**, with no variable binding (no lambda), no general recursion
and no I/O. The full specification is in [acr-specification.md](../acr-specification.md);
the essentials:

| Node | Encoding | Printed as |
|---|---|---|
| Task input *i* | `('$x', i)` | `x0`, `x1` … |
| Constant (int, bool, char) | `('$c', v)` | `3`, `#t`, `'a'` |
| Unary operator used as a function value | `('$f', name)` | `&square` |
| Hole (parameter of a template) | `('$h', i)` | `?0`, `?1` … |
| Application | `(name, a1, …, ak)` | `(name a1 … ak)` |

- **Types** (`representation/types.py`): `int`, `bool`, `char`, lists `[T]`,
  unary function values `(A -> B)` and type variables, with unification
  (occurs check, no let-polymorphism). Lists are homogeneous; a string is a
  list of characters and a grid is a list of lists.
- **Function values without lambdas.** Higher-order operators take explicit
  unary function slots (`map`, `filter`, `count`). Function values are either
  a unary operator (`&reverse`) or built by combinators: `compose`, `plus_k`,
  `times_k`, `eq_k`, `gt_k`, `lt_k`, `not_f`, `mapf`. Because combinator
  arguments are ordinary expressions, simple closures are expressible, e.g.
  `(map (plus_k x0) x1)` — "add the first input to every element of the
  second".
- **First-order guards.** Operators accept function-typed arguments only
  where they declare them, and function values may neither take nor return
  functions (`Operator.match` in `representation/operators.py`).
- **Base vocabulary.** 61 operators (integer arithmetic, predicates and logic,
  polymorphic sequence operations, higher-order operators and combinators,
  character operations) and the constants `0, 1, 2, 3` and `' '`.
- **Totality.** Every operator is a pure function that terminates; partial
  operations (`head` of an empty list, division by zero, ragged `transpose` …)
  raise `EvalError`, and value sizes are bounded by the sandbox limits
  (`MAX_INT = 10**9`, `MAX_LEN = 256`, `MAX_RANGE = 64`).
- **Execution by closure compilation** (`representation/interpreter.py`):
  each expression is compiled once into nested Python closures over the
  whitelisted operator implementations; no `eval`/`exec` exists anywhere in
  the package.
- **Content addressing.** `concept_id` is the first 16 hex digits of
  `sha1(kind + ":" + s-expression)`; a learned abstraction is named `abs_`
  followed by the first 6 hex digits of its body's concept id.
- **Learned abstractions are operators too**, with cost 1 in the search, so
  the engine treats innate and acquired knowledge uniformly.

## Alternatives considered

| Alternative | Why it was not chosen for v0.1 |
|---|---|
| Lambda calculus with variables (e.g. de Bruijn indices), as in DreamCoder (PLDI 2021) | More expressive (arbitrary anonymous functions, abstractions over function bodies), but enlarges the search space, needs normal forms to compare programs, and makes anti-unification higher-order (generalising under binders). Deferred until evidence shows the missing binders are a main cause of failures. |
| Host-language code (Python source or ASTs) | Executing it is a code-execution path; the grammar is huge; termination is not guaranteed. Incompatible with the safety requirements. |
| Untyped s-expressions | The search would spend most candidates on ill-typed terms, and abstractions would get no signatures (so no principled reuse across domains). |
| Hyperdimensional / vector-symbolic encodings as the primary representation | Useful for similarity and associative recall, but not directly executable or checkable against examples. A possible *secondary* index in the future. |
| Rich graph representations as the primary language (e.g. the Atomspace/MeTTa approach of OpenCog Hyperon, arXiv 2310.18318) | Far more general, but heavier and outside the zero-dependency constraint. ACR expressions are nevertheless stored as nodes of the substrate graph ([ADR-0007](0007-sqlite-substrate.md)). |

## Consequences

**Positive**

- Tuples hash and compare in C: observational-equivalence sets, memo tables,
  type-match caches and pattern matching are cheap.
- Lossless s-expression printing and parsing (round-trip tested in
  `tests/test_representation.py`), so programs, abstractions and episodes are
  human-readable in the database and in reports.
- Matching and anti-unification are first-order and simple.
- Polymorphic types let one abstraction apply to integer lists, strings and
  grids (see the polymorphism and transfer tests in `tests/test_compiler.py`).
- Every program terminates and is bounded in size; programs can be explained
  in English from operator glosses ([ADR-0009](0009-language-as-interface.md)).

**Negative**

- No recursion: anything that needs iteration beyond the provided
  higher-order operators is inexpressible.
- No lambdas: some functions need structural detours. Example: "mirror every
  row of a grid" is a 7-node detour through `transpose` with the innate
  operators, but `(map &abs_… x0)` (3 nodes) once a unary mirror abstraction
  `(append ?0 (reverse ?0))` exists
  (`test_abstraction_transfers_to_another_domain`).
- Few constants: `5` must be built, e.g. `(add 2 3)`, which costs 3 nodes.
- Function values are compared through fixed probe inputs, which is an
  approximation ([ADR-0004](0004-bottom-up-enumeration-with-oe.md)).

**Risks**

- The base vocabulary shapes which tasks are "easy". All results are relative
  to this DSL; this bias is reported as a limitation, not hidden.
- Changing a base operator changes the meaning of stored programs and
  abstractions (see [development.md](../development.md#adding-an-operator)).

## Revisit when

- Failure analysis of the experiment suite attributes a substantial share of
  unsolved tasks to missing binders or recursion.
- Higher-order abstraction learning (abstractions over function bodies) becomes
  a research question.
- A new domain needs new base types (for example rationals or records), which
  also requires new probe values, parsing and rendering.
