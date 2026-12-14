# ADR-0011: Atlas Lab, a local web app in a separate package

**Status:** Accepted — 2026-12-14

## Context

The command-line interface solves one task per call. That is enough for
scripts and experiments, but poor for what continual learning needs people
to see:

- a task taught, checked and corrected;
- the next task reusing the experience;
- consolidation proposing abstractions and the gate refusing most of them;
- the effect of all this on unseen tasks.

The project needed its own interactive test app for that. It is not an
integration into a general-purpose agent: what is under study is Atlas's own
learning, and a language model in the loop would confound it.

The app has to respect decisions already taken:

- standard library only, with no third-party dependency
  ([ADR-0001](0001-python-stdlib-prototype.md));
- no networking, threading or process creation inside `atlas_genesis`,
  enforced by static tests (`tests/test_security.py`);
- no autonomous change of permissions, resource limits, objectives, audit or
  supervision ([ADR-0006](0006-empirical-evolution-gate.md)).

## Decision

1. **A second top-level package, `atlas_lab`**, next to `atlas_genesis`. It
   imports the core and is never imported by it, so the core's static
   guarantees stay unchanged. This extends
   [ADR-0002](0002-single-package-layout.md): one package for the cognitive
   system, and one for the shell around it.
2. **The standard library's `http.server` (`ThreadingHTTPServer`)**, bound
   to the loopback address only (`127.0.0.1` or `::1`; anything else is
   refused at start-up). A JSON API serves a static web app.
3. **One worker thread owns `AtlasGenesis`.**
   - Interactive jobs run first.
   - Background jobs (consolidation, curriculum training, the learning test)
     are generators advanced one step at a time, so they can be cancelled
     and never block an interactive request for more than one step.
   - Automatic consolidation runs in the same worker. It is subject to the
     core's own trigger (`should_consolidate`) and to an idle time.
4. **Read-only connections for views.** Request threads open SQLite
   connections with `mode=ro`, and `Memory(path, readonly=True)` refuses
   writes.
5. **A web app with no build step:**
   - plain ES modules, CSS and SVG, with no framework and nothing loaded
     from other hosts;
   - a strict Content-Security-Policy: no inline scripts, styles or
     handlers;
   - text always set with `textContent`;
   - Brazilian Portuguese and English, light and dark themes;
   - installable as a progressive web app.
6. **Request guards against the browser itself:**
   - a `Host` allowlist, against DNS rebinding;
   - a required custom header, plus `Origin` and `Sec-Fetch-Site` checks,
     against cross-site requests;
   - JSON bodies of at most 64 KB;
   - no CORS;
   - static files from an exact table.

## Alternatives considered

| Alternative | Why it was rejected |
|---|---|
| Put the server inside `atlas_genesis` | It would break the static guarantee that the cognitive core has no network or threading code, which is cheap to check and valuable to keep. |
| A desktop GUI with `tkinter` | It is in the standard library, but charts, accessibility, theming and testing are all harder. The result looks dated, and its interface could not be tested over HTTP as the API is. |
| Electron, Tauri or another native shell | Third-party toolchains and runtimes, contrary to ADR-0001. They also need a build step to reproduce the app. |
| A web framework (Flask, FastAPI) with a bundled front end (React, Vite) | Dependencies and a build step. For one local user, the standard library is enough. |
| Atlas as a tool of a general agent (for example over MCP) | It answers a different question: how Atlas serves another system, not how Atlas itself learns. It may come later as a separate adapter, never as the main interface. |
| Push updates (WebSocket or Server-Sent Events) | Polling `/api/status` (2.5 s idle, 0.9 s busy), with incremental job logs, is simpler, works with `http.server`, and is fast enough for one user. |

## Consequences

**Positive**

- Zero dependencies and offline by construction. The app runs wherever the
  core runs.
- The whole app is testable with `http.client` in the standard test suite,
  security guards included.
- The core is unchanged in its guarantees. Its public API gained only small,
  general additions:
  - read-only memory;
  - episode and version queries;
  - feedback by episode id;
  - the candidate answers of an ambiguity query.

**Negative**

- No authentication. Any local process, under any user account, can reach
  the loopback port. This is documented in [lab.md](../lab.md) and
  [security.md](../security.md).
- `http.server` is not a hardened server. It is acceptable only because the
  app binds to loopback for one local user.
- Python's global interpreter lock makes page reads slower while the worker
  searches.
- The front end is hand-written, so mistakes a compiler would catch are
  caught by tests instead: translation keys, imports and forbidden APIs, in
  `tests/test_lab.py`.

**Risks:**

- Users may expose the port through a tunnel or proxy, which defeats the
  guards.
- Two app instances could write the same memory file.

Both are documented as unsupported.

## Revisit when

- The app must serve more than one user or another machine. That needs
  authentication and TLS, and a new ADR.
- Polling becomes a measurable cost, for example with many open pages or
  much larger memories.
- A native or multi-process core makes the single worker thread the
  bottleneck.
