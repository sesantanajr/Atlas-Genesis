# ADR 0017 · Evidência, intenção e compromissos duráveis

Proposed · 2026-12-16 · Implementado na branch local

**Motivação.** Cópias de um episódio apagavam correções e a troca de conversa perdia o vínculo entre pedido, prova e tarefa. Uma avaliação podia herdar o resultado de outro gabarito.

**Decisão.** Preservar IDs de episódios. Agregar feedback por contexto, domínio, assinatura visível, programa e versão. Manter uma decisão por evento, com auditoria e calibração na mesma transação. Reconstituir hipóteses concorrentes ao recordar. Usar uma identidade própria de avaliação com entradas ocultas, biblioteca e configuração. Passar somente os exemplos visíveis à busca. Interpretar o pedido antes de consultar recursos. Gravar metas e eventos por projeto, fora da transcrição, no mesmo SQLite e no escritor do Lab.

**Alternativa.** Apagar todas as cópias menos a última e reconstruir o trabalho pela conversa. Isso perderia origem, referências antigas e o estado após uma limpeza.

**Custo e risco.** O histórico e os índices crescem. A migração antiga não tem a ordem exata das avaliações, portanto conflitos ficam refutados até revisão. O processo local administra todas as conversas do projeto.

**Teste.** [Regressões e falha durante migração](../../tests/test_evolution_evidence.py), [foco](../../tests/test_dialogue_continuity.py) e [reinício, escopo e concorrência](../../tests/test_commitments.py).

**Reversão.** Encerrar o escritor e reabrir o backup anterior com a revisão anterior. A biblioteca de procedimentos também permite rollback próprio. [Procedimento](../privacidade-evolucao.md).
