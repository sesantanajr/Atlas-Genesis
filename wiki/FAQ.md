# Frequently asked questions

[Guia em português](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR) · [Install](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App) · [Examples](https://github.com/sesantanajr/Atlas-Genesis/wiki/Conversation)

### How do I finish an update?

The 0.9.1 and 0.9.2 sidebar buttons change after each step. Complete the download, select **Install update** and finish Windows Setup. Reopen from Start and confirm **v0.9.3**. [Windows troubleshooting in Portuguese and English](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App).

### What is the current release?

[Atlas Genesis 0.9.3](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.9.3) is the application. [v5.0 Phase 0](https://github.com/sesantanajr/Atlas-Genesis/wiki/v5-Phase-0) is the name of an earlier research programme measured on 0.3.0. The [synthesis results](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/core-results.md) describe specific tasks and hardware.

### Can it write arbitrary software?

It assembles specific [drafts](https://github.com/sesantanajr/Atlas-Genesis/wiki/Files-in-chat) for Intune maintenance, inventory, data conversion, word counts, HTML pages and study. When a task is outside this range it may ask for clarification or research instructions. Documentation checks are textual. Atlas cannot certify production readiness.

### Does Atlas use a generative AI or a token service?

No. A controlled grammar, program synthesis, explicit rules and extractive search produce its answers. A question outside the grammar or the evidence can remain unanswered. Atlas makes no claim of general intelligence or superiority over other systems.

### Why is my download smaller than the installed database?

The Windows installer compresses the files. Both languages include the same [Portuguese collection](https://github.com/sesantanajr/Atlas-Genesis/wiki/Offline-Library) of 1,111,309 introductions. The code checkout and GitHub source archives omit the generated database. To add it to a checkout, [build the collection](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/offline-library.md#build-the-collection).

### Can I work without internet?

Yes. Turn off web research under **Knowledge → Internet**. Try `offline: Sistema Solar`. The MSI includes the database. Following a source link opens an external page. [Web research](https://github.com/sesantanajr/Atlas-Genesis/wiki/Research-and-Knowledge) uses public services with permission and has separate settings for idle checks.

### What improves with use?

Solved examples can be recalled and compiled into abstractions. Votes affect the order of offline results. Repeated observations can become durable notes and competing values require a choice. Web feedback changes route weights. The [evolution gate](https://github.com/sesantanajr/Atlas-Genesis/wiki/Cognitive-Evolution-and-Safety) tests proposed changes to the procedural library. It does not rewrite the application or its permissions.

### What happens when I start a new chat?

It starts a fresh history and logic notebook. Skills, facts, preferences and personal notes are shared. Deleting a note is independent of clearing a conversation. Close the app before copying `%LOCALAPPDATA%\AtlasGenesis` for backup. Personal storage is unencrypted. See [Memory](https://github.com/sesantanajr/Atlas-Genesis/wiki/Memory) and [security](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/security.md).

### Which parts run in Rust?

The native policy scores affinity, retention, route weights and review intervals. Python implements the symbolic core and a fallback for that policy. SQLite stores personal data and serves the read-only reference edition. [Runtime details](https://github.com/sesantanajr/Atlas-Genesis/wiki/CPU-First-Runtime)

### How are learning claims checked?

The [benchmarks](https://github.com/sesantanajr/Atlas-Genesis/wiki/Benchmarks-and-Results) measure candidates and CPU time per correct answer on defined tasks. Search is deterministic for fixed inputs and budgets unless a deadline cuts it short. Timing and memory vary by machine. [Metacognition](https://github.com/sesantanajr/Atlas-Genesis/wiki/Metacognition) refers to confidence and ambiguity checks.

### What are the terms of reuse?

The project code has no separate licence file. The collection has its own [credits and terms](https://github.com/sesantanajr/Atlas-Genesis/blob/main/packaging/offline/CREDITOS.txt). See the [Developer Guide](https://github.com/sesantanajr/Atlas-Genesis/wiki/Developer-Guide) for reproductions, fixes and contributions.
