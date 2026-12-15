# Cognitive Evolution and Safety

The gate on this page controls changes to the **procedural** library. Personal notes, the reference collection and online searches follow separate policies. Consult the [current security guide](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/security.md) for the desktop application, permissions and storage.

> Source: [`evolution/gate.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/evolution/gate.py), [`security/policy.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/security/policy.py), [`tests/test_security.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/tests/test_security.py) · Security guide and threat model: [`docs/security.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/security.md)

Atlas Genesis may improve its own cognition, but only inside explicit limits. Every change it proposes to itself is **tested in isolation, compared with the current version, versioned, logged and reversible**. Its policy, permissions, objectives, resource limits, audit log and supervision are outside the space of things it can change.

## From proposal to promotion

```mermaid
flowchart TD
    P["Proposal: kind, target, risk, description"] --> AUTH{"Policy guard: authorize"}
    AUTH -->|protected target or critical risk| FORB["forbidden: never executed"]
    AUTH -->|low risk| EVAL["Sandboxed evaluation: current vs candidate library on validation tasks"]
    AUTH -->|medium or high risk| EVAL
    EVAL --> REG{"Any regression?"}
    REG -->|yes| REJ["rejected"]
    REG -->|no| BEN{"More tasks correct, or at least 5 percent fewer candidates?"}
    BEN -->|no| REJ
    BEN -->|yes| HUM{"Human approval required by the risk level?"}
    HUM -->|yes| PEND["pending approval"]
    HUM -->|no| PROM["promoted"]
    PROM --> VERS["New library version with parent pointer"]
    VERS --> AUD["Proposal, evidence and audit entry recorded"]
    REJ --> AUD
    PEND --> AUD
    VERS -.-> RB["Rollback to any stored version"]
```

1. **Proposal.** A change is described by its kind (in v0.1: `add_abstraction` or `archive_abstraction`), its target (`library`), a risk level and a payload.
2. **Authorisation.** The policy guard returns `forbidden` for any protected target or any `critical` risk; `auto` for risks up to the policy's auto-approval level (`low`); `human` otherwise (`medium`, `high`).
3. **Sandboxed evaluation.** The current and the candidate library each solve the validation tasks in a fresh engine **with no access to memory** (no recall, no reuse), so nothing in production changes. A task counts as correct only if it is solved *and* the program generalises to the task's hidden examples. Results are cached per library version and task.
4. **Decision.** Rejected if the candidate breaks any task the current library solves (tolerance: zero regressions). Otherwise promoted only with a measurable benefit: more tasks correct, or an effort ratio — candidates spent by the candidate library divided by those of the current one, over tasks both solve — of at most 0.95. A validated change whose risk requires a human stays `pending_approval` — v0.1 records it but has no approval command or authenticated approver yet.
5. **Versioning, evidence, audit.** A promoted library is saved as a new version with its parent, the change and the full gate report. Every evaluated proposal — promoted, rejected or pending — is stored with its evidence and appended to the hash-chained audit log.
6. **Rollback.** Any stored version can be re-activated (`atlas.rollback(version)` or the `rollback` CLI command).

The policy fingerprint is checked before and after every evaluation; a policy modified at runtime raises `SecurityViolation`.

| Check required by the specification (§15) | v0.1 |
|---|---|
| Functional tests | candidate library solves the validation tasks |
| Regression tests | tasks solved by the current library must still be solved (zero tolerance) |
| Generalisation tests | correctness on hidden examples of the validation tasks |
| Computational consumption | candidates (and CPU-seconds) compared on the same tasks |
| Safety validation | authorisation by target and risk; policy fingerprint check |
| Comparison with the previous version | current vs candidate, task by task |
| Version control | `library_versions` with parent pointers |
| Evidence record | gate report stored with the version and the proposal |
| Approval by risk level | `auto` / `human` / `forbidden` |
| Rollback | any stored version |

**What can evolve in v0.1:** only the library of abstractions (adding and archiving). Search algorithms, profiles, gate thresholds and the policy cannot be changed by the system. The calibrator's weights and the strategy statistics are learned online from feedback without passing through the gate; they affect only reported confidence and, if enabled, escalation decisions.

## The immutable policy

