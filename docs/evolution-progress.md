# Evolução local do Atlas

Base limpa `main`, `37d1e61e9dfefcaa07e764e2a73e1112f0c9c67f`, 0.7.4. Branch local `evolution/local-continuity`. Alterações sem publicação ou mudança de versão. Bases temporárias e dados sintéticos. [Guia](guia-evolucao.md) · [Métricas e reprodução](../experiments/evolution-local/REPORT.md) · [Privacidade e reversão](privacidade-evolucao.md)

## Verificação em 16/12/2026

Windows 11 x64, Python 3.12.14, SQLite 3.53.1, Node 26.1.0. Na origem passaram 272 de 273 testes. Na verificação desta branch passaram 312 de 313 em 24,36 s. Nenhuma falha em ambas. A comparação com a Wiki externa foi ignorada por falta de `ATLAS_WIKI_DIR`. Autoteste desktop 19/19, service worker 4/4, `atlas_lab --version` 0.7.4 e `git diff --check` limpo. Chrome 159 em perfis descartáveis, desktop e visão móvel. Inicialização e saída do simulador verificadas também com Python 3.14. Não foi encontrado `verificar_atlas.py`.

| Etapa | Evidência local | Limite e próxima tarefa |
|---|---|---|
| A · Aprendizagem | Quatro testes novos produziram 13 falhas na referência. Após a correção, a repetição mantém 0,3243. A rejeição de `reverse` leva a `sort` ainda provisório. Avaliação, deduplicação, revisão e rollback da migração passaram. | IDs e avaliações preservados ocupam espaço. Medir crescimento em um histórico longo e recalibrar com desfechos independentes. |
| B · Contexto | Pedido CIR tipado, foco, provas por ID, consentimento por conversa e pesquisa tardia. H15 manteve 47/47 e 20/20. Leituras de paráfrases subiram de 3 para 10/19, além da recusa correta. 200/200 pedidos sintéticos nas duas configurações. | Nove abstenções. Curar uma amostra independente de linguagem espontânea e testar ambiguidades de atributos e horários. |
| C · Continuidade | Acompanhamento durável, eventos, painel, preferências e revisão de inglês. 30/30 cenários, zero ação, exposição ou alerta perdido nas verificações. Dois clientes com falha, recuperação única e encerramento. | O administrador do projeto ainda vê o conjunto do banco. Próximo passo técnico é separar índices de temas, Biblioteca e exportações por permissão antes de permitir colaboração entre usuários. |
| D · Acesso e voz | Cliente restrito em Chrome, pareamento, revogação, CSRF, sessão expirada, escopo recusado, restauração criptografada e ditado fictício revisável. | Origem HTTPS simulada por ponte WSGI. Falta validação independente de identidade, Tailscale, dispositivo e microfone reais. |
| E · Adaptadores | Testes locais de Graph, calendário, GitHub, publicação Windows e arquivo selecionado. Os transportes e o OCR de imagem foram injetados. | Sem tenant, cadastro de dispositivos, coletor hospedado, OCR real ou serviço de entrega externa. Validar o contrato em laboratório organizacional autorizado. |
| F · Pesquisa | Retração diferencial na CIR, ranking de verificações, planejamento simulado com limite e dois experimentos de transferência. Na triagem, regra explícita e programa aprendido acertaram 120/120, contra 44/120 no vizinho. | A regra fixa custou menos. Falta aprender a decomposição, validar transferência sem a mesma estrutura de entrada e avaliar hipóteses com intervenções. |

**Retomada.** Reexecute os comandos do relatório e confira a branch. O primeiro déficit quantitativo na aprendizagem é a calibração, ECE 0,3086 em 48 sondas. Preserve essas sondas para avaliação e monte treino e validação separados antes de mudar pesos. Mantenha o cliente privado e os conectores externos desligados por padrão.
