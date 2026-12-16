# Atlas Lab

This bilingual local interface powers the [Windows app](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App). From a checkout, Python 3.9+ runs the personal memory, controlled conversation and experiments. The [offline collection](https://github.com/sesantanajr/Atlas-Genesis/wiki/Offline-Library) needs a separate build when running from source.

```bash
git clone https://github.com/sesantanajr/Atlas-Genesis.git
cd Atlas-Genesis
python -m atlas_lab        # then open http://127.0.0.1:8765/
```

The interface is in Portuguese and English, with light and dark themes.
The full guide, with every option, the API and the security model, is
[docs/lab.md](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/lab.md).

## Monitor a read-only goal

Open **Conversation → Goals** to create a goal, browse its timeline or review unresolved alerts. The [temporary monitoring exercise](https://github.com/sesantanajr/Atlas-Genesis/wiki/Monitoring-and-Continuity) includes a simulated inventory and clock. The ordinary installation starts without an authorised fleet inventory.

## What you can do

| Page | What it is for |
|---|---|
| **Conversation** | Open a chat, teach a skill, run a deduction or ask for an explanation. |
| **Library** | Search the Portuguese edition, rate an entry, add a note and resolve a conflict. |
| **Knowledge** | Inspect sources, route scores and corrections. Configure web permission and idle review. |
| **Lab** | Teach a task with input → output examples. See the program, the strategy that found it (recall, reuse or search), the effort in candidate programs and a calibrated confidence. Answer the question Atlas asks when your examples are ambiguous. Mark the answer correct or incorrect. Run the program on new inputs. |
| **Evolution** | Key figures; consolidation, on request or by itself when the app is idle, with the gate's report; calibration of confidence; effort per task over time; where solutions come from; the library timeline. |
| **Training** | Curriculum training with an automatic teacher, using the [benchmark](https://github.com/sesantanajr/Atlas-Genesis/wiki/Benchmarks-and-Results) protocol. A **learning test** that solves unseen tasks with the current memory and with an empty one, and compares them with confidence intervals. |
| **Memory** | Learned abstractions, episodes, library versions with one-click restore, and every [evolution gate](https://github.com/sesantanajr/Atlas-Genesis/wiki/Cognitive-Evolution-and-Safety) decision with its evidence. |
| **Safety** | The hash-chained audit log, the immutable policy, the resource profile and limits, and what the app can and cannot do. |

## How it shows continual learning

1. **Online.** Every solved task is stored at once. The same task is
   answered next time by *recall*, and a task of the same type may be
   answered by *reuse*.
2. **Feedback.** It updates the calibration of confidence. A solution marked
   incorrect is never reused. A confirmed one protects later consolidations
   from regressions.
3. **Offline.** Consolidation proposes abstractions from sub-programs that
   repeat across solutions. The gate promotes one only if it causes no
   regression and gives more correct answers or at least 5% less effort. In
   the app this happens on request, or after 8 new solutions once nobody has
   used the app for 20 s.
4. **Measured.** The learning test is the controlled comparison. The charts
   on the Evolution page describe what happened, but tasks differ in
   difficulty, so the charts are not evidence.

Expect few abstractions: most proposals are rejected, and a report with every
proposal rejected is the gate refusing a change without evidence.
[docs/lab.md](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/lab.md#how-the-app-drives-continual-learning)
describes one measured run and how to reproduce it.

## How it is built

- **A separate package** (`atlas_lab`), so the cognitive core still has no
  network or threading code. See
  [ADR-0011](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0011-local-lab-app.md).
- **A standard-library HTTP server** bound to `127.0.0.1` or `::1` only.
- **One worker thread owns the cognitive system.**
  - Interactive requests go first.
  - Training, consolidation and the learning test advance one step at a
    time, and can be cancelled between steps.
- **The pages read the memory** through read-only SQLite connections.
- **A web app with no build step:**
  - plain ES modules, CSS and SVG charts;
  - local static assets. The host can fetch public sources with permission;
  - a strict Content-Security-Policy;
  - installable as an app in Chrome and Edge.

## Safety in one paragraph

The app protects against three things:

- other machines, because it binds to loopback only;
- other web sites open in your browser: it checks `Host`, `Origin`,
  `Sec-Fetch-Site` and a custom header, so cross-site requests and DNS
  rebinding are refused;
- itself: each proposed procedural abstraction goes through the same evolution gate,
  policy and audit as the command line.

It has **no authentication**: any program on the computer can use it while it
runs. Use it on a single-user computer, and never expose its port beyond
loopback. Details:
[security guide](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/security.md)
(C13 and N10).

Next: [Getting Started](https://github.com/sesantanajr/Atlas-Genesis/wiki/Getting-Started) · [Continual Learning](https://github.com/sesantanajr/Atlas-Genesis/wiki/Continual-Learning) · [Cognitive Evolution and Safety](https://github.com/sesantanajr/Atlas-Genesis/wiki/Cognitive-Evolution-and-Safety)
