![Atlas Genesis](docs/assets/atlas-genesis-cover.jpg)

# Atlas Genesis 0.7.4

**[English](README.md) · [Wiki em português](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR) · [Guia prático](docs/memoria-adaptativa.md) · [Novidades da versão](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.7.4)**

O Atlas Genesis é um assistente simbólico pessoal. Você pode consultar assuntos sem internet, ensinar uma operação por exemplos e pedir que ele explique uma dedução. Ele usa a CPU e mantém a memória pessoal no SQLite. Funciona sem modelo generativo, GPU, chave de API ou cobrança por tokens.

[![Tests](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/tests.yml/badge.svg)](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/tests.yml) [![Windows MSI](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/windows-msi.yml/badge.svg)](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/windows-msi.yml)

## Acompanhamento e aprendizagem em laboratório

Na raiz desta branch, execute `python -m examples.monitor_lab --port 0` e abra o endereço exibido. O Lab usa um banco temporário, relógio simulado e inventário fictício. Experimente uma meta com prazo, reinicie o serviço e confira o alerta e a recuperação em outro navegador. O teste funciona offline. Os instaladores publicados continuam na versão 0.7.4 e não incluem este experimento.

No Windows você também pode abrir `Iniciar-Atlas-Demo.cmd` com Python instalado. Escolha **Acompanhar grupo**. A linha do tempo separa falha de coleta, alerta e recuperação. Informe quando uma mudança entrou em vigor para conferir se ela poderia explicar o início do atraso. A conversa mantém hipóteses alternativas ao rever exemplos e sugere perguntas a partir das regras ensinadas.

[Guia e diálogos](docs/guia-evolucao.md) · [Privacidade e limites](docs/privacidade-evolucao.md) · [Resultados e telas](experiments/continuity-review/REPORT.md) · [Progresso](docs/evolution-progress.md)

## Baixe a edição offline

[![Baixar Atlas Genesis 0.7.4 para Windows x64 em português](docs/assets/download-msi-pt-BR.svg)](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.7.4/AtlasGenesis-0.7.4-x64-pt-BR.msi)

[Instalador em inglês](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.7.4/AtlasGenesis-0.7.4-x64-en-US.msi) · [Verificar SHA-256](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.7.4/SHA256SUMS.txt) · [Página da versão](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.7.4) · [Instalação no Windows](docs/windows-app.md)

Os dois instaladores para Windows 10 e 11 x64 têm cerca de **732 MB**. Ambos incluem a interface bilíngue e o mesmo acervo em **português**. A instalação ocupa aproximadamente **950 MB**. Reserve espaço extra para o download, arquivos temporários e dados pessoais. O MSI requer permissão de administrador e ainda não tem assinatura digital. Antes de atualizar, feche o Atlas e faça uma cópia de `%LOCALAPPDATA%\AtlasGenesis`.

![Tela de conversa do Atlas Genesis 0.7.3](docs/assets/atlas-073-chat.jpg)

## Novidades da 0.7.4

A 0.7.4 reforça a estabilidade: operações simultâneas do atualizador são bloqueadas, o instalador anterior preparado pela mesma sessão é descartado ao consultar novamente, o cache offline é limitado aos arquivos da interface e a publicação exige testes completos além dos dois MSIs.

A 0.7.1 integra memória adaptativa temática no SQLite já existente. Consulte em Conhecimento os temas e suas pontuações; habilite nas configurações do chat a retenção opcional de trechos públicos relevantes por até 30 dias. Use `evidências: Conditional Access` para recuperar trechos offline. O suporte à assinatura da 0.7.0 permanece; builds sem certificado confiável continuam não assinados. A 0.7.2 acrescentou a atualização pelo aplicativo; a 0.7.3 trouxe a identidade visual em bronze celestial, com novo ícone e interface. Consulte o [guia de assinatura](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/windows-signing.md) e o [roadmap](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/roadmap-0.7.0.md).

### Recursos preservados da 0.6.0

Envie **“Crie um script de manutenção do Windows 11. Esse script deve ser de remediação do Intune.”** O Atlas prepara dois arquivos PowerShell para revisar, copiar ou baixar. O exemplo verifica a integridade do repositório de componentes do Windows. Com sua autorização, o Atlas consulta a documentação da Microsoft e mostra quais termos encontrou. Ele não executa o código.

Experimente `Crie uma página HTML sobre fotossíntese offline`, `Faça um plano de estudos sobre fotossíntese em 5 dias` ou `Crie um conversor Python de CSV para JSON`. A montagem usa regras e componentes locais. O conjunto de tarefas é limitado. [Exemplos, fontes e cuidados antes de usar](docs/memoria-adaptativa.md#arquivos-criados-no-chat)

![Entrega local de arquivo no Atlas Genesis 0.7.3](docs/assets/atlas-073-delivery.jpg)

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

![Painel Conhecimento do Atlas Genesis 0.7.3](docs/assets/atlas-073-knowledge.jpg)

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

**0.7.4** é a versão do aplicativo. **v5.0 Fase 0** identifica um programa experimental de pesquisa. Os estudos históricos medem tarefas e configurações específicas. Não medem a capacidade geral de conversar.

[Histórico de versões](CHANGELOG.md) · [Plano de pesquisa](ROADMAP.md) · [Resultados do núcleo e metas originais](docs/resultados-do-nucleo.md) · [Relatório da Fase 0](experiments/phase0-v5/REPORT.md) · [Artigo técnico](docs/whitepaper.md) · [Decisões de arquitetura](docs/adr/)

O repositório ainda não declara uma licença própria para o código. A [coleção de referência](packaging/offline/CREDITOS.txt) tem condições específicas de atribuição e compartilhamento.
