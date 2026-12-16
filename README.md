![Atlas Genesis](docs/assets/atlas-genesis-cover.jpg)

# Atlas Genesis 0.7.4

**[Português do Brasil](README.pt-BR.md) · [Baixar para Windows em português](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.7.4/AtlasGenesis-0.7.4-x64-pt-BR.msi) · [Wiki em português](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR)**

Atlas Genesis is a personal symbolic assistant. Look up a subject offline, teach it a procedure by example or ask it to explain a deduction. It runs on your CPU and keeps your personal memory in SQLite. No generative model, GPU, paid API or inference service is required.

[![Tests](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/tests.yml/badge.svg)](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/tests.yml) [![Windows MSI](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/windows-msi.yml/badge.svg)](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/windows-msi.yml)

## Monitoring and learning in the lab

From this checkout run `python -m examples.monitor_lab --port 0`, then open the printed loopback URL. The lab uses a disposable SQLite file, a simulated clock and synthetic inventory. Create a read-only goal, restart the service and inspect the alert and recovery in a second browser. The experiment runs offline. Published 0.7.4 installers predate this work.

On Windows you can also run `Iniciar-Atlas-Demo.cmd` with Python installed. Choose **Monitor a group**. The timeline distinguishes missing readings, alerts and recovery. Enter the effective time of a reported change to check its chronology. The chat keeps alternative programs on repeated examples and can suggest questions grounded in the rules you teach it.

[Demo and dialogue guide in Portuguese](docs/guia-evolucao.md) · [Architecture](docs/architecture.md) · [Security](docs/security.md) · [Measurements and screenshots](experiments/continuity-review/REPORT.md)

## Download the offline edition

[![Download Atlas Genesis 0.7.4 for Windows x64 in English](docs/assets/download-msi-en.svg)](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.7.4/AtlasGenesis-0.7.4-x64-en-US.msi)

