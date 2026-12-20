# Privacidade, migração e acesso de laboratório

## Onde cada dado fica

A versão 0.9.3 destina-se a um operador por ambiente. Use dados sintéticos nos experimentos e nos adaptadores opcionais. Mantenha bancos, pastas de configuração, perfis de navegador e serviços separados por proprietário, tenant, área e projeto. Não misture o banco profissional com o pessoal nem o envie a uma VPS pessoal.

| Objeto | Escopo e retenção |
|---|---|
| Canvas | Até dez versões salvas por conversa. Limpar a conversa remove essas versões. O rascunho fica na memória da janela. O controle de apresentação recebe só contadores. |
| Histórico, prova, pergunta pendente, caderno de lógica | Por conversa. Limpar a conversa remove o histórico e o contexto transitório, incluindo a prova do botão. A sequência de IDs é preservada. |
| Fatos pessoais declarados, atalhos, habilidades nomeadas, cartões de inglês | Por conversa, sobrevivem à limpeza da transcrição. Use o comando específico de esquecimento. Um exercício não cria uma autorização. |
| Objetivos, revisão e eventos | Por projeto do operador. Outra conversa desse projeto pode acompanhar o mesmo objetivo. Cancelar interrompe coletas e avisos e mantém a trilha. O gateway recebe só IDs concedidos. |
| Perfil, Biblioteca, temas, evidências de pesquisa, versões e auditoria | Mantidos pelo projeto no SQLite. As telas administrativas locais podem mostrar informações de várias conversas. Use uma base separada se a fronteira de privacidade precisar incluir a administração. |
| Navegador | O rascunho digitado usa armazenamento da sessão por instância e conversa. Tema, idioma e preferência de voz pertencem ao navegador. A PWA do Lab guarda apenas arquivos estáticos em seu cache offline. O cliente restrito usa `no-store` e limpa a vista ao sair. |

O acompanhamento mantém em `commitment_baseline` os horários da última sincronização por equipamento e um resumo SHA-256 do número da meta com o identificador do dispositivo. Essa referência local permite detectar trocas de equipamento e regressão de horário. É pseudonimização. Quem souber os identificadores pode recomputar os valores. A linha da referência é excluída no cancelamento ou encerramento. Rótulos, horários e fontes de alertas permanecem na trilha da meta. As mensagens novas guardam a apresentação e a revisão, sem duplicar a lista interna de dispositivos.

A auditoria nova de pesquisa registra contagens, status e a decisão de consentimento. A auditoria de ações locais mantém tipo e estado. O conteúdo consultado ainda pode aparecer na conversa, na Biblioteca e em registros anteriores. O horário informado para uma investigação fica no diálogo como relato. Não é gravado como telemetria.

O arquivo SQLite em uso não tem criptografia de aplicação. Restrinja acesso à pasta, proteja o volume e as cópias e evite segredos no chat. Exportar o perfil grava um JSON local legível com as configurações já salvas. O texto original, a auditoria e cópias de segurança podem sobreviver ao esquecimento de uma preferência ou nota. Uma exclusão lógica não garante apagamento físico. As rotas de pesquisa e o caderno da Biblioteca ainda são recursos do projeto. Não há garantia de isolamento multiusuário, classificação automática de conteúdo legado ou compartilhamento seletivo de todo o acervo.

## Migração e reversão

1. Feche os escritores e preserve uma cópia consistente do banco anterior. Use a API de backup do SQLite ou uma cópia offline após encerramento limpo. Copiar apenas o arquivo principal com um WAL ativo pode perder mudanças recentes.
2. Faça o teste em uma cópia sintética isolada. A primeira abertura com escrita acrescenta contexto, versão da hipótese, análise e referência de cópia aos episódios, registra avaliações legadas e cria índices. A migração de evidências usa transação e marcador `evidence_schema=1`. Falhas nessa transação revertem o lote. A inicialização também cria `commitments`, `commitment_events`, `commitment_baseline` e seus índices com operações idempotentes. A referência por equipamento começa na primeira leitura aceita após a atualização. Episódios sem o campo de calibração continuam com os pesos gerais.
3. Os IDs dos episódios são preservados. Quando as avaliações antigas divergem e falta uma ordem histórica confiável, a rejeição prevalece até revisão explícita. A trilha original permanece. A vinculação padrão é local privada. Uma base já vinculada a outro escopo é recusada.
4. Reabra a cópia, confira `verify_audit()` e compare as contagens. Para reverter o esquema, encerre o serviço, selecione o checkout anterior e restaure a cópia original em outro caminho. Conserve o banco da experiência se precisar consultar eventos posteriores. O rollback da biblioteca reverte procedimentos, não o esquema ou os dados.

