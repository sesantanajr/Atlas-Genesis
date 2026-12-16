# ADR 0019 · Retração incremental na CIR

Proposed · 2026-12-16 · Experimento local

**Motivação.** A retirada de uma premissa pode invalidar várias derivações, inclusive em ciclos com suporte alternativo.

**Decisão.** Em um fechamento completo, cacheado e sem dependências temporais, invalidar os predicados alcançáveis e refazer a dedução afetada. Preservar o caminho completo para casos fora da condição segura. Manter as quatro possibilidades de evidência da CIR.

**Alternativa.** Apagar apenas os descendentes de uma prova perderia apoios independentes. Recalcular tudo continua sendo o oráculo.

**Custo e risco.** Há trabalho adicional para percorrer dependências e reconstruir índices. Um grafo muito conectado pode exigir quase todo o recálculo. Não foi demonstrado ganho de latência.

**Teste.** O [teste diferencial](../../tests/test_temporal_update.py) compara conjuntos de literais em 160 operações com semente 741 e depois remove regras. A igualdade não prova equivalência para todos os programas.

**Reversão.** Invalidar o cache completo após cada retração. Não há mudança de esquema nesta decisão.
