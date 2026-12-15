# Universal Cognitive Substrate (UCS)

> Source: [`atlas_genesis/substrate/graph.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/substrate/graph.py) · Related: [Memory](https://github.com/sesantanajr/Atlas-Genesis/wiki/Memory), [Atlas Cognitive Representation](https://github.com/sesantanajr/Atlas-Genesis/wiki/Atlas-Cognitive-Representation)

The UCS is the common persistent representation underneath the procedural engine. See [Memory](https://github.com/sesantanajr/Atlas-Genesis/wiki/Memory) for the separate offline collection, notes and temporary web index. In v0.1 it is a **typed, weighted graph with executable payloads**, plus tables for propositions, experiences, versions and audit, stored in a single SQLite file.

Every piece of knowledge — a learned abstraction, a solved program, a task, an entity of the world, a fact — has a stable identifier, a kind, an optional ACR payload and type, an epistemic status, a confidence and its provenance.

## What the substrate represents

| Requested by the specification | v0.1 representation |
|---|---|
| Concepts, procedural knowledge, abstract patterns | `abstraction` and `program` nodes whose payload is an executable ACR expression |
| Entities and relations | fact subjects and objects; typed, weighted edges |
| Events | `episodes` (every attempt to solve a task) |
| States and actions | ACR values; actions of toy worlds are programs (see [World Model](https://github.com/sesantanajr/Atlas-Genesis/wiki/World-Model)) |
| Hypotheses, evidence, uncertainty | epistemic status, `confidence`, `provenance`, gate evidence records |
| Temporal information | validity intervals of facts, timestamps, library version lineage |
| Contradictions | facts flagged `contested`, kept side by side until resolved |
| Goals, intentions, constraints, probability distributions, causal graphs | **not yet represented** (see [Roadmap](https://github.com/sesantanajr/Atlas-Genesis/wiki/Roadmap)) |

## Schema

| Table | Purpose | Key columns |
|---|---|---|
| `nodes` | concepts of every kind | `id`, `kind`, `label`, `acr` (s-expression), `type`, `status`, `confidence`, `provenance`, `uses`, `data` |
| `edges` | typed, weighted relations | `src`, `rel`, `dst`, `weight` (repeated links accumulate weight), `provenance` |
| `predicates` | declared predicates | `name`, `functional` (at most one value at a time) |
| `facts` | propositions with epistemics and time | `subject`, `predicate`, `object`, `status`, `source`, `confidence`, `valid_from`, `valid_to`, `contested` |
| `episodes` | experience | task, domain, signature, type signature, examples, solved, program, strategy, candidates, CPU-s, confidence, correct, library version, features |
| `library_versions` | procedural knowledge, versioned | `version`, `parent`, `records`, `status` (`active` / `superseded` / `rolled_back`), `change`, `evidence` |
| `proposals` | every proposed self-change | kind, target, risk, payload, status, evidence, decided by |
| `meta` | metacognitive and operational state | calibrator weights, strategy statistics, rejected templates, consolidation round |
| `audit` | append-only, hash-chained log | `seq`, `ts`, `actor`, `action`, `detail`, `prev_hash`, `hash` |

Node kinds used in v0.1: `task` (`task:<signature>`), `program` (`prog:<content id>`) and `abstraction` (`abs:<name>`). Edge relations: `solved_by` (task → program), `uses` (program → abstraction) and `derived_from` (abstraction → the tasks it was compiled from).

Epistemic statuses: `verified`, `reported`, `hypothesis`, `inferred`, `obsolete`. Information is never silently overwritten: superseded facts receive an end of validity, losers of a contradiction become `obsolete`, and old library versions stay stored.

## Persistent, content-addressed references

Programs and abstractions are identified by content: `concept_id` is the first 16 hexadecimal digits of SHA-1 over `"<kind>:<s-expression>"`. The same structure has the same identifier across runs and machines, so memory can refer to knowledge by reference instead of re-describing it — the substrate's version of the specification's "semantic identifiers" and "persistent references".

## The audit chain

Every entry stores `hash = SHA-256(JSON{ts, actor, action, detail, prev})`, where `prev` is the previous entry's hash (`"genesis"` for the first). `verify_audit()` recomputes the chain; any edited, inserted or deleted entry breaks it (`test_audit_log_is_tamper_evident`). The chain is tamper-*evident*, not tamper-*proof*: someone with write access to the file could rebuild the whole chain. Anchoring the head hash outside the database is listed in the [Roadmap](https://github.com/sesantanajr/Atlas-Genesis/wiki/Roadmap).

## Why SQLite

Local, single-file, crash-safe (write-ahead logging is enabled for on-disk databases), part of the Python standard library, portable between operating systems and processor architectures, and cheap on CPU-only machines. Storage is measured exactly (`page_count × page_size`) and reported in the [Cognitive Efficiency Index](https://github.com/sesantanajr/Atlas-Genesis/wiki/Cognitive-Efficiency-Index). Payloads are text (s-expressions, type strings, JSON) — no pickled objects — so a memory file can move between machines and Python versions. See ADR 0007 in the [Decision Log](https://github.com/sesantanajr/Atlas-Genesis/wiki/Decision-Log).

## Alternatives studied but not adopted in v0.1

The specification asked to investigate typed graphs, hypergraphs, sparse tensor representations, algebraic structures, probabilistic logic, latent representations and executable intermediate languages without assuming any single one suffices. v0.1 combines two of them — a typed graph and an executable intermediate language (ACR) — because together they make knowledge both *addressable* and *testable*: a stored abstraction is not a compressed description but an operation that is re-validated on held-out examples. Distributed representations (hyperdimensional computing / vector-symbolic architectures, sparse distributed memory) are the leading candidates for similarity-based retrieval, which v0.1 lacks; see [Research Foundations](https://github.com/sesantanajr/Atlas-Genesis/wiki/Research-Foundations).

## Limitations

- Retrieval is exact (task signature) or structural (type signature); there is no similarity search.
- Semantic facts are stored and queried, but the v0.1 reasoning engine does not consult them; facts and program knowledge are not yet connected by inference.
- No representation yet for goals, intentions, constraints, probability distributions or causal graphs.
- Multimodal inputs (text, images, structured data) are not ingested; everything must first be expressed as ACR values.
