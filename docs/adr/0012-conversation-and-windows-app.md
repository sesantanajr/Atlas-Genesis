# ADR-0012: A symbolic conversation that grows its language, and a Windows app

**Status:** Accepted — 2026-12-14

> **Implementation update.** This record documents the 0.2 design. The optional language bridge described below was removed in 0.4. The [current dialogue](../conversation.md) uses local rules, deduction and search.

## Context

People want to *talk* to Atlas Genesis and give it commands, and to install it
on Windows like any other program. The obvious design — put a large language
model in front of the core — contradicts the programme: no mandatory external
models, no tokens for native operations, language as a means of
communication rather than of thought ([ADR-0008](0008-no-neural-component-v0-1.md),
[ADR-0009](0009-language-as-interface.md)). It would also confound what is
under study: whose learning would the user be watching?

## Decision

1. **A deterministic dialogue layer in the core** (`atlas_genesis.dialogue`).
   Ordered intent rules over a skeleton of the message (literals replaced by
   `§`), bilingual phrasebook, no network and no OS calls. Every reply carries
   the intent, the rule and a reading confidence.
2. **The language grows by use, not by training.** Three mechanisms, each
   stored in the memory and audited:
   - *skills*: a program learned by example and verified is named and becomes
     a verb;
   - *learned phrases*: after a message it did not understand, "quero dizer
     <command>" stores the message as a pattern over its data, so it
     generalises to new values;
   - *shortcuts*: "quando eu disser X, faça Y".
3. **Facts use the existing semantic memory** with validity times, so a new
   statement supersedes an old one without erasing it. Secrets are refused.
4. **Actions are descriptors.** The core describes `open_app`, `open_folder`,
   `open_url`, `sysinfo`, `navigate`, `consolidate`, and refuses destructive
   requests itself. The host executes only fixed-table targets; web sites
   need a single-use confirmation.
5. **An optional, advisory language bridge** to a model on the same computer
   (Ollama), off by default, loopback only, in the app package. It answers
   only what the core did not understand and can execute nothing.
6. **A Windows app without new dependencies.** `atlas_desktop` serves the
   existing web app and shows it in an Edge app window; an MSI built with WiX
   bundles the official Python embeddable distribution (pinned SHA-256) and
   two small C# launchers compiled by the .NET Framework compiler present on
   Windows.

## Alternatives considered

- **LLM front-end** (cloud or local, always on): rejected — mandatory model,
  token cost, opaque interpretation, confounds the learning under study.
- **A small neural intent classifier**: deferred — needs training data and a
  runtime; rules are enough for a small vocabulary and are inspectable. The
  learned-phrase mechanism collects exactly the data such a component would
  need, should it ever pay for itself.
- **pywebview / Electron / Tauri for the window**: rejected for now — extra
  runtimes (WebView2 bindings, Node, Rust toolchain) for what Edge's app mode
  already gives; the server and page are unchanged.
- **PyInstaller single file**: rejected — slower start (unpacking), frequent
  antivirus false positives, and no real installer (shortcuts, PATH, uninstall).

## Consequences

- The conversation understands a small, explicit vocabulary plus what each
  user teaches it. It does not understand arbitrary prose; with the bridge on,
  free text gets a labelled, advisory answer.
- The core still has no network or process code (static tests unchanged in
  intent; the "no built-in eval/exec/compile" test now allows `re.compile`).
- The installer is not code-signed; SmartScreen may warn until it is.
- No scientific claim is attached to the conversation layer.
