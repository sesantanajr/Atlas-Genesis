# Atlas Genesis · revisão de continuidade

Em 16/12/2026 comparamos a [primeira entrega](../evolution-local/REPORT.md), commit `6e7f9c0`, com esta revisão da branch `evolution/local-continuity`. A origem é `37d1e61`, versão 0.7.4. O histórico de experimentos foi preservado. Toda a avaliação usa dados sintéticos, sem acesso ao banco do operador, credenciais reais ou serviços de produção.

## Resultado principal

O Atlas distingue melhor perguntas, instruções e evidências contraditórias. O novo modelo de confiança aproximou as estimativas dos resultados conhecidos sem alterar a ordem dos programas. A busca continua limitada pelo orçamento. Não houve aumento de acerto nas sequências testadas.

| Verificação | Origem 0.7.4 | Primeira entrega | Revisão |
|---|---:|---:|---:|
| Testes Python aprovados, 1 opcional ignorado em cada execução | 272 | 312 | 335 |
| Autoteste desktop | 19/19 | 19/19 | 19/19 |
| Service worker | 4/4 | 4/4 | 4/4 |
| H15, construções previstas | 47/47 | 47/47 | 47/47 |
| H15, paráfrases que exigem interpretação | 3/19 | 10/19 | 19/19 |
| H15, recusa prevista entre as paráfrases | 1/1 | 1/1 | 1/1 |
| H15, recusas fora do escopo | 20/20 | 20/20 | 20/20 |
| Pedidos PT-BR completos | sem medição comparável | 200/200 | 200/200 |
| Acompanhamentos corretos | sem medição comparável | 30/30 | 30/30 |
| Acertos nas 48 sondas originais | sem medição comparável | 32 | 32 |
| Brier nas 48 sondas | — | 0,2972 | 0,2083 |
| Erro esperado de calibração nas 48 sondas | — | 0,3086 | 0,1658 |

As sentenças H15 foram examinadas no desenvolvimento. Os 200 pedidos distintos derivam de dez operações e vinte grupos. Os 30 cenários combinam dez trajetórias com três limites. Nenhum desses resultados é validação cega de linguagem espontânea ou de um ambiente real.

Os primeiros 11 testes de revisão revelaram oito falhas e um erro antes das correções. A revisão final acrescenta 23 testes sobre o commit anterior. Uma versão intermediária interpretou a ordem de retomar seguida por uma pergunta como simples consulta, falhando em 20 dos 200 pedidos. A correção separa o imperativo da pergunta, preserva as restrições de acesso e mantém o gabarito original. O teste de resolução de módulos também detectou um caminho absoluto no cliente restrito. O módulo compartilhado agora usa caminho relativo.

## Confiança, aprendizagem e transferência

[Dados da calibração](confidence.json) · [Gerador e ajuste](../../benchmarks/confidence_review.py) · [Decisão](../../docs/adr/0020-calibration-and-time.md)

Foram geradas 720 tarefas sobre doze transformações de sequências de inteiros, com 1 a 4 exemplos visíveis e 3 verificações adicionais por tarefa. As faixas de inteiros das partições são disjuntas. Um caso duplicado foi removido do treino e outro do teste. Nenhuma tarefa ficou sem programa candidato. A seleção exigiu redução das duas métricas antes da abertura do teste. Usamos erro esperado de calibração com dez intervalos e Brier, ambos menores quando melhores.

| Partição e semente | Acertos antes e depois | Brier antes → depois | Erro esperado antes → depois |
|---|---:|---:|---:|
| Treino · 18371 | 236/359 | 0,3213 → 0,2148 | 0,3382 → 0,0706 |
| Seleção · 29411 | 78/120 | 0,3053 → 0,2106 | 0,3191 → 0,0388 |
| Teste separado · 33889 | 157/239 | 0,3271 → 0,2190 | 0,3396 → 0,0688 |

O ajuste e a avaliação offline custaram 8,20 s de CPU no perfil `test`. A execução normal carrega os coeficientes já ajustados. A distribuição e o gerador são comuns às partições. Os dados não demonstram transferência para outros tipos, fontes ou domínios. O vetor específico só se aplica à população indicada em [metacognição](../../docs/metacognition.md). Uma decisão de feedback atualiza apenas a população guardada no episódio.

Na sequência do [guia](../../docs/guia-evolucao.md), `reverse` recebeu 0,5819 antes e depois de pular a pergunta e repetir os exemplos. Na origem a repetição subia de 0,3243 para 0,9478. A rejeição agora levou a `sort` com 0,5549 e alternativas ainda em aberto. A pontuação representa uma previsão estatística, sem confirmação do operador.

