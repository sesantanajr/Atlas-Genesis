# Pesquisa na internet · Web research

[Início](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR) · [Guia em português](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/memoria-adaptativa.md) · [English reference](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/research.md) · [Offline library](https://github.com/sesantanajr/Atlas-Genesis/wiki/Offline-Library)

## Escolha onde pesquisar

- **Sem internet.** Envie `offline: fotossíntese` ou use a [Biblioteca](https://github.com/sesantanajr/Atlas-Genesis/wiki/Biblioteca-pt-BR). Selecione **Conhecimento → Internet → Desligada** para bloquear pesquisas online. Abrir um link de origem no navegador é uma ação externa.
- **Uma pesquisa pública.** Envie `pesquise o que é SQLite`. O modo padrão pede autorização. Revise a consulta antes de enviá-la. Buscadores recebem a consulta e os sites acessados recebem as requisições. Não inclua dados privados.
- **Correção.** Confira as fontes da resposta. Use **Ajudou** ou **Está errado**. Você pode corrigir uma etapa de uma sequência. A correção vale para a mesma sequência identificada pelo conteúdo.

## O que o Atlas conserva

Cada pesquisa nova usa um índice SQLite temporário em RAM. O índice é fechado ao fim da tarefa. A janela pode exibir a resposta e o servidor mantém resultados recentes em memória. Ao reabrir uma conversa, as lições voltam como referências às fontes. Perguntas, avaliações, erros, correções e auditoria podem permanecer no computador. Artigos armazenados pela versão 0.3 são preservados na atualização.

Uma segunda consulta em 90 dias, um interesse correspondente ou uma avaliação ajudam a selecionar os caminhos úteis. O Atlas mantém até 512 rotas. O peso positivo ou negativo perde metade da força em 30 dias. Até 1.024 relações de suporte, requisito e mudança de nome podem ficar por 30 dias, com filtro de afinidade, relevância e fonte. Há limites no reconhecimento de frases e contradições.

Use `o que você sabe sobre SQLite?` para consultar as relações ou `esqueça tudo sobre SQLite` para remover rotas e relações do tema. O histórico e as notas pessoais são independentes.

## Revisão opcional

Em **Conhecimento → Internet → Permitir**, ative **Revisar fontes durante a ociosidade**. O Atlas precisa estar aberto. A cada 90 segundos, ele verifica se há trabalho elegível. Aguarda um minuto sem tarefas interativas e reserva no máximo uma rota a cada 15 minutos. Considera uso, idade e afinidade de rotas HTTPS recorrentes em domínios de referência.

Se a impressão digital dos primeiros 64 KiB da página mudar, o Atlas neutraliza o peso e invalida relações dessa fonte. Mudanças posteriores ao trecho podem passar despercebidas. Falhas temporárias adiam a próxima tentativa. A revisão não instala atualizações do aplicativo nem da coleção offline.

## English

Use **Knowledge → Internet → Off** for local use. `offline: fotossíntese` searches the Portuguese reference collection. With the default permission setting, review each public query before sending it. Check the sources and rate or correct the result. Queries, feedback, route scores and selected relations can persist in personal SQLite storage. New article bodies are indexed in working memory. Existing documents saved by 0.3 remain on disk.

A repeat query within 90 days, an interest or a rating can make a topic relevant. Positive and negative route weights halve every 30 days. With continuing internet permission and a separate opt-in, the running app checks one eligible route at most every 15 minutes while idle. A changed 64 KiB prefix invalidates related claims and resets the route score. Web research may fail or find inconsistent sources. The [offline edition](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App) changes separately.
