# Atlas Genesis 0.9.3 for Windows

[Guia em português](memoria-adaptativa.md) · [Release notes](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.9.3) · [Offline library and backup](offline-library.md)

Windows 10 or 11 x64 and administrator access are required for installation. Each **737 MB** installer includes Python, the native Rust policy, the interface in both languages and a read-only **923 MB** SQLite edition of 1,111,309 Portuguese Wikipedia introductions. The installed files occupy about **965 MB**. Allow additional space for the MSI, installer cache, temporary files and personal data. [Collection credits](../packaging/offline/CREDITOS.txt).

The installer includes the [Studio tools](atlas-studio.pt-BR.md) and pairing dependencies. The remote service is off unless explicitly configured and started. The local application runs on CPU without internet. Public web research requires permission. Close the app and back up `%LOCALAPPDATA%\AtlasGenesis` before upgrading.

To try the [read-only monitoring lab](https://github.com/sesantanajr/Atlas-Genesis/wiki/Monitoring-and-Continuity), open `%ProgramFiles%\Atlas Genesis\Iniciar-Atlas-Demo.cmd`. It uses the bundled runtime with a separate temporary database. The optional private gateway and OCR dependencies require separate configuration. See [backup and migration](privacidade-evolucao.md) before upgrading.

See [Files in chat](conversation.md#files-in-chat) for code and study examples, review steps and limits.

## Install

<p align="center">
  <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-en-US.msi"><img src="assets/download-msi-en.svg?v=0.9.3" alt="Download Atlas Genesis 0.9.3 for Windows (MSI x64, English)" width="340"></a>
  <br>
  <sub><a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-pt-BR.msi">Portuguese installer</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/SHA256SUMS.txt">SHA256SUMS</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases">All releases</a></sub>
</p>

1. Download `AtlasGenesis-<version>-x64-pt-BR.msi` (Portuguese) or
   `…-en-US.msi` (English) from the
   [releases](https://github.com/sesantanajr/Atlas-Genesis/releases) or from
   the artifact of the `windows-msi` workflow.
2. Check its SHA-256 against `SHA256SUMS.txt`:
   `Get-FileHash .\AtlasGenesis-0.9.3-x64-pt-BR.msi`.
3. Run it. Windows asks for administrator rights (the app goes to Program
   Files). The installer is unsigned. Verify the source and checksum before proceeding.

Silent install (for example with Intune or another deployment tool):

```powershell
msiexec /i AtlasGenesis-0.9.3-x64-pt-BR.msi /qn /norestart
msiexec /i AtlasGenesis-0.9.3-x64-pt-BR.msi /qn INSTALLDESKTOPSHORTCUT=0   # no desktop icon
msiexec /x AtlasGenesis-0.9.3-x64-pt-BR.msi /qn                             # uninstall
```

Microsoft Edge displays the application window.

## What is installed

```text
C:\Program Files\Atlas Genesis\
  AtlasGenesis.exe        opens the app (Start menu and desktop shortcuts)
  bin\atlas.exe           the terminal command (this folder is added to PATH)
  runtime\                the official Python embeddable distribution (pinned, SHA-256 checked)
  app\                    atlas_genesis, atlas_lab, atlas_desktop, atlas_research (precompiled)
    atlas_genesis\knowledge\ptwiki.sqlite3   reference collection
    atlas_research\atlas_policy.dll          native scoring policy
```

Each user's data lives in `%LOCALAPPDATA%\AtlasGenesis`:

| File | Content |
|---|---|
| `atlas-lab.db` | personal memory, notes, votes, history, logic notebooks, skills, routes and audit log |
| `research.json` | internet research settings: ask / allow / off, engines, pages (if you changed them) |
| `window-profile\` | the private browser profile of the app window |
| `desktop.log` | messages of the app when something goes wrong |

Uninstalling removes Program Files, the shortcuts and the PATH entry. **The
memory is kept**, so a reinstall or an upgrade continues where it was. Delete
`%LOCALAPPDATA%\AtlasGenesis` to start from zero.

## How the app works

`AtlasGenesis.exe` starts `runtime\pythonw.exe -m atlas_desktop`, which:

1. starts the Atlas Lab server on `127.0.0.1` (port 8765, or a free one);
2. opens Edge in app mode (`--app=`) with a private profile: a window without
   tabs or address bar;
3. stops the server and saves the memory when the window closes (the page
   says goodbye; a window silent for 90 s also counts as closed).

Opening the app again while it runs only opens another window on the same
server. If neither Edge nor Chrome is found, the default browser opens the page
and a small dialog lets you quit.

## The `atlas` command

```powershell
atlas "quanto é 15% de 240?"
atlas "ordene [5, 3, 9, 1]"
atlas                    # a conversation; empty line to leave
atlas -v "bom dia"       # also shows how each message was understood
```

When the app is open, `atlas` talks to it, so the window and the terminal
share one conversation. Otherwise it opens the memory file directly.

## Check an installation

```powershell
& "C:\Program Files\Atlas Genesis\runtime\python.exe" -m atlas_desktop --selftest
```

It starts a private server with a throw-away memory, holds a short
conversation (arithmetic, a built-in verb, learning by example, naming and
using a skill, a fact, a computer command sent to a stand-in, a refused
command), checks that HTTPS root certificates load, then researches a sample
page **offline** (a stand-in replaces the internet): it asks for consent,
extracts three steps, checks feedback and the retained route, verifies that
no passages remain, then tests local deduction, personal notes and the Intune draft pair without running either file. If a reference edition is present, it also searches for `fotossíntese`.

## Build the installer

On Windows, use the .NET SDK, PowerShell 7, curl and stable Rust for x64 with its linker.
The full build also verifies and reads six Parquet files (about 1.58 GB total) from a pinned
Wikimedia snapshot. DuckDB 1.4.4 is used only at build time. Allow several GB for temporary
files, the extracted edition and the two installers. To reuse a verified copy of the edition
pass `-Library <path-to-ptwiki.sqlite3>` to the build script.

```powershell
dotnet tool install --global wix --version 5.0.2
wix extension add -g WixToolset.UI.wixext/5.0.2
wix extension add -g WixToolset.Util.wixext/5.0.2
./packaging/windows/build.ps1
```

`build.ps1` downloads the pinned Python embeddable package and checks its
SHA-256, builds and tests the Rust policy, stages the app and builds the two launchers with the C#
compiler of the .NET Framework that ships with Windows, runs the self-test on
the staged copy, and produces one MSI per language plus `SHA256SUMS.txt` in
`dist\`. The icon is drawn by `packaging/windows/make_icon.py` (standard
library only).

The `windows-msi` workflow builds on pull requests, pushes to `main` and version tags, then
installs each language MSI on a clean runner, checks files, shortcut and PATH, runs the
self-test and the `atlas` command, starts the window launcher, uninstalls and
checks that nothing is left. A release is created for explicitly approved versions on `main` or a matching
`v*` tag, only after both language installers and the full test matrix pass.

## Troubleshooting

| Symptom | What to do |
|---|---|
| The window does not open | Read `%LOCALAPPDATA%\AtlasGenesis\desktop.log`. Run the self-test above. |
| "port in use" | Another program uses 8765; the app picks a free port by itself. |
| `atlas` is not recognised | Open a **new** terminal after installing (PATH changes reach new terminals only). |
| Opening apps does nothing | Only the apps and folders listed in [conversation.md](conversation.md#commands-to-the-computer) are allowed. |
| Research: "could not reach the sources" | Check the internet connection. Behind a proxy, the Windows proxy setting (a fixed proxy; automatic PAC scripts are not read) or `HTTPS_PROXY` is used; certificates come from the Windows certificate store, so a company's inspection certificate installed there is trusted. |
| Research: "DuckDuckGo paused" | The engine asked for a human check; it is paused for 10 minutes. Microsoft Learn and Wikipedia keep working; a SearXNG address (public `https`) can be set on the Knowledge page. |
| Research never starts | Internet research may be *Off*: Knowledge page → Internet → *Always ask* or *Allow*. |


## Upgrade from 0.9.1 or 0.9.2

The first click checks GitHub. Wait for the sidebar button to change, then select **Download update** and **Install update** in order. Keep Atlas open through verification. Save your work in all windows, confirm the prompt, complete Windows Setup, then reopen Atlas from Start. Verify **v0.9.3** under the app name.

If you see “Up to date” on an older build, compare with the [latest stable release](https://github.com/sesantanajr/Atlas-Genesis/releases/latest). Retry in a few minutes or close Atlas, back up your profile and run the verified MSI above over the current installation. [Portuguese troubleshooting guide](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App).

## In-app updates in 0.9.3

An update panel shows the installed and available versions. Reloading the page restores the state of the running app. Closing Atlas ends the download. If the API is unavailable or reports no newer version, Atlas checks the published release manifest. Brief transfer failures allow two retries with range validation. A cancelled setup is reported when the app reopens.

In the Windows desktop app, use **Check for updates** in the sidebar. Only stable
published releases of this repository are considered, with a matching x64 MSI
for the selected interface language. Select **Download** to fetch
the full MSI (not a delta update). Atlas validates its size and the release's
SHA-256 manifest (also the GitHub asset digest when available). It removes
partial or invalid downloads. The verified file is staged in the user data
folder. **Install** requests native confirmation and closes
Atlas, then opens the normal Windows installer. Administrator rights may
be required for the per-machine upgrade. This does not bypass UAC or
SmartScreen; checksums check integrity, not publisher identity. Back up your
personal data before upgrading. No check or download starts automatically.