Na [transferência simples](transfer.json), regra fixa, vizinho mais próximo e procedimento induzido obtiveram 120, 51 e 120 acertos em 120, respectivamente. Na [triagem em duas etapas](diagnosis.json), os resultados foram 120, 44 e 120, em 0,006, 0,009 e 0,914 s de tempo total incluindo aprendizado. O procedimento reconheceu 18 casos sem informação suficiente e não afirmou um diagnóstico neles. A regra fixa foi mais econômica. O teste usa representações compatíveis, decomposição fornecida e rótulos sintéticos. Na recuperação textual com oito casos, HDC e trigramas acertaram cinco, o léxico sete. A amostra não sustenta uma escolha geral de arquitetura.

## Medição de recursos

[Perfil pequeno](tiny.json) · [Perfil de referência](reference.json) · [Primeira medição](../evolution-local/REPORT.md)

Windows 11 x64, CPython 3.12.14, SQLite 3.53.1, Node 26.1.0 e Chrome 159.0.8154.59. Semente 913. Afinidade e teto de memória privada comprometida consultados pelo processo em Windows Jobs. Uma execução por perfil em um host de 20 processadores lógicos. Nenhuma medição energética. Os tempos por pedido abrangem o núcleo e SQLite, sem renderização nem rede. O pico de memória e a CPU incluem toda a bateria `evolution_local`. O custo do ajuste offline foi medido à parte.

| Métrica | 1 CPU, 2 GiB antes → depois | 6 CPUs, 12 GiB antes → depois |
|---|---:|---:|
| Mediana em ms | 6,74 → 3,64 | 6,46 → 3,52 |
| p95 em ms | 48,39 → 47,40 | 47,85 → 44,90 |
| Consultas de leitura por turno | 12,81 → 12,01 | 12,81 → 12,01 |
| CPU em segundos | 2,78 → 2,33 | 2,83 → 2,36 |
| Pico do processo em MiB | 46,46 → 47,04 | 46,31 → 46,75 |
| SQLite fechado em KiB | 436 → 448 | 436 → 448 |
| Objetivos preservados após reabrir | 20/20 → 20/20 | 20/20 → 20/20 |

Nas duas configurações, 200 pedidos completos, 0 interpretações erradas, 0 esclarecimentos e 0 recusas nessa bateria. Os cenários separados incluem recusas e esclarecimentos obrigatórios. Em 30 casos por perfil houve 0 falsos alertas, 0 eventos esperados de alerta ou recuperação ausentes, 0 ações solicitadas e 0 exposições ao projeto de controle. Auditoria íntegra após reabertura. A base cresceu 12 KiB. O histórico continua limitado a 300 mensagens. O tamanho da referência de sincronização varia com os equipamentos por meta. Falta medir bancos de vários anos e concorrência real.

## Interface verificada

[Início](00-start.png) · [Desktop](01-desktop.png) · [Janela móvel](02-mobile.png) · [Filtros e encerramento](03-summary.png) · [Cliente restrito](04-companion.png) · [Tema escuro](05-dark.png) · [Inglês](06-english.png) · [Cronologia](07-investigation.png)

O Chrome percorreu caminhos reais do Lab em 1366 × 840, 1216 × 800 e 390 × 844. Exercitou seleção de grupo por texto e botão, mudança de assunto, reinício, falha de leitura, alerta, comparação de horários, recuperação, encerramento, criação, pausa, retomada, cancelamento, busca, prova antiga e revisão de transcrição. O áudio foi simulado. O cliente restrito usou uma ponte WSGI com origem simulada e perfil isolado. A fonte de inventário e o relógio são fictícios. Permanecem sem validação em telefone físico, microfone, Tailscale, Intune, OCR real ou VPS.

## Reprodução

Na raiz do checkout, com o extra opcional `companion` para o teste do cliente restrito e Playwright para Node com Chromium disponível ou `CHROME_PATH`, execute os comandos abaixo. Em outros sistemas omita `--windows-limits` e documente o isolamento usado. Use um diretório novo para as capturas.

```sh
python -W error::ResourceWarning -m unittest discover -s tests -v
python -m atlas_desktop --selftest
python -m atlas_lab --version
node --test tests/test_service_worker.js
python -m benchmarks.confidence_review --fit
python -m benchmarks.confidence_review
python -m benchmarks.evolution_local --windows-limits --profile tiny-2gb
python -m benchmarks.evolution_local --windows-limits --profile reference-12gb
python -m benchmarks.transfer_local
python -m benchmarks.diagnosis_local
node docs/tools/monitor-ui.cjs screenshots --companion
git diff --check
```

O teste de publicação da Wiki é opcional e ficou fora da suíte padrão. A comparação separada com o checkout público `46cdcf1`, referente à versão 0.6.0, encontrou 13 páginas divergentes de 35 já na origem e 15 na branch. As fontes atualizadas ficam em `wiki/`. A Wiki pública permanece independente. O repositório não contém `verificar_atlas.py`. Para implantação, consulte [limites e reversão](../../docs/privacidade-evolucao.md). O experimento não gera versão ou instalador.
