# Atlas Genesis 0.9.3 · Guia prático

A versão 0.9.3 inclui o [Studio com Canvas e revisão crítica](atlas-studio.pt-BR.md). A versão 0.8.0 acrescentou [objetivos com prazo, provas por resposta e treino de inglês](guia-evolucao.md). As mudanças de escopo estão no [guia de privacidade](privacidade-evolucao.md).

## Atualizar pelo Windows

Na versão 0.9.1 ou 0.9.2, clique em **Verificar atualização**, depois em **Baixar atualização** e, ao fim, **Instalar atualização**. Conclua o assistente e reabra o Atlas pelo menu Iniciar. Verifique **v0.9.3** no canto superior esquerdo. [Falha na atualização ou versão antiga no aplicativo](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App).

> **Memória seletiva (0.7.1):** em Conhecimento, consulte temas recorrentes e relevância de 1 a 10. Nas configurações do chat, escolha se deseja aprender temas e ativar a retenção de pequenos trechos públicos (até 30 dias). Use `evidências: Conditional Access` para consultar a memória offline. Desative a retenção para excluir os trechos da busca; desligar o aprendizado também remove pontuações. Históricos e notas são separados. Não armazene dados confidenciais.


[Baixar para Windows x64 em português](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-pt-BR.msi) · [Versão em inglês](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-en-US.msi) · [Conferir SHA-256](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/SHA256SUMS.txt)

