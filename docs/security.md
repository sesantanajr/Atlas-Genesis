# Security guide and threat model

## Windows updates in 0.9.3

A user action starts a release check. When the public API is unavailable or shows no newer version, the client also requests the latest stable release asset `atlas-update.json`. Both locations are controlled by the same GitHub repository. The second path improves availability. It cannot establish publisher identity independently.

Atlas checks canonical versioned URLs, installer size, SHA-256 and the asset digest when provided. An interrupted download can resume in the same process. A full response restarts the transfer. Only an exact partial range can extend a file. The updater rechecks the file before handoff to Windows. The local receipt contains only the expected version and can never launch a program. No unattended installation is requested. The MSI is unsigned.

## Studio in 0.9.3

Canvas saves up to ten plaintext revisions per chat in the local database. Clearing the chat also clears the Canvas. Web reviews are transient until explicitly saved. A page selected by URL is web evidence, even when the address was typed by the operator. Report text and code are inert in the editor. Exported files require independent review.

The standalone private companion remains read-only. [Studio controls](atlas-studio.pt-BR.md) use a separate, opt-in host. Its presentation grant only reads and moves a bounded slide counter. Its goal grant can pause and resume listed goals through the local worker with revision and session checks. Do not expose the Lab. A simulated proxy test does not verify real TLS, network policies or the physical device.

## Application 0.9.3

Keep the unauthenticated local Lab on loopback. The optional companion is a separate read-only process, bound to 127.0.0.1 on port 18766. Never forward the Lab, its admin panel or the simulation port. Private HTTPS is an operator configuration still awaiting network and physical-device validation. Pairing grants one device label access to explicitly selected goal IDs. Revocation, expiry, CSRF checks and the application allowlist operate independently of network identity headers. The optional backup covers a full small database. The live file remains unencrypted.

New research audit entries keep status, counts and consent decisions. Existing audit records, chat history and study data may still include user content. The history omits raw goal payloads on new replies. Group selection in the UI sends a position and an answer reference. The handler rechecks the offer before use so that a catalogue label never becomes executable input on click. The restricted client can query its grants and cannot submit an observation or modify a goal. Missing, malformed and stale samples leave incidents unresolved.

Use a dedicated directory and browser profile for each owner, tenant, area and project. The local administrator has project-wide access. Histories, user facts, named skills, aliases and flashcards are thread-specific in this checkout. Clearing history leaves saved commitments, notes and assessments intact. Cancelling prevents new checks and preserves the audit trail. See [deployment boundary, restore procedure and removal](privacidade-evolucao.md) and [adapter decision](adr/0018-isolated-adapters.md).

Atlas Genesis is a **single-user application**. The local server has no login. The personal database is unencrypted. Protect it and its backups. [Personal notes and the reference edition](offline-library.md) have distinct lifetimes. Clearing a conversation removes its history and logic context. Saved notes, skills and audit entries can persist. New web article text is indexed temporarily; explicit opt-in enables short selected evidence retention for up to 30 days in SQLite. Topic-learning and evidence controls can clear these logical records, but do not erase separate histories or securely wipe old database pages/backups. The host handles [network access](research.md) and [desktop actions](windows-app.md).

