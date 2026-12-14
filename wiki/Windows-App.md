# Windows App (MSI)

One installer with **everything inside** — Python included — for Windows 10
and 11 (x64). No GPU, no internet, no other software needed.

<p align="center">
  <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/AtlasGenesis-0.3.0-x64-en-US.msi"><img src="https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/download-msi-en.svg" alt="Download Atlas Genesis 0.3.0 for Windows (MSI x64, English)" width="340"></a>
  <br>
  <sub><a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/AtlasGenesis-0.3.0-x64-pt-BR.msi">Portuguese installer</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/SHA256SUMS.txt">SHA256SUMS</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases">All releases</a></sub>
</p>

<p align="center">
  <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/AtlasGenesis-0.3.0-x64-pt-BR.msi"><img src="https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/download-msi-pt-BR.svg" alt="Baixar o Atlas Genesis 0.3.0 para Windows (MSI x64, português)" width="340"></a>
  <br>
  <sub><a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/AtlasGenesis-0.3.0-x64-en-US.msi">Instalador em inglês</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/SHA256SUMS.txt">SHA256SUMS</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases">Todas as versões</a></sub>
</p>

1. Download `AtlasGenesis-<version>-x64-pt-BR.msi` or `…-en-US.msi` from the
   [releases](https://github.com/sesantanajr/Atlas-Genesis/releases) and check
   it against `SHA256SUMS.txt`.
2. Install (administrator rights; SmartScreen may warn because the MSI is not
   code-signed yet: *More info → Run anyway*).
3. Open **Atlas Genesis** from the Start menu: a window of its own opens on the
   [Conversation](Conversation).

In a terminal, the `atlas` command talks to the same memory:

```powershell
atlas "quanto é 15% de 240?"
atlas            # a conversation; empty line to leave
```

| | |
|---|---|
| Program | `C:\Program Files\Atlas Genesis` (window launcher, `bin\atlas.exe`, Python runtime, app) |
| Your memory | `%LOCALAPPDATA%\AtlasGenesis\atlas-lab.db` — kept when you uninstall |
| Silent install | `msiexec /i AtlasGenesis-0.3.0-x64-pt-BR.msi /qn` (`INSTALLDESKTOPSHORTCUT=0` for no desktop icon) |
| Check | `& "C:\Program Files\Atlas Genesis\runtime\python.exe" -m atlas_desktop --selftest` |

Every pull request builds the MSI, installs it on a clean Windows runner,
runs the self-test and the `atlas` command, starts the app and uninstalls it.

Full guide, building the MSI and troubleshooting:
[docs/windows-app.md](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/windows-app.md).