[Wiki em português](https://github.com/sesantanajr/Atlas-Genesis/wiki/Home-pt-BR) · [Instalação no Windows](windows-app.md) · [Guia da biblioteca em inglês](offline-library.md)

O download de cada MSI é de aproximadamente **737 MB**. A instalação ocupa cerca de **965 MB** e requer privilégios de administrador. Reserve espaço adicional para o download, temporários e dados pessoais. Ao clonar o repositório, siga a seção [Recriar o acervo](#recriar-o-acervo-ao-usar-o-código-fonte) para incluir a enciclopédia na execução local.

O Atlas aprende com exemplos, fatos, regras e avaliações. Trabalha em CPU, sem serviço generativo, chaves de API ou modelo de linguagem. Ele reconhece formas de pergunta delimitadas. Se não entender, reformule ou ensine um exemplo.

## Arquivos criados no chat

Você pode pedir o resultado diretamente. Para código, o Atlas identifica uma tarefa suportada e monta o arquivo localmente. Para estudo, seleciona trechos do acervo ou de páginas públicas. A resposta mostra o que foi montado e o que foi consultado. **Ver conteúdo**, **Copiar** e **Baixar** deixam o arquivo sob seu controle. O Atlas não executa os programas que entrega.

| Mensagem | O que você recebe |
| --- | --- |
| `Crie um script de manutenção do Windows 11. Esse script deve ser de remediação do Intune.` | Dois arquivos PowerShell para detectar e reparar corrupção sinalizada no repositório de componentes. |
| `Crie um script PowerShell de inventário do Windows em CSV` | Versão do sistema e espaço livre nos discos locais, com saída em arquivo novo. |
| `Crie um conversor Python de CSV para JSON sem linhas duplicadas` | Programa para tabelas planas em UTF-8. Também funciona no sentido JSON para CSV. |
| `Crie um código JavaScript para contar palavras` | Script para Node.js. Também há uma opção em Python. |
| `Crie uma página HTML para meu portfólio com tema escuro e contato` | HTML responsivo com CSS local. O formulário opcional é uma prévia sem envio. |
| `Mude a cor para verde` e depois `Salve este estilo` | Revisa o HTML na mesma conversa e salva a cor e o tema para novas páginas. `Esqueça o estilo` remove a preferência. |
| `Crie uma página HTML sobre fotossíntese offline` | Página com trechos da biblioteca e créditos. |
| `Faça um plano de estudos sobre fotossíntese em 5 dias` | Texto para estudo com exercícios e respostas. O prazo pode ser de 1 a 30 dias. Também aceita resumo ou flashcards. |

![Scripts e conferência da documentação](assets/entregas.png)

### Antes de usar no Intune

O exemplo cobre a integridade da imagem. A detecção usa `CheckHealth`, que identifica problemas já sinalizados. Para uma varredura ativa, peça `Use a varredura completa` na mesma conversa. `ScanHealth` pode demorar. `Detect-Windows11.ps1` retorna 1 somente para o estado reparável. `Remediate-Windows11.ps1` verifica o estado, chama `RestoreHealth` quando necessário e confere o resultado. O código 2 exige revisão manual. Nenhum dos arquivos reinicia o equipamento. A reparação pode acessar o Windows Update.

Use UTF-8, revise o código e as regras de assinatura. Valide em um grupo piloto no contexto de sistema com PowerShell de 64 bits antes de ampliar o uso. Confira os [requisitos de Remediações do Intune](https://learn.microsoft.com/en-us/intune/device-management/tools/deploy-remediations) e a [referência do DISM](https://learn.microsoft.com/en-us/powershell/module/dism/repair-windowsimage?view=windowsserver2025-ps).

### Fontes e limites

A pesquisa online pede permissão por padrão. Nos exemplos de programação, as fontes sugeridas têm endereços definidos. O Atlas confere se a página contém termos previstos. Encontrar esses termos não comprova a correção do programa. Para páginas de estudo, o conteúdo externo entra como texto escapado com referência. O programa não executa código extraído de sites.

Use **Conhecimento → Internet → Desligada** para permanecer offline. O histórico recente mantém os arquivos locais nas últimas 30 mensagens. Os arquivos de estudo baseados em uma pesquisa online ficam apenas na resposta ativa. Baixe-os antes de fechar a conversa. Não inclua segredos. As tarefas são limitadas aos tipos implementados. Outros pedidos podem resultar em uma pergunta de esclarecimento ou oferta de pesquisa. O Atlas não tem a capacidade geral de um modelo de linguagem.

## Biblioteca offline

O MSI inclui **1.111.309 introduções** em português, extraídas da [coleção de novembro de 2023 publicada pela Wikimedia](https://huggingface.co/datasets/wikimedia/wikipedia/tree/b04c8d1ceb2f5cd4588862100d08de323dccfbaa/20231101.pt). As informações podem ter mudado. Cada verbete indica a data e tem link para a página, cujo histórico identifica os autores. [Créditos e licenças](../packaging/offline/CREDITOS.txt).

![Consulta da biblioteca](assets/biblioteca.png)

A edição é somente leitura. O banco ocupa cerca de 923 MB e fica na pasta do programa. O índice FTS5 busca nos títulos e nos primeiros 350 caracteres. O leitor descompacta as introduções selecionadas, de até 1.800 caracteres cada. O texto apresentado no chat é uma seleção mais curta. Você pode ler o trecho mais longo na Biblioteca. A consulta não exige conexão. Abrir um link externo exige internet.

Para usar somente recursos locais, escolha **Conhecimento → Internet → Desligada**. O prefixo `offline:` e a aba **Biblioteca** restringem a consulta aos dados locais em qualquer modo. Uma pergunta de definição cotidiana também procura um título direto. Se quiser material atual, peça uma pesquisa online explicitamente.

| Mensagem no chat | Efeito |
| --- | --- |
| `offline: fotossíntese` | Busca mesmo sem acentos e cita a fonte |
| `compare energia solar e energia eólica` | Coloca dois trechos lado a lado na resposta e destaca vocabulário compartilhado, quando houver |
| `aprenda: banco do projeto = SQLite` | Fixa a informação sem vencimento |
| `banco do projeto?` | Consulta sua memória pessoal |
| `observação: local da reunião = sala 3` | Abre uma lembrança provisória |
| `minhas notas: reunião` | Pesquisa as lembranças pelo título e pelo conteúdo |
| `aprenda: Atlas depende de API` e `aprenda: API depende de banco` | Registra dois vínculos que você declarou |
| `dependências: Atlas` | Percorre a cadeia de pré-requisitos e indica ciclos ou elos incertos |
| `esqueça a nota: banco do projeto` | Remove essa nota do banco de lembranças |

## O que guardar e por quanto tempo

![Painel para revisar lembranças](assets/lembrancas.png)

- **Provisória**. Uma observação expira em 7 dias, ou 14 se o assunto combinar suficientemente com seus interesses. Algumas frases pessoais explícitas, como `Meu projeto Íris usa SQLite.`, também entram nessa fila. Ela comporta até 512 observações sem conflito.
- **Consolidada**. Confirme o mesmo título e conteúdo depois de pelo menos 24 horas, antes de vencer, para consolidar por 120 dias. Ler várias vezes a resposta não aumenta o número de confirmações. Repetições na mesma hora não bastam. O critério mede utilidade presumida, sem atestar a verdade da informação.
- **Fixada**. Use `aprenda:` ou o botão **Fixar**. Vale até ser excluída ou revisada.
- **Em revisão**. Se você ensinar dois valores diferentes para o mesmo título, a resposta é suspensa. Decida entre o primeiro e o novo na Biblioteca. O Atlas não usa um terceiro relato para resolver essa divergência.
- **Avaliações**. As ações de priorizar e rejeitar alteram a ordenação da busca correspondente. Fica um voto por hash de consulta e identificador de verbete. O peso diminui com o tempo. O Atlas conserva até 4.096 associações por até 180 dias. Você pode zerar as avaliações.
- **Importação**. Use **Biblioteca → Carregar texto** para copiar um TXT ou MD de até 3.600 caracteres. Revise antes de salvar. O arquivo original continua no local onde você o escolheu. O programa não monitora sua pasta.

A cadeia de dependências percorre até 12 vínculos confirmados, com um único pré-requisito por chave. As lembranças são compartilhadas entre conversas. Excluir ou deixar vencer uma nota não apaga o histórico de mensagens. Limpar a conversa também não apaga uma nota fixada. O filtro de dados sensíveis é heurístico. Não salve segredos. A atualização da coleção ocorre com a troca da edição do software. O ciclo de revisão online das rotas é independente dela.

## Comece sem internet

Abra **Atlas Genesis** pelo menu Iniciar. Na primeira tela, os cartões preenchem o campo de texto para você conferir e editar. Pressione Enter para enviar. Shift + Enter abre outra linha.

![Conversa no aplicativo para Windows](assets/atlas-073-chat.jpg)

Experimente cada mensagem separadamente, na mesma conversa.

| Mensagem | O que observar |
| --- | --- |
| `O que é causa?` | Uma definição da semente local |
| `Quanto é 15% de 240?` | O cálculo produz 36 |
| `lógica: srv-db1 é um servidor de produção.` | O Atlas registra o fato |
| `lógica: Todos os servidores de produção exigem backup diário.` | O Atlas registra a regra |
| `lógica: srv-db1 exige backup diário?` | A conclusão é “Sim.” |
| `Por quê?` | A prova aponta a regra e o fato |
| `lógica: srv-db1 não exige backup diário.` | O Atlas avisa que há conflito |
| `lógica: srv-db1 exige backup diário?` | Há suporte para as duas respostas |

A dedução trabalha com quatro resultados possíveis. Uma conclusão pode ter suporte, ter oposição, ter ambos ou ficar em aberto. A voz do assistente não altera esse cálculo. O caderno de lógica aceita até 80 enunciados de até 350 caracteres por conversa. Os comandos de lógica precisam do prefixo `lógica:` ou `logic:`. Uma página da web não pode criar uma regra nesse caderno.

Para ensinar uma operação, envie `transforme [1, 2, 3] em [3, 2, 1] e [4, 5] em [5, 4]`. Depois diga `chame isso de espelhar` e teste `espelhar [7, 8, 9]`. Veja o programa, a estratégia e os exemplos no Laboratório.

## Pesquisa e correção

1. Em **Personalizar**, escolha o tom e cadastre alguns interesses separados por vírgula. Deixe nível e formato em automático para usar preferências aprendidas. As frases `sou iniciante`, `sou especialista`, `prefiro passo a passo` e `prefiro respostas curtas` alteram o perfil. As avaliações também registram acertos por formato.
2. Pergunte `pesquise o que é SQLite`. Confira a consulta antes de autorizar. Use apenas assuntos que possam ser enviados a buscadores públicos.
3. Leia as fontes e clique em **Ajudou** ou **Está errado**. Se a lição tiver passos, você pode corrigir um deles. A correção é ligada à impressão digital da sequência. Se a fonte mudar os passos, o Atlas evita aplicar uma correção antiga à posição errada.
4. Abra **Conhecimento**. Ali ficam a origem das rotas, o peso atualizado, os erros e o prazo de revisão. Use `o que você sabe sobre SQLite?` para consultar as relações que houver. Muitas páginas não contêm uma relação do tipo reconhecido.

O modo **Perguntar sempre** é o padrão. **Desligada** impede pesquisas novas. A busca pública pode falhar por indisponibilidade, exigência de confirmação humana ou falta de trechos adequados. O Atlas mostra a limitação e mantém uma fila de estudo. A confiança exibida é uma estimativa baseada em cobertura e fontes, sem garantia de veracidade.

## O que permanece no dispositivo

| Camada | Conteúdo e duração |
| --- | --- |
| Semente | Dez conceitos bilíngues, além dos operadores, do calendário e das gramáticas em código |
| Trabalho | Documentos, blocos e índice de busca em um SQLite `:memory:` separado. O índice fecha ao fim da tarefa. A interface exibe a resposta e o servidor mantém resultados recentes em RAM |
| Episódios | Histórico de até 300 mensagens por conversa. Ao reabrir, a lição web vira referência às fontes com opção de consultar de novo. Ficam perguntas, metadados de avaliação, provas locais, comandos, erros, correções e auditoria |
| Rotas | Até 512 associações entre assunto e URL, com mecanismo de busca, peso, uso e impressão digital. Reforço e penalidade perdem metade do peso em 30 dias |
| Relações | Até 1.024 relações com origem e validade de 30 dias. O extrator reconhece frases curtas de suporte, requisito e mudança de nome, inclusive certas negações em português e inglês |
| Afinidade | Até 512 sinais de frequência por hash do tema. Uma segunda consulta em 90 dias, um interesse correspondente ou uma avaliação tornam o caminho relevante |

Na primeira consulta isolada o Atlas pode guardar o episódio com os metadados necessários para aceitar feedback. O tema não ocupa o grafo por padrão. Uma relação precisa de afinidade, relevância e uma referência reconhecida ou dois domínios independentes. As regras de extração são conservadoras e limitadas. Uma divergência reconhecida reduz a confiança e suspende a conclusão. A página original continua sendo a autoridade para consulta.

Os limites das tabelas adaptativas não limitam o tamanho total do SQLite. Conversas diferentes, operações ensinadas, auditoria, correções e dados de versões anteriores também ocupam espaço. O aplicativo não remove artigos já guardados pela versão 0.3. Limpar uma conversa apaga seu histórico e seu caderno de lógica. Nesta branch os fatos pessoais e habilidades permanecem na conversa de origem. Perfil, metas e auditoria pertencem ao projeto. Use `esqueça tudo sobre SQLite` para retirar as rotas e relações desse assunto. O armazenamento local não é criptografado pelo Atlas.

No Windows, os dados ficam em `%LOCALAPPDATA%\AtlasGenesis`. Feche o aplicativo antes de copiar a pasta para backup. O instalador não apaga a memória do usuário. O MSI não tem assinatura digital. Compare o SHA-256 do download com o arquivo da mesma publicação.

## Ciclo de revisão

A coleta local não depende da internet. Para permitir revisões online, vá a **Conhecimento → Internet → Permitir** e habilite **Revisar fontes durante a ociosidade**. Mudar para outro modo de internet desliga essa opção. O processo precisa estar aberto.

O ciclo verifica a fila a cada 90 segundos. Aguarda pelo menos um minuto sem tarefas interativas e não inicia uma revisão junto com treinamento ou pesquisa. Reserva, no máximo, uma rota a cada 15 minutos. Prioriza afinidade, idade e uso. Só considera rotas HTTPS recorrentes de domínios de referência, sem parâmetros de consulta ou credenciais. A leitura usa o filtro de rede do Atlas e limita o corpo a 64 KiB. A verificação de robots.txt e redirecionamentos podem exigir requisições adicionais.

O Atlas compara o SHA-256 do início da página. Se mudar, neutraliza o peso da rota e invalida as relações dessa origem. A próxima pesquisa volta a avaliar o conteúdo. Uma falha temporária aumenta o intervalo de nova tentativa. Uma alteração visual pode causar revalidação desnecessária e mudanças após os 64 KiB podem passar despercebidas. A revisão não instala software e não altera o código nem as permissões.

## Linux e VPS de uso individual

Na raiz do repositório, com Python 3.9 ou posterior, execute `python3 -m atlas_lab --profile medium-8gb`. O servidor escuta apenas em `127.0.0.1:8765`. Para compilar a política Rust antes de iniciar, use `rustc --edition 2021 -O --crate-type cdylib native/policy.rs -o atlas_research/libatlas_policy.so`. Sem a biblioteca, a aplicação usa as mesmas fórmulas em Python. Confira o motor em **Conhecimento**.

Em uma VPS, mantenha a porta local e conecte pelo túnel `ssh -N -L 8765:127.0.0.1:8765 usuario@servidor`. Abra `http://127.0.0.1:8765/` no seu computador. O serviço não tem login e deve ser usado por uma única pessoa. Há um [exemplo de serviço de usuário](../packaging/linux/atlas-genesis.service) para systemd. Ajuste o caminho e a cota se necessário. O arquivo supõe um clone em `~/Atlas-Genesis`. O limite de memória é de todo o processo. A capacidade de 6 vCPUs e 12 GB é um cenário de uso, sem medição em uma VPS real nesta versão.

### Recriar o acervo ao usar o código-fonte

No Linux o programa funciona sem o acervo externo. Para gerar a mesma coleção em uma máquina de preparação, use Python 3.12 com SQLite FTS5, curl e uma instalação isolada do DuckDB. O construtor confere o SHA-256 dos seis arquivos antes de ler os dados. Requer rede para a primeira obtenção e vários GB livres. No computador de destino basta instalar o banco pronto junto aos módulos.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install duckdb==1.4.4
.venv/bin/python packaging/offline/build.py --output atlas_genesis/knowledge/ptwiki.sqlite3
python3 -m atlas_lab
```

Para copiar a coleção para uma segunda instalação, feche o programa antes e mantenha os [créditos](../packaging/offline/CREDITOS.txt) junto ao banco. Nenhum banco pessoal é necessário para essa cópia.

## Código e verificação

- [Pontuação em Rust](../native/policy.rs) e [referência em Python](../atlas_genesis/knowledge/adaptive.py)
- [Leitura em RAM](../atlas_genesis/knowledge/working.py), [expressão e lógica](../atlas_genesis/dialogue/adaptive.py), [revisão](../atlas_lab/recycle.py)
- [Testes da memória](../tests/test_adaptive.py), [pesquisa](../tests/test_research.py) e [aplicativo](../tests/test_desktop.py)

Para reproduzir as verificações, execute `python -m unittest discover -s tests` e `python -m atlas_desktop --selftest`. Os testes usam fontes simuladas e bancos temporários. O custo por pergunta depende das fontes, do computador e das regras que você ensinou. Um caminho reaproveitado pode evitar uma consulta ao buscador, mas ainda depende de reler a fonte.
