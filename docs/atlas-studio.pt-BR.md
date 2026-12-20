# Atlas Genesis Studio

**Atlas Genesis 0.9.3 para Windows x64.** O Atlas trabalha na CPU, mantém a memória em SQLite e oferece um Canvas por conversa. A classificação de evidências, a comparação de alternativas e a geração experimental por caracteres rodam localmente em Rust. Não há mensalidade de inferência, chave de API de IA ou cobrança por token.

## Comece em dois minutos

1. Antes de atualizar, feche o Atlas e faça uma cópia do banco em `%LOCALAPPDATA%\AtlasGenesis`. Confira o SHA-256 do MSI, instale a versão 0.9.3 e abra **Atlas Genesis** pelo menu Iniciar. A instalação requer administrador. O MSI não tem assinatura digital. A edição portátil opcional abre com **AtlasStudio.exe** e mantém os dados em `%LOCALAPPDATA%\AtlasGenesisStudio` separadamente.
2. Selecione **Comparar opções → Usar exemplo → Comparar**. O plano A vence por meio ponto. Em **Ajustar pesos**, troque o peso de Economia de 3 para 8 e recalcule. O plano B passa à frente. Em **Ver cálculos**, confira os totais.
3. Em **Salvar versão** ou **Ctrl+S**, guarde a decisão. Edite uma nota, salve de novo e abra **Versões**. Compare os trechos modificados antes de restaurar. Salve a restauração para criar uma nova versão.

## Conversa e Canvas

### Fazer uma pergunta e continuar

Escreva `Encontre uma TV 4K de 50 polegadas com bom custo-benefício`. Confira os dados da consulta e clique em **Comparar preços**. Continue com `E até R$ 2.300?`, `Compare as duas primeiras` ou `E de 55?`. Em **Conhecimento → Internet**, a opção **Desligado** bloqueia a consulta. Mesmo no modo **Permitir**, cada busca no catálogo exige uma confirmação específica.

A comparação automática cobre somente o catálogo público brasileiro da KaBuM!. O Atlas envia um termo reduzido como `tv-50-4k`. O site recebe os dados normais da conexão, como o endereço IP. Orçamento e restante do diálogo ficam locais. O Atlas lê os nomes, preços em reais e links dos produtos anunciados. Rejeita ofertas marcadas como indisponíveis e usa os primeiros 30 itens válidos para mostrar até cinco opções ordenadas pelo preço. A data é a da consulta. A lista não mede a qualidade real da tela, a reputação do vendedor ou o preço de todo o mercado. A sugestão geral destaca recursos citados no título por até 15% a mais. Pergunte “E para jogos?” ou “E para filmes?” para procurar características específicas entre os itens exibidos, sem esse limite adicional. Ausência no título não significa ausência do recurso.

O cache de ofertas em memória dura até 15 minutos para refinamentos. **Atualize os preços** inicia outra consulta. O cartão e o texto da comparação ficam no histórico local da conversa, inclusive após o preço mudar. Não há compra automática. Se faltarem dados verificáveis, o Atlas pede outra fonte. Para usar duas lojas mesmo sem internet, cole os dois valores na mesma mensagem, um por linha.

```text
Loja A 10x de R$ 129,90 + R$ 30 de frete
Loja B R$ 1.310,00
```

A Loja B custa R$ 19,00 a menos, considerando somente os valores informados. O núcleo Rust soma de 1 a 120 parcelas e o frete, em centavos. O chat aceita de 2 a 15 propostas. Confira juros, descontos e encargos faltantes.

### Escrever, revisar e encontrar uma conversa

Peça `Escreva um e-mail pedindo orçamento para 12 notebooks`. Continue com `Mais formal` ou `Mais curto`. O Atlas produz um rascunho por regras e não envia e-mails. O botão **Canvas** abre o texto para revisão. O lápis ao lado da mensagem permite corrigir e reenviar seu pedido sem remover o original. Perguntas que ficaram sem resposta na 0.9.0 podem ser retomadas com **Revisar e tentar de novo**.

Pressione **Ctrl+K** e procure `orcamento`, mesmo sem acento. A busca é local, considera até 100 conversas recentes e as últimas 300 mensagens de cada uma. Apresenta até 24 resultados. Selecione a conversa para destacar a ocorrência mais recente. **Esc** volta ao campo de mensagem.

### Trabalhar com um documento