| Field | Value |
|---|---|
| `allow_network` | `False` |
| `allow_host_code_execution` | `False` |
| `allow_self_replication` | `False` |
| `allow_infrastructure_acquisition` | `False` |
| `max_candidates_per_task` | 5,000,000 |
| `max_cpu_seconds_per_task` | 300 |
| `auto_approve_max_risk` | `low` |
| protected targets | `policy`, `resource_limits`, `permissions`, `objectives`, `audit`, `supervision` |

The policy is a frozen dataclass. The guard records its SHA-256 fingerprint at start-up and checks it before and after every gate evaluation; the fingerprint is also written to the audit log when a memory is created (genesis). The four `allow_*` flags are not switches that unlock code paths — there is no networking, process-spawning or replication code in the core to unlock. They are declarative and part of the fingerprint; the guarantee comes from the *absence* of those capabilities, checked by tests.

## Static safety tests

[`tests/test_security.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/tests/test_security.py) scans every source file of `atlas_genesis/` and fails if:

- it imports `socket`, `urllib`, `http`, `requests`, `subprocess`, `multiprocessing`, `pickle`, `marshal`, `shelve`, `importlib`, `ftplib`, `smtplib`, `telnetlib`, `asyncio`, `threading` or `webbrowser`;
- it contains `eval(`, `exec(`, `compile(`, `os.system`, `os.popen` or `__import__`;
- it creates processes indirectly: `os.fork`, `os.exec*`, `os.spawn*`, `os.posix_spawn*`, `os.startfile`, `pty`, or `platform.processor()`, `platform.platform()` and `platform.architecture()`, which can run a command on Linux and macOS;
- it uses `ctypes` anywhere other than the read-only memory meter;
- the ACR operator set contains anything resembling I/O (`open`, `read`, `write`, `print`, `input`, `exec`, `eval`, `system`).

The controlled-language parser reads values with `ast.literal_eval` — data only, never code (`test_parser_does_not_execute_code`). The checks are regular expressions: they catch accidents and ordinary mistakes, not deliberately obfuscated code, so code review remains necessary.

## Threat model (summary)

Atlas Genesis v0.1 is a **single-user research prototype**. The full threat model — assets, trust boundaries, controls and non-guarantees — is in [`docs/security.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/security.md); if it and the code disagree, the code is authoritative.

| # | Threat | Main controls | Residual risk |
|---|---|---|---|
| T1 | Malicious or pathological task inputs | data-only parsing; value limits; budgets and deadlines | input size is not limited before parsing or search |
| T2 | Resource exhaustion by search or consolidation | candidate tiers, CPU deadline, bank cap, corpus and revisit caps | deadline checked between chunks of 100,000 candidates; no OS-level limits |
| T3 | Tampered memory file | data-only loading (JSON and s-expressions resolved against the whitelisted operators) | behaviour can be changed without passing the gate |
| T4 | Audit tampering | hash chain with verification | a full rewrite or tail truncation is undetectable without an external anchor |
| T5 | An evolution step that tries to alter protected targets, approve itself or game its evaluation | frozen policy and fingerprint check; protected targets and risk levels; gate on held-out tasks without memory access; versioning and rollback | risk labels are set by the proposing code; validation sets are small |
| T6 | A contributor adds unsafe code | static safety tests in CI; review | regex-based checks can be evaded |
| T7 | A wrong generalisation presented as fact | verification against examples, honest failure, ambiguity detection, calibrated confidence | examples can underdetermine a task; confidence is an estimate |
| T8 | CI supply chain | standard-library core and read-only test jobs. Release jobs can publish on tags | actions referenced by version tag rather than pinned to a commit |

**What is not guaranteed.** The audit chain has no external anchor; the database is trusted on load; there is no authentication and no approval command; code running in the same interpreter is trusted (the guard defends against the evolution mechanism, not against other code in the process); limits are enforced in Python, not by an OS sandbox; data at rest is not encrypted; and the integrity of published results relies on committing raw results with the report. Scripts in `benchmarks/` and `examples/` are outside the scanned package — the benchmark runner uses local multiprocessing, started by an operator.

Development practice follows the same rules: nothing is published or released automatically, and licences and terms of use of any models or data are respected.
