# Atlas Genesis 0.9.3

**[Baixar 0.9.3 em português](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-pt-BR.msi) · [Windows x64 in English](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-en-US.msi) · [GitHub Releases](https://github.com/sesantanajr/Atlas-Genesis/releases/latest)**

**Ainda na 0.9.1 ou 0.9.2?** Na barra lateral, escolha **Verificar atualização → Baixar atualização → Instalar atualização**. Conclua o assistente do Windows. Se a versão não mudar, [atualize pelo MSI](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App) e reabra o Atlas pelo menu Iniciar.

![Atlas Genesis](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/atlas-genesis-cover.jpg)

> **Studio integrado ao Atlas.** Edite um Canvas por conversa, revise medições, compare alternativas, investigue até três perguntas e gere estruturas Rust a partir de JSON. [Guia do Studio e limites](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/atlas-studio.pt-BR.md).

[English](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home) · [Guia completo](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/memoria-adaptativa.md) · [Código-fonte](https://github.com/sesantanajr/Atlas-Genesis) · [Notas da versão](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.9.3)

O Atlas Genesis é um assistente simbólico pessoal para consultar assuntos offline, aprender com exemplos e explicar deduções. Conversas, habilidades e anotações ficam no banco SQLite do usuário. Ele roda em CPU, sem serviço de inferência pago.

## Instale a edição offline

**[Baixar para Windows x64 em português](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-pt-BR.msi) · [Windows x64 in English](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-en-US.msi) · [SHA-256](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/SHA256SUMS.txt)**

Os dois instaladores de **737 MB** para Windows 10 e 11 incluem a interface bilíngue e a mesma coleção em português. Separe cerca de **965 MB** para os arquivos instalados, além do espaço para o download e os temporários. O MSI não é assinado digitalmente. Feche o Atlas e faça uma cópia de `%LOCALAPPDATA%\AtlasGenesis` antes de atualizar. [Instalação e atualização](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App)

![Comparação no Canvas do Atlas Genesis 0.9.3](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/atlas-093-studio.png)

## Novidades da 0.9.3

O atualizador mostra a versão em uso, o tamanho do arquivo e a etapa seguinte. Se a consulta à API falhar ou indicar que o aplicativo já está atualizado, o Atlas confere também o arquivo da versão estável no GitHub. Você decide quando baixar e quando instalar. É possível recarregar a janela durante o download com o aplicativo aberto.

Se o Windows interromper a instalação, o Atlas avisa na próxima abertura. Confira **v0.9.3** abaixo do nome do aplicativo. [Guia de atualização e solução de problemas](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App).

### Pesquisa na web

Pergunte `O que mudou no Python 3.14?` ou `Como economizar na assinatura do Claude?`. Quando a informação local for insuficiente, o Atlas pode procurar páginas públicas, refazer a consulta e seguir referências. Em **Web**, abaixo do campo de mensagem, escolha se ele deve perguntar antes, buscar automaticamente ou ficar offline.

Abra a contagem de páginas para conferir quais fontes responderam e use **Investigar mais** para ampliar a pesquisa. Trechos, resumos de índices e documentação relacionada aparecem identificados. O resultado depende das fontes acessíveis. O Atlas não verifica sua conta nem garante ofertas. A análise local usa Rust e regras de extração, sem assinatura de IA ou cobrança por tokens.

### Conversas e compras

Na conversa em português, peça `Compare TVs 4K de 50 polegadas`. A consulta ao catálogo brasileiro da KaBuM! requer autorização a cada busca. Confira a hora e o link de cada oferta. Para comparar preços de outras lojas sem internet, cole um por linha, por exemplo `A 10x R$ 129 + R$ 30 de frete` e `B R$ 1.290`. O Atlas soma os valores em centavos.

Use o lápis para editar e reenviar, **Ctrl+K** para localizar mensagens e `Mais curto` ou `Mais formal` após pedir um rascunho de e-mail. A revisão distingue mais valores, unidades, códigos e períodos. O diálogo continua baseado em regras locais.

### Comparações e revisão no Canvas

Abra **Comparar opções → Usar exemplo → Comparar**. Troque o peso de Economia de 3 para 8 e veja por que a liderança muda. Guarde a análise com **Salvar versão**. O Canvas mantém até dez versões por conversa.

Experimente `Analise: O voo dura 2 horas. A duração do voo é de 90 minutos.` O Atlas cita as duas frases e calcula a diferença. As regras reconhecem apenas algumas paráfrases e estados opostos. O recurso de variação por caracteres é experimental. O pareamento remoto vem desligado.

### Recursos da 0.8.0

Em **Conversa → Objetivos**, acompanhe prazos, pausas, falhas de coleta e recuperações na linha do tempo. Compare o horário de uma mudança com o início do atraso. O Atlas mantém as hipóteses concorrentes ao rever exemplos e permite consultar a prova de uma resposta anterior.

### Experimente em um banco temporário

No Windows, abra `%ProgramFiles%\Atlas Genesis\Iniciar-Atlas-Demo.cmd`. Pelo código-fonte, execute `python -m atlas_lab.monitor_demo --port 0`. Abra o endereço exibido no terminal. O simulador usa equipamentos fictícios, recusa ações do sistema e começa com a pesquisa desligada. O monitoramento de uma frota real exige uma fonte autorizada.

[Guia de acompanhamento](https://github.com/sesantanajr/Atlas-Genesis/wiki/Monitoring-and-Continuity) · [Privacidade e reversão](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/privacidade-evolucao.md) · [Resultados medidos](https://github.com/sesantanajr/Atlas-Genesis/blob/main/experiments/continuity-review/REPORT.md) · [Versão anterior 0.7.4](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.7.4)

### Recursos preservados da 0.6.0

Envie **“Crie um script de manutenção do Windows 11. Esse script deve ser de remediação do Intune.”** O Atlas prepara dois arquivos PowerShell para revisar, copiar ou baixar. O exemplo verifica a integridade do repositório de componentes do Windows. Com sua autorização, o Atlas consulta a documentação da Microsoft e mostra quais termos encontrou. Ele não executa o código.

Experimente `Crie uma página HTML sobre fotossíntese offline`, `Faça um plano de estudos sobre fotossíntese em 5 dias` ou `Crie um conversor Python de CSV para JSON`. A montagem usa regras e componentes locais. O conjunto de tarefas é limitado. [Exemplos, fontes e cuidados antes de usar](https://github.com/sesantanajr/Atlas-Genesis/wiki/Arquivos-no-chat)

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

A versão disponível é a **0.9.3**. O nome [v5.0 Fase 0](https://github.com/sesantanajr/Atlas-Genesis/wiki/v5-Phase-0) identifica um programa de pesquisa. O [arquivo de resultados em português](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/resultados-do-nucleo.md) preserva os ensaios anteriores e suas limitações.
