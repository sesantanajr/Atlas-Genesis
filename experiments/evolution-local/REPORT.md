# Evolução local · registro de avaliação

Base limpa `37d1e61e9dfefcaa07e764e2a73e1112f0c9c67f`, versão 0.7.4, branch `evolution/local-continuity`. Execução em Windows 11 x64 com bancos sintéticos. Os programas de teste não consultam a memória pessoal nem o tenant do operador. As métricas abaixo medem conjuntos controlados e não avaliam inteligência geral.

## Antes e depois

| Verificação | Referência | Branch local |
|---|---|---|
| Unittest | 272 passaram, 1 ignorado, 0 falhas | 312 passaram, 1 ignorado, 0 falhas. [Registro](../../docs/evolution-progress.md) |
| Autoteste desktop | 19/19 | 19/19 |
| Service worker | 4/4 | 4/4 |
| Versão do Lab | 0.7.4 | 0.7.4 |
| Repetição de exemplos | `reverse` 0,3243 → 0,9478 | `reverse` 0,3243 → 0,3243 |
| Mesmos exemplos após “errado” | `reverse` 0,9424 | `sort` 0,3632, ainda sem confirmação |
| Uma confirmação e cópia sem avaliação | 1 → 0 após consolidar | 1 → 1 após duas consolidações e reabertura |
| Segundo gabarito oculto 5 → 42 | Acerto indevido herdado | Falha igual à avaliação com cache vazio |
| Mesmo feedback aplicado duas vezes | Atualiza o calibrador duas vezes | Uma atualização |
| H15, construções previstas | 47/47 | 47/47 |
| H15, paráfrases que exigem leitura | 3/19 | 10/19 |
| H15, recusa prevista dentro das paráfrases | 1/1 | 1/1 |
| H15, recusas fora do escopo | 20/20 | 20/20 |

A comparação externa da Wiki requer um segundo checkout indicado por `ATLAS_WIKI_DIR` e foi ignorada. O checkout não continha `verificar_atlas.py`. Os primeiros quatro testes adicionais falharam na base, com 13 falhas contando os subtestes. Os cenários de evidência passaram nos perfis `test`, `tiny-2gb`, `medium-8gb` e `reference-12gb`. Os testes separados cobrem abertura em arquivo, versão de hipótese, revisão de correção, isolamento de contexto, migração legada abortada e nova tentativa. Houve uma regressão intermediária de redação de uma resposta em inglês, corrigida mantendo o teste.

Na sequência do [guia](../../docs/guia-evolucao.md), o motor escolheu `[2, -3, -3, 0]` como pergunta e encontrou três saídas concorrentes. A repetição preservou as alternativas. Depois da refutação o programa alternativo ainda tinha concorrente. Os números são `details.confidence`, uma estimativa de generalização com erro medido. `intent.confidence` sinaliza o roteamento. Nenhum desses valores atesta a execução de uma ação.

## Linguagem, continuidade e custo

[Resultados do perfil menor](tiny.json) · [Resultados de referência](reference.json) · [Gerador e critérios](../../benchmarks/evolution_local.py)

Host Windows 11 AMD64, CPython 3.12.14, SQLite 3.53.1, Node 26.1.0, Chrome 159.0.8154.59. O processo encontrou 20 processadores lógicos. O runtime do host informou cerca de 23,7 GiB disponíveis. No teste com `--windows-limits` a afinidade e o teto de memória privada comprometida do processo foram aplicados e consultados pela API de Jobs do Windows. A medição não reproduz uma VM com CPUs exclusivas, disco ou carga de produção.

| Métrica | tiny-2gb | reference-12gb |
|---|---:|---:|
| CPUs lógicas permitidas / limite de compromisso privado | 1 / 2 GiB | 6 / 12 GiB |
| Completo / interpretação errada / esclarecimento / recusa | 200 / 0 / 0 / 0 | 200 / 0 / 0 / 0 |
| Acompanhamento com estado e eventos esperados | 30/30 | 30/30 |
| Alertas falsos / eventos de alerta ou recuperação ausentes | 0 / 0 | 0 / 0 |
| Ações solicitadas / exposições no projeto de controle | 0 / 0 | 0 / 0 |
| Metas idênticas após reabrir / auditoria íntegra | 20/20 · sim | 20/20 · sim |
| Mediana / p95 por turno | 6,74 / 48,39 ms | 6,46 / 47,85 ms |
| SELECT ou WITH por turno | 12,81 | 12,81 |
| CPU de todo o processo medido | 2,78 s | 2,83 s |
| Pico de memória residente | 46,46 MiB | 46,31 MiB |
| Arquivo SQLite após fechar | 446.464 bytes | 446.464 bytes |
| Acertos em sondas ocultas / Brier / ECE | 32/48 · 0,2972 · 0,3086 | 32/48 · 0,2972 · 0,3086 |

Amostra de linguagem sintética com 20 séries, 10 turnos por série, 200 textos distintos. Varia entidades, verbos, horários, quantificadores e durações. Recria `Conversation` a cada turno e compara intenção e campo esperado. Para metas compara alvo, prazo, condição, estado e restrição. É um teste de regressão desenvolvido junto com o código. As frases são correlacionadas. O resultado não estima o desempenho em fala livre nem constitui avaliação cega. O H15 permanece separado e inalterado. Nove paráfrases que exigiam leitura ainda provocaram abstenção e não houve leitura incorreta no H15.

A primeira passagem nos 200 pedidos resultou em 160 completos, 20 divergências e 20 recusas. O verificador esperava indevidamente um sublinhado em identificadores com hífen. Corrigimos o verificador para preservar o hífen. A construção passiva faltava na gramática. A nova regra preserva papéis e polaridade, e o gabarito verifica a ordem exata dos argumentos. Há testes adicionais de equivalência ativa e passiva em dois idiomas.

