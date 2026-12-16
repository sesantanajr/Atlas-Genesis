# Atlas Genesis em laboratório

A demonstração usa o Lab, o trabalhador cognitivo e o SQLite do projeto. O inventário, o relógio e as pessoas são fictícios. O adaptador de ações do sistema recusa operações e a pesquisa começa desligada. A partir da 0.8.0, a demonstração também está disponível no Windows em `%ProgramFiles%\Atlas Genesis\Iniciar-Atlas-Demo.cmd`.

## Comece em um banco descartável

Na raiz do checkout, com Python 3.9 ou superior, execute o comando abaixo. No Windows, abra `Iniciar-Atlas-Demo.cmd` na raiz do repositório. A cópia instalada usa o Python do próprio Atlas. A cópia do repositório procura o Python no ambiente virtual do projeto, no inicializador do Windows ou no PATH.

```sh
python -m examples.monitor_lab --port 0
```

Abra o endereço `http://127.0.0.1:…/` impresso no terminal e entre em **Conversa**. O sistema escolhe uma porta livre. Mantenha o terminal aberto. Com o comando sem `--port 0` a porta padrão é 18765. Use dois perfis ou navegadores na mesma máquina para separar os clientes. Um telefone físico não alcança o loopback do PC.

### Do pedido ao encerramento

Cada linha de diálogo abaixo corresponde a **uma mensagem**. Os comandos de relógio vão no terminal.

| Local | Ação | Resultado para conferir |
|---|---|---|
| PC | Atlas, acompanhe o piloto até as 16h. Avise se algum computador passar duas horas sem sincronizar. Não altere nada | Aparecem dois grupos. O objetivo aguarda uma escolha. |
| PC | Os 24 notebooks com Windows 11 | A resposta traz o ID, Piloto móvel, 24 equipamentos, fonte simulada, limite de 2 h, 09/11/2026 às 16h em São Paulo e a restrição de leitura. |
| PC | Quanto é 2+2? | O resultado é 4. A meta permanece salva. |
| Terminal | Digite `restart` e pressione Enter. Depois pressione Enter duas vezes, uma por linha vazia. | O serviço reabre o mesmo banco. A coleta das 14h05 falha. Às 14h10 uma leitura válida observa atraso de 130 minutos no PC-01. |
| Segundo navegador | Abra a mesma URL e diga “Retome o piloto. O que mudou?” | A lacuna e a ultrapassagem aparecem separadas. |
| Segundo navegador | Foi a política nova, certo? | O Atlas informa que a causa continua em aberto e indica uma comparação entre grupos e redes. |
| Segundo navegador, opcional | Em **Horário da mudança**, escolha 09/11/2026 às 14h08 e clique em **Comparar horários**. Outra opção é enviar `Mudança em 2026-11-09 14:08`. | O limite foi atingido às 14h. Se o horário informado estiver correto, essa mudança não explica o atraso inicial. O relato não vira uma observação do conector. |
| Terminal | Pressione Enter uma vez. | Às 14h15 o monitor observa a sincronização das 14h14min30s. A tela mostra o horário em minutos. |
| Segundo navegador | Retome o piloto | Uma recuperação com fonte e horário aparece. A meta continua ativa. |
| Terminal | Pressione Enter duas vezes. | O primeiro avanço chega às 14h20. O último percorre os intervalos de cinco minutos até 16h. |
| Segundo navegador | Abra **Objetivos** no cabeçalho de Conversa. | 1 alerta, 1 recuperação e 1 coleta sem dados válidos. A última observação válida é das 15h55. Nenhuma alteração de configuração. |
| Terminal | Digite `quit` e pressione Enter. | O processo encerra e limpa o banco temporário. |

A faixa no topo da conversa mostra atividades, alertas e pendências. Abra **Objetivos** e filtre por nome, número ou estado. O painel mostra até 100 metas, com as abertas primeiro, e as últimas 50 mudanças de cada uma. As coletas válidas rotineiras continuam registradas. A conversa recupera as mudanças restantes em páginas de 50 por meta. Para consultar uma meta mais antiga, diga `Mostre a meta 17` com o número correspondente.

Use **Acompanhar grupo** na tela inicial, **Novo objetivo** no painel ou envie uma mensagem. Com uma meta ativa, experimente `Pause a meta 1`, `Edite a meta 1 até 18h`, `Retome a meta 1` e `Cancele a meta 1`. Ajuste o número conforme a tela. Um prazo que já passou exige data e horário, por exemplo `amanhã às 17h`. Em caso de edição concorrente, abra o painel de novo para obter a revisão atual.

