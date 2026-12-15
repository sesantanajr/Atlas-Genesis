# Resultados do núcleo e da Fase 0

[Voltar ao Atlas Genesis](../README.pt-BR.md) · [Relatório da v0.1](../experiments/results/REPORT.md) · [Fase 0](../experiments/phase0-v5/REPORT.md)

Este arquivo reúne as seções de pesquisa antes publicadas no README. As medições usam os protocolos de cada estudo. A Fase 0 da proposta v5.0 foi executada sobre a base 0.3.0. Para conhecer a versão disponível e sua biblioteca offline, consulte o [guia do aplicativo](memoria-adaptativa.md).

## Resultados (v0.1)

<!-- RESULTS:BEGIN -->
Todos os números abaixo vêm do [relatório de experimentos](../experiments/results/REPORT.md).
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

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/fig-anytime-dark.svg"><img alt="Fração das tarefas inéditas resolvidas corretamente com até N candidatos. Com um milhão de candidatos: Atlas Genesis 92,5 %, baseline e só memória 87,5 %." src="assets/fig-anytime-light.svg"></picture>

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

**O que não se confirmou** (detalhado no relatório e no [whitepaper](whitepaper.md#6-results))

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
contrariada. Veja [research/hypotheses.md](../research/hypotheses.md).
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
| Universal Cognitive Substrate (UCS) | grafo em SQLite com conceitos; fatos com procedência, confiança, status epistêmico e validade temporal; episódios; biblioteca versionada; auditoria encadeada | [`substrate/`](../atlas_genesis/substrate), [`memory/`](../atlas_genesis/memory) |
| Atlas Cognitive Representation (ACR) | tipos polimórficos, termos combinatórios tipados, conceitos endereçados por conteúdo, sintaxe de *s-expressions* | [`representation/`](../atlas_genesis/representation) |
| Elastic Cognitive Engine (ECE) | lembrar → reutilizar → busca retomável em camadas, sob limites de CPU e de candidatos | [`reasoning/`](../atlas_genesis/reasoning) |
| Adaptive Cognitive Compilation (ACC) | antiunificação, ranqueamento por MDL, inferência de assinaturas polimórficas | [`compiler/`](../atlas_genesis/compiler) |
| Evolução controlada | portão em *sandbox*, autorização por nível de risco, *rollback*, alvos protegidos | [`evolution/`](../atlas_genesis/evolution), [`security/`](../atlas_genesis/security) |
| Metacognição | confiança calibrada *online*, Brier/ECE, estatísticas de estratégia, perguntas de desambiguação | [`metacognition/`](../atlas_genesis/metacognition) |
| Modelo de mundo | ações induzidas como programas; previsão, planejamento e contrafactuais (mundos de brinquedo) | [`world_model/`](../atlas_genesis/world_model) |
| Linguagem | linguagem controlada de exemplos na entrada; descrições em inglês dos programas na saída | [`language/`](../atlas_genesis/language) |
| Cognitive Efficiency Index (CEI) | perfil qualidade × esforço × recursos, com contabilidade do custo total | [`validation/`](../atlas_genesis/validation) |

## Fase 0 da v5.0 — validação científica (experimental)

A proposta v5.0 pede uma Fase 0 antes de construir qualquer coisa. A proposta
foi conferida com este código ([reconciliação](../research/v5-phase0/reconciliation.md), em inglês).
Foram pré-registradas oito hipóteses novas e construídos três protótipos
pequenos, sem modelo de linguagem, sem GPU e sem API externa:

- uma **representação cognitiva intermediária** com dedução em quatro valores:
  as respostas são explicáveis, as contradições ficam locais e os fatos são
  bitemporais;
- um **compilador controlado** de português e inglês que se abstém em vez de
  chutar;
- **formação de conceitos**: predicados sintetizados a partir de poucos
  exemplos, que viram habilidades pelo portão de evolução.

Desde a versão 0.4, a conversa inclui dedução controlada pelo prefixo `lógica:`. A formação de conceitos segue experimental. Primeiros resultados
([relatório](../experiments/phase0-v5/REPORT.md), em inglês):

| Medido | Resultado |
|---|---|
| Conceitos a partir de 4 + 4 exemplos (17 conceitos × 3 sementes) | acurácia 0,921, contra 0,553 de um protótipo de hipervetores e 0,592 do vizinho mais próximo |
| Compilador controlado, 87 frases | 0 leituras erradas; 20 de 20 frases fora do escopo recusadas; só 3 de 19 paráfrases lidas |
| Dedução sobre 10.000 fatos | fechamento em 0,48 CPU-s; consulta p95 0,004 ms; contradições mudaram 0 respostas sem relação |
| Recursos | 25 MB em repouso, pico de 132 MB, despacho de habilidade p95 0,68 ms |
| Premissa da v4.0 "um erro de digitação mantém > 82 % de similaridade" | **não confirmada**: 0,67–0,78 |
| Um conceito validado vira habilidade (≥ 80 % das tarefas novas) | **não confirmada**: 98 %, 65 % e 98 % |

Índice das dez entregas, decisões e roadmap:
[research/v5-phase0/README.md](../research/v5-phase0/README.md). As decisões estão
*propostas*: ADRs [0014](adr/0014-v5-programme-amendment.md)–[0016](adr/0016-concepts-as-synthesized-predicates.md).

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

## Limitações

A v0.1 trabalha com domínios sintéticos pequenos, projetados pela mesma equipe
que projetou o aprendiz; ainda não foi avaliada no ARC-AGI nem em outro benchmark
externo, nem comparada com modelos de linguagem, agentes ou sistemas RAG. Os
programas são pequenos (no máximo cerca de uma dúzia de nós), a implementação é
Python interpretado e o portão de evolução é caro. O
[whitepaper](whitepaper.md#8-limitations-and-threats-to-validity) e o
[relatório](../experiments/results/REPORT.md) listam os resultados negativos.
