<p align="center">
  <img src="https://github.com/sesantanajr/Atlas-Genesis/raw/main/docs/assets/cover.svg" alt="Atlas Genesis — Universal Adaptive Intelligence" width="100%">
</p>

# Atlas Genesis — Universal Adaptive Intelligence

**One intelligence. Continuous evolution. Minimal computation.**
*Uma inteligência. Evolução contínua. Computação mínima.*

*English: [Home](Home)* · *Resumo completo em português: [README.pt-BR.md](https://github.com/sesantanajr/Atlas-Genesis/blob/main/README.pt-BR.md)*

<p align="center">
  <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/AtlasGenesis-0.3.0-x64-pt-BR.msi"><img src="https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/download-msi-pt-BR.svg" alt="Baixar o Atlas Genesis 0.3.0 para Windows (MSI x64, português)" width="340"></a>
  <br>
  <sub><a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/AtlasGenesis-0.3.0-x64-en-US.msi">Instalador em inglês</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/SHA256SUMS.txt">SHA256SUMS</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases">Todas as versões</a></sub>
</p>

> **Novo: Fase 0 da v5.0 (experimental).** A proposta v5.0 foi conferida com o código antes de qualquer outra construção da v5.0: oito hipóteses pré-registradas, três protótipos pequenos e medições reais. Duas hipóteses não se confirmaram. Leia [v5 Phase 0](v5-Phase-0) (em inglês).

O Atlas Genesis é um programa de pesquisa e engenharia de longo prazo organizado em torno de uma pergunta verificável: **um único runtime cognitivo integrado, executado apenas em CPU, pode se tornar mensuravelmente mais competente — e mais barato por resposta correta — à medida que acumula experiência, sem modelo de linguagem, sem GPU e sem retreinamento?**

A versão atual é a **0.3.0**, um protótipo de pesquisa. O núcleo dela, da versão 0.1.0, testa essa pergunta em um mundo pequeno e totalmente controlado: problemas gerados proceduralmente sobre listas de inteiros, textos, inteiros e pequenas grades, além de ambientes de brinquedo determinísticos para modelagem de mundo. A versão 0.2 trouxe a [conversa](Conversation) e o [app para Windows](Windows-App); a 0.3 trouxe a [pesquisa com consentimento](Research-and-Knowledge). AGI e ASI são tratadas como questões de pesquisa de longo prazo — nunca como resultados, nem como desfechos garantidos.

> As páginas técnicas desta wiki estão em inglês. Os links abaixo levam a elas, com uma descrição em português.

## O que a v0.1 é

- **Um runtime, uma identidade.** Um único pacote Python (`atlas_genesis`, somente biblioteca padrão, zero dependências) com uma memória, uma representação, uma biblioteca de operadores, um motor de raciocínio e um portão de evolução, compartilhados por todos os domínios. Não há agentes por domínio.
- **Raciocínio como busca tipada de programas** na [Atlas Cognitive Representation](Atlas-Cognitive-Representation) (ACR), conduzida pelo [Elastic Cognitive Engine](Elastic-Cognitive-Engine), que gasta computação em faixas crescentes e retomáveis e declara suas limitações quando o orçamento se esgota.
- **Aprendizado como compilação.** Soluções validadas viram novos operadores reutilizáveis e polimórficos por meio da [Adaptive Cognitive Compilation](Adaptive-Cognitive-Compilation) (antiunificação + Minimum Description Length).
- **Evolução controlada.** Toda mudança que o sistema propõe a si mesmo passa por um [portão empírico em sandbox](Cognitive-Evolution-and-Safety) que não tolera regressões, e é versionada, registrada em log de auditoria encadeado por hash e reversível.
- **Memória persistente** em um único arquivo SQLite: episódios, procedimentos, fatos com proveniência, status epistêmico e validade temporal, e todas as versões da biblioteca ([Memory](Memory), [Universal Cognitive Substrate](Universal-Cognitive-Substrate)).
- **Eficiência medida.** Esforço contado em programas candidatos avaliados (independente de hardware) e em CPU-segundos, ao lado de pico de memória e armazenamento. Um contador de energia (RAPL, no Linux) pode ser lido quando o hardware o expõe, mas a energia ainda não faz parte dos resultados. Tokens locais e externos são estruturalmente zero ([Cognitive Efficiency Index](Cognitive-Efficiency-Index)).

## A v0.1 em números

Em 120 tarefas de teste inéditas (3 sementes), o sistema completo acertou
**92,5 %**, contra **87,5 %** da busca inata sozinha (+5,0 p.p., IC 95 % de 0,8 a
9,2). Ele usou **2,5× menos programas candidatos** por resposta correta, sem
esquecimento.

Os resultados negativos pesam o mesmo:

- **A tarefa mediana não ficou mais barata.** A economia se concentra nas tarefas
  difíceis.
- **O portão de evolução** gastou 58 % de todo o esforço sem benefício mensurável
  nesta escala.
- **Sem transferência.** Uma biblioteca aprendida com listas não se transferiu
  para outros domínios.
- **Sem dependência de estrutura latente.** Os ganhos em tarefas sem estrutura
  plantada foram igualmente grandes.

Todos os números, positivos e negativos, estão em [Benchmarks and Results](Benchmarks-and-Results).

## Fase 0 da v5.0 (experimental)

A proposta v5.0 foi conferida com o código. A Fase 0 dela construiu três protótipos pequenos, sem modelo de linguagem, sem GPU e sem API externa:

- dedução em quatro valores sobre as afirmações do usuário;
- um compilador de português e inglês que se abstém em vez de chutar;
- conceitos aprendidos com poucos exemplos, que viram habilidades.

Os três foram medidos contra hipóteses pré-registradas:

- conceitos aprendidos com 4 + 4 exemplos chegaram a 0,921 de acurácia;
- o compilador não leu errado nenhuma de 87 frases, mas leu só 3 de 19 paráfrases;
- a dedução sobre 10.000 fatos levou 0,48 CPU-s;
- o núcleo ocupa 25 MB em repouso.

Duas hipóteses não se confirmaram. Uma delas é a premissa da v4.0 de que um erro de digitação mantém pelo menos 0,82 de similaridade entre hipervetores. O resumo completo está em [v5 Phase 0](v5-Phase-0); veja também [Scientific Hypotheses](Scientific-Hypotheses) e [`research/v5-phase0/`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/research/v5-phase0/README.md) (em inglês).

## O que não é

- Não é um LLM, chatbot, sistema RAG, framework de agentes, orquestrador de ferramentas nem interface para modelos de terceiros.
- Não entende linguagem natural: a interface é uma sintaxe controlada de exemplos e glosas em inglês.
- Não é AGI; sua competência se limita a programas pequenos sobre um conjunto pequeno de operadores.
- Não é evidência de consciência, sentimentos ou experiência subjetiva; "metacognição" aqui significa confiança calibrada e estatísticas de estratégia.
- Ainda não foi comparado com modelos de linguagem, agentes ou RAG, nem avaliado no ARC-AGI. Nenhuma superioridade é alegada.

## Estado dos componentes

| Componente | Estado na v0.1 | Página |
|---|---|---|
| Representação cognitiva (ACR) | implementada: linguagem tipada de combinadores, 61 operadores inatos, avaliação segura que sempre termina | [ACR](Atlas-Cognitive-Representation) |
| Motor cognitivo elástico (ECE) | implementado: recordação → reutilização → busca em faixas; perguntas de desambiguação; limitações explícitas | [ECE](Elastic-Cognitive-Engine) |
| Compilação cognitiva adaptativa (ACC) | implementada: antiunificação + MDL com inferência de tipos polimórficos | [ACC](Adaptive-Cognitive-Compilation) |
| Substrato e memória | implementados: grafo tipado, episódios, fatos com status epistêmico e tempo, biblioteca versionada, auditoria | [UCS](Universal-Cognitive-Substrate), [Memory](Memory) |
| Aprendizado contínuo | implementado para currículos procedurais, com testes de retenção | [Continual Learning](Continual-Learning) |
| Evolução controlada | implementada para mudanças na biblioteca | [Evolution and Safety](Cognitive-Evolution-and-Safety) |
| Metacognição | implementada: confiança calibrada (Brier, ECE), estatísticas por domínio | [Metacognition](Metacognition) |
| Modelo de mundo | mínimo: ambientes determinísticos e totalmente observáveis | [World Model](World-Model) |
| Linguagem | mínima: sintaxe controlada | [Getting Started](Getting-Started) |
| Componentes neurais próprios | não iniciados, por decisão (ADR 0008) | [Decision Log](Decision-Log) |
| Avaliação | benchmarks procedurais com ablações, transferência, controle, poucos exemplos e perfis de recursos, além do custo completo do aprendizado | [Benchmarks and Results](Benchmarks-and-Results) |

## Como começar

Requisitos: Python 3.9 ou superior. Nada mais para instalar.

```bash
git clone https://github.com/sesantanajr/Atlas-Genesis.git
cd Atlas-Genesis
python -m atlas_genesis solve "[3, 1, 2] -> [3, 2, 1]; [5, 9, 0] -> [9, 5, 0]"
python examples/quickstart.py
python -m unittest discover -s tests
```

Detalhes em [Getting Started](Getting-Started); para contribuir, [Developer Guide](Developer-Guide).

### Pergunte: ele pesquisa, aprende e corrige os erros (v0.3)

Quando não sabe, ele [pesquisa em fontes públicas](Research-and-Knowledge)
(com a sua permissão), lê as páginas, guarda o que leu e responde com uma
lição que cita as fontes — passos, pré-requisitos, avisos. Diga “ajudou” ou
“está errado” (e por quê): ele ajusta a confiança nos sites e o critério de
escolha, corrige passos e mostra tudo na página **Conhecimento**. Exemplo:
“pesquise sobre intune e me ensine como configurar uma política de
conformidade”.

### Converse com ele (v0.2)

A [Conversa](Conversation) aprende com os seus exemplos e cria a própria
linguagem com você: os programas que ele aprende viram comandos ("chame isso
de …"), frases que ele não entendeu viram moldes quando você corrige ("quero
dizer …") e atalhos ("quando eu disser X, faça Y") ficam na memória. Tudo
local, sem modelo de linguagem. No Windows, instale o [MSI](Windows-App): o
Python vai junto, e você ganha janela própria e o comando `atlas`.

### Atlas Lab: o app local de testes

Para ensinar tarefas, dar feedback, treinar e ver o aprendizado contínuo
acontecer, use o app do próprio projeto:

```bash
python -m atlas_lab        # depois abra http://127.0.0.1:8765/
```

O app tem estas telas:

- **Laboratório:** ensinar por exemplos, ver o programa, a estratégia, o
  esforço e a confiança, e testar o programa;
- **Evolução:** consolidação, que também roda sozinha quando o app fica
  ocioso, calibração e gráficos de esforço;
- **Treino:** currículo com professor automático e uma prova de aprendizado
  contra uma memória vazia, com intervalos de confiança;
- **Memória** e **Segurança.**

A interface é em português e inglês. O app escuta só no endereço local,
nesta máquina, e não tem autenticação: use-o num computador de um único
usuário. Guia completo (em inglês): [Atlas Lab](Atlas-Lab).

## Mapa da wiki

| Página | Conteúdo |
|---|---|
| [Vision and Manifesto](Vision-and-Manifesto) | visão, princípios e o que o projeto questiona |
| [Architecture Overview](Architecture-Overview) | componentes, ciclo cognitivo, mapeamento das pastas sugeridas para o pacote |
| [Universal Cognitive Substrate](Universal-Cognitive-Substrate) | grafo tipado em SQLite, esquema, identificadores por conteúdo, auditoria |
| [Atlas Cognitive Representation](Atlas-Cognitive-Representation) | tipos, expressões, sintaxe, os 61 operadores, sandbox, limites de expressividade |
| [Elastic Cognitive Engine](Elastic-Cognitive-Engine) | recordação, reutilização, busca em faixas, equivalência observacional, ambiguidade |
| [Adaptive Cognitive Compilation](Adaptive-Cognitive-Compilation) | antiunificação, MDL, tipos polimórficos, exemplos trabalhados |
| [Memory](Memory) | dimensões da memória, contradições, tempo, versionamento |
| [Continual Learning](Continual-Learning) | currículo, consolidação, retenção, esquecimento |
| [World Model](World-Model) | dinâmica aprendida por intervenção, planejamento, contrafactuais |
| [Metacognition](Metacognition) | confiança calibrada, métricas, monitor de estratégias |
| [Cognitive Evolution and Safety](Cognitive-Evolution-and-Safety) | portão de evolução, política imutável, testes estáticos, modelo de ameaças |
| [CPU-First Runtime](CPU-First-Runtime) | perfis de 2 a 16 GB, medições reais de recursos |
| [Cognitive Efficiency Index](Cognitive-Efficiency-Index) | definição do CEI e protocolo de comparação |
| [Benchmarks and Results](Benchmarks-and-Results) | experimentos, condições, reprodução e resultados |
| [Scientific Hypotheses](Scientific-Hypotheses) | hipóteses, critérios de falha e metas iniciais |
| [v5 Phase 0](v5-Phase-0) | Fase 0 da v5.0: protótipos, hipóteses H11–H18, resultados e próximos passos |
| [Research Foundations](Research-Foundations) | anterioridade científica e resultados contrários |
| [Roadmap](Roadmap) | fases 0–8 e próximos passos |
| [Decision Log](Decision-Log) | registros de decisões arquiteturais (ADRs) |
| [Atlas Lab](Atlas-Lab) | o app local de testes: ensinar, testar, treinar e observar o aprendizado |
| [Research and Knowledge](Research-and-Knowledge) | pesquisa com permissão, lições com fontes e aprendizado com os erros (v0.3) |
| [FAQ](FAQ) · [Glossary](Glossary) | perguntas frequentes e glossário |

## Regras do projeto

1. **Hipóteses, não alegações.** Toda afirmação de capacidade está ligada a um teste ou experimento que pode falhar.
2. **Resultados negativos são resultados** e são documentados ao lado dos positivos.
3. **Nenhuma evidência inventada**: nada de benchmarks, números ou referências fabricados; os números dos benchmarks são regenerados a partir dos arquivos brutos do repositório.
4. **Autoaperfeiçoamento limitado.** O sistema só pode propor mudanças na própria biblioteca de abstrações; política, permissões, objetivos, limites de recursos, auditoria e supervisão estão fora do seu alcance.
5. **Contabilidade de custo completo**: busca, aprendizado, validação e armazenamento contam, não apenas o tempo de resposta.