Uma pergunta como `Cancele a meta 1?` pede esclarecimento. A instrução `Retome a meta 1. O que mudou?` retoma uma pausa no Lab e mostra os eventos. Para só consultar, use `Mostre a meta 1`. Uma edição mantém bloqueios e pausas. No cliente restrito, a consulta preserva o estado da meta.

O estado *ativo* comprova que a regra foi registrada com fonte habilitada e avaliação agendada. O campo *Última observação válida* comprova o que foi lido. Sem fonte, a meta fica bloqueada. Uma data imprecisa ou uma escolha em aberto exige esclarecimento. Sincronização recente por si só não prova conformidade.

[Início](../experiments/continuity-review/00-start.png) · [PC](../experiments/continuity-review/01-desktop.png) · [Janela móvel](../experiments/continuity-review/02-mobile.png) · [Resumo](../experiments/continuity-review/03-summary.png) · [Cliente restrito](../experiments/continuity-review/04-companion.png) · [Investigação](../experiments/continuity-review/07-investigation.png)

## Experimentos curtos

**Ambiguidade.** Em uma conversa nova, envie cada linha abaixo separadamente.

```text
[2,1] -> [1,2]; [4,3] -> [3,4]
pular
[2,1] -> [1,2]; [4,3] -> [3,4]
errado
[2,1] -> [1,2]; [4,3] -> [3,4]
```

A pergunta é escolhida a partir dos programas concorrentes. Pular encerra a pergunta imediata. Na repetição, a inversão continua incerta. Depois da rejeição, o Atlas tenta outra regra. Use os botões da resposta original para avaliar ou rever aquela hipótese. Uma mensagem “errado” depois de uma conta não corrige uma solução antiga.

**Fatos e provas.** Tente `Lembre que a reunião é às 15h`, `Quem cancelou a reunião?` e `Quando é a reunião?`. Depois faça uma dedução e troque de assunto.

```text
lógica: srv-db1 é um servidor de produção.
lógica: Qualquer servidor de produção é crítico.
lógica: srv-db1 é crítico?
Quanto é 11+3?
Por quê?
```

A explicação do turno atual é a da conta. O botão **Por quê?** da dedução abre a prova original enquanto aquela resposta estiver no histórico.

**Inventário e intenção.** Use `Mostre os equipamentos do piloto`, escolha `Piloto móvel` e peça `Agora só os que estão há mais de dois dias sem sincronizar`. A hora da observação acompanha o filtro. Tente também `lógica: PC-01 é um notebook.`, `lógica: Preciso garantir que o notebook esteja conforme até sexta.` e `Quais são os meus objetivos?`. Falta uma fonte para verificar conformidade e a data precisa de hora. O pedido salvo fica bloqueado.

**Inglês.** O treino é local e usa respostas que você fornece. Cada cartão mantém acertos e erros na conversa. A ordem prioriza cartões com menor taxa suavizada de acerto. Tente reiniciar o serviço depois do quarto turno.

```text
Inglês: ontem = yesterday
Praticar inglês
Resposta: tomorrow
Inglês: cedo = early
Retome inglês
Resposta: yesterday
```

O Atlas retoma “ontem” e mostra por que o escolheu. Para zerar os cartões dessa conversa, use `Esqueça os exercícios de inglês`.

**Preferências.** Em **Personalizar**, ajuste nome, formalidade, voz, nível técnico, formato, fuso de novas metas, canal, interrupções e silêncio, por exemplo `22:00-07:00`. É possível exportar o perfil salvo para JSON. `Minhas preferências` consulta os valores e `Esqueça minhas preferências` limpa o perfil e as estatísticas de estilo. O canal de avisos é interno. A lista de objetivos continua disponível durante o silêncio.

**Voz.** O botão **Voz** tenta iniciar um único ditado local por até 12 segundos. Revise o texto, especialmente nomes, negativas, números e prazos. Escape descarta o ditado. **Inserir** permite editar antes de enviar. O botão **Parar áudio** interrompe o ditado ou a leitura. A leitura usa uma voz local disponível no idioma da conversa e tem limite de 600 caracteres. Na ausência do motor, use o teclado.

## Validação

O [relatório com comandos](../experiments/continuity-review/REPORT.md) cobre os dois clientes, as regressões e os custos. O [guia de privacidade](privacidade-evolucao.md) explica a migração, o acesso opcional e os limites de cada adaptador. O [registro de progresso](evolution-progress.md) separa os resultados de pesquisa das funções já exercitadas.