No chat, use o botão **Canvas** em uma resposta ou arquivo. O editor importa texto UTF-8, permite trabalhar em uma seleção, apresenta uma prévia simples de Markdown e exporta o arquivo. A interface não executa o código do documento. Use **Acrescentar** ou **Substituir** para aplicar uma sugestão. Sem seleção, a ferramenta considera o documento inteiro.

| Objetivo | Como experimentar | Como interpretar |
| --- | --- | --- |
| Revisar criticamente | `analise: O projeto custa 90 reais. O projeto custa 120 reais. O serviço nunca falha.` | O Atlas destaca duas quantias e questiona a generalização. Verifique a data, a unidade e as condições. |
| Resumir | `resuma: A equipe mediu o prazo. A entrega levou 12 dias. A entrega levou 12 dias.` | A seleção extrativa remove repetições e preserva as referências. |
| Cruzar fontes locais | `dossiê: fotossíntese` | O Canvas combina o texto com até três notas e três verbetes. O comando no chat usa a biblioteca e as notas. |
| Esboçar dados em Rust | `rust: [{"id":1,"nome":"Ana"},{"id":2}]` | O modelo inclui `Option<String>` para o nome ausente. A ferramenta normaliza nomes e rejeita exemplos incompatíveis. |
| Experimentar criação textual | `remix: À noite a lua ilumina a praça. De dia o sol ilumina a cidade.` | O algoritmo tenta recombinar frases por contexto de caracteres. Pode recusar textos sem variedade ou produzir combinações sem sentido. |
| Personalizar | Em **Personalizar**, escolha **Analista**. | O estilo destaca a origem das afirmações e a dependência das premissas. Não modifica provas nem permissões. |

**Continue sem colar novamente.** Experimente `Pode resumir o seguinte texto: A viagem dura 2 horas. A viagem dura 90 minutos.` e depois `Revise o último texto`. O Atlas recupera o original dessa conversa e compara as durações. Clique na sugestão numerada para retomar um texto específico e envie a mensagem. O recurso usa as mensagens de análise e resumo que ainda estão no histórico da conversa.

**Limites do editor.** Cada conversa conserva até dez versões. A interface limita o documento a 16 mil unidades de texto e o chat a 4 mil. Separe até seis textos com `---` em uma linha. A análise seleciona até 96 trechos, com até 420 caracteres por trecho. Em `[2.3]`, o primeiro número identifica o segundo texto e o segundo número indica o terceiro trecho. A numeração recomeça em cada consulta de um relatório.

**Privacidade.** Rascunhos do Canvas permanecem na memória da janela até o salvamento. Uma gravação desatualizada é recusada. Exporte o rascunho antes de recarregar em caso de conflito. **Limpar conversa** remove as versões do Canvas e o histórico da conversa. Notas, auditoria e cópias de segurança têm ciclo próprio. O banco local não é cifrado e o filtro de dados sensíveis é heurístico. Evite inserir credenciais.

## Pesquisa avançada

### Perguntar sem decorar comandos

1. Abra **Web** abaixo do campo de mensagem. Escolha **Automática** para permitir a busca pública quando faltar informação ou **Perguntar** para revisar a consulta antes de enviá-la. **Desligada** mantém a pesquisa offline. A opção **Offline** do campo de mensagem vale para o pedido atual.
2. Experimente `O que mudou no Python 3.14?`, `Como obter um passaporte brasileiro?` ou `Existem promoções para a assinatura do ChatGPT Plus?`. O Atlas tenta localizar a documentação correspondente. Pedidos ambíguos podem gerar uma proposta de busca que exige confirmação.
3. Abra o domínio ao lado da resposta para conferir a origem. Clique na contagem de páginas para ver buscadores, tempo e falhas de leitura. Um resumo de índice não equivale a uma página lida. Uma referência relacionada pode ajudar mesmo quando falta evidência para concluir.
4. Use **Investigar mais** ou escreva `busque em outras fontes` logo após a pergunta. Em uma conversa antiga que terminou sem resultado, escolha **Pesquisar novamente**. O Atlas não reenvia o histórico por conta própria.
5. Para conservar uma síntese completa, abra **Canvas** e salve uma revisão. As sínteses da web ficam temporariamente na memória do processo. Quando a sessão termina, o histórico conserva a pergunta e os nomes das fontes.

### Como ampliar as fontes

