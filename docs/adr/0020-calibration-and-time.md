# ADR 0020 · Calibração por domínio e evidência temporal

Proposed · 2026-12-16 · Branch de evolução

## Contexto

A confiança geral apresentou erro esperado de calibração de 0,3086 em 48 sequências. Um único valor global misturaria programas verificados e hipóteses recuperadas sem busca. No acompanhamento, editar o limite depois de um alerta poderia ainda alterar a interpretação histórica do atraso.

## Decisão

Guardar a população de calibração junto da análise do episódio. Treinar um vetor separado para sequências inteiras, com busca de alternativas, e só adotá-lo se melhorar Brier e erro esperado de calibração na seleção. Preservar os pesos gerais e o caminho anterior dos episódios legados. Atualizar uma única população por avaliação efetiva.

No registro de um alerta, conservar o instante calculado para o limite e o instante da coleta válida que mostrou o atraso. Um horário digitado fica identificado como relato. O Atlas só descarta a hipótese de uma mudança ter iniciado o atraso quando ela é posterior ao limite e sob a condição de o horário estar correto. Empate no mesmo minuto é inconclusivo. Uma revisão diferente exige nova consulta.

## Alternativas

Alterar todos os pesos afetaria domínios sem medição. Recalcular o limite pela configuração atual reescreveria a cronologia. Usar nomes de exibição como identidade dos dispositivos permitiria falsas recuperações após troca do inventário.

## Consequências

A conferência de identidade custa espaço proporcional à frota de cada meta em aberto. Uma troca legítima exige revisão e, se necessário, nova meta. A confiança tem validade limitada à distribuição avaliada. Nem a precedência temporal nem uma pontuação bastam para confirmar uma causa ou autorizar uma operação.

## Reavaliar quando

Repetir com novos geradores, entradas de outras distribuições e grupos com entrada e saída de equipamentos. Comparar a calibração e o custo em históricos longos antes de ampliar o uso.

[Resultados reproduzíveis](../../experiments/continuity-review/REPORT.md) · [Testes](../../tests/test_continuity_review.py)
