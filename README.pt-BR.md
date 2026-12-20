# Atlas Genesis 0.9.3

**[Baixar 0.9.3 em português](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-pt-BR.msi) · [Windows x64 in English](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-en-US.msi) · [GitHub Releases](https://github.com/sesantanajr/Atlas-Genesis/releases/latest)**

**Ainda na 0.9.1 ou 0.9.2?** Na barra lateral, escolha **Verificar atualização → Baixar atualização → Instalar atualização**. Conclua o assistente do Windows. Se a versão não mudar, [atualize pelo MSI](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App) e reabra o Atlas pelo menu Iniciar.

![Atlas Genesis](docs/assets/atlas-genesis-cover.jpg)

> **Studio integrado ao Atlas.** Edite um Canvas por conversa, revise medições, compare alternativas, investigue até três perguntas e gere estruturas Rust a partir de JSON. [Guia do Studio e limites](docs/atlas-studio.pt-BR.md).

**[English](README.md) · [Wiki em português](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR) · [Guia prático](docs/memoria-adaptativa.md) · [Novidades da versão](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.9.3)**

O Atlas Genesis é um assistente simbólico pessoal. Você pode consultar assuntos sem internet, ensinar uma operação por exemplos e pedir que ele explique uma dedução. Ele usa a CPU e mantém a memória pessoal no SQLite. Funciona sem modelo neural externo, GPU, chave de API ou cobrança por tokens.

[![Tests](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/tests.yml/badge.svg)](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/tests.yml) [![Windows MSI](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/windows-msi.yml/badge.svg)](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/windows-msi.yml)

## Baixe a edição offline

[![Baixar Atlas Genesis 0.9.3 para Windows x64 em português](docs/assets/download-msi-pt-BR.svg?v=0.9.3)](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-pt-BR.msi)

[Instalador em inglês](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-en-US.msi) · [Verificar SHA-256](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/SHA256SUMS.txt) · [Página da versão](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.9.3) · [Instalação no Windows](docs/windows-app.md)

Os dois instaladores para Windows 10 e 11 x64 têm cerca de **737 MB**. Ambos incluem a interface bilíngue e o mesmo acervo em **português**. A instalação ocupa aproximadamente **965 MB**. Reserve espaço extra para o download, arquivos temporários e dados pessoais. O MSI requer permissão de administrador e ainda não tem assinatura digital. Antes de atualizar, feche o Atlas e faça uma cópia de `%LOCALAPPDATA%\AtlasGenesis`.

![Comparação no Canvas do Atlas Genesis 0.9.3](docs/assets/atlas-093-studio.png)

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

[Guia de acompanhamento](docs/guia-evolucao.md) · [Privacidade e reversão](docs/privacidade-evolucao.md) · [Resultados medidos](experiments/continuity-review/REPORT.md) · [Versão anterior 0.7.4](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.7.4)

### Recursos preservados da 0.6.0

Envie **“Crie um script de manutenção do Windows 11. Esse script deve ser de remediação do Intune.”** O Atlas prepara dois arquivos PowerShell para revisar, copiar ou baixar. O exemplo verifica a integridade do repositório de componentes do Windows. Com sua autorização, o Atlas consulta a documentação da Microsoft e mostra quais termos encontrou. Ele não executa o código.

Experimente `Crie uma página HTML sobre fotossíntese offline`, `Faça um plano de estudos sobre fotossíntese em 5 dias` ou `Crie um conversor Python de CSV para JSON`. A montagem usa regras e componentes locais. O conjunto de tarefas é limitado. [Exemplos, fontes e cuidados antes de usar](docs/memoria-adaptativa.md#arquivos-criados-no-chat)

## Experimente sem internet

Abra **Atlas Genesis** pelo menu Iniciar. Envie uma mensagem de cada vez. Para desativar as pesquisas na web, escolha **Conhecimento → Internet → Desligada**.

| Mensagem | O que acontece |
| --- | --- |
| `offline: fotossíntese` | Consulta a biblioteca local e identifica a fonte. |
| `aprenda: banco do projeto = SQLite` | Fixa uma resposta na memória pessoal. |
| `banco do projeto?` | Recupera a resposta, inclusive em outra conversa. |
| `lógica: srv-db1 é um servidor de produção.` | Registra um fato nesta conversa. |
| `lógica: Todos os servidores de produção exigem backup diário.` | Registra uma regra. |
| `lógica: srv-db1 exige backup diário?` e depois `Por quê?` | Apresenta a conclusão e os enunciados que a sustentam. |

A **Biblioteca** contém **1.111.309 introduções de verbetes** da [coleção da Wikipédia em português de novembro de 2023](https://huggingface.co/datasets/wikimedia/wikipedia/tree/b04c8d1ceb2f5cd4588862100d08de323dccfbaa/20231101.pt). O banco de leitura ocupa cerca de 923 MB e permite buscar pelo título e pelo começo do texto. Há trechos incompletos ou desatualizados. Cada resposta inclui a origem para consulta do artigo e do histórico. [Créditos e licença da coleção](packaging/offline/CREDITOS.txt).

## Como o Atlas aprende

- **Lembranças pessoais.** Uma observação dura 7 dias, ou 14 quando combina com seus interesses. Repita a mesma informação após pelo menos 24 horas, antes do vencimento, para consolidá-la por 120 dias. Uma leitura não conta como confirmação. Você pode fixar uma nota sem prazo, escolher entre versões conflitantes e carregar um arquivo TXT ou Markdown de até 3.600 caracteres.
- **Procedimentos.** Mostre exemplos de entrada e saída, dê um nome ao programa encontrado e reutilize essa operação. O [Laboratório](docs/lab.md) mostra o esforço da busca, as incertezas e as verificações das regras propostas.
- **Pesquisas.** O padrão é pedir autorização antes de usar a internet. O Atlas lê páginas novas na RAM e preserva avaliações, rotas de busca, relações selecionadas e correções. A revisão em segundo plano requer permissão contínua e uma opção separada. Ela revisita fontes elegíveis enquanto o Atlas estiver aberto. A coleção instalada muda com a edição do software.
- **Busca em múltiplas fontes.** Microsoft Learn, DuckDuckGo, Wikipédia, Stack Overflow, Server Fault, Super User e GitHub Issues, com SearXNG opcional. Consulte o [guia de pesquisa](docs/research.md).

Nesta branch, cada conversa mantém histórico, fatos pessoais, atalhos, habilidades nomeadas e caderno de lógica. Notas da Biblioteca, perfil e metas ficam no projeto local do operador. Excluir uma nota e limpar uma conversa são ações independentes. O Atlas não criptografa os dados pessoais. Evite registrar segredos. A linguagem aceita tem limites e uma conclusão pode ficar em aberto ou ser contraditória. [Guia de uso e memória](docs/memoria-adaptativa.md) · [Segurança](docs/security.md)

## Execute pelo código-fonte

```bash
git clone https://github.com/sesantanajr/Atlas-Genesis.git
cd Atlas-Genesis
python -m atlas_lab
```

Use Python 3.9 ou superior e abra `http://127.0.0.1:8765/`. O clone contém o programa e os testes. O instalador inclui o banco enciclopédico, que se [constrói separadamente](docs/memoria-adaptativa.md#recriar-o-acervo-ao-usar-o-código-fonte) ao executar pelo código-fonte. O servidor local é de uso individual e não tem login. [Linux e VPS](docs/memoria-adaptativa.md#linux-e-vps-de-uso-individual)

| Componente | Implementação |
| --- | --- |
| Raciocínio simbólico, aprendizado por exemplos e diálogo controlado | [Núcleo em Python](atlas_genesis/), [dedução](atlas_genesis/cir/) |
| Busca e memória pessoal | [SQLite FTS5](atlas_genesis/knowledge/library.py), [lembranças](atlas_genesis/knowledge/notebook.py) |
| Retenção, afinidade, rotas e decaimento | [Política em Rust](native/policy.rs) e [implementação em Python](atlas_genesis/knowledge/adaptive.py) |
| Interface, revisão e pesquisa web | [Atlas Lab](atlas_lab/), [pesquisa](atlas_research/), [aplicativo](atlas_desktop/) |
| Distribuição | [Windows](packaging/windows/), [construtor da coleção](packaging/offline/), [serviço Linux](packaging/linux/atlas-genesis.service) |

Para testar, execute `python -m unittest discover -s tests` e `python -m atlas_desktop --selftest`. [Desenvolvimento](docs/development.md) · [Como contribuir](CONTRIBUTING.md) · [Relatar vulnerabilidade](SECURITY.md)

## Atualizar pelo aplicativo

No Windows, selecione **Verificar atualização** no menu lateral, depois **Baixar atualização** e **Instalar atualização**. O Atlas confere a versão estável oficial no GitHub e o SHA-256, pede confirmação nativa, fecha e abre o instalador MSI convencional. O download é do instalador completo; o Windows ainda poderá alertar sobre a assinatura. Mantenha um backup dos seus dados.

## Pesquisa e histórico

**0.9.3** é a versão do aplicativo. **v5.0 Fase 0** identifica um programa experimental de pesquisa. Os estudos históricos medem tarefas e configurações específicas. Não medem a capacidade geral de conversar.

[Histórico de versões](CHANGELOG.md) · [Plano de pesquisa](ROADMAP.md) · [Resultados do núcleo e metas originais](docs/resultados-do-nucleo.md) · [Relatório da Fase 0](experiments/phase0-v5/REPORT.md) · [Artigo técnico](docs/whitepaper.md) · [Decisões de arquitetura](docs/adr/)

O repositório ainda não declara uma licença própria para o código. A [coleção de referência](packaging/offline/CREDITOS.txt) tem condições específicas de atribuição e compartilhamento.
