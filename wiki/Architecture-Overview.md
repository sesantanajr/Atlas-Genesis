# Architecture Overview

> Detailed document: [`docs/architecture.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/architecture.md) · Entry point in code: [`atlas_genesis/core/atlas.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/core/atlas.py)

## Application 0.8.0

The [Windows app](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App) runs [Atlas Lab](https://github.com/sesantanajr/Atlas-Genesis/wiki/Atlas-Lab) on loopback. A controlled dialogue selects a local operation, a logic notebook, a search of the [offline library](https://github.com/sesantanajr/Atlas-Genesis/wiki/Offline-Library) or a [web request](https://github.com/sesantanajr/Atlas-Genesis/wiki/Research-and-Knowledge) subject to permission. The host handles networking and idle work. The Python core supports a native [Rust scoring policy](https://github.com/sesantanajr/Atlas-Genesis/blob/main/native/policy.rs) loaded by the host, with a portable fallback.

[Personal memory](https://github.com/sesantanajr/Atlas-Genesis/wiki/Memory) and the read-only collection use separate SQLite files. New web documents are indexed in RAM. The following diagram describes the underlying procedural engine.

The worker owns commitment writes, enforces revision checks and records time-stamped events. The Lab reads its project overview, while the optional read-only companion uses an explicit list of goal IDs. See the [monitoring walkthrough](https://github.com/sesantanajr/Atlas-Genesis/wiki/Monitoring-and-Continuity) and [privacy boundaries](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/security.md).

## Original synthesis architecture

Atlas Genesis v0.1 is **one integrated runtime**: one identity, one memory, one representation, one library of operators, one reasoning engine and one evolution gate. Lists, text, integers, grids and the dynamics of toy worlds are all handled by the same machinery. Different strategies (recall, reuse, search, experimentation, planning) are operations of that one system, not separate agents.

## Components

```mermaid
flowchart TB
    subgraph IO["Interfaces"]
        CLI["CLI and Python API"]
        LANG["language: controlled syntax to and from ACR"]
    end
    subgraph RT["core: AtlasGenesis, one cognitive identity"]
        ECE["reasoning: Elastic Cognitive Engine"]
        ACC["compiler: Adaptive Cognitive Compilation"]
        GATE["evolution: evolution gate"]
        META["metacognition: calibration and strategy statistics"]
        WM["world_model: actions as induced programs"]
    end
    subgraph KN["Knowledge"]
        ACR["representation: ACR types, operators, interpreter"]
        LIB["compiler: versioned library of operators"]
        MEM["memory: episodic, procedural, semantic, temporal, metacognitive"]
        UCS["substrate: UCS on SQLite"]
    end
    subgraph GD["Guards and measurement"]
        SEC["security: immutable policy and guard"]
        SBX["sandbox: value limits"]
        CMP["compute: resource profiles and meters"]
        VAL["validation: CEI and experiment harness"]
    end
    CLI --> LANG --> ECE
    WM --> ECE
    ECE --> ACR
    ECE --> LIB
    ECE <--> MEM
    META <--> ECE
    MEM --> ACC
    ACC --> GATE
    GATE --> LIB
    LIB --> MEM
    MEM --> UCS
    SEC --> GATE
    SEC --> ECE
    CMP --> ECE
    SBX --> ACR
    VAL --> ECE
```

| Component | Role | Page |
|---|---|---|
| Atlas Cognitive Representation (ACR) | Typed, executable internal language for problems, hypotheses, solutions and abstractions | [ACR](https://github.com/sesantanajr/Atlas-Genesis/wiki/Atlas-Cognitive-Representation) |
| Elastic Cognitive Engine (ECE) | Decides how much computation a problem deserves: recall → reuse → tiered search | [ECE](https://github.com/sesantanajr/Atlas-Genesis/wiki/Elastic-Cognitive-Engine) |
| Adaptive Cognitive Compilation (ACC) | Turns validated solutions into new reusable operators | [ACC](https://github.com/sesantanajr/Atlas-Genesis/wiki/Adaptive-Cognitive-Compilation) |
| Evolution gate | Empirically validates every self-change; versioning, audit, rollback | [Evolution and Safety](https://github.com/sesantanajr/Atlas-Genesis/wiki/Cognitive-Evolution-and-Safety) |
| Universal Cognitive Substrate (UCS) | Persistent typed graph, facts, episodes and versions in SQLite | [UCS](https://github.com/sesantanajr/Atlas-Genesis/wiki/Universal-Cognitive-Substrate) |
| Memory | Memory dimensions on top of the substrate | [Memory](https://github.com/sesantanajr/Atlas-Genesis/wiki/Memory) |
| Metacognition | Calibrated confidence, strategy statistics, calibration metrics | [Metacognition](https://github.com/sesantanajr/Atlas-Genesis/wiki/Metacognition) |
| World model | Learns action effects as programs from interventions; plans; counterfactuals | [World Model](https://github.com/sesantanajr/Atlas-Genesis/wiki/World-Model) |
| Security and sandbox | Immutable policy, tamper detection, value limits, static safety tests | [Evolution and Safety](https://github.com/sesantanajr/Atlas-Genesis/wiki/Cognitive-Evolution-and-Safety) |
| Compute | Resource profiles (2–16 GB) and real measurement of CPU time and memory (energy counter readable on Linux, not yet in results) | [CPU-First Runtime](https://github.com/sesantanajr/Atlas-Genesis/wiki/CPU-First-Runtime) |
| Validation | Cognitive Efficiency Index and the experiment harness | [CEI](https://github.com/sesantanajr/Atlas-Genesis/wiki/Cognitive-Efficiency-Index), [Benchmarks](https://github.com/sesantanajr/Atlas-Genesis/wiki/Benchmarks-and-Results) |

## The cognitive cycle

```mermaid
flowchart LR
    REQ["Request as examples"] --> TASK["Task: ACR values and inferred types"]
    TASK --> ECE["Elastic Cognitive Engine: recall, reuse, tiered search"]
    ECE -->|solved| RES["Program, calibrated confidence, query if ambiguous"]
    ECE -->|not solved| LIM["Stated limitation and closest hypothesis"]
    RES --> EP["Episode stored in memory"]
    LIM --> EP
    EP --> FB["Feedback from teacher, user or tests"]
    FB --> CAL["Calibrator update"]
    EP -.->|enough new experience| CONS["Consolidation"]
    CONS --> PROP["ACC proposals: anti-unification and MDL"]
    PROP --> GATE{"Evolution gate"}
    GATE -->|promoted| VER["New library version"]
    GATE -->|rejected| NEG["Negative evidence kept"]
    VER --> REV["Revisit past failures"]
    VER -.->|next problems| ECE
```

1. **Perceive.** A request — input/output examples in a controlled syntax — becomes a `Task` whose values and types are ACR values and types.
2. **Reason elastically.** The engine tries exact recall, then reuse of known procedures of the same type, then a typed program search whose budget escalates in tiers. It returns a verified program with a calibrated confidence, a disambiguating question when several explanations fit, or an explicit statement of what it could not do.
3. **Remember.** Every attempt becomes an episode (task, program, strategy, effort, confidence, library version). Feedback marks episodes as correct or incorrect and trains the confidence model.
4. **Consolidate.** When enough new experience exists (`should_consolidate()`), the host triggers consolidation: recurring structure in validated solutions is compiled into candidate abstractions.
5. **Evolve under control.** Each candidate is validated in a sandbox against held-out tasks. Only changes with no regressions and a measurable benefit are promoted, as a new library version with a parent pointer, an evidence record and an audit entry.
6. **Reuse.** New operators are searched first and cost one node, so solutions that needed deep programs become shallow — the mechanism by which experience is expected to reduce future effort.

Within the core, consolidation is an explicit offline phase. The host can schedule it while idle. In the original design, the core contains no threading or process-spawning code, and it does no work while idle unless the host asks for it.

## From the specification's folders to the package

The specification suggested a set of top-level folders and allowed the structure to change if a more efficient organisation was demonstrated. Python package names cannot contain hyphens, and a single importable package keeps one runtime with internal modularity, so v0.1 maps each suggested component to a subpackage of `atlas_genesis` (see ADR 0002 in the [Decision Log](https://github.com/sesantanajr/Atlas-Genesis/wiki/Decision-Log)).

| Suggested folder | v0.1 location | Contents |
|---|---|---|
| `core/` | `atlas_genesis/core/` | `AtlasGenesis` runtime, `Task` |
| `cognitive-substrate/` | `atlas_genesis/substrate/` | UCS over SQLite |
| `cognitive-representation/` | `atlas_genesis/representation/` | ACR types, expressions, operators, interpreter |
| `cognitive-compiler/` | `atlas_genesis/compiler/` | abstraction discovery, library |
| `adaptive-reasoning/` | `atlas_genesis/reasoning/` | Elastic Cognitive Engine, typed enumerator |
| `continual-learning/` | `atlas_genesis/learning/` + `core/atlas.py` | procedural curriculum; consolidation loop |
| `memory/` | `atlas_genesis/memory/` | memory dimensions |
| `world-model/` | `atlas_genesis/world_model/` | world model |
| `language/` | `atlas_genesis/language/` | controlled language |
| `neural/` | not created | no neural component in v0.1 (ADR 0008); an empty module would contradict the "no empty modules" rule |
| `metacognition/` | `atlas_genesis/metacognition/` | calibrator, metrics, strategy monitor |
| `cognitive-evolution/` | `atlas_genesis/evolution/` | evolution gate |
| `compute/` | `atlas_genesis/compute/` | resource profiles, meters |
| `validation/` | `atlas_genesis/validation/` | CEI, experiment harness |
| `security/` | `atlas_genesis/security/` | immutable policy and guard |
| `sandbox/` | `atlas_genesis/sandbox/` | ACR value limits |
| `benchmarks/`, `experiments/`, `tests/`, `research/`, `docs/`, `examples/` | repository root | runners, results, tests, research notes, documentation, demos |

## Design invariants of the procedural engine

- **Immutable libraries.** A `Library` is never changed in place: adding or archiving an abstraction returns a new object. Sandboxed evaluation therefore cannot touch production, and rollback is a pointer swap to a stored version.
- **Program synthesis uses ACR.** Parsing examples and explaining programs happen at the boundary. The current application also exposes a distinct logic notebook.
- **Effort is always counted.** Every evaluated candidate program is counted, so effort can be compared across machines independently of CPU speed.
- **The core cannot reach the outside world.** No networking, process, serialisation-with-code or dynamic-code modules are imported in `atlas_genesis/`; this is enforced by static tests.
- **Personal state.** Episodes, facts, procedural library versions, proposals, calibration and audit belong to the personal SQLite file. Read-only reference data lives separately.

## Key types

| Type | Module | Purpose |
|---|---|---|
| `Task` | `core/task.py` | examples, optional hidden examples, inferred types, content signature |
| `Operator` | `representation/operators.py` | typed, pure operation (innate or learned) |
| `Library` | `compiler/library.py` | immutable set of base operators + abstractions; content-hashed version |
| `SolveResult` | `reasoning/engine.py` | program, strategy, effort, confidence, ambiguity, limitation |
| `Proposal`, `GateReport` | `evolution/gate.py` | a proposed self-change and the evidence for the decision |
| `ResourceProfile` | `compute/profiles.py` | budgets for a class of machine |
| `Policy` | `security/policy.py` | frozen safety policy with a fingerprint |
