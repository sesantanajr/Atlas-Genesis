# Atlas Genesis 0.9.2

[Início](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR) · [Instalação](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App) · [In English](https://github.com/sesantanajr/Atlas-Genesis/wiki/Files-in-chat)

## Arquivos criados no chat

Você pode pedir o resultado diretamente. Para código, o Atlas identifica uma tarefa suportada e monta o arquivo localmente. Para estudo, seleciona trechos do acervo ou de páginas públicas. A resposta mostra o que foi montado e o que foi consultado. **Ver conteúdo**, **Copiar** e **Baixar** deixam o arquivo sob seu controle. O Atlas não executa os programas que entrega.

| Mensagem | O que você recebe |
| --- | --- |
| `Crie um script de manutenção do Windows 11. Esse script deve ser de remediação do Intune.` | Dois arquivos PowerShell para detectar e reparar corrupção sinalizada no repositório de componentes. |
| `Crie um script PowerShell de inventário do Windows em CSV` | Versão do sistema e espaço livre nos discos locais, com saída em arquivo novo. |
| `Crie um conversor Python de CSV para JSON sem linhas duplicadas` | Programa para tabelas planas em UTF-8. Também funciona no sentido JSON para CSV. |
| `Crie um código JavaScript para contar palavras` | Script para Node.js. Também há uma opção em Python. |
| `Crie uma página HTML para meu portfólio com tema escuro e contato` | HTML responsivo com CSS local. O formulário opcional é uma prévia sem envio. |
| `Mude a cor para verde` e depois `Salve este estilo` | Revisa o HTML na mesma conversa e salva a cor e o tema para novas páginas. `Esqueça o estilo` remove a preferência. |
| `Crie uma página HTML sobre fotossíntese offline` | Página com trechos da biblioteca e créditos. |
| `Faça um plano de estudos sobre fotossíntese em 5 dias` | Texto para estudo com exercícios e respostas. O prazo pode ser de 1 a 30 dias. Também aceita resumo ou flashcards. |

![Scripts e conferência da documentação](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/entregas.png)

### Antes de usar no Intune

O exemplo cobre a integridade da imagem. A detecção usa `CheckHealth`, que identifica problemas já sinalizados. Para uma varredura ativa, peça `Use a varredura completa` na mesma conversa. `ScanHealth` pode demorar. `Detect-Windows11.ps1` retorna 1 somente para o estado reparável. `Remediate-Windows11.ps1` verifica o estado, chama `RestoreHealth` quando necessário e confere o resultado. O código 2 exige revisão manual. Nenhum dos arquivos reinicia o equipamento. A reparação pode acessar o Windows Update.

Use UTF-8, revise o código e as regras de assinatura. Valide em um grupo piloto no contexto de sistema com PowerShell de 64 bits antes de ampliar o uso. Confira os [requisitos de Remediações do Intune](https://learn.microsoft.com/en-us/intune/device-management/tools/deploy-remediations) e a [referência do DISM](https://learn.microsoft.com/en-us/powershell/module/dism/repair-windowsimage?view=windowsserver2025-ps).

### Fontes e limites

A pesquisa online pede permissão por padrão. Nos exemplos de programação, as fontes sugeridas têm endereços definidos. O Atlas confere se a página contém termos previstos. Encontrar esses termos não comprova a correção do programa. Para páginas de estudo, o conteúdo externo entra como texto escapado com referência. O programa não executa código extraído de sites.

Use **Conhecimento → Internet → Desligada** para permanecer offline. O histórico recente mantém os arquivos locais nas últimas 30 mensagens. Os arquivos de estudo baseados em uma pesquisa online ficam apenas na resposta ativa. Baixe-os antes de fechar a conversa. Não inclua segredos. As tarefas são limitadas aos tipos implementados. Outros pedidos podem resultar em uma pergunta de esclarecimento ou oferta de pesquisa. O Atlas não tem a capacidade geral de um modelo de linguagem.
