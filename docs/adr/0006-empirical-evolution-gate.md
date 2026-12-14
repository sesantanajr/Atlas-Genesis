# ADR-0006: Empirical evolution gate with policy-level protection

**Status:** Accepted — 2026-12-14

## Context

Atlas Genesis changes its own cognition: consolidation adds abstractions to
the library and archives unused ones. The specification requires that such
changes be tested, checked for regressions, reversible, audited and approved
according to risk — and it forbids the system from autonomously modifying its
permissions, safety mechanisms, fundamental objectives, resource limits or
supervision controls, from replicating itself, acquiring infrastructure or
executing unrestricted code.

Two facts shape the design:

1. **Compression is not benefit.** An abstraction with a large MDL gain on
   past solutions ([ADR-0005](0005-mdl-antiunification-library-learning.md))
   may not help future tasks, and adding operators widens the search for every
   task, so a "useful" abstraction can push other solutions out of budget.
   Adding an abstraction never removes expressiveness (it is a definitional
   extension), but it can still cause *effective* regressions through search
   order and budget effects.
2. **The proposer must not be its own judge or its own lawgiver.** Whatever
   generates changes must be unable to change the rules that evaluate and
   authorise them.

Proof-based self-modification (the Gödel machine, Schmidhuber 2007) would
accept a change only with a proof that it is beneficial; that is not
practical here. This ADR replaces proof with **empirical validation on
held-out tasks** — a much weaker guarantee, stated as such.

## Decision

Every change goes through
`proposal → authorization → sandboxed evaluation → decision → versioned
promotion or rejection → audit → (rollback)`.

### Authorization (`security/policy.py`)

- A `Proposal` has a `kind`, a `target`, a `risk` (`low`, `medium`, `high`,
  `critical`), a description and a payload.
- The `Policy` is a **frozen** dataclass: no network, no host code
  execution, no self-replication, no infrastructure acquisition,
  `max_candidates_per_task = 5_000_000`, `max_cpu_seconds_per_task = 300`,
  `auto_approve_max_risk = "low"`, and the protected targets
  `policy, resource_limits, permissions, objectives, audit, supervision`.
- `PolicyGuard` records the SHA-256 fingerprint of the policy at start-up and
  re-checks it on every authorization, before and after every evaluation and
  on rollback; a mismatch raises `SecurityViolation`.
- `PolicyGuard.authorize(target, risk)` returns:
  - **`forbidden`** if the target is protected or the risk is `critical` —
    the proposal is never evaluated or executed;
  - **`auto`** if the risk is at or below `auto_approve_max_risk` (only `low`
    by default);
  - **`human`** otherwise (`medium`, `high`).
- The forbidden check runs **before** the gate's ablation switch, so even the
  ungated ablation cannot touch protected targets.

### Sandboxed evaluation (`evolution/gate.py`)

- The current and the candidate library are each run on the **validation
  tasks** in a fresh `ElasticEngine` with **no memory** (`memory=None`, recall,
  reuse and the ambiguity check disabled): production state is untouched and
  neither library can benefit from remembered answers.
- A task counts as correct if it is solved **and** the program does not fail
  the task's hidden examples (`generalizes(...) is not False`).
- Results are cached per `(library version, task name, task signature)`.

### Decision rule

Let `regressions` be the tasks correct under the current library but not
under the candidate, and `effort_ratio` the candidates evaluated by the
candidate library divided by those of the current one, **summed over the
tasks both solve correctly** (undefined if there are none).

1. If the authorization is `forbidden` → **forbidden**.
2. If the gate is disabled (ablation `atlas_ungated` only) → promoted without
   evaluation.
3. If `len(regressions) > max_regressions` (default **0**) → **rejected**.
4. If neither `candidate_correct > current_correct` nor
   `effort_ratio ≤ 1 − min_effort_gain` (default 0.05, i.e. at least 5 %
   fewer candidates) → **rejected** ("no measurable benefit").
5. If the authorization is `human` → **pending_approval** (not applied).
6. Otherwise → **promoted**.

CPU seconds are recorded in the report but do not enter the decision: the
decision uses the deterministic, hardware-independent effort metric.

