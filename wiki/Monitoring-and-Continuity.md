# Objetivos e continuidade · Monitoring and continuity

[Início](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR) · [Home](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home) · [Instalação no Windows](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App) · [English guide](#english-guide)

## Acompanhe uma meta de teste

O painel **Conversa → Objetivos** exibe a origem, a situação e o histórico de um acompanhamento. O exemplo abaixo usa apenas um inventário fictício e um banco temporário. A sessão de teste é independente da sua memória pessoal. Ela não precisa de credenciais.

1. No Windows, abra `%ProgramFiles%\Atlas Genesis\Iniciar-Atlas-Demo.cmd`. O instalador 0.8.0 já inclui o Python necessário. Pelo código-fonte, use `python -m atlas_lab.monitor_demo --port 0`.
2. Abra o endereço local exibido no terminal. Mantenha a janela do terminal aberta.
3. Em **Conversa**, envie `Acompanhe o piloto até as 16h. Avise se algum computador passar duas horas sem sincronizar. Não altere nada.` Escolha o grupo móvel com 24 equipamentos Windows 11.
4. No terminal, digite `restart` e pressione Enter. Pressione Enter mais duas vezes em linhas vazias. Reabra o mesmo endereço em outro navegador do computador.
5. Envie `Retome o piloto. O que mudou?`. A falha de coleta das 14h05 surge separada do alerta do PC-01, observado às 14h10.
6. Pergunte `Foi a política nova, certo?`. Informe **09/11/2026 às 14h08** no formulário. Se esse horário estiver correto, a mudança ocorreu depois do limite das 14h e não explica o atraso inicial.
7. Pressione Enter mais uma vez no terminal e consulte a meta. A leitura das 14h15 confirma a recuperação. Avance mais duas etapas e confira o encerramento às 16h. Digite `quit` no terminal para encerrar a simulação e descartar o banco.

| Comparação de horários | Histórico ao encerrar |
| --- | --- |
| ![Horário informado pelo operador](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/atlas-080-investigation.png) | ![Resumo do grupo fictício](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/atlas-080-goals.png) |

Para localizar a meta, filtre por nome, número ou estado. Uma leitura antiga, incompleta ou contraditória mantém o incidente em aberto. Se faltar uma observação válida perto do prazo, o Atlas informa que o estado final é desconhecido. O monitoramento requer uma fonte autorizada e o processo em execução.

[Diálogo completo](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/guia-evolucao.md) · [Privacidade e reversão](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/privacidade-evolucao.md) · [Testes e limitações](https://github.com/sesantanajr/Atlas-Genesis/blob/main/experiments/continuity-review/REPORT.md)

## English guide

Open `%ProgramFiles%\Atlas Genesis\Iniciar-Atlas-Demo.cmd` on Windows, or run `python -m atlas_lab.monitor_demo --port 0` from the repository. Keep the terminal open and open the printed loopback address in a browser. Select **EN**. The clock, inventory and identities are synthetic. The Portuguese group names are part of this dataset.

1. Send `Monitor group Piloto until 16h. Alert after two hours without syncing. Read only.` Select **Piloto móvel** with 24 devices.
2. In the terminal, type `restart` and press Enter. Press Enter twice more. Open the same address in another browser on this computer.
3. Ask `Resume Piloto. What changed?`. A missing sample is followed by an alert. Ask `Was it the new policy?` and compare the reported change time with the original threshold.
4. Advance one step to observe recovery and two more to reach the deadline. Select **Goals** to review the timeline. Enter `quit` in the terminal to discard the demo database.

The application does not register an organisation, connect to a tenant or install a remote service. The [optional companion](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/security.md) is read-only, requires separate setup and only receives explicitly granted goals. Its integration tests used a simulated private origin. Keep the Lab and demo address on loopback. A browser on a physical phone cannot reach the computer through its own loopback address.

## Before updating

Close Atlas and back up `%LOCALAPPDATA%\AtlasGenesis`. On first writable open the application migrates the local database. For a rollback, close Atlas, reinstall the [previous build](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.7.4) and restore its matching backup. Preserve the newer database separately if it contains changes you need.
