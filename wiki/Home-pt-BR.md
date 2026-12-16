![Atlas Genesis](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/atlas-genesis-cover.jpg)

# Atlas Genesis 0.7.4

[English](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home) · [Guia completo](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/memoria-adaptativa.md) · [Código-fonte](https://github.com/sesantanajr/Atlas-Genesis) · [Notas da versão](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.7.4)

O Atlas Genesis é um assistente simbólico pessoal para consultar assuntos offline, aprender com exemplos e explicar deduções. Conversas, habilidades e anotações ficam no banco SQLite do usuário. Ele roda em CPU, sem IA generativa ou serviço pago por tokens.

## Experimento local

No código em desenvolvimento, rode `python -m examples.monitor_lab --port 0` para experimentar o acompanhamento com inventário fictício. Veja a linha do tempo e compare o horário de uma mudança com o limite original do alerta. Abra `docs/guia-evolucao.md` e `experiments/continuity-review/REPORT.md` para conferir os passos e as métricas da branch de evolução. O instalador 0.7.4 permanece separado.

## Instale a edição offline

**[Baixar para Windows x64 em português](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.7.4/AtlasGenesis-0.7.4-x64-pt-BR.msi) · [Windows x64 in English](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.7.4/AtlasGenesis-0.7.4-x64-en-US.msi) · [SHA-256](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.7.4/SHA256SUMS.txt)**

Os dois instaladores de **732 MB** para Windows 10 e 11 incluem a interface bilíngue e a mesma coleção em português. Separe cerca de **950 MB** para os arquivos instalados, além do espaço para o download e os temporários. O MSI não é assinado digitalmente. Feche o Atlas e faça uma cópia de `%LOCALAPPDATA%\AtlasGenesis` antes de atualizar. [Instalação e atualização](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App)

![Conversa no Atlas Genesis](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/atlas-073-chat.jpg)

## Novidades da 0.7.4

A 0.7.4 reforça a estabilidade: operações simultâneas do atualizador são bloqueadas, o instalador anterior preparado pela mesma sessão é descartado ao consultar novamente, o cache offline é limitado aos arquivos da interface e a publicação exige testes completos além dos dois MSIs.

A 0.7.1 integra memória adaptativa temática no SQLite já existente. Consulte em Conhecimento os temas e suas pontuações; habilite nas configurações do chat a retenção opcional de trechos públicos relevantes por até 30 dias. Use `evidências: Conditional Access` para recuperar trechos offline. O suporte à assinatura da 0.7.0 permanece; builds sem certificado confiável continuam não assinados. A 0.7.2 acrescentou a atualização pelo aplicativo; a 0.7.3 trouxe a identidade visual em bronze celestial, com novo ícone e interface. Consulte o [guia de assinatura](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/windows-signing.md) e o [roadmap](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/roadmap-0.7.0.md).

### Recursos preservados da 0.6.0

Envie **“Crie um script de manutenção do Windows 11. Esse script deve ser de remediação do Intune.”** O Atlas prepara dois arquivos PowerShell para revisar, copiar ou baixar. O exemplo verifica a integridade do repositório de componentes do Windows. Com sua autorização, o Atlas consulta a documentação da Microsoft e mostra quais termos encontrou. Ele não executa o código.

Experimente `Crie uma página HTML sobre fotossíntese offline`, `Faça um plano de estudos sobre fotossíntese em 5 dias` ou `Crie um conversor Python de CSV para JSON`. A montagem usa regras e componentes locais. O conjunto de tarefas é limitado. [Exemplos, fontes e cuidados antes de usar](https://github.com/sesantanajr/Atlas-Genesis/wiki/Arquivos-no-chat)

![Arquivos e referências no Atlas Genesis](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/entregas.png)

## Primeiros passos

| Objetivo | Experimente |
| --- | --- |
| Consultar o acervo | `offline: fotossíntese` |
| Fixar uma resposta | `aprenda: banco do projeto = SQLite` e depois `banco do projeto?` |
| Guardar uma observação temporária | `observação: sala da reunião = sala 3` |
| Ver uma cadeia de dependências | Ensine `aprenda: Atlas depende de API` e `aprenda: API depende de banco`. Depois pergunte `dependências: Atlas`. |
| Verificar uma contradição | Na mesma conversa, ensine os enunciados com `lógica:` e peça a justificativa com `Por quê?`. |

A **Biblioteca** contém **1.111.309 introduções de verbetes em português** da [coleção da Wikipédia de novembro de 2023](https://huggingface.co/datasets/wikimedia/wikipedia/tree/b04c8d1ceb2f5cd4588862100d08de323dccfbaa/20231101.pt). Há trechos incompletos e informações que podem ter mudado. Consulte os [créditos](https://github.com/sesantanajr/Atlas-Genesis/blob/main/packaging/offline/CREDITOS.txt) e as fontes que acompanham cada resultado.

Para pesquisar somente nos dados locais, use **Conhecimento → Internet → Desligada**. Abrir um link de origem no navegador requer internet. A revisão opcional das rotas web não substitui a edição da enciclopédia.

## Onde encontrar cada recurso

- [Biblioteca e memória pessoal em português](https://github.com/sesantanajr/Atlas-Genesis/wiki/Biblioteca-pt-BR) · [Pesquisa na internet](https://github.com/sesantanajr/Atlas-Genesis/wiki/Research-and-Knowledge) · [Conversa e lógica](https://github.com/sesantanajr/Atlas-Genesis/wiki/Conversation)
- [Instalação no Windows](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App) · [Execução em Linux e VPS](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/memoria-adaptativa.md#linux-e-vps-de-uso-individual) · [Segurança](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/security.md)
- [Arquitetura](https://github.com/sesantanajr/Atlas-Genesis/wiki/Architecture-Overview) · [Laboratório](https://github.com/sesantanajr/Atlas-Genesis/wiki/Atlas-Lab) · [Perguntas frequentes](https://github.com/sesantanajr/Atlas-Genesis/wiki/FAQ) · [Glossário](https://github.com/sesantanajr/Atlas-Genesis/wiki/Glossary)
- [Histórico de versões](https://github.com/sesantanajr/Atlas-Genesis/blob/main/CHANGELOG.md) · [Decisões de arquitetura](https://github.com/sesantanajr/Atlas-Genesis/wiki/Decision-Log) · [Plano de pesquisa](https://github.com/sesantanajr/Atlas-Genesis/wiki/Roadmap)

A versão disponível é a **0.7.4**. O nome [v5.0 Fase 0](https://github.com/sesantanajr/Atlas-Genesis/wiki/v5-Phase-0) identifica um programa de pesquisa. O [arquivo de resultados em português](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/resultados-do-nucleo.md) preserva os ensaios anteriores e suas limitações.