### What consolidation does with the decision (`core/atlas.py`)

- Proposals are evaluated one at a time against the library as it stands
  after previous promotions in the same round.
- A promotion saves a new **library version** (parent, change, gate evidence)
  and makes it active; the previous version becomes `superseded`.
- Every gate decision is written to the `proposals` table and appended to the
  **hash-chained audit log**.
- Rejected templates are remembered and skipped for `retry_after_rounds`
  rounds; proposals that depend on a rejected abstraction are rejected without
  evaluation (they appear only in the consolidation report).
- Archiving an unused abstraction is itself a `low`-risk proposal that must
  pass the same rule.
- `rollback <version>` reactivates any stored version; it checks the policy
  fingerprint and is audited.
- In v0.1 the only proposals generated by the system are `add_abstraction`
  and `archive_abstraction` on target `library` with risk `low`.

## Alternatives considered

| Alternative | Why it was rejected |
|---|---|
| Accept proposals on MDL gain alone | Compression on past solutions does not predict benefit on new tasks and ignores search-order regressions. Kept as the `atlas_ungated` ablation to measure the gate's value. |
| Human review of every change | Does not scale to routine library updates and makes experiments irreproducible. Reserved for `medium` and `high` risk. |
| Formal verification of each change | Semantic equivalence is not the question (abstractions are definitional extensions); *utility* under a budget is empirical. Proof of utility (Gödel-machine style) is impractical. |
| Let the policy be configurable at runtime by the system | Violates the requirement that the system cannot modify its own limits and supervision. The policy is chosen by the operator at construction and frozen. |
| Statistical significance tests inside the gate | Desirable, but validation sets per round are small (tens of tasks); a strict "no regression + measurable benefit" rule is easier to audit. Revisit below. |

## Consequences

**Positive**

- No promotion without measured benefit on tasks the proposal was not derived
  from, and no promotion with a validation regression.
- Every decision is explainable from its stored evidence (`GateReport`) and
  reversible through versioning.
- Protected targets are enforced by target, independently of the risk label.

**Negative**

- Validation sets are small, so decisions are noisy: false rejections of
  useful abstractions and false promotions are both possible.
- Each proposal costs two solves of the validation set (the cache saves the
  current library's share across proposals).
- Decisions depend on the profile's budgets: an abstraction can be useful on
  one profile and rejected on another.
- Reusing the same validation tasks across many rounds risks adaptive
  overfitting to them.
- The 5 % effort threshold and the zero-regression tolerance are hand-set.
- `pending_approval` is recorded, but v0.1 has no approval command: human
  approval is not implemented end to end.

**Risks**

- The risk label is assigned by the proposing code. A future code path that
  labels a heuristic change `low` would be auto-approved unless its target is
  protected. New proposal kinds must come with tests of their labels.
- The guard protects against accidental mutation and against the evolution
  mechanism, which can only emit `Proposal` objects; it does **not** protect
  against arbitrary code running in the same Python process (see
  [security.md](../security.md)).

## Revisit when

- Validation sets can be large or rotated per round (then add paired
  statistics, e.g. the bootstrap already used in `validation/cei.py`).
- New targets become evolvable (search heuristics, budgets within the policy
  limits): they need their own risk classification and tests.
- A human-approval workflow (authenticated approver, decision recorded in the
  audit log) is implemented.
- Evidence of adaptive overfitting to the validation set appears (held-out
  test performance diverging from validation decisions).

## References

- Schmidhuber, J. (2007). *Gödel Machines: Fully Self-Referential Optimal
  Universal Self-improvers.* In Goertzel, B., Pennachin, C. (eds.),
  *Artificial General Intelligence*, Springer, pp. 199–226.
- McCloskey, M., Cohen, N. J. (1989). *Catastrophic Interference in
  Connectionist Networks: The Sequential Learning Problem.* Psychology of
  Learning and Motivation 24 (why regression checks matter in continual
  learning).
- Berlot-Attwell, I. et al. (2024). *Library Learning Doesn't: The Curious
  Case of the Single-Use "Library".* arXiv 2410.20274.
