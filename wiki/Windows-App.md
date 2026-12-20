# Atlas Genesis 0.9.3 · Windows x64

[Baixar para Windows x64 em português](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-pt-BR.msi) · [Windows x64 in English](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-en-US.msi) · [SHA-256](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/SHA256SUMS.txt)

## Instalação e atualização

1. Escolha o MSI para Windows 10 ou 11 x64. A interface permite alternar entre português e inglês. Os dois arquivos têm cerca de 737 MB e incluem a mesma [biblioteca em português](https://github.com/sesantanajr/Atlas-Genesis/wiki/Biblioteca-pt-BR).
2. Feche o Atlas. Se já usa o programa, copie a pasta `%LOCALAPPDATA%\AtlasGenesis` para fazer backup. Reserve cerca de 965 MB para os arquivos instalados, além de espaço para o download, o cache do instalador e os dados pessoais.
3. Na pasta do download, execute o comando abaixo no PowerShell. Compare os 64 caracteres com a linha do mesmo arquivo em [SHA256SUMS.txt](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/SHA256SUMS.txt). O instalador requer permissão de administrador e não é assinado digitalmente.
4. Execute o MSI e abra **Atlas Genesis** pelo menu Iniciar. Em **Biblioteca**, confira a data da coleção e pesquise `Sistema Solar` sem internet.

```powershell
Get-FileHash .\AtlasGenesis-0.9.3-x64-pt-BR.msi -Algorithm SHA256
```

## O botão não atualizou o Atlas

Na 0.9.1 e na 0.9.2, o primeiro clique apenas consulta o GitHub. A legenda muda no canto inferior da barra lateral. Complete os passos a seguir.

1. Salve os rascunhos. Feche o Atlas, faça a cópia de segurança indicada acima e reabra o programa.
2. Clique em **Verificar atualização**. Quando aparecer **Baixar atualização**, clique outra vez. Mantenha o Atlas aberto enquanto ele baixa e verifica o MSI.
3. Clique em **Instalar atualização** e confirme o fechamento. Conclua o assistente do Windows. Baixar o arquivo deixa a versão em uso intacta até o fim da instalação.
4. Abra o Atlas Genesis pelo menu Iniciar. Confirme **v0.9.3** sob o nome do aplicativo. Em **Configurações → Aplicativos → Aplicativos instalados**, deve haver uma única instalação do Atlas Genesis.

| O que apareceu | Como continuar |
| --- | --- |
| “Versão atualizada” em uma versão antiga | Confira a [versão estável](https://github.com/sesantanajr/Atlas-Genesis/releases/latest). A publicação pode demorar a aparecer na API. Tente novamente ou use o MSI acima. |
| O botão voltou ao início | Na 0.9.1 e na 0.9.2, evite recarregar durante o download. A 0.9.3 recupera o estado ao recarregar com o aplicativo aberto. |
| A rede caiu ou o GitHub não respondeu | Confira a conexão. Na 0.9.3, o Atlas consulta também o arquivo da versão publicada e pode retomar um download interrompido em até duas novas tentativas. |
| A verificação do arquivo falhou | Descarte o arquivo. Baixe uma cópia oficial e confira o SHA-256 antes de executar. |
| O assistente foi cancelado ou o aplicativo continua antigo | Feche todas as janelas do Atlas. Use o MSI verificado da seção anterior sobre a instalação existente. Abra pelo menu Iniciar. Um atalho para uma pasta portátil abre outra cópia. |

Na 0.9.3, o painel exibe o tamanho e o progresso. Em **Em segundo plano**, o download continua enquanto o Atlas estiver aberto. A confirmação final também depende do Windows. As versões anteriores recebem a nova interface ao concluir a instalação.

## Demonstração local

Abra `%ProgramFiles%\Atlas Genesis\Iniciar-Atlas-Demo.cmd` para [acompanhar um grupo fictício](https://github.com/sesantanajr/Atlas-Genesis/wiki/Monitoring-and-Continuity). O exemplo usa o Python incluído no instalador e descarta o banco ao sair. O aplicativo normal continua acessível pelo menu Iniciar.

## English installation and checks

On 0.9.1 or 0.9.2 select **Check for updates → Download update → Install update**, complete Windows Setup and reopen Atlas from Start. Look for **v0.9.3** in the sidebar. If an older version still appears, run the verified MSI above over the existing installation.

Close Atlas, back up the user data folder, verify the checksum for your file and run the installer as administrator. Windows may flag the unsigned package. Open **Atlas Genesis** from the Start menu. Both languages include Python, the Rust policy and the Portuguese offline collection.

| Item | Location or command |
| --- | --- |
| Installed application | `C:\Program Files\Atlas Genesis` |
| Read-only edition | `app\atlas_genesis\knowledge\ptwiki.sqlite3` under the installation directory |
| Personal database | `%LOCALAPPDATA%\AtlasGenesis\atlas-lab.db` |
| Offline CLI | `atlas --offline "quanto é 15% de 240?"` |
| Silent setup | `msiexec /i AtlasGenesis-0.9.3-x64-en-US.msi /qn /norestart` |
| Self-test | `& "C:\Program Files\Atlas Genesis\runtime\python.exe" -m atlas_desktop --selftest` |

Uninstalling preserves personal data. Keep the program closed while copying it. [Full Windows guide](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/windows-app.md) · [Português](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR) · [Release](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.9.3)
