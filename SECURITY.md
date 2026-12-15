# Security policy

Atlas Genesis is a single-user local application. The loopback server has no login and personal SQLite data is unencrypted. Avoid sharing a running instance or publishing its port. The [security guide](docs/security.md) covers the core, desktop actions, [offline edition](docs/offline-library.md) and optional [public research](docs/research.md).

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
- unapproved host execution, network requests outside the consent policy or process creation by the core.

## Supported versions

Only the `main` branch is maintained. See the [published packages](https://github.com/sesantanajr/Atlas-Genesis/releases) and [change history](CHANGELOG.md). Report the installed version and platform without attaching private conversations or databases.