A matriz de acompanhamento cruza três limites com dez caminhos. Inclui ambiguidade, fonte ausente, negação de acesso, atraso, igualdade no limiar, cancelamento, recuperação, conflito, amostra velha e tentativas esgotadas. Os contadores comparam a trilha de eventos com o oráculo, inspecionam a lista de ações e consultam metas, eventos e avisos de outro projeto. A ausência de vazamento observada vale para essas consultas. Não é um teste de invasão nem uma medição de entrega de push. O teste de retenção compara 20 registros de metas já canceladas. O fluxo HTTP testa separadamente uma meta ativa após reinício.

Latências e leituras cobrem os 200 turnos do núcleo e incluem a construção de uma conversa. Não incluem o navegador, a internet ou o OCR. O tempo de CPU e o pico são do processo que roda a bateria sintética, com calibração, acompanhamento e H15. Uma execução por perfil, sem controle de carga concorrente. A calibração usou 48 problemas de ordenar ou inverter, semente 913, cada um com uma sonda oculta. O erro é alto e desaconselha uma certeza numérica na conversa. Não há série comparável de custo anterior nem medida de energia ou retenção por anos.

## Investigação e transferência

[Comparação por limiar](transfer.json) · [Triagem em dois passos](diagnosis.json) · [Implementação da triagem](../../benchmarks/diagnosis_local.py)

| Experimento e método | Backup | Relatório | Tempo total com aprendizado |
|---|---:|---:|---:|
| Limiar fixo | 60/60 | 60/60 | 0,0032 s |
| Vizinho mais próximo | 30/60 | 21/60 | 0,0032 s |
| Limiar aprendido | 60/60 | 60/60 | 0,1445 s |
| Triagem fixa | 60/60 | 60/60 | 0,0057 s |
| Triagem por vizinho | 19/60 | 25/60 | 0,0079 s |
| Triagem com procedimentos aprendidos | 60/60 | 60/60 | 0,9141 s |

O primeiro ensaio usa 12 exemplos de sincronização e compara tempo decorrido ao prazo. Semente 1853, até 2 segundos por método. O WorldModel testou 13.600 candidatos e encontrou `(lt (last x0) (head x0))`. Restaram dois comportamentos nas sondas. A igualdade no limiar não dispara o alerta.

No segundo ensaio, semente 2071, somam-se 16 exemplos da proporção de pares atrasados. O segundo programa compara o dobro da contagem com o tamanho da amostra. Os dois procedimentos exigiram 70.528 candidatos e 0,875 s de CPU na aprendizagem. Os três métodos usam o mesmo simulador, dependências explícitas, teto de quatro unidades por caso e limite de cinco segundos por método. Se uma observação faltar, o simulador reordena as opções de custo permitido, busca uma alternativa quando aplicável e para se faltar evidência. Os métodos fixo e aprendido gastaram 242 unidades de verificação cada, com 24 consultas alternativas e 18 abstenções corretas. O vizinho usou 290 unidades. Nomes, identificadores e datas não são apresentados ao aprendiz. Os intervalos e tamanhos de coorte da avaliação são distintos dos de treino.

O experimento transfere dois predicados entre domínios em uma estrutura fornecida pelo programador. Não aprende a decomposição completa da tarefa nem demonstra causalidade. As regras fixas tiveram o mesmo acerto com custo menor. No teste auxiliar de recuperação, o HDC e os trigramas acertaram 5/8 cada. O léxico manual acertou 7/8 e contém equivalências escolhidas para o vocabulário. A amostra é pequena. Não se demonstrou vantagem do HDC. O teste de retração na CIR compara 160 operações aleatórias, semente 741, e a retirada das regras com recálculo integral.

## Execução na raiz do repositório

```sh
python -W error::ResourceWarning -m unittest discover -s tests -v
python -m atlas_desktop --selftest
python -m atlas_lab --version
node --test tests/test_service_worker.js
git diff --check
python -m benchmarks.evolution_local --profile tiny-2gb --windows-limits
python -m benchmarks.evolution_local --profile reference-12gb --windows-limits
python -m benchmarks.transfer_local
python -m benchmarks.diagnosis_local
```

Em outros sistemas omita `--windows-limits` e registre os limites reais. Os executáveis imprimem os resultados. Redirecione para arquivos novos se quiser preservar esta coleta. Os dois experimentos de transferência usam o perfil `test`. A referência anterior está nos testes da revisão original. A comparação H15 usa `benchmarks/data/phase0_v5_sentences.json`.

Para o teste visual opcional, disponibilize Playwright para Node, um Chromium compatível ou `CHROME_PATH` e o extra `companion` com cryptography. Execute `node docs/tools/monitor-ui.cjs screenshots --companion`. Sem a opção final, a jornada do Lab dispensa criptografia. O teste bloqueia tráfego externo, abre perfis isolados e usa portas livres. A PWA é testada em separado pelo teste do service worker.

[Desktop 1366 × 840](01-desktop.png) · [Celular emulado 390 × 844](02-mobile.png) · [Encerramento no Lab](03-summary.png) · [Gateway em origem simulada](04-companion.png)

O Chrome exercitou a criação pelo chat e pelo painel, pausa, retomada, cancelamento, consulta de uma prova antiga e revisão do ditado simulado. O segundo percurso passou pelo pareamento, cookie protegido, consulta, hipótese, recuperação, encerramento e saída do cliente restrito. O teste da origem privada usa uma ponte WSGI em memória e não depende de rede externa. Sem teste de microfone, Tailscale, telefone físico, Intune, VPS, entrega externa, MSI ou reconhecimento óptico real.