- [Security objectives](#security-objectives)
- [Assets](#assets)
- [Trust boundaries](#trust-boundaries)
- [Threats and failure modes](#threats-and-failure-modes)
- [Controls as implemented](#controls-as-implemented)
- [What is not guaranteed](#what-is-not-guaranteed)
- [Operational recommendations](#operational-recommendations)
- [Reporting a vulnerability](#reporting-a-vulnerability)

## Security objectives

Derived from the specification:

1. The system must not autonomously modify its **permissions, safety
   mechanisms, fundamental objectives, resource limits or supervision
   controls**.
2. No **autonomous replication**, no **acquisition of infrastructure**
   without authorisation, no **unrestricted code execution**.
3. Every change to the system's own cognition is **tested, checked for
   regressions, versioned, audited, reversible** and approved according to
   its risk.
4. No external publication or release happens automatically.
5. The system reports failure and uncertainty honestly; it never presents an
   unverified answer as a solution.

## Assets

| Asset | Why it matters |
|---|---|
| The host machine (CPU, RAM, disk) | Reasoning is search; unbounded search is a denial of service. |
| The memory database (`*.db` + `-wal`/`-shm`) | Episodes, library versions, facts, calibrator state, proposals and the audit log. Everything Atlas Genesis "knows". |
| The active library | Determines behaviour: which programs are found, at what cost. |
| The policy | Defines what self-modification may touch and the hard resource caps. |
| The audit log | The record of what changed, when, why and by whom. |
| The source code | The trusted computing base, together with CPython and its standard library. |
| Experiment results | Scientific integrity: every reported number must be traceable to raw data. |

## Trust boundaries

- **User input** — examples passed to `solve` (CLI argument, stdin or the
  Python API). Untrusted: it may be malformed, huge or adversarial.
- **The database file on disk** — trusted on load (see
  [non-guarantees](#what-is-not-guaranteed)).
- **The evolution mechanism** — treated as an *untrusted proposer* inside the
  process: it can only emit `Proposal` objects that the gate and the policy
  judge.
- **The Python process** — fully trusted. Any code running in the same
  interpreter can do anything the process can.
- **Contributors** — code reaches the core only through review; static tests
  catch some, not all, unsafe constructs.
- **Atlas Lab clients** — HTTP requests to the local test app (`atlas_lab`,
  [lab.md](lab.md)). Untrusted: any web page open in the browser can try to
  send them, and any process on the computer can.
- **The internet** ([research.md](research.md)) — search results and
  pages read by `atlas_research`. Untrusted: their text can be wrong,
  misleading, written to manipulate a reader, or crafted to attack a parser,
  a browser or the local network.
- **Statements and examples** (v5.0 Phase 0, experimental) — sentences
  given to the CIR session (`atlas_genesis.cir`) and labelled examples given
  to the concept learner (`atlas_genesis.concepts`). Untrusted as *claims*:
  they are believed as the user's statements, never as verified facts, and
  every answer derived from them says so.

## Threats and failure modes

| # | Threat / failure mode | Main controls | Residual risk |
|---|---|---|---|
| T1 | Malicious or pathological task inputs (huge lists, deep nesting, inputs crafted to make search explode) | Data-only parsing (C2), sandbox value limits (C3), budgets and deadlines (C4) | Input size is not limited before parsing or search; see N6, N7. |
| T2 | Resource exhaustion by search or consolidation | Candidate tiers, CPU deadline, bank cap, corpus and revisit caps (C4) | Deadline granularity and extra budgets (N7); no OS-level limits (N6). |
| T3 | Tampered SQLite file (altered library, episodes, facts, calibrator) | Data-only loading: JSON and s-expressions, operators resolved against the whitelisted library (C2) | Behaviour can be changed without running the gate; see N2. |
| T4 | Audit tampering (edit, delete, truncate, rewrite) | Hash chain with `verify_audit` (C8) | Full rewrite and tail truncation are undetectable without an external anchor; see N1. |
| T5 | An evolution step that tries to alter protected targets, approve itself, or game its evaluation | Frozen policy and fingerprint check (C5), protected targets and risk levels (C6), empirical gate on held-out validation tasks without memory access (C7), versioning and rollback (C9) | Risk labels are set by the proposing code (N5); small validation sets (see ADR-0006). |
| T6 | A contributor adds unsafe code (network, subprocess, `eval`, dynamic imports, I/O operators) | Static safety tests in CI (C10), review | Regex-based checks can be evaded (N4). |
| T7 | Wrong generalisation presented as fact | Verification against examples, honest failure, ambiguity detection with a disambiguating query, calibrated confidence (C12) | Examples can underdetermine a task; confidence is an estimate. |
| T8 | CI supply chain | Standard-library core. Tests and builds have read access. The release job has contents write access for version tags. The edition builder verifies pinned inputs and uses DuckDB | Actions are referenced by major-version tag, not pinned to a commit SHA (see recommendations). |
| T9 | Requests to Atlas Lab from other machines, from other web sites open in the browser (cross-site requests, DNS rebinding) or with oversized and malformed bodies | Loopback-only binding and request guards (C13) | Any local process can use the app; no authentication (N10). |
| T10 | Poisoned statements and rules (v5.0 Phase 0): a false fact or an over-general rule ("every server is safe") changes later answers | The compiler reads only what its grammar covers and abstains otherwise. Every fact and rule keeps its source, sentence and record time, and every answer can be explained down to them. Retraction is possible. Contradictions are reported, not resolved silently. Only explicit user statements are admitted from chat (C14). | A well-formed false statement is believed until it is retracted. There is no record of *who* said it beyond the session. The procedural audit does not prove statement accuracy (N11). |
| T11 | Resource exhaustion by rules (v5.0 Phase 0), such as a transitive relation over a long chain | Derivation budgets: at most 200,000 derived facts and 1,000 rounds per closure. A cut closure answers "unknown (incomplete)", never "false" (C14). | The budget counts facts, not CPU time: the Phase 0 chain test hit it after 5.9 CPU-s. The experimental API lacks a general input cap. The chat notebook limits statements to 80 per conversation and 350 characters each. Memory per fact has not been measured. |
| T12 | Concept poisoning (v5.0 Phase 0): mislabelled examples produce a wrong concept, and a promoted wrong concept changes every later search that uses it | A concept is promoted only if it is validated on at least 10 held-out labelled values with no error. It then goes through the evolution gate (C7), with versioning and rollback (C9). Answers computed by a concept are labelled with its revision and status. | The validation labels come from the same person as the training labels. Promotion is classified as low risk, so it is automatic (N5). |

## Controls as implemented

**C1 — A total, I/O-free language.** ACR programs are compositions of 61 pure
operators with no recursion, no loops other than bounded higher-order
operators over bounded lists, and no I/O. Partial operations raise
`EvalError`. `tests/test_security.py::test_operator_set_has_no_io` checks
that no operator is named `open`, `read`, `write`, `print`, `input`, `exec`,
`eval` or `system`. See [ADR-0003](adr/0003-acr-typed-combinators.md).

**C2 — No code execution from data.** Programs are compiled into nested
closures over whitelisted operator implementations
(`representation/interpreter.py`); `eval`, `exec`, `compile(`, `os.system`,
`os.popen` and `__import__` do not occur in the package (static test).
User values are read with `ast.literal_eval` (data only;
`test_parser_does_not_execute_code`); programs and library records are read
from s-expressions and JSON, and every operator name is resolved against the
library — an unknown name is an error, not a lookup into the host.

**C3 — Sandbox value limits** (`sandbox/limits.py`): integers produced by
growing operations must stay within ±`MAX_INT` (10⁹); lists built by
`append`, `cons` and `flatten` are limited to `MAX_LEN` (256) elements;
`range` accepts at most `MAX_RANGE` (64). Violations raise `EvalError`, and
the search treats the candidate as non-existent.

**C4 — Budgets.** Per task, the Elastic Cognitive Engine spends at most the
profile's cumulative candidate tiers (each clamped to
`Policy.max_candidates_per_task` = 5,000,000) and stops at a CPU deadline of
`min(profile.cpu_seconds_per_task, Policy.max_cpu_seconds_per_task = 300 s)`.
The value bank is capped at the profile's `max_entries`. Consolidation is
bounded by `consolidation_corpus`, a template shortlist and at most
`max_new_abstractions` proposals per round; revisiting failed tasks is capped
at `revisit_limit` tasks and the first two tiers. See
[ADR-0010](adr/0010-cpu-first-profiles.md).

**C5 — Frozen policy with a tamper check** (`security/policy.py`). `Policy` is
a frozen dataclass. `PolicyGuard` stores its SHA-256 fingerprint at start-up
and re-checks it on every authorization, around every gate evaluation and on
rollback; a mismatch raises `SecurityViolation`
(`test_policy_tampering_is_detected`). The genesis audit entry records the
policy fingerprint and profile.

**C6 — Protected targets and risk levels.** `authorize(target, risk)` returns
`forbidden` for the targets `policy`, `resource_limits`, `permissions`,
`objectives`, `audit`, `supervision`, and for any `critical` risk; `auto` for
risks up to `auto_approve_max_risk` (`low`); `human` otherwise. Forbidden
proposals are never evaluated or executed — this check runs before the
gate's ablation switch, so even the ungated ablation cannot touch protected
targets (`test_protected_targets_are_forbidden`,
`test_medium_risk_waits_for_a_human`).

**C7 — Empirical evolution gate** (`evolution/gate.py`). A proposed library is
evaluated in a fresh engine without memory, on validation tasks, against the
current library: no regressions allowed (default) and a measurable benefit
required (more tasks correct, or at least 5 % fewer candidates on the tasks
both solve). Decisions are stored in the `proposals` table. See
[ADR-0006](adr/0006-empirical-evolution-gate.md).

**C8 — Hash-chained audit log** (`substrate/graph.py`). Each entry stores
`prev_hash` and `hash = SHA-256(JSON{ts, actor, action, detail, prev})`.
`verify_audit()` recomputes the chain; `python -m atlas_genesis stats`
reports `audit_chain_valid`. Audited events: genesis (policy fingerprint,
profile), every decision taken by the evolution gate (promoted, rejected,
pending approval, forbidden), rollbacks, and resolution of contradictions in
semantic memory (`test_audit_log_is_tamper_evident`). Proposals discarded
before reaching the gate (for example, because they depend on a rejected
abstraction) appear in the consolidation report but not in the audit log.

**C9 — Versioned library and rollback.** Every promotion stores a new
version with its parent, the change and the gate's evidence;
`python -m atlas_genesis history` lists versions and
`python -m atlas_genesis rollback <version>` reactivates one (the genesis
version is `base`). Rollbacks are audited.

**C10 — Static safety tests in CI** (`tests/test_security.py`, run on every
push and pull request): no imports of `socket`, `urllib`, `http`, `requests`,
`subprocess`, `multiprocessing`, `pickle`, `marshal`, `shelve`, `importlib`,
`ftplib`, `smtplib`, `telnetlib`, `asyncio`, `threading`, `webbrowser`
anywhere in `atlas_genesis/`; no dynamic code execution; no indirect process
creation (`os.fork`/`exec*`/`spawn*`/`posix_spawn*`/`startfile`, `pty`, and
`platform.processor()`/`platform.platform()`/`platform.architecture()`, which
can run a command); `ctypes` confined to `compute/meter.py`.

**C11 — Minimal capabilities.** The core uses the personal SQLite database. It also reads the installed reference edition, the Linux RAPL energy counter and
`/proc/cpuinfo` if present. The meter uses a read-only Windows memory query (`GetProcessMemoryInfo`). The host can load a native scoring policy. The core contains no networking, process-creation or
threading code. `compute/meter.environment()`, which describes the machine in
benchmark results, deliberately avoids `platform.processor()` and
`platform.platform()`, because on Linux and macOS they run `uname -p` in a
subprocess; it reads the CPU model from `/proc/cpuinfo` (Linux) or the
`PROCESSOR_IDENTIFIER` environment variable (Windows) instead.

**C12 — Honest failure.** An answer is returned as solved only if it
reproduces every example; recalled and reused programs are re-verified
against the current examples. When the budget runs out the engine reports
the reason and its closest partial hypothesis, and when several programs fit
but behave differently it lowers confidence and proposes a query.

**C13 — Atlas Lab request guards** (`atlas_lab/server.py`, tested in
`tests/test_lab.py`). The local test app lives in its own package, so C10 and
C11 still hold for `atlas_genesis` ([ADR-0011](adr/0011-local-lab-app.md)).

- **Binding.** The server binds to `127.0.0.1` or `::1` only; any other
  address is refused at start-up.
- **Host allowlist.** `Host` must be `127.0.0.1:<port>`, `localhost:<port>` or
  `[::1]:<port>`, against DNS rebinding.
- **Cross-site requests.** API requests must carry `X-Atlas-Lab: 1`, which a
  cross-site page cannot add without a CORS preflight. Preflights, CORS
  headers and the `PUT`, `DELETE`, `PATCH` and `OPTIONS` methods are refused.
  A present `Origin` must be the app's own. `Sec-Fetch-Site` must be
  `same-origin` or `none`.
- **Request bodies.** JSON only, at most 64 KB, with typed per-field
  validation. At most 40 examples and 20 test inputs.
- **Static files.** They come from an exact table built at start-up; no
  request path is ever resolved against the file system.
- **Response headers.** A strict Content-Security-Policy (`default-src
  'self'`, no inline code, `frame-ancestors 'none'`), `nosniff`, no referrer,
  and same-origin opener and resource policies.
- **Page code.** The pages set text with `textContent` only. Tests forbid
  `innerHTML`-style APIs and `eval`.
- **Process.** The app's code creates no processes and runs no dynamic code
  (a static test). Request threads read the memory through read-only SQLite
  connections. One worker thread owns the cognitive system, and every library
  change still goes through the gate (C6, C7).

### Conversation and the Windows app

- **Reviewable drafts.** The [file builders](../atlas_genesis/dialogue/recipes.py) return text and fixed file names. The interface uses text nodes for preview and an explicit download action. Study HTML escapes source text and blocks scripts, remote resources and form submissions. The application does not run a draft. Downloaded scripts can change a system if executed by the owner. Review them separately and pilot before deployment. Reference checks only look for terms at planned addresses.

- **The dialogue core describes, the host acts.** `atlas_genesis.dialogue`
  has no OS or network code; it returns action descriptors and refuses
  destructive requests (shut down, delete, install, format, registry,
  terminals) itself, writing the refusal to the audit log.
- **Fixed targets.** `atlas_desktop.actions` opens only listed programs and
  known folders, started without a shell; `http`/`https` sites need a
  single-use confirmation token (10 minutes). Every executed action is audited.
- **Data, not code.** Literals in messages are read with `ast.literal_eval`;
  arithmetic is evaluated by walking a restricted AST (bounded exponents).
- **Secrets.** A heuristic filter can refuse sensitive requests. It can miss secrets. Do not paste them into chat or notes.
- **Local reasoning.** The current application has no language-model bridge.
  It loads a numeric policy library built from the Rust source in this repository.
  The library only receives numeric inputs. The independent Python implementation
  supports source installs without the library.
- **Installer.** The Python runtime is the official embeddable package,
  checked against a pinned SHA-256 at build time; the `._pth` file limits
  imports to the runtime and the app folder. The program folder is in Program
  Files (not writable by standard users). The MSI is **not code-signed** yet.
- **No authentication.** Like Atlas Lab, the app trusts every local user
  session that can reach the loopback port; use it on a single-user computer.

### Research and the knowledge base

For new web research, page bodies and the search index live in an in-memory database.
Conversation metadata, questions, feedback, routes, short relations and audit
records are persistent. Existing 0.3 data are preserved. Idle checks are off
by default and require both Allow and a separate explicit switch. A check reads
up to 64 KiB from a recurring public reference route, at most one route per
15 minutes. These requests disclose the page being checked to its host.
See [the retention guide](memoria-adaptativa.md).

- **The core still has no network code.** The conversation emits a `research`
  descriptor; the host package `atlas_research` does the network work. The
  static test that forbids `socket`, `urllib`, `http`, `subprocess`,
  `threading` and friends in `atlas_genesis` is unchanged.
- **Consent.** Internet research is *Always ask* by default: the reply holds a
  single-use token (10 minutes) that only the app's own page can redeem
  (same `X-Atlas-Lab` header and origin checks as every other request).
  *Allow* and *Off* are explicit choices saved in `research.json`. Requests,
  consents, refusals and every page read are audited.
- **What leaves the computer.** The question text (as a search query) and
  ordinary page requests with a generic user agent. No cookies, logins or
  form posts other than the DuckDuckGo search form. Questions about the user
  are not researched unless explicitly asked.
- **Address guard (SSRF).** Only `http`/`https` on ports 80 and 443. Names are
  resolved and **every** address must be public: loopback, private, link-local,
  carrier-grade NAT, multicast, reserved and unspecified ranges and names like
  `localhost`, `.local`, `.internal`, `.lan` are refused. Redirects (at most
  5) are checked hop by hop before they are followed. After connecting, the
  address actually reached is checked too, so a name that resolves to a
  public address for the check and to a private one for the connection (DNS
  rebinding) is refused. When the user has configured a proxy in the
  environment, the proxy makes the connection and this last check is skipped.
- **Polite reading.** robots.txt is honoured; one request per second per site;
  responses over 3 MB are cut; only text types are read; timeouts on every
  request and a time budget per research. A search engine that answers with a
  human check is paused for 10 minutes; it is never bypassed.
- **Page content is data.** Pages are parsed by the standard library HTML
  parser into text blocks; nothing in them is executed, followed as an
  instruction or used to choose an action. In the app, lesson text is
  inserted with `textContent`, links are rendered only for `http(s)` URLs and
  open in the system browser with `rel="noopener noreferrer"`, and the page's
  Content-Security-Policy is unchanged (no inline scripts, no `eval`).
- **Learning is bounded.** Feedback changes only knowledge-base content:
  passage counts, site trust, ranker weights (clipped), step fixes,
  corrections and blocks. It cannot change permissions, consent settings,
  limits or the audit log. "Esqueça o que aprendeu sobre X" deletes a topic.

### Statements, rules and learned concepts (v5.0 Phase 0, experimental)

**C14 — Statements are claims with provenance** (`atlas_genesis/cir/`,
tested in `tests/test_cir.py`).

- **The compiler abstains.** A sentence outside the controlled grammar is
  not stored, and the reply says why. In the Phase 0 measurement, all 20
  out-of-scope sentences were abstained and none of 87 was misread. That
  measurement is not blind ([hypotheses](../research/v5-phase0/hypotheses.md), H15).
- **Provenance and time.** Every fact and rule keeps its source, its sentence
  and its record time. Facts can have a valid time. Retraction closes the
  record interval without deleting it, so earlier states can still be asked
  about.
- **Contradictions stay visible and local.** Answers take four values (true,
  false, both, unknown). A contradiction is reported with both sides. It does
  not make unrelated answers change: 0 changed in the Phase 0 measurement at
  up to 20,000 facts (H16 c).
- **Budgets.** Closures stop at 200,000 derived facts or 1,000 rounds and
  report the answer as incomplete. They never report a missing derivation as
  false.
- **Learned concepts are labelled.** A concept attached to the knowledge base
  answers as "computed by learned concept *name* (revision, status)". It never
  answers as a stated fact. A statement that contradicts it is reported as a
  contradiction.
- **Rule input.** Only explicit user statements enter the chat's CIR notebook.
  The research process does not populate the proof system.
- **Same core rules.** The new modules are part of `atlas_genesis`, so the
  static tests (C10) apply to them: no network, process, threading or
  dynamic-code imports.

## What is not guaranteed

**N1 — The audit chain has no external anchor.** Anyone with write access to
the database can modify entries and recompute every hash, or delete the last
entries; `verify_audit()` will still succeed. The chain detects *partial*
edits (changing or deleting an entry in the middle), not a determined
adversary with file access. *Mitigation:* periodically copy the latest
`hash` and the entry count to a place the process cannot write (a signed
commit, another machine, a write-once log).

**N2 — The database is trusted on load.** A modified `library_versions` row
can activate abstractions that never passed the gate (they can only combine
whitelisted operators, so they cannot execute host code, but they change
behaviour). Episodes, facts and calibrator weights can likewise be altered.
*Mitigation:* restrict file permissions; keep backups; compare the active
library with `history` and the audit log.

**N3 — Single user, no authentication.** Whoever can run the process can run
`rollback`, replace the database or construct `AtlasGenesis` with a different
`Policy`. Proposals that require human approval are recorded as
`pending_approval`, but v0.1 has **no approval command** and no notion of an
authenticated approver. The policy in force is audited at genesis only, not
at every start-up.

**N4 — In-process code is trusted; static checks are heuristics.**
`PolicyGuard` defends against accidental mutation and against the evolution
mechanism, which can only emit proposals. It cannot defend against other code
in the same interpreter (Python has no enforced private state). The policy
flags `allow_network`, `allow_host_code_execution`,
`allow_self_replication` and `allow_infrastructure_acquisition` are
declarative: they are part of the fingerprint, and the guarantee comes from
the *absence* of those capabilities in the code. The static tests are
regular expressions and can be evaded by obfuscated code (for example
attribute lookups on `builtins`); code review remains necessary. Scripts in
`benchmarks/` and `examples/` are outside the scanned package (the benchmark
runner uses `multiprocessing` and writes result files).

**N5 — Risk labels are self-assigned.** The proposing code sets the risk of
each proposal. In v0.1 the system only generates `add_abstraction` and
`archive_abstraction` proposals on the `library` target with risk `low`.
Protection of the protected targets does not depend on the label; correct
labelling of any future proposal kind must be tested.

**N6 — Python-level limits are not an OS sandbox.** There is no seccomp,
container, cgroup or ulimit applied by Atlas Genesis. Memory is bounded only
indirectly (bank cap, value limits); Python's own allocations, SQLite's cache
and very large inputs are not capped.

**N7 — Budget granularity.** The CPU deadline is checked between chunks of
100,000 candidates, so it can be overrun by one chunk. The tier caps apply to
search; the recall check (1 candidate), the reuse checks (up to
`reuse_limit` = 200) and the post-solution search for alternatives (up to the
profile's `alt_budget_cap`) come on top. Value limits apply to values
*produced by operators*; task inputs themselves are not size-checked, and the
Python documentation warns that `ast.literal_eval` can exhaust memory or the
interpreter stack on very large or deeply nested input.

**N8 — Data at rest is not encrypted.** The database stores the examples you
give it, the facts you assert and derived programs in plain text. Treat it
as sensitive if your inputs are.

**N9 — Results integrity relies on process.** Raw experiment JSON files can
be edited; `benchmarks/make_report.py` regenerates every table and figure from
them, so commit raw results together with the report and record the commit
that produced them.

**N10 — Atlas Lab trusts the local machine.** The app has no
authentication. Any process on the computer, under any user account, can
reach its loopback port and teach, consolidate or roll back. A browser
extension with access to the page can act in it. Do not run it on a machine
shared with people you do not trust. Keep the port private. The standard-library HTTP server is designed for a single user on loopback. A private SSH tunnel must remain limited to that user's local machine. Two app instances writing the
same memory file are not supported.

**N11 — Statement provenance and persistence.** The original Phase 0 CIR session lives in memory. The application persists the user's explicit statements in the personal SQLite database by chat. It reconstructs the logic context from those statements. Clearing the conversation clears that notebook. Stored claims have no independent verification of the speaker or accuracy. The procedural audit chain cannot establish either. See the [conversation guide](conversation.md).

## Operational recommendations

- Run as an unprivileged user. For untrusted inputs, run inside a container
  or VM with memory and CPU limits enforced by the operating system.
- Validate input size before calling `solve` if you expose Atlas Genesis to
  other people. Do not expose the CLI or API as a network service. The app has no
  authentication, rate limiting or multi-tenant isolation.
- Keep each database in a private directory with restrictive permissions; back
  it up (including `-wal`/`-shm`, or after a clean close) before experiments.
- After consolidation, review `python -m atlas_genesis history`,
  `abstractions` and `stats` (check `audit_chain_valid`), and anchor the audit
  head externally (N1).
- Use one process per database file. That includes Atlas Lab: one running
  app per memory file.
- Run Atlas Lab only on a single-user computer, and never expose its port
  beyond loopback (N10).
- Leave internet research on *Always ask* unless you trust every question you
  type to leave the computer; a SearXNG instance must be a public `https`
  address (the address guard refuses private ones by design).
- Choose the smallest resource profile that answers your question; the
  `test` profile is meant for CI.
- In CI, consider pinning third-party GitHub Actions to commit SHAs and
  enabling branch protection with required reviews and status checks.
- Never add a runtime dependency, an I/O operator, dynamic imports or
  `eval`/`exec` to the package without an ADR and a security review; keep
  `tests/test_security.py` passing and extend it when you add a new kind of
  capability.

## Reporting a vulnerability

Please **do not open a public issue** for a vulnerability. Use GitHub's
private vulnerability reporting for this repository
(**Security → Advisories → Report a vulnerability** on
<https://github.com/sesantanajr/Atlas-Genesis>). If that option is not
available, contact the maintainer privately through their GitHub profile and
ask for a private channel.

Include: the commit or version, your platform and Python version, a minimal
reproduction, the impact you observed or expect, and whether the issue is
already public. Coordinated disclosure is appreciated; no bug bounty is
offered.

## Shopping and local drafts in 0.9.1

The Portuguese product flow always asks before fetching public JSON-LD from KaBuM!, even when general search is enabled. The outbound URL uses a product slug. Price ceilings and messages remain on device. The retailer still receives network metadata. Offer links lead to a third-party site when opened. Results are untrusted data. The app never signs in or places orders. It may reuse a matching in-memory response for 15 minutes. Selected prices, URLs and the retrieval time remain in local chat history. Email drafts and pasted quotes also use local history. The app does not send mail.


## Research changes in 0.9.2

The Web control in chat uses the same ask, allow and deny settings as Knowledge. Ambiguous suggestions need one-time approval. Existing always-allow profiles keep Mwmbl, Crossref and IBGE off until enabled. Public search can send query terms to api.mwmbl.org, api.crossref.org or servicodados.ibge.gov.br and retrieve linked pages, including DOI redirects. Optional official lookups use built-in public URLs, version numbers or a fixed help topic. Access is limited by the application fetcher, page budgets and provider policies. A human verification challenge pauses that provider. Queries must be public, since private-data heuristics are incomplete.

The Rust evidence scorer compares UTF-8 byte triples across an excerpt and inside a 112-byte window. This measures relevance only. Source text is untrusted. No commands are derived from pages. Reopening a conversation can redisplay its own recent research summaries while the process still has them. The persistent transcript records the question and domains. Explicitly saving to Canvas retains the selected content. Compact evidence, URLs, audit events and pending questions still use the existing retention rules.