[Portuguese installer](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.7.4/AtlasGenesis-0.7.4-x64-pt-BR.msi) · [SHA-256 checksums](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.7.4/SHA256SUMS.txt) · [Release notes](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.7.4) · [Windows guide](docs/windows-app.md) · [Wiki](https://github.com/sesantanajr/Atlas-Genesis/wiki)

Both Windows 10/11 x64 installers are about **732 MB**. They ship the same **Portuguese** reference collection and a bilingual interface. The installed files take about **950 MB**. Allow extra space for the download, temporary files and personal data. Installation requires administrator privileges. The MSI is unsigned. Close Atlas and back up `%LOCALAPPDATA%\AtlasGenesis` before upgrading.

![Atlas Genesis 0.7.3 conversation screen](docs/assets/atlas-073-chat.jpg)

## What's new in 0.7.4

0.7.4 hardens update concurrency, removes the previously staged installer when checking again in the same session, limits offline caching to bundled UI files, and gates release publication on the full test matrix and both MSI installations.

0.7.1 introduced selective adaptive memory within the existing SQLite database. Recurring topics and interest scores appear under Knowledge. Enable public evidence retention in Chat settings to keep short, relevant cited excerpts for up to 30 days; use `evidence: Conditional Access` to retrieve them offline. Signing support from 0.7.0 is preserved; installers built without a trusted identity remain unsigned. 0.7.2 added in-app update checks, verified MSI downloads and an explicit installation prompt. 0.7.3 introduced the celestial bronze identity, new desktop icon and redesigned local chat. See the [signing guide](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/windows-signing.md) and the [release roadmap](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/roadmap-0.7.0.md).

### Features carried over from 0.6.0

Ask **“Create a Windows 11 maintenance script for Intune remediation.”** Atlas prepares separate PowerShell detection and remediation drafts for the Windows component store. Review, copy or download each file. With permission the app checks documentation for expected terms. It never executes the drafts.

Try `Create a Python CSV to JSON converter`, `Build an HTML portfolio with a dark theme` or `Make a study plan about fotossíntese in 5 days`. These tasks use local rules and reusable components. The supported range is limited. [Examples and safe use](docs/conversation.md#files-in-chat)

![Local file delivery in Atlas Genesis 0.7.3](docs/assets/atlas-073-delivery.jpg)

## Try it offline

Open **Atlas Genesis** from the Start menu. Send these messages separately. You can turn off web research in **Knowledge → Internet → Off**.

| Message | Result |
| --- | --- |
| `offline: fotossíntese` | Retrieve a Portuguese introduction and its source. |
| `teach: project database = SQLite` | Pin an answer in personal memory. |
| `project database?` | Recall it in this conversation or a new one. |
| `logic: Every production server is critical.` | Add a rule to this conversation. |
| `logic: web-02 is a production server.` | Add a fact. |
| `logic: Is web-02 critical?` then `Why?` | Get the conclusion and the supporting statements. |

The **Library** contains **1,111,309 article introductions** from the [November 2023 Portuguese Wikipedia dataset](https://huggingface.co/datasets/wikimedia/wikipedia/tree/b04c8d1ceb2f5cd4588862100d08de323dccfbaa/20231101.pt). Its read-only SQLite file takes about 923 MB. It indexes titles and the beginning of each text. Extracts can be incomplete or out of date. Open the source link for the article and its history. [Collection credits and license](packaging/offline/CREDITOS.txt).

## What Atlas learns

![Knowledge panel in Atlas Genesis 0.7.3](docs/assets/atlas-073-knowledge.jpg)

- **Personal notes.** Observe an answer for 7 days, or 14 for a matching interest. Repeat the same observation at least 24 hours later, before expiry, to keep it for 120 days. Reading it back does not count. Pin it to retain it indefinitely. Conflicting versions await your decision. You can load a TXT or Markdown file of up to 3,600 characters.
- **Procedures.** Give input/output examples, name the resulting program and reuse it. The [laboratory](docs/lab.md) shows search effort, uncertainty and the validation of proposed abstractions.
- **Research.** Atlas asks before going online by default. New web pages are indexed in RAM; with explicit opt-in, short selected public excerpts can be retained in SQLite for up to 30 days. Ratings, route weights, selected relations and corrections remain supported. Background checks require continuous internet permission and a separate opt-in. They revisit eligible sources while Atlas is running. The bundled edition changes with the software release.
- **Multi-source search.** Microsoft Learn, DuckDuckGo, Wikipedia, Stack Overflow, Server Fault, Super User and GitHub Issues; optional SearXNG. Learn more in the [research guide](docs/research.md).

In this checkout each chat owns its history, personal facts, aliases, named skills and logic notebook. Library notes, profile and commitments belong to the operator's local project. Clearing a chat and deleting a personal note are separate operations. Personal data is stored locally without application-level encryption. Avoid entering secrets. The grammar is limited and an answer can be unknown or contradictory. See [conversation](docs/conversation.md), [memory](docs/offline-library.md), [research](docs/research.md) and [security](docs/security.md).

## Run from source

```bash
git clone https://github.com/sesantanajr/Atlas-Genesis.git
cd Atlas-Genesis
python -m atlas_lab
```

Use Python 3.9+ and open `http://127.0.0.1:8765/`. The checkout includes the application and tests. The reference collection is built separately and shipped inside the MSI. See [install from source](docs/installation.md) and [build the collection](docs/offline-library.md#build-the-collection). The loopback server is for a single user. It has no login.

| Component | Implementation |
| --- | --- |
| Symbolic reasoning, examples and controlled dialogue | [Python core](atlas_genesis/), [deduction](atlas_genesis/cir/) |
| Search and personal memory | [SQLite FTS5](atlas_genesis/knowledge/library.py), [notebook](atlas_genesis/knowledge/notebook.py) |
| Retention, affinity, route scoring and decay | [Rust policy](native/policy.rs) and [portable Python implementation](atlas_genesis/knowledge/adaptive.py) |
| Interface, background reviews and web research | [Atlas Lab](atlas_lab/), [research host](atlas_research/), [desktop app](atlas_desktop/) |
| Distribution | [Windows build](packaging/windows/), [collection builder](packaging/offline/), [Linux user service](packaging/linux/atlas-genesis.service) |

Run `python -m unittest discover -s tests` and `python -m atlas_desktop --selftest`. [Development guide](docs/development.md) · [Contributing](CONTRIBUTING.md) · [Security reporting](SECURITY.md)

## Update from the app

On Windows, select **Check for updates** in the sidebar, then **Download update** and **Install update**. Atlas validates the stable official GitHub release and SHA-256, requests native confirmation, closes and opens the regular MSI installer. Updates download the full installer; Windows may still display its unsigned-publisher warning. Keep a backup of your data.

## Research and release history

**0.7.4** is the application release. **v5.0 Phase 0** names an experimental research programme. Its results and the original synthesis benchmarks cover specific tasks and hardware. They do not measure general conversational accuracy.

[Release history](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [Core results and original goals](docs/core-results.md) · [Phase 0 report](experiments/phase0-v5/REPORT.md) · [Whitepaper](docs/whitepaper.md) · [Decision log](docs/adr/)

The repository has no separate project code license yet. The [reference collection](packaging/offline/CREDITOS.txt) has its own attribution and sharing terms.
