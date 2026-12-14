# Security policy

Atlas Genesis is a research prototype (v0.1). The threat model, the controls
that are implemented and the things that are explicitly **not** guaranteed are
described in [docs/security.md](docs/security.md).

## Reporting a vulnerability

Please report vulnerabilities **privately**, through GitHub's
[private security advisories](https://github.com/sesantanajr/Atlas-Genesis/security/advisories/new)
for this repository. Do not open a public issue for a vulnerability.

Useful reports include: the affected file and function, the input or database
state that triggers the problem, what happens, and what you expected. Examples of
what we want to hear about:

- a task, value or stored database row that makes the interpreter escape the
  sandbox limits, hang, or exhaust memory beyond the active resource profile;
- any way for an evolution proposal to change a protected target (policy,
  resource limits, permissions, objectives, audit, supervision) or to be promoted
  without passing the gate;
- audit-chain tampering that `verify_audit` does not detect (beyond the documented
  limitation of an unanchored chain);
- code paths that execute host code, open network connections or start processes.

## Supported versions

Only the `main` branch is maintained. No release has been published yet.