No menu **Web**, revise as centrais oficiais e ative as fontes adicionais que desejar. O [Mwmbl](https://developer.mwmbl.org/) oferece busca aberta, o [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) localiza referências acadêmicas e o [IBGE](https://servicodados.ibge.gov.br/api/docs/noticias?versao=3) disponibiliza notícias e indicadores. Quem já permitia buscas automáticas na 0.9.1 precisa ativar esses três novos serviços para que recebam consultas. As demais opções ficam em **Conhecimento**.

O Atlas pode consultar mais de um índice e reduzir a pergunta a termos públicos. Quando um buscador exige verificação humana, a consulta é pausada nesse serviço. Algumas pesquisas técnicas em português também usam o nome da tecnologia na Wikipédia em inglês. A leitura depende de rede, idioma e acesso permitido. Confira datas e condições na fonte. As respostas sobre promoções dependem dos textos encontrados e não verificam a elegibilidade da conta.

### Planejar várias consultas

Abra **Ferramentas** no campo de mensagem, escreva até três perguntas públicas e clique em **Montar plano**. Revise o texto no chat antes de enviar. Também funciona pelo comando abaixo.

```text
investigar: Como funciona a energia solar? | Quais são os limites do armazenamento de energia solar?
```

A pesquisa usa a configuração de **Conhecimento → Internet**. Em **Perguntar**, o Atlas solicita permissão. Em **Permitir**, começa ao enviar. Em **Desligado**, use o dossiê local. A consulta web não inclui automaticamente o texto do Canvas ou suas notas. Serviços de pesquisa recebem a consulta pública. O relatório agrupa as respostas por pergunta, identifica evidência limitada e mantém os endereços das fontes. Selecione **Abrir relatório no Canvas** para editar e salve explicitamente para manter a cópia. Se ultrapassar o limite do editor, copie o relatório completo.

No teste com a [documentação do Rust](https://doc.rust-lang.org/book/ch01-01-installation.html), a versão original tratava páginas indicadas pelo usuário como correções pessoais. Agora o Atlas registra a página como fonte externa, preserva a URL e evita recomendar o procedimento inverso na seleção de trechos para instalação. Os filtros de ações cobrem poucos pares de verbos. Confirme as instruções na fonte antes de usá-las.

O acervo do instalador inclui **1.111.309 introduções da Wikipédia em português**, edição de 1º de novembro de 2023. Pode estar desatualizado. Consulte a página original e o histórico para autoria e alterações. A adaptação está sob [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Os créditos estão em `CREDITOS.txt`. O código-fonte sozinho não inclui o banco da enciclopédia.

## Comparar decisões

A primeira linha contém os critérios. A segunda contém os pesos inteiros de 1 a 100. As demais descrevem de duas a vinte alternativas com notas inteiras de 0 a 100. Use de dois a doze critérios. Todas as escalas devem premiar resultados melhores com notas maiores. Para comparar custo, dê uma nota maior à alternativa mais econômica.

```text
Opção;Rapidez;Economia;Suporte
Pesos;5;3;2
Plano A;90;40;80
Plano B;60;95;70
Plano C;75;65;60
```

A pontuação é a soma das notas multiplicadas pelos pesos, dividida pela soma dos pesos. O Atlas preserva empates e refaz a classificação sem cada critério. No exemplo, o plano A tem 73 pontos e o plano B tem 72,5. Ao retirar Rapidez, a classificação muda. Isso indica que a decisão depende dessa premissa. O Atlas não valida as notas de entrada.

## Apresentar e controlar pelo celular

Para apresentar no computador, separe as páginas do Canvas com `---` em uma linha. Use o botão triangular **Apresentar**, as setas do teclado e **Esc** para sair. Para ver um exemplo, carregue os dois textos da revisão crítica.

O controle remoto é opcional e vem desligado. Para testar em rede já autorizada, use um nome privado válido do [Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve) no lugar do exemplo. Abra um terminal em `C:\Program Files\Atlas Genesis` ou na pasta portátil e execute **um** dos comandos abaixo. O primeiro abre uma sessão temporária do Canvas para apresentação. O segundo cria objetivos fictícios de monitoramento para testar pausa e retomada.

```powershell
.\runtime\python.exe -I -B -X utf8 -m atlas_lab.control --canvas --host atlas.exemplo.ts.net --device telefone
.\runtime\python.exe -I -B -X utf8 -m atlas_lab.control --demo --host atlas.exemplo.ts.net --device telefone
```

1. Abra no computador o endereço local mostrado pelo terminal. Na sessão com Canvas, importe ou digite o documento e clique em **Apresentar**.
2. A configuração da rede é externa ao Atlas. Somente o serviço restrito em `127.0.0.1:18766` deve ficar atrás do HTTPS privado. Nunca publique o Lab, a porta 8765 ou a porta aleatória da sessão. Confira as regras de acesso da rede privada.
3. No celular, abra o endereço HTTPS privado, informe o nome do dispositivo e use o código exibido no terminal. O código vale dois minutos e a sessão até 30 minutos. O telefone recebe a posição, o total de páginas e o número da revisão. O texto permanece no computador.
4. Clique em **Sair** no celular. Exporte qualquer edição antes de encerrar a sessão temporária com **Ctrl+C** no computador. O banco dessa sessão é descartado.

No modo de objetivos, o controle permite pausar e retomar apenas metas concedidas, com confirmação, revisão e validade da sessão. O cliente original de leitura continua separado. O uso com equipamento real requer uma fonte autorizada integrada ao processo local. Não há acesso à área de trabalho, mouse, teclado, terminal ou arquivos remotos. O teste automatizado simulou o proxy HTTPS e o segundo dispositivo. Ainda falta verificar rede, certificados e um aparelho físico.

## Como a IA funciona

Modelos generativos da família GPT aprendem regularidades em grandes conjuntos de dados, fazem previsões condicionadas ao contexto e passam por ajustes para seguir instruções. A [descrição de pré-treinamento e pós-treinamento da OpenAI](https://cdn.openai.com/pdf/a253471f-8260-40c6-a2cc-aa93fe9f142e/economic-research-chatgpt-usage-paper.pdf) explica esse processo. O [Byte Latent Transformer](https://arxiv.org/abs/2412.09871) pesquisa uma alternativa neural com bytes e agrupamentos dinâmicos. Treinar esse tipo de modelo ainda exige dados, capacidade computacional e avaliação.

O Atlas Studio preserva a dedução simbólica e a aprendizagem por exemplos. A extensão em Rust compara janelas de três bytes, combina relevância, centralidade e diversidade e constrói variações de texto com contextos de quatro a doze caracteres. A variação aprende somente no material fornecido e descarta o índice após cada execução. Não há vocabulário de subpalavras, serviço de inferência ou medidor de créditos. Ainda existem unidades discretas, divisão de palavras na busca tradicional e credenciais temporárias de autenticação no pareamento. O projeto não implementa BLT nem um modelo de linguagem geral.

O desenho do editor aproveita padrões públicos do [Canvas](https://openai.com/index/introducing-canvas/) e dos [Artifacts](https://support.claude.com/en/articles/17153992-what-are-artifacts-and-how-do-i-use-them). A pesquisa em lote permite revisar as perguntas e conferir origens, duas etapas relevantes da [pesquisa aprofundada](https://openai.com/index/introducing-deep-research/). A navegação remota tem escopo menor que o [uso geral de computador](https://www.anthropic.com/news/3-5-models-and-computer-use).

## Arquitetura e medições

A biblioteca `native/studio.rs` expõe uma interface versionada com buffers limitados. A aplicação mantém a implementação de referência em Python e usa Rust quando a biblioteca compatível está disponível. O inicializador portátil usa Rust. O MSI conserva os inicializadores de janela e terminal da versão anterior. O diálogo, o controle de tarefas, a persistência e as regras permanecem em Python. A interface usa JavaScript e CSS locais.

Medições na máquina de desenvolvimento, Windows x64, Python 3.14.11 e Rust 1.100.1 otimizado. Mediana de 31 chamadas após uma comparação de igualdade, em dados sintéticos. As durações incluem a travessia da interface nativa e excluem banco, rede e renderização.

| Operação | Python | Rust | Razão de tempos |
| --- | ---: | ---: | ---: |
| Classificar 12 trechos | 621,90 µs | 37,20 µs | 16,72× |
| Classificar 48 trechos | 8.170,40 µs | 499,80 µs | 16,35× |
| Classificar 96 trechos | 31.443,50 µs | 2.037,70 µs | 15,43× |
| Matriz com 20 opções e 12 critérios | 97,10 µs | 26,00 µs | 3,73× |
| Variação de duas frases | 75,40 µs | 16,10 µs | 4,68× |

Essas medições comparam as duas implementações das novas funções. Não medem ganho no aplicativo inteiro nem qualidade de conversação.

### Em quais casos a revisão falha?

Criei 20 pares curtos em português e usei esse conjunto para ajustar as regras. A primeira rodada sinalizou 5 de 11 divergências e gerou dois alertas indevidos. Depois de normalizar números, comparar unidades e separar períodos explícitos, a revisão sinalizou 9 das 11 divergências. Os 9 alertas citaram os dois trechos originais. Os outros 9 pares não produziram alertas indevidos. Em mais 8 exemplos, o filtro selecionou ou rejeitou o trecho esperado, inclusive distinguindo a sigla “IA” do final da palavra “economia”.

A 0.9.0 introduz regras de capacidade, custo, peso e duração em português, alguns pares de estados opostos e diferenças numéricas para unidades físicas simples. Na repetição dos mesmos 20 pares, os 11 alertas esperados citaram os dois trechos e os nove controles ficaram sem alertas. O conjunto serviu para desenvolvimento. Esses resultados não estimam a precisão em documentos inéditos.

Uma segunda avaliação com 24 pares em português encontrou quatro omissões e dois alertas indevidos na 0.9.0. Na 0.9.1, após ajustes com esses mesmos exemplos, os 12 pares divergentes geraram alertas com os dois trechos citados e os 12 controles passaram sem alerta. Reproduza com `python -m benchmarks.conversation_quality`. O teste usa dados de desenvolvimento.

A revisão ainda pode perder, por exemplo, “Cabem quarenta pessoas na sala” e “A lotação máxima é de 50 pessoas”. Os separadores numéricos seguem o idioma da interface. Confirme a entidade, a data e as condições nas fontes antes de concluir.

## Próximas prioridades

| Prioridade | Lacuna atual | Experimento e critério de decisão |
| --- | --- | --- |
| 1 · Qualidade em português | A análise confunde semelhança de escrita com significado e perde paráfrases. | Construir um conjunto separado com negações, unidades, prazos, fontes desatualizadas e perguntas sem resposta. Medir citações corretas, alertas indevidos e abstenção antes de alterar o motor. |
| 2 · Geração livre | A recombinação não produz diálogo aberto, raciocínio geral nem programas arbitrários. | Avaliar um pequeno modelo local por bytes, com dados licenciados e comparação cega contra a base simbólica. Medir incoerência, memória, tempo de resposta e custo de treinamento. |
| 3 · Projetos e arquivos | Há um documento por conversa e suporte a texto. | Experimentar vários documentos, PDFs e planilhas em leitores isolados. Testar retenção, exclusão, conteúdo malicioso e citações de página. |
| 4 · Trabalho remoto | O celular só opera as funções concedidas. | Validar HTTPS privado e revogação em aparelhos reais antes de ampliar permissões. Manter confirmação, auditoria e interrupção local. |
| 5 · Distribuição | O MSI não tem assinatura digital. | Avaliar a atualização em mais versões do Windows, revisar dependências e configurar uma identidade de assinatura confiável. |

## Reproduzir a partir do código

Com Python 3.9 ou posterior e um compilador Rust recente, execute os comandos na raiz. A biblioteca nativa é opcional ao executar do código-fonte. Para o aplicativo portátil ela já vem compilada.

```powershell
python packaging/build_native.py
python -m atlas_lab
```

Para validação local, execute em outro terminal.

```powershell
cargo test --manifest-path native/Cargo.toml
python -W error::ResourceWarning -m unittest discover -s tests
node --test tests/test_service_worker.js
python -m atlas_desktop --selftest
python -m benchmarks.studio
python -m benchmarks.studio_quality
```

O teste de navegador usa o Playwright, o Edge e o extra opcional de pareamento. Ele cria um banco temporário e simula duas fontes web e o HTTPS do celular.

```powershell
python -m pip install ".[companion]" playwright
python -m benchmarks.studio_browser --channel msedge
```

O empacotador `packaging/windows/portable.py` exige Windows, o arquivo oficial `python-3.14.11-embed-amd64.zip` conferido por SHA-256 e uma pasta de destino nova. Use um ambiente Python 3.14 x64 com o extra de pareamento. Omita `--edition` para criar uma versão sem o acervo.

```powershell
python packaging/windows/portable.py --runtime python-3.14.11-embed-amd64.zip --out dist/AtlasStudio --edition ptwiki.sqlite3 --companion
```
