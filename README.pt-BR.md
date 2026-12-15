<p align="center">
  <img src="docs/assets/atlas-genesis.png" alt="Atlas Genesis — Universal Adaptive Intelligence. Uma inteligência. Evolução contínua. Computação mínima." width="100%">
</p>

# Atlas Genesis

**Universal Adaptive Intelligence** — *Uma inteligência. Evolução contínua. Computação mínima.*

[![tests](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/tests.yml/badge.svg)](https://github.com/sesantanajr/Atlas-Genesis/actions/workflows/tests.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab)
![Rust](https://img.shields.io/badge/rotas-Rust-b45309)
![SQLite](https://img.shields.io/badge/mem%C3%B3ria-SQLite-1760d8)
![GPU: não necessária](https://img.shields.io/badge/GPU-n%C3%A3o%20necess%C3%A1ria-555555)
![status: protótipo de pesquisa](https://img.shields.io/badge/status-prot%C3%B3tipo%20de%20pesquisa-e76624)

<p align="center">
  <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.5.0/AtlasGenesis-0.5.0-x64-pt-BR.msi"><img src="docs/assets/download-msi-pt-BR.svg" alt="Baixar o Atlas Genesis 0.5.0 para Windows (MSI x64, português)" width="340"></a>
  <br>
  <sub><a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.5.0/AtlasGenesis-0.5.0-x64-en-US.msi">Instalador em inglês</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.5.0/SHA256SUMS.txt">SHA256SUMS</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases">Todas as versões</a></sub>
</p>

🇺🇸 [Read in English](README.md) · 📖 [Wiki](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR) · 📄 [Whitepaper](docs/whitepaper.md) · 📊 [Resultados](experiments/results/REPORT.md) · 🧪 [Fase 0 da v5.0](research/v5-phase0/README.md)

## Uma inteligência simbólica pessoal

O **Atlas Genesis 0.5** inclui uma biblioteca offline de **1.111.309 introduções de verbetes em português** nos dois instaladores Windows. Funciona em CPU, sem modelo generativo, chaves de API ou cobrança por tokens. O acervo é uma edição de novembro de 2023 da [Wikipédia em português](https://huggingface.co/datasets/wikimedia/wikipedia/tree/b04c8d1ceb2f5cd4588862100d08de323dccfbaa/20231101.pt). [Créditos e licenças](packaging/offline/CREDITOS.txt).

Experimente `offline: fotossíntese`, `aprenda: banco do projeto = SQLite` e depois `banco do projeto?`. A tela **Biblioteca** também permite carregar um TXT ou MD curto, fixar respostas e resolver conflitos. A memória pessoal fica em um banco SQLite separado. A pesquisa online exige autorização.

![Biblioteca offline e lembranças pessoais](docs/assets/biblioteca.png)

[Guia prático da versão 0.5](docs/memoria-adaptativa.md) · [Instalação no Windows](docs/windows-app.md) · [Resultados da Fase 0](experiments/phase0-v5/REPORT.md)

![Nova interface de conversa do Atlas Genesis](docs/assets/conversa.png)

Envie uma frase de cada vez na mesma conversa.

```text
lógica: srv-db1 é um servidor de produção.
lógica: Todos os servidores de produção exigem backup diário.
lógica: srv-db1 exige backup diário?
Por quê?
```

Em **Personalizar**, ajuste personalidade, nível técnico, formato e interesses. Em **Conhecimento**, veja os pesos das rotas e as relações aprendidas. Revisões online durante a ociosidade vêm desligadas e exigem consentimento separado. O MSI inclui a biblioteca Rust. Ao executar pelo código-fonte, há também uma implementação de referência em Python.

## Programa de pesquisa

O Atlas Genesis é um programa de pesquisa e um protótipo funcional que investiga
um caminho alternativo para a resolução geral de problemas: **um único sistema
cognitivo que acumula, comprime e reutiliza o que aprende, de modo que cada
problema resolvido torne os próximos mais baratos** — em uma CPU comum, sem
modelo de linguagem, sem GPU e com zero tokens externos.

A versão atual é a **0.5.0**. O núcleo, da versão 0.1, é deliberadamente pequeno
e integralmente medido; a 0.2 trouxe a conversa e o app para Windows, e a 0.3
trouxe a pesquisa com consentimento. O Atlas Genesis **não** é uma AGI e não
afirma ser. Existe para testar, com números reproduzíveis, se a *compilação
cognitiva cumulativa* reduz o esforço necessário para resolver problemas que o
sistema nunca viu — e quanto esse aprendizado custa.

## Visão geral

- **Uma entidade, não uma equipe de agentes.** Uma memória, uma representação
  tipada e uma biblioteca de abstrações compartilhadas por todos os domínios
  (listas de inteiros, textos, inteiros e grades).
- **Raciocínio como síntese de programas.** Uma tarefa é um conjunto de exemplos
  de entrada e saída; o sistema procura um programa tipado pequeno que os explique
  (enumeração *bottom-up* com equivalência observacional), começando pelas
  estratégias mais baratas: lembrar → reutilizar → busca elástica.
- **Aprendizado como compilação.** Subprogramas recorrentes são encontrados por
  antiunificação, ordenados por comprimento mínimo de descrição (MDL),
  generalizados em operadores polimórficos — e só são promovidos se ajudarem em
  tarefas de validação que o sistema não usou para aprender.
- **Evolução controlada.** Toda alteração da biblioteca é avaliada em *sandbox*,
  versionada, registrada em um log de auditoria encadeado por *hash* e reversível.
  O sistema não pode alterar as próprias permissões, limites, objetivos ou
  supervisão.
- **Honestidade sobre a incerteza.** Confiança calibrada, detecção de exemplos
  ambíguos com a pergunta que resolveria a ambiguidade e relatórios explícitos de
  falha.
- **CPU primeiro.** Perfis de recursos de 2 GB a 16 GB de RAM; apenas a biblioteca
  padrão do Python; persistência em SQLite; funciona sem internet.

## Resultados (v0.1)

<!-- RESULTS:BEGIN -->
Todos os números abaixo vêm do [relatório de experimentos](experiments/results/REPORT.md).
O `benchmarks/make_report.py` gera esse relatório a partir dos registros brutos por
tarefa em `experiments/results/raw/`.

- **Esforço** é contado em **programas candidatos avaliados**. A medida é
  determinística e não depende do hardware.
- **O experimento principal** tem 120 tarefas de teste inéditas (3 sementes × 40).
- **Correta** significa que o programa também reproduz 5 exemplos ocultos que o
  sistema nunca viu.

| Condição | Corretas em tarefas inéditas | Candidatos por solução correta | AUC *anytime* | Retenção (mín.) |
|---|---|---|---|---|
| Só busca inata (*baseline*) | 87,5 % | 104.109 | 0,619 | 100 % |
| Só memória: guarda e reutiliza soluções inteiras | 87,5 % | 103.265 | 0,648 | 100 % |
| **Atlas Genesis (completo)** | **92,5 %** | **41.663** | **0,734** | **100 %** |
| Ablação: sem portão de evolução | 92,5 % | 34.408 | 0,741 | 91,7 % |

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/fig-anytime-dark.svg"><img alt="Fração das tarefas inéditas resolvidas corretamente com até N candidatos. Com um milhão de candidatos: Atlas Genesis 92,5 %, baseline e só memória 87,5 %." src="docs/assets/fig-anytime-light.svg"></picture>

**O que se confirmou**

- **Mais tarefas inéditas resolvidas.** +5,0 pontos percentuais sobre o *baseline*
  (IC 95 % pareado de 0,8 a 9,2). Sete tarefas foram resolvidas só pelo Atlas
  Genesis e uma só pelo *baseline*.
- **Menos busca.** O Atlas Genesis precisou de 2,5× menos candidatos por solução
  correta.
  - Em comparação com *só memória*, que tem o mesmo atalho de reutilização, o
    esforço por tarefa caiu 1,7× em média geométrica (Δlog₁₀ −0,22, IC −0,31 a
    −0,13).
  - Contando só respostas encontradas por busca, o esforço caiu 1,9×.
- **Sem esquecimento, com autoavaliação melhor.** A retenção foi de 100 % em todas
  as rodadas de todas as sementes. A calibração aprendida reduziu o erro esperado
  de calibração de 0,145 para 0,059.
- **Máquinas pequenas.** Em todos os perfis de recursos, de 2 GB a 16 GB, o Atlas
  Genesis resolveu de 1 a 4 tarefas a mais que o *baseline*, entre 40 (uma
  semente). O pico de memória por execução ficou em até 412 MB.

**O que não se confirmou** (detalhado no relatório e no [whitepaper](docs/whitepaper.md#6-results))

- **A tarefa mediana não ficou mais barata.** O fator de esforço na tarefa mediana
  é 0,99×. A economia se concentra nas tarefas difíceis.
- **O aprendizado ainda não se pagou.**
  - O portão de evolução gastou 46,6 milhões de candidatos, 58 % de todo o esforço.
  - Com o aprendizado incluído, o custo total do Atlas Genesis é de 80,6 milhões de
    candidatos, contra 50,3 milhões do *baseline*.
  - O empate só viria após cerca de 700 tarefas adicionais, ou cerca de 6.000
    contando em segundos de CPU.
- **O portão não mostrou benefício mensurável.** Com e sem portão, acerto e esforço
  não se distinguem. O único ponto a seu favor é o único episódio de esquecimento,
  que ocorreu sem ele.
- **A regra de suporte de duas tarefas não mudou nada.** Ela produziu bibliotecas
  idênticas.
- **Sem transferência entre domínios.** Uma biblioteca aprendida com listas de
  inteiros deixou textos, grades e inteiros um pouco *mais* caros (Δlog₁₀ +0,04,
  IC +0,03 a +0,05) e perdeu uma tarefa.
- **Os ganhos não dependem de estrutura latente.** Numa distribuição de controle,
  sem motivos plantados, eles foram tão grandes quanto na estruturada.
- **Nenhum ganho confiável com poucos exemplos.** Com 3 exemplos em vez de 5, o
  ganho de +5 p.p. não é significativo e a precisão caiu.
- **Um defeito encontrado na revisão.** A reutilização podia aceitar um programa
  armazenado que se ajustasse aos exemplos por acaso.
  - O modelo de mundo agora verifica os programas reutilizados (`verify_reuse`).
  - A opção vem desligada por padrão, que é a configuração em que todos os números
    relatados foram medidos.

Hipóteses: 5 confirmadas, 1 confirmada em parte, 3 não confirmadas e 1
contrariada. Veja [research/hypotheses.md](research/hypotheses.md).
<!-- RESULTS:END -->

## Como funciona

```mermaid
flowchart LR
    T["Tarefa<br/>alguns exemplos entrada → saída"] --> R{"Lembrar<br/>tarefa já vista?"}
    R -- sim --> V["Verificar nos exemplos"]
    R -- não --> U{"Reutilizar<br/>programa guardado<br/>do mesmo tipo?"}
    U -- serve --> V
    U -- não --> S["Busca elástica<br/>enumeração tipada + EO<br/>5K → 60K → 700K candidatos"]
    S --> A["Verificação de ambiguidade<br/>alternativas → pergunta"]
    A --> V
    V --> M[("Memória<br/>episódios · fatos · biblioteca · auditoria")]
    M -. consolidação .-> C["Compilação<br/>antiunificação + MDL"]
    C --> G{"Portão de evolução<br/>validação em sandbox"}
    G -- promove --> L["Nova versão da biblioteca"]
    G -- rejeita --> M
    L -. usada pela .-> S
```

| Componente | O que a v0.1 implementa | Código |
|---|---|---|
| Universal Cognitive Substrate (UCS) | grafo em SQLite com conceitos; fatos com procedência, confiança, status epistêmico e validade temporal; episódios; biblioteca versionada; auditoria encadeada | [`substrate/`](atlas_genesis/substrate), [`memory/`](atlas_genesis/memory) |
| Atlas Cognitive Representation (ACR) | tipos polimórficos, termos combinatórios tipados, conceitos endereçados por conteúdo, sintaxe de *s-expressions* | [`representation/`](atlas_genesis/representation) |
| Elastic Cognitive Engine (ECE) | lembrar → reutilizar → busca retomável em camadas, sob limites de CPU e de candidatos | [`reasoning/`](atlas_genesis/reasoning) |
| Adaptive Cognitive Compilation (ACC) | antiunificação, ranqueamento por MDL, inferência de assinaturas polimórficas | [`compiler/`](atlas_genesis/compiler) |
| Evolução controlada | portão em *sandbox*, autorização por nível de risco, *rollback*, alvos protegidos | [`evolution/`](atlas_genesis/evolution), [`security/`](atlas_genesis/security) |
| Metacognição | confiança calibrada *online*, Brier/ECE, estatísticas de estratégia, perguntas de desambiguação | [`metacognition/`](atlas_genesis/metacognition) |
| Modelo de mundo | ações induzidas como programas; previsão, planejamento e contrafactuais (mundos de brinquedo) | [`world_model/`](atlas_genesis/world_model) |
| Linguagem | linguagem controlada de exemplos na entrada; descrições em inglês dos programas na saída | [`language/`](atlas_genesis/language) |
| Cognitive Efficiency Index (CEI) | perfil qualidade × esforço × recursos, com contabilidade do custo total | [`validation/`](atlas_genesis/validation) |

## Início rápido

Requer Python 3.9 ou mais recente. Não há dependências de terceiros.

```bash
git clone https://github.com/sesantanajr/Atlas-Genesis.git
cd Atlas-Genesis
python -m unittest discover -s tests        # a suíte completa de testes
python -m atlas_genesis --profile small-4gb solve "[3,1,2] -> [3,2,1]; [5,9,0,7] -> [9,7,5,0]"
```

```text
program     : (reverse (sort x0))
meaning     : the input sorted reversed
confidence  : 0.79
strategy    : search
effort      : 2482 candidates, 0.109 CPU-s, profile small-4gb
```

O episódio fica guardado em `atlas.db` (use `--db` para escolher outro arquivo);
na próxima vez, o mesmo pedido é respondido por lembrança. Em Python:

```python
from atlas_genesis import AtlasConfig, AtlasGenesis
from atlas_genesis.language.controlled import parse_examples

with AtlasGenesis("atlas.db", AtlasConfig(profile="small-4gb")) as atlas:
    r = atlas.solve(parse_examples('"Hello World" -> "HELLOWORLD"; "a1 b2" -> "AB"'))
    print(r.program_text)   # (map &upper (filter &is_alpha x0))
    print(r.confidence)     # probabilidade calibrada de que o programa generalize
```

Há mais em [`examples/`](examples): início rápido em vários domínios, aprendizado
cumulativo com currículo, modelo de mundo com planejamento e contrafactuais e
memória de conhecimento com contradições e trilha de auditoria. Outros comandos:
`learn`, `stats`, `abstractions`, `history`, `rollback`, `profiles` — veja o
[guia de instalação](docs/installation.md).

## Pesquisa com permissão

Quando não sabe algo, o Atlas Genesis **pesquisa** em fontes públicas (com a
sua permissão), **lê** as páginas na RAM, **aprende** rotas úteis e responde com uma
**lição que cita as fontes**. Diga o que estava errado e ele **aprende com o
erro** — a próxima resposta muda. Continua sem modelo de linguagem e sem API
paga: cada frase de uma lição vem de uma página que ele leu ou de você.

```text
você  > pesquise sobre intune e me ensine como configurar uma politica de conformidade
atlas > Vou pesquisar: “intune como configurar uma politica de conformidade”.   [Pesquisar agora · Sempre permitir · Não]
        Buscando… lendo learn.microsoft.com (3/4)… seguindo links promissores…
atlas > Criar políticas de conformidade do dispositivo no Microsoft Intune   pesquisei agora · confiança 90%
        Antes de começar · Passo a passo (11 passos, fonte [1]) · Atenção · Fontes [1] [2]
        [Ajudou] [Está errado] [Corrigir um passo] [Pesquisar de novo]
você  > passo 2: Selecione Dispositivos > Conformidade
atlas > Aprendi com o erro: passo 2 corrigido. Vou mostrar a versão corrigida sempre.
você  > como configurar uma política de conformidade no intune?
atlas > Vou consultar as fontes. Se o procedimento for o mesmo, aplico sua correção ao passo 2.
```

- **Pesquisa como uma pessoa.** Buscadores (DuckDuckGo, Microsoft Learn,
  Wikipédia e, se quiser, o seu SearXNG), depois as páginas, depois os links
  mais promissores dentro delas — uma página de visão geral costuma levar ao
  procedimento.
- **Responde com fontes.** Passos, pré-requisitos, avisos e fontes numeradas
  com data e confiança. A confiança é calculada pelas evidências e fica em no
  máximo 90% até você confirmar uma resposta.
- **Aprende com os erros, à vista.** “Está errado” pergunta o porquê: outro
  assunto, desatualizado, fonte não confiável, um passo errado ou a sua
  própria correção — cada um com o seu conserto. As avaliações ajustam a
  confiança em cada site e os pesos que ele usa para escolher trechos; a
  página **Conhecimento** mostra tudo isso, inclusive o diário de erros.
- **Pede licença antes de usar a internet** (padrão), não manda perguntas
  pessoais a buscadores por conta própria, só lê endereços públicos, respeita
  o robots.txt e trata o texto das páginas como dado.

Guia (em inglês): [docs/research.md](docs/research.md) ·
Registro de decisão: [ADR-0013](docs/adr/0013-research-knowledge-and-learning-from-errors.md).

## Converse com ele — e veja a linguagem dele crescer (v0.2)

Agora o Atlas Genesis tem uma **conversa**: escreva uma mensagem em português
ou inglês e ele responde ou age. Nada nela é um modelo de linguagem.

```text
você  > transforme [1, 2, 3] em [3, 2, 1] e [4, 5] em [5, 4]
atlas > Entendi a regra.  (reverse x0)   confiança 38% · 2.088 candidatos · busca
você  > chame isso de espelhar
atlas > Pronto! "espelhar" agora é um comando meu.
você  > espelhar [7, 8, 9]
atlas > [7, 8, 9] → [9, 8, 7]
você  > organiza pra mim [3, 1, 2]
atlas > Não entendi esse pedido. … diga: quero dizer <um comando que eu conheço>
você  > quero dizer ordene [3, 1, 2]
atlas > Aprendi uma expressão nova: da próxima vez, "organiza pra mim …" já vai funcionar.
```

O que o torna diferente:

- **Uma linguagem que cresce com você.** Os programas que ele aprende com os
  seus exemplos viram verbos novos; frases que ele não entendeu viram moldes
  quando você corrige ("quero dizer …"); "quando eu disser X, faça Y" cria
  atalhos. Tudo fica na memória, auditado e reversível.
- **Ele mostra como entendeu.** Cada resposta traz a intenção reconhecida, a
  regra e a certeza dessa leitura — e, para programas aprendidos, o programa,
  o significado em inglês controlado, o esforço de busca e a confiança
  calibrada.
- **Ele lembra sem sobrescrever.** "Lembre que a reunião é às 15h" e depois
  "…às 16h": o fato novo encerra o antigo no tempo; o histórico fica. Ele se
  recusa a guardar senhas e outros segredos.
- **Ele age no computador, dentro de uma cerca.** Apps e pastas conhecidos
  abrem na hora; sites só depois da sua confirmação; desligar, apagar,
  instalar ou abrir terminal são recusados e auditados.

Guia (em inglês): [docs/conversation.md](docs/conversation.md) ·
Registro de decisão: [ADR-0012](docs/adr/0012-conversation-and-windows-app.md).

### App para Windows (MSI)

<p align="center">
  <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.5.0/AtlasGenesis-0.5.0-x64-pt-BR.msi"><img src="docs/assets/download-msi-pt-BR.svg" alt="Baixar o Atlas Genesis 0.5.0 para Windows (MSI x64, português)" width="340"></a>
  <br>
  <sub><a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.5.0/AtlasGenesis-0.5.0-x64-en-US.msi">Instalador em inglês</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.5.0/SHA256SUMS.txt">SHA256SUMS</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases">Todas as versões</a></sub>
</p>

Ou baixe `AtlasGenesis-0.5.0-x64-pt-BR.msi` ou `…-en-US.msi` nas
[releases](https://github.com/sesantanajr/Atlas-Genesis/releases) (ou no
artefato do workflow `windows-msi`), confira o `SHA256SUMS.txt` e instale. O
Python vai junto; não precisa de GPU, e a internet só é usada para pesquisar,
com a sua permissão. Você ganha uma janela
própria, um atalho no menu Iniciar e o comando `atlas` para terminais:

```powershell
atlas "quanto é 15% de 240?"
atlas                          # uma conversa no terminal
```

Detalhes, instalação silenciosa e como gerar o MSI:
[docs/windows-app.md](docs/windows-app.md). Em qualquer sistema, a partir de
um clone: `python -m atlas_desktop` (app) ou `python -m atlas_desktop.cli`
(terminal).

## Atlas Lab — o app local de testes

O Atlas Lab é o app do próprio projeto para ensinar e testar o Atlas Genesis
no seu computador e acompanhar o aprendizado contínuo enquanto ele acontece.
Não precisa de nada além do repositório:

```bash
python -m atlas_lab        # mostra http://127.0.0.1:8765/ para abrir no navegador
```

- **Conversa** — a página inicial (acima).
- **Laboratório** — ensine uma tarefa com exemplos e veja:
  - o programa;
  - a estratégia que o encontrou (lembrar, reusar ou buscar);
  - o esforço e a confiança calibrada.

  Depois, responda às perguntas de ambiguidade, marque a resposta como
  correta ou incorreta e execute o programa em novas entradas.
- **Evolução** — esforço por tarefa ao longo do tempo, de onde vêm as
  soluções, calibração e linha do tempo da biblioteca. Também a consolidação,
  quando você pedir ou sozinha quando o app fica ocioso, sempre pelo portão de
  evolução.
- **Treino** — treino por currículo com um professor automático. Também uma
  prova de aprendizado que compara a memória atual com uma vazia em tarefas
  inéditas, com intervalos de confiança.
- **Memória** e **Segurança** — abstrações, episódios, versões com
  restauração em um clique, cada decisão do portão, a cadeia de auditoria, a
  política e os limites.

O app escuta apenas no endereço local, não carrega nada da internet e não tem
dependências. A interface é em português e inglês, com temas claro e escuro.
Guia, arquitetura, API e modelo de segurança (em inglês):
[docs/lab.md](docs/lab.md).

## Fase 0 da v5.0 — validação científica (experimental)

A proposta v5.0 pede uma Fase 0 antes de construir qualquer coisa. A proposta
foi conferida com este código ([reconciliação](research/v5-phase0/reconciliation.md), em inglês).
Foram pré-registradas oito hipóteses novas e construídos três protótipos
pequenos, sem modelo de linguagem, sem GPU e sem API externa:

- uma **representação cognitiva intermediária** com dedução em quatro valores:
  as respostas são explicáveis, as contradições ficam locais e os fatos são
  bitemporais;
- um **compilador controlado** de português e inglês que se abstém em vez de
  chutar;
- **formação de conceitos**: predicados sintetizados a partir de poucos
  exemplos, que viram habilidades pelo portão de evolução.

A conversa da versão 0.4 inclui dedução controlada pelo prefixo `lógica:`. A formação de conceitos segue experimental. Primeiros resultados
([relatório](experiments/phase0-v5/REPORT.md), em inglês):

| Medido | Resultado |
|---|---|
| Conceitos a partir de 4 + 4 exemplos (17 conceitos × 3 sementes) | acurácia 0,921, contra 0,553 de um protótipo de hipervetores e 0,592 do vizinho mais próximo |
| Compilador controlado, 87 frases | 0 leituras erradas; 20 de 20 frases fora do escopo recusadas; só 3 de 19 paráfrases lidas |
| Dedução sobre 10.000 fatos | fechamento em 0,48 CPU-s; consulta p95 0,004 ms; contradições mudaram 0 respostas sem relação |
| Recursos | 25 MB em repouso, pico de 132 MB, despacho de habilidade p95 0,68 ms |
| Premissa da v4.0 "um erro de digitação mantém > 82 % de similaridade" | **não confirmada**: 0,67–0,78 |
| Um conceito validado vira habilidade (≥ 80 % das tarefas novas) | **não confirmada**: 98 %, 65 % e 98 % |

Índice das dez entregas, decisões e roadmap:
[research/v5-phase0/README.md](research/v5-phase0/README.md). As decisões estão
*propostas*: ADRs [0014](docs/adr/0014-v5-programme-amendment.md)–[0016](docs/adr/0016-concepts-as-synthesized-predicates.md).

## Metas iniciais do programa

O programa definiu estes itens como **metas, não como resultados**. Situação na
v0.1:

<!-- GOALS:BEGIN -->
| # | Meta | Situação na v0.1 | Evidências e condições |
|---|---|---|---|
| 1 | Operação do núcleo sem GPU dedicada | **Atingida** | Código Python puro para CPU. Todos os experimentos rodaram no processador de um notebook, sem GPU. |
| 2 | Execução dentro de 6 vCPUs e 12 GB de RAM | **Atingida, com emulação** | *Jobs* de uma *thread*, seis em paralelo; até 307 MB por *job* no perfil de referência (412 MB no de 16 GB). Os limites foram impostos dentro do processo num notebook Windows de 14 *threads*, não numa máquina Linux de 6 vCPUs e 12 GB. |
| 3 | Nenhuma dependência obrigatória de APIs externas | **Atingida** | Só a biblioteca padrão. Nenhum código de rede, o que um teste estático garante. 0 tokens externos, US$ 0. |
| 4 | Aprendizado incremental sem retreinamento completo | **Atingida** | Cada episódio é guardado na hora. A consolidação adiciona ou arquiva entradas da biblioteca. Nada é retreinado. |
| 5 | Persistência das competências após reinicializações | **Atingida** | Substrato SQLite; `test_competence_survives_restart`. A CLI responde a uma tarefa repetida por recordação. |
| 6 | Reutilização cognitiva entre tarefas | **Atingida dentro da distribuição de treino; não entre domínios** | 34 % das soluções de teste corretas chamam uma abstração aprendida, e a reutilização respondeu 23 tarefas de teste (22 corretamente). Treinado com listas e testado em outros domínios, nenhuma abstração foi usada e o esforço aumentou (H5). |
| 7 | Redução ≥ 90 % de tokens externos em tarefas reutilizáveis frente a um *baseline* explícito | **Não avaliável** | O núcleo não usa tokens, mas nenhum *baseline* que consuma tokens foi executado; não há com o que medir a redução. |
| 8 | Redução progressiva do custo computacional por tarefa resolvida corretamente | **Parcialmente atingida** | O esforço de busca por solução de teste correta é 2,5× menor. O esforço de treino ficou estável em rodadas de dificuldade crescente, enquanto o do *baseline* quase dobrou. Mas a tarefa mediana não mudou. Com o aprendizado contado, o custo total é 1,6× o do *baseline*, com empate após cerca de 700 tarefas. |
| 9 | Qualidade mantida em tarefas repetidas após a compilação | **Atingida** | Retenção de 100 % em todas as rodadas de todas as sementes, com as tarefas resolvidas de novo por raciocínio, sem recordação. Precisão de 94,9 % contra 95,5 % do *baseline*. |
| 10 | Competências com poucos exemplos, quando demonstravelmente possível | **Não demonstrada** | Toda tarefa é aprendida com 5 (ou 3) exemplos. Com 3, o ganho de acerto da biblioteca (+5 p.p., IC 0 a 12,5) não é significativo e a precisão caiu. Exploratório, uma semente. |
| 11 | Evolução comprovada por métricas de generalização | **Atingida dentro da distribuição de treino** | Os ganhos são medidos só em tarefas inéditas com verificação oculta: +5,0 p.p., IC 0,8 a 9,2. Não entre domínios (H5). |
| 12 | Nenhuma promoção de mudança crítica sem validação e autorização | **Atingida: imposta e testada** | Toda mudança da biblioteca passa pelo portão em *sandbox*, e risco médio e alto aguardam um humano. Alvos protegidos são proibidos. Testes: `test_protected_targets_are_forbidden`, `test_medium_risk_waits_for_a_human`, `test_policy_tampering_is_detected`. |
<!-- GOALS:END -->

## Documentação

A documentação técnica está em inglês; a [wiki](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR)
tem uma página inicial em português.

| Leia | Para |
|---|---|
| [Whitepaper](docs/whitepaper.md) | a fundamentação científica: modelo formal, método, resultados e limitações |
| [Manifesto](docs/manifesto.md) | os princípios que o projeto se compromete a seguir |
| [Arquitetura](docs/architecture.md) · [Especificação da ACR](docs/acr-specification.md) · [Runtime](docs/runtime.md) · [Metacognição](docs/metacognition.md) | como o sistema é construído |
| [Instalação](docs/installation.md) · [Desenvolvimento](docs/development.md) · [Experimentação](docs/experimentation.md) | como usar, estender e avaliar |
| [Pesquisa](docs/research.md) | como ele pesquisa, lê, cita as fontes e aprende com as suas correções |
| [Conversa](docs/conversation.md) · [App para Windows](docs/windows-app.md) | conversar com o Atlas, a linguagem que ele aprende, o MSI e o comando `atlas` |
| [Atlas Lab](docs/lab.md) | o app local de testes: guia, arquitetura, API e modelo de segurança |
| [Benchmarks](docs/benchmarks.md) · [Relatório de experimentos](experiments/results/REPORT.md) | o que é medido e todos os números, positivos e negativos |
| [Segurança](docs/security.md) | modelo de ameaças, controles e o que **não** é garantido |
| [Revisão de literatura](research/literature-review.md) · [Matriz de anterioridade](research/prior-art-matrix.md) · [Hipóteses](research/hypotheses.md) | fundamentos científicos |
| [Fase 0 da v5.0](research/v5-phase0/README.md) · [Relatório da Fase 0](experiments/phase0-v5/REPORT.md) | a proposta v5.0 conferida com o código: hipóteses, protótipos, medições, decisões |
| [Registros de decisão (ADRs)](docs/adr/README.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) | decisões e planos |

## Estrutura do repositório

```text
atlas_genesis/          o sistema cognitivo (um único pacote, só biblioteca padrão)
  core/                 AtlasGenesis: a entidade cognitiva única; tarefas
  representation/       ACR: tipos, expressões, operadores, interpretador
  reasoning/            Elastic Cognitive Engine e o enumerador
  compiler/             Adaptive Cognitive Compilation, biblioteca
  memory/  substrate/   memória universal sobre o substrato SQLite
  evolution/ security/  portão de evolução, política, autorização
  metacognition/        calibração, estatísticas de estratégia
  world_model/          modelos de ação induzidos, planejamento, contrafactuais
  language/             linguagem controlada e descrições
  learning/             currículo procedural
  compute/  sandbox/    perfis de recursos, medidores, limites da sandbox
  validation/           CEI e o arcabouço de experimentos
atlas_genesis/dialogue/ a conversa: intenções, comandos ensinados, expressões aprendidas, fatos, comandos ao PC, pesquisa
atlas_genesis/knowledge/ base de conhecimento: trechos, BM25, confiança nas fontes, critério, lições, erros (sem rede)
atlas_genesis/cir/       Fase 0 da v5.0: afirmações e regras, dedução em quatro valores, compilador controlado (experimental)
atlas_genesis/concepts/  Fase 0 da v5.0: conceitos sintetizados de exemplos, promovidos pelo portão (experimental)
atlas_research/         pesquisa na internet (lado do app): guarda de rede, leitor de HTML, buscadores
atlas_lab/              Atlas Lab, o app local de testes: servidor, trabalhador, app web (static/)
atlas_desktop/          app para Windows: janela, ações permitidas, comando `atlas`, autoteste
packaging/windows/      MSI (WiX), lançadores, ícone, script de build
benchmarks/             execução dos experimentos e geração do relatório
experiments/results/    JSON brutos, resumo e o relatório gerado
experiments/phase0-v5/  Fase 0 da v5.0: JSON brutos e o relatório gerado
docs/                   whitepaper, especificações, guias, ADRs, figuras
research/               revisão de literatura, matriz de anterioridade, hipóteses; v5-phase0/
examples/               exemplos executáveis
tests/                  testes unitários, de integração e de segurança estática
wiki/                   fonte da wiki do GitHub
```

O programa sugeria uma pasta de primeiro nível por subsistema; a v0.1 usa um
único pacote importável ([ADR-0002](docs/adr/0002-single-package-layout.md)).
O app de testes é um segundo pacote, para que o núcleo continue sem código de
rede ou de threads ([ADR-0011](docs/adr/0011-local-lab-app.md)).

## Segurança

O autoaperfeiçoamento se limita ao *conteúdo* da biblioteca e sempre passa pelo
portão de evolução. Limites de recursos, permissões, objetivos, o log de auditoria
e a supervisão são alvos protegidos que nenhuma proposta pode alterar; mudanças
de risco médio ou alto aguardam decisão humana; toda mudança é versionada,
auditada e reversível. A DSL é total (sem recursão, sem E/S), os programas são
compilados em *closures* (nunca `eval`/`exec`) e o pacote não contém código de
rede nem de criação de processos — o que é verificado por testes estáticos. O
Atlas Lab é um pacote separado: escuta só no endereço local e verifica a origem
de cada requisição. Ele não tem autenticação, então use-o num computador de um
único usuário. A pesquisa na internet fica num terceiro pacote,
`atlas_research`: só depois do seu consentimento, só para endereços públicos
(conferidos de novo a cada redirecionamento e depois de conectar), com
robots.txt e limite de ritmo. Leia o
[guia de segurança](docs/security.md), inclusive o que **não** é garantido. Para
relatar uma vulnerabilidade, abra um *security advisory* privado neste repositório.

## Limitações

A v0.1 trabalha com domínios sintéticos pequenos, projetados pela mesma equipe
que projetou o aprendiz; ainda não foi avaliada no ARC-AGI nem em outro benchmark
externo, nem comparada com modelos de linguagem, agentes ou sistemas RAG. Os
programas são pequenos (no máximo cerca de uma dúzia de nós), a implementação é
Python interpretado e o portão de evolução é caro. O
[whitepaper](docs/whitepaper.md#8-limitations-and-threats-to-validity) e o
[relatório](experiments/results/REPORT.md) listam os resultados negativos.

## Como contribuir

*Issues* e *pull requests* são bem-vindos — inclusive reproduções que contradigam
os resultados relatados. Comece pelo [guia de desenvolvimento](docs/development.md);
mudanças experimentais seguem as regras do
[guia de experimentação](docs/experimentation.md).

## Licença

Nenhuma licença foi escolhida ainda. Até que o proprietário do repositório
adicione uma, valem as regras padrão de direito autoral e nenhum direito de
reutilização do código é concedido.
