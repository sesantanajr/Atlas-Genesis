# Atlas Genesis 0.9.3

**[Baixar 0.9.3 em português](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-pt-BR.msi) · [Windows x64 in English](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-en-US.msi) · [GitHub Releases](https://github.com/sesantanajr/Atlas-Genesis/releases/latest)**

**Updating from 0.9.1 or 0.9.2?** In the sidebar choose **Check for updates → Download update → Install update**. Finish Windows Setup. If the version stays the same, [upgrade with the MSI](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App) and reopen Atlas from Start.

![Atlas Genesis](docs/assets/atlas-genesis-cover.jpg)

> **Atlas Studio is included.** Edit a versioned Canvas, compare measurements, review evidence, research up to three questions and infer Rust structs from JSON. [Studio guide in Portuguese](docs/atlas-studio.pt-BR.md).

**[Português do Brasil](README.pt-BR.md) · [Baixar para Windows em português](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-pt-BR.msi) · [Wiki em português](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR)**

Atlas Genesis is a personal symbolic assistant. Look up a subject offline, teach it a procedure by example or ask it to explain a deduction. It runs on your CPU and keeps your personal memory in SQLite. No generative model, GPU, paid API or inference service is required.

[![Tests](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/tests.yml/badge.svg)](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/tests.yml) [![Windows MSI](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/windows-msi.yml/badge.svg)](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/windows-msi.yml)

## Download the offline edition

[![Download Atlas Genesis 0.9.3 for Windows x64 in English](docs/assets/download-msi-en.svg?v=0.9.3)](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-en-US.msi)

[Portuguese installer](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-pt-BR.msi) · [SHA-256 checksums](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/SHA256SUMS.txt) · [Release notes](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.9.3) · [Windows guide](docs/windows-app.md) · [Wiki](https://github.com/sesantanajr/Atlas-Genesis/wiki)

Both Windows 10/11 x64 installers are about **737 MB**. They ship the same **Portuguese** reference collection and a bilingual interface. The installed files take about **965 MB**. Allow extra space for the download, temporary files and personal data. Installation requires administrator privileges. The MSI is unsigned. Close Atlas and back up `%LOCALAPPDATA%\AtlasGenesis` before upgrading.

![Atlas Genesis 0.9.3 Canvas in Portuguese](docs/assets/atlas-093-studio.png)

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

[Monitoring guide](https://github.com/sesantanajr/Atlas-Genesis/wiki/Monitoring-and-Continuity) · [Security](docs/security.md) · [Results and screenshots](experiments/continuity-review/REPORT.md) · [Previous release 0.7.4](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.7.4)

### Features carried over from 0.6.0

Ask **“Create a Windows 11 maintenance script for Intune remediation.”** Atlas prepares separate PowerShell detection and remediation drafts for the Windows component store. Review, copy or download each file. With permission the app checks documentation for expected terms. It never executes the drafts.

Try `Create a Python CSV to JSON converter`, `Build an HTML portfolio with a dark theme` or `Make a study plan about fotossíntese in 5 days`. These tasks use local rules and reusable components. The supported range is limited. [Examples and safe use](docs/conversation.md#files-in-chat)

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

**0.9.3** is the application release. **v5.0 Phase 0** names an experimental research programme. Its results and the original synthesis benchmarks cover specific tasks and hardware. They do not measure general conversational accuracy.

[Release history](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [Core results and original goals](docs/core-results.md) · [Phase 0 report](experiments/phase0-v5/REPORT.md) · [Whitepaper](docs/whitepaper.md) · [Decision log](docs/adr/)

The repository has no separate project code license yet. The [reference collection](packaging/offline/CREDITOS.txt) has its own attribution and sharing terms.