O adaptador opcional `atlas_lab.private.encrypted_backup` usa [Fernet](https://cryptography.io/en/latest/fernet/) para autenticar e criptografar uma exportação lógica completa de uma base pequena, limitada a 32 MiB antes da exportação. O conteúdo pode ocupar mais memória durante a operação. A chave é fornecida pelo operador e deve ficar separada, em cofre protegido. `restore_backup` exige um destino inexistente e verifica a integridade SQLite. Use somente cópias de confiança da própria instalação. O [teste de restauração](../tests/test_companion.py) usa uma chave efêmera e rejeita chave errada e sobrescrita. Não há cópia automática nem gerenciamento de chaves de produção.

## Cliente restrito opcional

**Para testar sem rede**, execute a [jornada automatizada](../experiments/continuity-review/REPORT.md) com `--companion`. O Chrome envia as requisições ao adaptador WSGI por um canal local de teste. O navegador usa a origem HTTPS simulada. O teste não comprova TLS, ACLs, conectividade de celular ou identidade de hardware.

Para um ensaio posterior em uma máquina dedicada, com autorização do operador e acesso privado já configurado, o procedimento é o seguinte. Nenhum encaminhamento é iniciado pelo projeto.

1. Instale o extra opcional `companion` em ambiente virtual de laboratório com `python -m pip install ".[companion]"`. Execute `python -m examples.monitor_lab --port 0 --show-test-db` em terminal privado. Crie a meta fictícia e confirme seu ID.
2. Em outro terminal privado da mesma máquina, substitua o caminho temporário, o nome DNS completo da máquina na tailnet e o ID concedido no comando abaixo. Use `--goal` mais de uma vez para conceder outros IDs. A CLI atende somente o escopo privado local.

```sh
python -m atlas_lab.private --db "CAMINHO_DO_BANCO_TEMPORARIO" --host atlas.exemplo.ts.net --device telefone --goal 1
```

3. Confira as regras da rede e `tailscale serve status`. Em um host de teste dedicado, sem configuração concorrente nessa rota, o encaminhamento previsto é `tailscale serve --https=443 http://127.0.0.1:18766`. Use somente o endereço HTTPS privado. [Referência do Tailscale Serve](https://tailscale.com/docs/reference/tailscale-cli/serve). Mantenha o Lab e o painel administrativo em loopback, inclusive a porta 8765. Nunca encaminhe a porta do simulador nem use Funnel.
4. Na página restrita, digite o identificador escolhido e o código exibido no terminal do gateway. Se expirou, reinicie o gateway. Cada código vale 120 segundos e é consumido uma vez. A sessão do dispositivo dura até 30 minutos. Consulte os objetivos, retome o piloto e peça uma explicação após selecionar uma meta. Use **Sair** para revogar a sessão.
5. Para remover, encerre o gateway com Ctrl+C. Pare o Serve de teste em primeiro plano e confira `tailscale serve status`. Caso uma rota dedicada persista, remova exclusivamente essa rota com `tailscale serve --https=443 http://127.0.0.1:18766 off`. Encerre o simulador com `quit` após fechar o leitor. Limpe os dados do site no navegador de teste.

O processo permite um pareamento por vez e até 50 IDs. Só oferece estado, objetivos, consulta de leitura e notificações. A chave de sessão vive no processo. O cookie `__Host-atlas` usa Secure, HttpOnly e SameSite Strict. A API confere origem, Host, loopback, cookie, dispositivo, escopo, autorização e token CSRF. O limite é de 60 POSTs por minuto por processo, com corpo de até 4096 bytes. Cabeçalhos de identidade do cliente não concedem acesso. A sessão é revogável e o identificador de dispositivo é um rótulo pareado, sem atestado de hardware. O acesso ainda depende da custódia do código e da sessão. Falta validação com um provedor de identidade, proteção de chaves em produção, serviço HTTPS real e aparelho físico. [Recomendações da OWASP para sessões](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).

## Adaptadores e autoridade

- O núcleo só recebe dados. O host define a capacidade, os campos, a permissão e o prazo. O Lab local consome uma confirmação vinculada à ação copiada, argumentos, escopo, conversa, dispositivo e validade. Uma meta, texto de página, transcrição ou documento não concede permissão. Não existe canal de comandos remotos.
- No [adaptador Graph](../atlas_research/inventory.py), `GraphReader` exige uma área `work` e um tenant UUID. Um provedor externo aprovado precisa obter o token Entra para o tenant e permissão pedidos. A leitura de [managedDevices](https://learn.microsoft.com/en-us/graph/api/intune-devices-manageddevice-list?view=graph-rest-1.0) solicita `DeviceManagementManagedDevices.Read.All`. Para [membros diretos de grupo](https://learn.microsoft.com/en-us/graph/api/group-list-members?view=graph-rest-1.0) a solicitação inicial é `GroupMember.ReadBasic.All`. Valide se a organização expõe a propriedade necessária para dispositivos com esse consentimento. Sem o identificador, a coleta é indisponível. Não há elevação de privilégio automática.
- O vínculo compara [azureADDeviceId do Intune](https://learn.microsoft.com/en-us/graph/api/resources/intune-devices-manageddevice?view=graph-rest-1.0) com [deviceId do dispositivo Entra](https://learn.microsoft.com/en-us/graph/api/resources/device?view=graph-rest-1.0). Nomes não determinam identidade. O adaptador limita [paginação](https://learn.microsoft.com/en-us/graph/paging) por origem, rota e orçamento, respeita [Retry-After](https://learn.microsoft.com/en-us/graph/throttling) e rejeita dados incompletos e conflitantes. O host pode publicar a leitura em `SnapshotCache(scope)` e passá-lo como `catalogue` ao `LabApp` no mesmo escopo. Credenciais, consentimento organizacional e execução periódica da coleta real ficam fora desta demonstração.
- O calendário usa `/me/events` com token delegado. O leitor GitHub limita a consulta à primeira página de até 50 itens e exclui PRs. O [agente Windows](../atlas_desktop/inventory.py) publica um inventário mínimo via HTTPS somente por chamada explícita, para registro previamente provisionado. Exige confirmação HTTP 204. Informa a idade do último contato disponível. Cadastro central, recepção e distribuição do agente ainda estão pendentes.
- `python -m atlas_desktop.inspect_file` abre um seletor local, e também aceita um caminho explícito. Suporta TXT e Markdown UTF-8, até 500 linhas. Imagens PNG, JPEG e TIFF exigem o extra `ocr`, Tesseract local e idiomas `por+eng`. Limite de 8 MiB por arquivo, 5 páginas e 12 MP por página. O resultado indica região, página e palavras com escore inferior a 70. A saída não é enviada ao roteador de ações. O teste de imagem injeta OCR fictício.
- A [API de fala no navegador](https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API/Using_the_Web_Speech_API) precisa informar disponibilidade de processamento local para o idioma. Sem isso o Lab mantém a entrada de texto. O Atlas não instala pacotes de voz nem guarda áudio. A qualidade real de ditado e leitura depende do aparelho.

## Comparações e rascunhos na 0.9.1

A pergunta inteira e o orçamento ficam no computador. A busca de ofertas pede autorização a cada consulta e envia à KaBuM! o tipo do produto e características como tamanho e resolução. O site recebe o IP e outros metadados normais da conexão. Os resultados selecionados, links, preços e horário ficam no histórico local, assim como propostas coladas e rascunhos. O cache de ofertas pode ser reutilizado por até 15 minutos. Limpar a conversa remove a cópia do histórico e o cache correspondente. A busca de mensagens é local. O Atlas não compra nem envia o e-mail.


## Pesquisa pública na 0.9.2

Em **Web**, o modo automático pode enviar uma pergunta pública ou termos dela a buscadores quando a informação local for insuficiente. **Perguntar** pede autorização antes da busca. **Desligada** impede novas consultas. Uma proposta ambígua exige consentimento pontual. Revise os termos antes de enviar. Os filtros de dados pessoais têm limites.

As novas opções Mwmbl, Crossref e IBGE usam api.mwmbl.org, api.crossref.org e servicodados.ibge.gov.br. A leitura pode abrir páginas públicas e seguir redirecionamentos de DOI. Em perfis antigos com permissão automática, essas três fontes ficam desligadas até sua escolha. As centrais oficiais usam endereços públicos, versões de software ou tópicos predefinidos. A busca técnica pode consultar a Wikipédia em inglês. As sínteses recentes podem reaparecer na própria conversa enquanto o aplicativo estiver aberto. O histórico persistente guarda a pergunta e os domínios. O Canvas só guarda a revisão quando você a salva.
