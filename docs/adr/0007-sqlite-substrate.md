# ADR-0007: SQLite as the Universal Cognitive Substrate store

**Status:** Accepted — 2026-12-14

## Context

The Universal Cognitive Substrate (UCS) is the single persistent store of
everything Atlas Genesis knows: concepts and programs as typed graph nodes,
relations as edges, propositional facts with epistemic status and validity
intervals, episodes, versions of the abstraction library, evolution
proposals, metacognitive state and an append-only audit log. Requirements:

- persistence across restarts (competence must survive a restart);
- transactional integrity (a crash must not leave a half-written library);
- local, single-file, portable, inspectable with standard tools;
- cheap on CPU-only machines with 2–16 GB of RAM;
- no third-party dependency ([ADR-0001](0001-python-stdlib-prototype.md));
- nothing that can execute code when data is loaded.

## Decision

- Use **SQLite through the standard-library `sqlite3` module**, one file per
  Atlas Genesis instance (`--db`, default `atlas.db`; `:memory:` for
  throw-away sessions).
- File databases run in **WAL mode** with `synchronous=NORMAL`.
- Schema (`substrate/graph.py`): `nodes`, `edges`, `predicates`, `facts`
  (status, source, confidence, `valid_from`/`valid_to`, `contested` flag),
  `episodes`, `library_versions`, `proposals`, `meta`, `audit`
  (with `prev_hash`/`hash`), plus indices for recall by task signature and
  reuse by type signature.
- Flexible payloads (provenance, abstraction records, gate evidence,
  calibrator weights) are **JSON text**; programs are stored as
  **s-expressions**. Nothing is pickled.
- A thin, explicit data-access class (`Substrate`) owns all SQL; the
  `Memory` facade (`memory/store.py`) implements the memory dimensions on top
  of it.

## Alternatives considered

| Alternative | Why it was rejected |
|---|---|
| Pickle / shelve files | Loading a pickle can execute code; both modules are forbidden in the package by the static safety tests. |
| Plain JSON files | No transactions, no indices, whole-file rewrites; corruption on crash. |
| Server graph databases | A server process, a runtime and a client dependency — out of proportion for a single-user, CPU-first prototype. |
| Embedded key-value stores (LMDB, RocksDB, …) | Third-party bindings; we would rebuild query and index logic that SQLite provides. |
| A hypergraph store such as the Atomspace of OpenCog Hyperon (arXiv 2310.18318) | Expressive and designed for cognitive architectures, but a large dependency with its own language (MeTTa); v0.1 needs a small, auditable store. |
| In-memory only | Violates persistent, cumulative memory. |

## Consequences

**Positive**

- ACID transactions; a single portable file; inspectable with any SQLite
  client; indexed recall and reuse.
- Data is loaded by parsing JSON and s-expressions only; loading a database
  cannot execute host code.
- `storage_bytes()` (page size × page count) gives an exact storage figure for
  the efficiency profile.

**Negative**

- Not a native graph engine: multi-hop traversals are repeated SQL queries.
- JSON columns are not schema-checked by the database.
- One writer at a time; the design assumes one process per database file.
- WAL mode creates `-wal` and `-shm` side files next to the database.
- With `synchronous=NORMAL` in WAL mode, the most recent transactions can be
  lost after a power failure or OS crash (the database stays consistent;
  durability of the last commits is traded for speed).
- No schema version is stored yet; schema changes need manual migration.

**Risks**

- The database file is trusted on load. Someone with write access to it can
  change the active library, episodes, facts or calibrator state, and can
  rewrite the audit chain end to end (see [security.md](../security.md)).

## Revisit when

- More than one process or user must share a memory.
- Graph traversals or similarity queries (e.g. over hypervector or embedding
  indices) become the bottleneck.
- The first schema change ships: add a `schema_version` entry in `meta` and a
  migration path.
- Durability requirements change (switch to `synchronous=FULL`).

## References

- SQLite documentation, *Write-Ahead Logging*: <https://www.sqlite.org/wal.html>
- Goertzel, B. et al. (2023). *OpenCog Hyperon: A Framework for AGI at the
  Human Level and Beyond.* arXiv 2310.18318.
