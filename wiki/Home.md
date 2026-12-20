# Atlas Genesis 0.9.3

**[Baixar 0.9.3 em português](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-pt-BR.msi) · [Windows x64 in English](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-en-US.msi) · [GitHub Releases](https://github.com/sesantanajr/Atlas-Genesis/releases/latest)**

**Updating from 0.9.1 or 0.9.2?** In the sidebar choose **Check for updates → Download update → Install update**. Finish Windows Setup. If the version stays the same, [upgrade with the MSI](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App) and reopen Atlas from Start.

![Atlas Genesis](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/atlas-genesis-cover.jpg)

> **Atlas Studio is included.** Edit a versioned Canvas, compare measurements, review evidence, research up to three questions and infer Rust structs from JSON. [Studio guide in Portuguese](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/atlas-studio.pt-BR.md).

**[Leia em português](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR)** · [User guide](https://github.com/sesantanajr/Atlas-Genesis/wiki/Getting-Started) · [Source code](https://github.com/sesantanajr/Atlas-Genesis) · [Release notes](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.9.3)

Atlas Genesis is a personal symbolic assistant for offline reference, learning from examples and controlled deduction. Your conversations, taught skills and personal notes stay in your local SQLite database. The application runs on CPU without an external language model or API subscription.

## Get the offline edition

**[Baixar para Windows x64 em português](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-pt-BR.msi) · [Windows x64 in English](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-en-US.msi) · [SHA-256](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/SHA256SUMS.txt)**

The **737 MB** Windows 10/11 installers include the bilingual interface and the same Portuguese reference collection. Allow about **965 MB** for installed files plus working space. The MSI is unsigned. See [Windows installation and upgrades](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App).

![Atlas Genesis 0.9.3 Canvas in Portuguese](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/atlas-093-studio.png)

## What's new in 0.9.3

The update window shows the running version, installer size and next action. If the API fails or reports no upgrade, Atlas also checks the stable release file on GitHub. You choose when to download and install. Reloading the window restores progress while Atlas stays open.

If Windows Setup stops early, Atlas reports it the next time it starts. Look for **v0.9.3** below the app name. [Upgrade and troubleshooting guide](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App).

### Web research

Try `What's new in Python 3.14?` or `How do I cancel a Claude subscription?`. When local information is insufficient, Atlas can read public help pages, reformulate a query and follow references. Use **Web** below the composer to ask first, search automatically or stay offline.

Expand the page count to check the sources and choose **Dig deeper** to widen the search. Extracts, index abstracts and related documentation are labelled. Coverage depends on the accessible sources. Atlas cannot check your account or guarantee an offer. Local analysis uses Rust and extraction rules without a paid AI API or per-token billing.

### Chat and shopping

Use **Ctrl+K** to search recent messages or edit a prompt and resend it. In Brazilian Portuguese, try `Compare TVs 4K de 50 polegadas`. Each live search requires approval and covers one Brazilian retailer, KaBuM!. Paste one quote per line to compare installment totals and shipping offline. Draft email in Portuguese and ask for a shorter or more formal revision. The local dialogue engine uses rules and has limited language coverage.

### Compare and review in Canvas

Open **Compare options**, load the sample and run the comparison. Change the second weight from 3 to 8 and inspect the new ranking. Canvas keeps up to ten saved versions per conversation.

Try `Review: The trip takes 2 hours. The trip takes 90 minutes.` Atlas cites both passages and calculates the difference. Its rules recognise a few paraphrases and opposite states. Character generation is experimental. Remote pairing is off by default.

### Features from 0.8.0

Open **Conversation → Goals** to see deadlines, pauses, missed readings and recoveries on a timeline. Compare the time of a reported change with the start of a delay. Atlas keeps competing explanations when examples repeat and lets you inspect the proof of an earlier answer.

### Try it in a temporary database

On Windows, open `%ProgramFiles%\Atlas Genesis\Iniciar-Atlas-Demo.cmd`. From source, run `python -m atlas_lab.monitor_demo --port 0`. Open the address printed in the terminal. The demo uses fictional devices, blocks system actions and starts with web research off. Real fleet monitoring needs an authorised source.

[Monitoring guide](https://github.com/sesantanajr/Atlas-Genesis/wiki/Monitoring-and-Continuity) · [Security](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/security.md) · [Results and screenshots](https://github.com/sesantanajr/Atlas-Genesis/blob/main/experiments/continuity-review/REPORT.md) · [Previous release 0.7.4](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.7.4)

### Features carried over from 0.6.0

Ask **“Create a Windows 11 maintenance script for Intune remediation.”** Atlas prepares separate PowerShell detection and remediation drafts for the Windows component store. Review, copy or download each file. With permission the app checks documentation for expected terms. It never executes the drafts.

Try `Create a Python CSV to JSON converter`, `Build an HTML portfolio with a dark theme` or `Make a study plan about fotossíntese in 5 days`. These tasks use local rules and reusable components. The supported range is limited. [Examples and safe use](https://github.com/sesantanajr/Atlas-Genesis/wiki/Files-in-chat)

## Your first five minutes

| Goal | Try this | Guide |
| --- | --- | --- |
| Find a reference | `offline: sistema solar` | [Offline Library](https://github.com/sesantanajr/Atlas-Genesis/wiki/Offline-Library) |
| Teach an answer | `teach: project database = SQLite` then `project database?` | [Personal memory](https://github.com/sesantanajr/Atlas-Genesis/wiki/Memory) |
| Check a deduction | Teach a fact and a rule with `logic:`, then ask `Why?` | [Conversation](https://github.com/sesantanajr/Atlas-Genesis/wiki/Conversation) |
| Learn a procedure | Give examples and name the resulting operation | [Atlas Lab](https://github.com/sesantanajr/Atlas-Genesis/wiki/Atlas-Lab) |
| Check current information | Ask for web research and review the proposed query | [Research and Knowledge](https://github.com/sesantanajr/Atlas-Genesis/wiki/Research-and-Knowledge) |

**1,111,309 Portuguese article introductions** come from a [November 2023 Wikipedia snapshot](https://huggingface.co/datasets/wikimedia/wikipedia/tree/b04c8d1ceb2f5cd4588862100d08de323dccfbaa/20231101.pt). Entries may be incomplete or outdated. In **Knowledge → Internet**, choose **Off** for local-only research. Manually opening a source link uses a browser. [Collection credits](https://github.com/sesantanajr/Atlas-Genesis/blob/main/packaging/offline/CREDITOS.txt)

## Explore the project

- [Architecture](https://github.com/sesantanajr/Atlas-Genesis/wiki/Architecture-Overview) · [Developer Guide](https://github.com/sesantanajr/Atlas-Genesis/wiki/Developer-Guide) · [Decision Log](https://github.com/sesantanajr/Atlas-Genesis/wiki/Decision-Log) · [Security](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/security.md)
- [What Atlas can and cannot do](https://github.com/sesantanajr/Atlas-Genesis/wiki/FAQ) · [Glossary](https://github.com/sesantanajr/Atlas-Genesis/wiki/Glossary) · [Roadmap](https://github.com/sesantanajr/Atlas-Genesis/wiki/Roadmap)
- [Original synthesis benchmarks](https://github.com/sesantanajr/Atlas-Genesis/wiki/Benchmarks-and-Results) · [Research foundations](https://github.com/sesantanajr/Atlas-Genesis/wiki/Research-Foundations) · [Scientific hypotheses](https://github.com/sesantanajr/Atlas-Genesis/wiki/Scientific-Hypotheses)

**Version 0.9.3** is the application you can download. [v5.0 Phase 0](https://github.com/sesantanajr/Atlas-Genesis/wiki/v5-Phase-0) is the name of a research programme. Measurements from the early prototype are preserved in the [research archive](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/core-results.md) with their protocols and limitations.
