![Atlas Genesis](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/atlas-genesis-cover.jpg)

# Atlas Genesis 0.7.4

**[Leia em português](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR)** · [User guide](https://github.com/sesantanajr/Atlas-Genesis/wiki/Getting-Started) · [Source code](https://github.com/sesantanajr/Atlas-Genesis) · [Release notes](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.7.4)

Atlas Genesis is a personal symbolic assistant for offline reference, learning from examples and controlled deduction. Your conversations, taught skills and personal notes stay in your local SQLite database. The application runs on CPU with no generative model or API subscription.

## From the development checkout

Run `python -m examples.monitor_lab --port 0` for the temporary offline monitoring demo. Use the terminal to restart or advance the simulated clock. Check the event timeline and compare a reported change with the original alert threshold. See `docs/guia-evolucao.md` and `experiments/continuity-review/REPORT.md` in the same checkout. This source experiment is separate from the 0.7.4 installer.

## Get the offline edition

**[Baixar para Windows x64 em português](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.7.4/AtlasGenesis-0.7.4-x64-pt-BR.msi) · [Windows x64 in English](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.7.4/AtlasGenesis-0.7.4-x64-en-US.msi) · [SHA-256](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.7.4/SHA256SUMS.txt)**

The **732 MB** Windows 10/11 installers include the bilingual interface and the same Portuguese reference collection. Allow about **950 MB** for installed files plus working space. The MSI is unsigned. See [Windows installation and upgrades](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App).

![Atlas Genesis conversation](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/atlas-073-chat.jpg)

## What's new in 0.7.4

0.7.4 hardens update concurrency, removes the previously staged installer when checking again in the same session, limits offline caching to bundled UI files, and gates release publication on the full test matrix and both MSI installations.

0.7.1 introduced selective adaptive memory within the existing SQLite database. Recurring topics and interest scores appear under Knowledge. Enable public evidence retention in Chat settings to keep short, relevant cited excerpts for up to 30 days; use `evidence: Conditional Access` to retrieve them offline. Signing support from 0.7.0 is preserved; installers built without a trusted identity remain unsigned. 0.7.2 added in-app update checks, verified MSI downloads and an explicit installation prompt. 0.7.3 introduced the celestial bronze identity, new desktop icon and redesigned local chat. See the [signing guide](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/windows-signing.md) and the [release roadmap](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/roadmap-0.7.0.md).

### Features carried over from 0.6.0

Ask **“Create a Windows 11 maintenance script for Intune remediation.”** Atlas prepares separate PowerShell detection and remediation drafts for the Windows component store. Review, copy or download each file. With permission the app checks documentation for expected terms. It never executes the drafts.

Try `Create a Python CSV to JSON converter`, `Build an HTML portfolio with a dark theme` or `Make a study plan about fotossíntese in 5 days`. These tasks use local rules and reusable components. The supported range is limited. [Examples and safe use](https://github.com/sesantanajr/Atlas-Genesis/wiki/Files-in-chat)

![Files and source checks in Atlas Genesis](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/entregas.png)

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

**Version 0.7.4** is the application you can download. [v5.0 Phase 0](https://github.com/sesantanajr/Atlas-Genesis/wiki/v5-Phase-0) is the name of a research programme. Measurements from the early prototype are preserved in the [research archive](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/core-results.md) with their protocols and limitations.
