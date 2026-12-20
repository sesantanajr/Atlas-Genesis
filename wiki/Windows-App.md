# Atlas Genesis 0.9.0 · Windows x64

[Baixar para Windows x64 em português](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.0/AtlasGenesis-0.9.0-x64-pt-BR.msi) · [Windows x64 in English](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.0/AtlasGenesis-0.9.0-x64-en-US.msi) · [SHA-256](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.0/SHA256SUMS.txt)

## Instalação e atualização

1. Escolha o MSI para Windows 10 ou 11 x64. A interface permite alternar entre português e inglês. Os dois arquivos têm cerca de 736 MB e incluem a mesma [biblioteca em português](https://github.com/sesantanajr/Atlas-Genesis/wiki/Biblioteca-pt-BR).
2. Feche o Atlas. Se já usa o programa, copie a pasta `%LOCALAPPDATA%\AtlasGenesis` para fazer backup. Reserve cerca de 965 MB para os arquivos instalados, além de espaço para o download, o cache do instalador e os dados pessoais.
3. Na pasta do download, execute o comando abaixo no PowerShell. Compare os 64 caracteres com a linha do mesmo arquivo em [SHA256SUMS.txt](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.0/SHA256SUMS.txt). O instalador requer permissão de administrador e não é assinado digitalmente.
4. Execute o MSI e abra **Atlas Genesis** pelo menu Iniciar. Em **Biblioteca**, confira a data da coleção e pesquise `Sistema Solar` sem internet.

```powershell
Get-FileHash .\AtlasGenesis-0.9.0-x64-pt-BR.msi -Algorithm SHA256
```

## Demonstração local

Abra `%ProgramFiles%\Atlas Genesis\Iniciar-Atlas-Demo.cmd` para [acompanhar um grupo fictício](https://github.com/sesantanajr/Atlas-Genesis/wiki/Monitoring-and-Continuity). O exemplo usa o Python incluído no instalador e descarta o banco ao sair. O aplicativo normal continua acessível pelo menu Iniciar.

## English installation and checks

Close Atlas, back up the user data folder, verify the checksum for your file and run the installer as administrator. Windows may flag the unsigned package. Open **Atlas Genesis** from the Start menu. Both languages include Python, the Rust policy and the Portuguese offline collection.

| Item | Location or command |
| --- | --- |
| Installed application | `C:\Program Files\Atlas Genesis` |
| Read-only edition | `app\atlas_genesis\knowledge\ptwiki.sqlite3` under the installation directory |
| Personal database | `%LOCALAPPDATA%\AtlasGenesis\atlas-lab.db` |
| Offline CLI | `atlas --offline "quanto é 15% de 240?"` |
| Silent setup | `msiexec /i AtlasGenesis-0.9.0-x64-en-US.msi /qn /norestart` |
| Self-test | `& "C:\Program Files\Atlas Genesis\runtime\python.exe" -m atlas_desktop --selftest` |

Uninstalling preserves personal data. Keep the program closed while copying it. [Full Windows guide](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/windows-app.md) · [Português](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR) · [Release](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.9.0)
