# Changelog

All notable changes to Atlas Genesis are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project intends to follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.9.3] — 2026-12-20

### Português

**Atualização para Windows x64** · [Baixar em português](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-pt-BR.msi) · [Verificar SHA-256](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/SHA256SUMS.txt)

Na 0.9.1 ou 0.9.2, salve seu trabalho e faça uma cópia do perfil. Use **Verificar atualização → Baixar atualização → Instalar atualização**. Conclua o assistente do Windows e reabra o Atlas pelo menu Iniciar. Se a versão continuar antiga, feche o Atlas e execute o MSI acima. O MSI exige administrador e ainda não tem assinatura digital. [Guia de atualização](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App).

- A 0.9.3 mostra cada etapa em uma janela própria e recupera o progresso ao recarregar a interface com o Atlas aberto.
- Uma consulta alternativa ao GitHub trata falhas da API e respostas antigas. Downloads interrompidos têm até duas novas tentativas e passam por verificação de tamanho e SHA-256.
- O Atlas protege rascunhos da janela ativa antes de instalar e confere a versão em execução ao reabrir.
- Os guias, imagens e links de instalação foram revisados. A automação de lançamento agora testa a atualização sobre a versão 0.9.1.

### English

**Windows x64** · [English installer](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/AtlasGenesis-0.9.3-x64-en-US.msi) · [SHA-256 checksums](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.9.3/SHA256SUMS.txt)

On 0.9.1 or 0.9.2, back up your profile and choose **Check for updates → Download update → Install update**. Finish Windows Setup and reopen Atlas from Start. If the previous version persists, close Atlas and run the verified MSI. The installer is unsigned and requires administrator rights.

- A dedicated panel restores progress on reload. Interrupted transfers can resume after a range check. The running version confirms setup on the next launch.
- An alternative release manifest helps when the API is stale or unavailable. The Windows release workflow exercises an upgrade from 0.9.1 and a fresh English installation.

## [0.9.2] — 2026-12-20

### Português

- A conversa identifica mais pedidos públicos, procura documentação oficial e tenta outras consultas quando os resultados são fracos. O filtro de HTML voltou a ler artigos com recorte visual do conteúdo.
- O motor Rust compara trechos próximos. O chat diferencia sínteses, trechos, resumos do IBGE e documentação relacionada. Exibe referências, tempo de busca, falhas e a opção **Investigar mais**.
- **Web** controla o acesso à internet e as fontes adicionais. Em perfis que já autorizavam consultas automáticas, Mwmbl, IBGE e Crossref exigem ativação. Ações em lojas continuam pedindo confirmação.
- A versão inclui os ajustes de conversa, busca no histórico e revisão feitos após a 0.9.1.

### English

- Atlas can look up official documentation, retry searches, read pages inside clipped layouts and distinguish related documentation from direct findings.
- A Rust proximity scorer evaluates candidate passages. Chat shows sources, retrieval failures, a Web preference control and a **Dig deeper** action. Prior automatic permissions do not enable the three new search providers.
- This release also includes previous improvements to dialogue, transcript search and local review.

Depois do fechamento do instalador 0.9.1, ampliamos o reconhecimento de pedidos de ajuda e escrita, medidas por extenso, buscas de informações e estimativas de público. Os 40 exemplos de desenvolvimento podem ser repetidos com `python -m benchmarks.conversation_examples`. Não representam uma avaliação independente.

In Brazilian Portuguese, help requests stay local, shopping recognises spelled-out sizes and budgets, and drafts accept indirect requests. Public research recognises “encontre informações”. Critical review flags some differing attendance estimates for human review. These changes follow the 0.9.1 installer.

## [0.9.1] — 2026-12-19

### Português

O Atlas reconhece pedidos de pesquisa com números e medidas em português e permite refinar uma comparação na conversa. Experimente `Quais TVs 4K de 50 polegadas têm bom custo-benefício?` e depois `E até R$ 2.300?`. Cada consulta de preços pede autorização e cobre o catálogo público de uma loja brasileira, a KaBuM!. A lista mostra valores anunciados, data e links. Confira o frete, o pagamento e a disponibilidade na loja.

Para comparar propostas offline, cole uma por linha. O núcleo Rust soma parcelas e frete em centavos. O chat também permite escrever e ajustar um e-mail sem enviá-lo, editar e reenviar pedidos e localizar mensagens com **Ctrl+K**. A revisão crítica distingue mais unidades monetárias, períodos e identificadores. O [guia](https://github.com/sesantanajr/Atlas-Genesis/blob/v0.9.1/docs/atlas-studio.pt-BR.md) explica exemplos e limites.

### English

Search recent messages with **Ctrl+K**, edit and resend prompts, and inspect response details on demand. Brazilian Portuguese now supports product comparisons, follow-up filters and email drafts. Each live price check requires approval and covers one Brazilian store. The Rust engine compares installments and shipping locally. Critical review better distinguishes identifiers, dates and prices. No AI API key or per-token billing is required.

## [0.9.0] — 2026-12-19

### Português

O **Studio** integra o Canvas à conversa, guarda até dez versões e oferece pesquisa em lote com fontes, revisão de diferenças de valores e estados, comparação ponderada, geração de estruturas Rust a partir de JSON e uma personalidade Analista. A variação de texto por caracteres é experimental. O funcionamento local dispensa uma API de IA.

Para testar, escolha **Comparar opções → Usar exemplo → Comparar**. O [guia do Studio](https://github.com/sesantanajr/Atlas-Genesis/blob/v0.9.0/docs/atlas-studio.pt-BR.md) descreve medidas e limitações. O controle remoto opcional vem desligado e requer HTTPS privado. Não há controle geral do computador.

Feche o Atlas, preserve uma cópia de `%LOCALAPPDATA%\AtlasGenesis` e confira o SHA-256 do MSI da sua preferência. Os dois instaladores são para Windows x64 e não têm assinatura digital. A memória da edição portátil continua separada.

### English

The Windows x64 installers include Studio and the optional pairing dependencies. Remote access remains off by default. Close the app, back up the existing data folder and check the SHA-256 digest before upgrading. Both installers are unsigned.


- Added bounded Rust passage ranking, character sampling and weighted comparisons with a portable reference and reproducible timings.
- Added versioned Canvas editing, a presentation view, JSON to Rust model generation and multi-question research reports in English and Portuguese.
- Kept read-only pairing as the default. Separate optional grants support presentation navigation or scoped goal pause and resume.
- Corrected the provenance of directly supplied web addresses. They can no longer receive the trust assigned to a personal correction.
- Added a separate Rust launcher for portable builds. The MSI continues to use the existing desktop launchers.

## [0.8.0] — 2026-12-16

### Português

Em **Conversa → Objetivos**, consulte prazos, pausas, alertas, lacunas e recuperações. O Atlas distingue o horário de uma mudança informada do horário observado e preserva as hipóteses concorrentes ao rever exemplos. Uma correção passa a acompanhar a hipótese mesmo após reiniciar.

Para experimentar, abra `%ProgramFiles%\Atlas Genesis\Iniciar-Atlas-Demo.cmd`. O [guia bilíngue](https://github.com/sesantanajr/Atlas-Genesis/wiki/Monitoring-and-Continuity) usa inventário fictício e banco temporário. Acesso privado, OCR e integrações externas dependem de configuração separada. Nenhum serviço remoto é ativado pela instalação.

**Antes de atualizar**, feche o Atlas e faça uma cópia de `%LOCALAPPDATA%\AtlasGenesis`. A primeira abertura migra o SQLite. Compare o SHA-256 do MSI escolhido com `SHA256SUMS.txt`. Os dois instaladores Windows 10/11 x64 são distribuídos sem assinatura digital.

### English

Open **Conversation → Goals** to review read-only monitoring, reported change times and the status of each incident. The assistant preserves competing programs on repeated examples, remembers corrections and can explain an earlier answer after the topic changes.

Both Windows x64 installers include a [standalone monitoring demo](https://github.com/sesantanajr/Atlas-Genesis/wiki/Monitoring-and-Continuity) with a synthetic clock and inventory. Private access, OCR and live connectors require separate configuration. Close Atlas and back up `%LOCALAPPDATA%\AtlasGenesis` before upgrading. The database migrates on first use. The installers are unsigned. Check the SHA-256 digest against `SHA256SUMS.txt`.

[Windows guide](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/windows-app.md) · [Privacidade e reversão](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/privacidade-evolucao.md) · [Synthetic evaluation](https://github.com/sesantanajr/Atlas-Genesis/blob/main/experiments/continuity-review/REPORT.md) · [0.7.4](https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.7.4)

## [0.7.4] — 2026-12-15

[Windows PT-BR](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.7.4/AtlasGenesis-0.7.4-x64-pt-BR.msi) · [Windows EN-US](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.7.4/AtlasGenesis-0.7.4-x64-en-US.msi) · [SHA-256](https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.7.4/SHA256SUMS.txt)

### Stability and maintenance
- Serialize update requests and reserve download state atomically; report a missing or altered verified installer without launching it.
- When rechecking, remove only the installer staged by this session; preserve unrelated files and personal data.
- Restrict service-worker caching to bundled shell assets and purge only older Atlas-owned caches. Network responses remain usable if cache writes fail.
- Test both Windows MSI locales and require the complete multi-platform test matrix before publishing releases; make screenshot capture version-independent.
- Remove accidentally tracked Python bytecode; align bilingual download links, documentation sources and version metadata. Keep the 0.7.3 visual identity and research records.
- Add offline updater and service-worker regression tests. No new runtime dependencies or network permissions.

## [0.7.3] — 2026-12-15

### Identity and desktop experience
- Original Atlas-inspired celestial bronze illustration, matching vector symbol, generated multi-resolution Windows icon and app PNG.
- Refined light/dark palette, navigation, welcome panel and responsive chat composer, with contrast-conscious controls and reduced-motion support.
- Updated bilingual documentation; a reproducible UI screenshot workflow captures the running local application. The welcome artwork is bundled for offline use.
- Existing memory, research, offline library and updater remain unchanged. No GPU or external image requests at runtime.

## [0.7.2] — 2026-12-15

### Windows updater
- Explicit in-app release check, background download with progress, exact stable version and official GitHub asset validation, bounded size, SHA-256 verification and cleanup on failure.
- Native confirmation before saving and closing Atlas and opening the standard Windows Installer; no silent installation, UAC bypass or SmartScreen bypass.
- Installs the selected language edition (full MSI), maintains the existing user data directory. Code signing remains unconfigured; checksum is not proof of publisher identity.
- No automatic network access by default. New visual identity remains planned.

## [0.7.1] — 2026-12-15

### Cognitive memory
- Integrated bounded topic observations into the existing SQLite database; user turns only, canonical aliases, parent topics, daily deduplication and decay over 90 days.
- Added interest scores (1–10), visible in Knowledge. Topic learning can be disabled and cleared.
- Added opt-in selective evidence retention for recurring/declared topics: short excerpts from allowlisted reference domains, source URL, digest and 30-day expiry; cached evidence can be searched with `evidence:` / `evidências:` and used when fresh research is unavailable.
- Invalidate cached evidence on conflict, correction, source change or explicit refresh; no full page retention or automated execution. Privacy filtering is heuristic; do not enter corporate secrets.
- Preserves existing notes, dialogues, rules, library and the optional signing foundation. No GPU, LLM or paid API.

### Multi-source research
- Added public API connectors for Stack Overflow, Server Fault, Super User and GitHub Issues. Technical queries select a relevant enabled community; Microsoft Learn is prioritized.
- Avoids filling the initial reading budget with one domain when alternatives exist; respects API quota/backoff and bounded gzip decoding.
- New community sources require explicit opt-in for existing always-allow users. Optional SearXNG still requires a trusted HTTPS endpoint with JSON search enabled.
- Community discussion is not official guidance; no paid AI API or GPU is required.

## [0.7.0] — 2026-12-15

### Windows packaging
- Added optional Authenticode signing of the project launchers, native policy DLL and both Windows MSIs; verifies the signature and timestamp before checksum generation.
- Added a fail-closed required-signing build option and signing documentation.
- No signing certificate or trusted provider is provisioned yet; GitHub builds remain unsigned. SmartScreen reputation is not guaranteed.
- First milestone of the 0.7.x development series; adaptive evidence memory integration, in-app updates, the new visual identity and documentation screenshots remain planned.
- Preserves the 0.6.0 personal data, symbolic core and offline collection.

## [0.6.0] — 2026-12-15

### Arquivos no chat e pesquisa com fontes

- Peça diretamente scripts de detecção e remediação do Intune para verificar a imagem do Windows 11. O Atlas oferece prévia, cópia e download. Ele não executa os arquivos.
- Crie uma página HTML, ajuste o tema por conversa, converta tabelas CSV e JSON, conte palavras e monte material de estudo com trechos citados.
- A pesquisa verifica a relação entre a pergunta e cada trecho. A conferência opcional de documentação procura termos específicos. Ela não substitui testes em ambiente piloto.
- As tarefas suportadas são delimitadas. O Atlas continua simbólico e sem modelo de linguagem. O MSI inclui a biblioteca offline em português. Feche o Atlas e faça backup de `%LOCALAPPDATA%\AtlasGenesis` antes da atualização. Os instaladores não são assinados digitalmente.

[Guia prático](https://github.com/sesantanajr/Atlas-Genesis/blob/v0.6.0/docs/memoria-adaptativa.md) · [Examples in English](https://github.com/sesantanajr/Atlas-Genesis/blob/v0.6.0/docs/conversation.md#files-in-chat) · [Créditos do acervo](https://github.com/sesantanajr/Atlas-Genesis/blob/v0.6.0/packaging/offline/CREDITOS.txt)

### Documentation
- Aligned both READMEs, download labels, setup instructions and Wiki pages with the 0.5.0 installers. Added an [offline guide](docs/offline-library.md) and [Wiki publication checks](docs/development.md#publishing-the-wiki).
- Preserved the [original synthesis results](docs/core-results.md) and [resultados em português](docs/resultados-do-nucleo.md) with their experimental scope.

## [0.5.0] — 2026-12-15

### Atlas Genesis · Edição offline

- Biblioteca de 1.111.309 introduções da Wikipédia em português, edição de novembro de 2023. Os dois instaladores incluem a mesma coleção em português.
- Índice local SQLite FTS5, busca sem acentos, comparação de trechos e avaliações por consulta.
- Memória pessoal com observações temporárias, confirmação espaçada, fixação e revisão de valores conflitantes.
- Ensino por arquivos TXT e MD curtos e consulta de cadeias de dependências.
- Execução em CPU, sem modelo generativo. A base de referência ocupa cerca de 923 MB instalada. Mantenha espaço para o instalador e os temporários do Windows.

Feche o Atlas antes de atualizar. Para backup, copie a pasta `%LOCALAPPDATA%\AtlasGenesis`. Os instaladores não são assinados. Confira o SHA-256 no arquivo da publicação.

[Guia prático](https://github.com/sesantanajr/Atlas-Genesis/blob/v0.5.0/docs/memoria-adaptativa.md) · [Créditos da coleção](https://github.com/sesantanajr/Atlas-Genesis/blob/v0.5.0/packaging/offline/CREDITOS.txt) · [English](https://github.com/sesantanajr/Atlas-Genesis/blob/v0.5.0/README.md)

## [0.4.0] — 2026-12-15

### Atlas Genesis · Memória adaptativa

- Conversas pesquisáveis, nova identidade visual e preferências em português e inglês.
- Dedução com regras explícitas, justificativas e detecção de contradições.
- Leitura em RAM, rotas com decaimento, afinidade por assunto e relações compactas no SQLite.
- Política de rotas em Rust no Windows e referência em Python para outras plataformas.
- Revisão opcional de fontes recorrentes durante a ociosidade, desativada por padrão.
- Remoção da ponte generativa. A atualização preserva os bancos de versões anteriores.

Baixe o MSI x64 no idioma desejado e compare seu hash com SHA256SUMS.txt. O MSI não é assinado digitalmente.

[Guia em português](https://github.com/sesantanajr/Atlas-Genesis/blob/v0.4.0/docs/memoria-adaptativa.md) · [English](https://github.com/sesantanajr/Atlas-Genesis/blob/v0.4.0/README.md)

## [Research archive] — v5.0 Phase 0 on application 0.3.0

These notes describe the study and its documentation at the time of measurement. See the [current application](README.md) for current downloads and behaviour.

Phase 0 examined the v5.0 proposal against the code with pre-registered
hypotheses, small prototypes and real measurements. Everything below is
**experimental**. The controlled reasoning subset is available in chat as of 0.4.0. Index: [research/v5-phase0/README.md](research/v5-phase0/README.md).

### Added
- **CIR v0.1** (`atlas_genesis.cir`), a cognitive intermediate representation.
  - Facts with strong negation, Horn rules, queries and goals, each kept with
    its sentence, language and source.
  - A deductive reasoner over them: semi-naive forward chaining, open world,
    four answer values (true, false, both, unknown).
  - Contradictions are reported and stay local. Budgets answer "unknown
    (incomplete)".
  - Every answer has an explanation down to the user's sentences. Facts are
    bitemporal.
- **A controlled semantic compiler** for pt-BR and English
  (`atlas_genesis.cir.semantic`). It reads only what its grammar covers and
  abstains otherwise, with the reason. A session (`atlas_genesis.cir.session`)
  answers in the user's language.
- **Concept formation** (`atlas_genesis.concepts`).
  - Concepts are typed ACR predicates synthesised from positive and negative
    examples.
  - Questions are chosen by a committee of hypotheses. Refinement uses
    counterexamples.
  - A concept is validated on held-out values. A validated concept can be
    promoted through the evolution gate, so it becomes a skill new tasks can
    use.
- **Binary hyperdimensional computing** (`atlas_genesis.representation.hdc`),
  used as a baseline and to test the v4.0 premises about hypervectors. Nothing
  in the solve path uses it.
- `AtlasGenesis.adopt()` sends one externally proposed library change through
  the evolution gate. `compute.meter.current_rss_mb()` reads the current
  resident memory.
- **Phase 0 runner** `benchmarks/phase0_v5.py`, its sentence set and the
  generated [report](experiments/phase0-v5/REPORT.md).
  - Supported: H11, H12, H13 (b), H14 (a), H15 (a, b, d), H16 (a–c), H18.
  - Not supported: H13 (a), the v4.0 premise that a typo keeps ≥ 0.82
    similarity, and H17, where one of three concepts stayed at 65 %.
- Docs:
  - review, hypotheses, reconciliation, feasibility, contracts, benchmark
    protocol and roadmap in [research/v5-phase0/](research/v5-phase0/);
  - ADRs [0014](docs/adr/0014-v5-programme-amendment.md),
    [0015](docs/adr/0015-cir-and-deduction.md) and
    [0016](docs/adr/0016-concepts-as-synthesized-predicates.md), all
    *Proposed*;
  - a threat-model delta in [docs/security.md](docs/security.md): T10–T12,
    C14 and N11.
- Tests: `test_cir.py`, `test_concepts.py`, `test_hdc.py`.

### Changed
- The README, in both languages, and the wiki now open with a short v5.0
  Phase 0 note. The wiki has a new page, *v5 Phase 0*, linked from its sidebar.

### Fixed
- The download buttons in the README and the wiki read "MSI 0.2.0" while they
  linked to the 0.3.0 installers. They now read "MSI 0.3.0".
- The README intro, the wiki's home pages and the wiki footer still presented
  0.1.0 as the current version.

### Found, not yet fixed
These are listed for the next phase in the
[reconciliation](research/v5-phase0/reconciliation.md) §7.
- Deduplicating episodes during consolidation can delete the row that holds a
  refutation. Recall then returns the refuted program again (reproduced).
- Search results are stored as `verified` before any feedback.
- Every proposal is created with risk `low`, so the human-approval path is
  never taken in practice.
- `test_protected_targets_are_forbidden` does not check `supervision`.

## [0.3.0] — 2026-12-14

Research, a knowledge base with sources, and learning from mistakes.

### Added
- **Research with consent** (`atlas_research`, a new host package): questions
  about the world ("pesquise sobre Intune e me ensine como configurar uma
  política de conformidade", "o que é BitLocker?", "aprenda com https://…")
  are researched in free public sources — DuckDuckGo, Microsoft Learn,
  Wikipedia, optionally your own SearXNG — after you allow it (*Always ask* by
  default; *Allow* and *Off* on the Knowledge page). Up to 4 pages are read
  (1–8), then the most promising links of those pages, the way a person goes
  from an overview to the procedure.
- **Knowledge base** (`atlas_genesis.knowledge`, in the same SQLite memory):
  pages become typed passages (steps, notes, tables, prose), indexed with
  BM25 and a pt↔en glossary of about 135 IT terms. The same question later is
  answered from memory, saying when it was studied.
- **Lessons with sources**: title, summary, prerequisites, numbered steps,
  "watch out" notes, numbered sources with date and trust, related pages and
  "how I learned". Every sentence comes from a source or from you. Confidence
  is computed from evidence and capped at 90 % until you confirm an answer.
- **Learning from mistakes**: "ajudou" / "está errado" adjust passage counts,
  per-site trust (Beta) and an online ranker over eight named features. The
  reason picks the repair: another subject (asks how you would put it and
  remembers it), out of date (marks stale, researches again), unreliable
  source (distrusts the site, researches without it), a wrong step
  ("passo 2: …", shown corrected in every later lesson), or your own
  correction ("correção: …", shown first from then on). An error journal,
  a study queue ("estude as pendências") and "esqueça o que aprendeu sobre X".
- **Knowledge page** in the app: pages studied, lessons, recent success
  (your ratings), what was learned from errors, your corrections, internet
  settings, sources and trust, study queue, recent lessons, studied pages and
  the ranker's weights.
- **Conversation**: research progress card (searching → reading → following
  links), consent card, lesson card with feedback buttons, "how are you"
  small talk, a "pesquise sobre …" suggestion when a message is not
  understood, new examples on the start screen and in help.
- **Self-test** of the installed app: HTTPS root certificates and an offline
  research of a sample page (consent, three steps, feedback, answer from
  memory) — 16 checks.
- Docs: [research.md](docs/research.md), [ADR-0013](docs/adr/0013-research-knowledge-and-learning-from-errors.md),
  research controls in [security.md](docs/security.md).

### Changed
- Questions about yourself ("quando é a reunião?") are answered from your
  facts and are not researched unless you say "pesquise …".
- Messages it does not understand are never researched implicitly; a
  suggestion chip offers the research instead.
- Older conversation history keeps the text of lessons, not their full cards
  (the last 30 entries keep everything).
- The MSI includes `atlas_research`; the Python package includes it too.

### Security
- Network access only in the host package, after consent, to public addresses
  on ports 80/443, re-checked on every redirect and against the address
  actually connected (DNS rebinding); robots.txt, one request per second per
  site, 3 MB per page, text types only, no cookies, generic user agent. Page
  text is data: rendered with `textContent`, http(s)-only links opened outside
  the app.

### Verified
- 161 automated tests (41 new), on Python 3.14 and 3.13; static security test
  unchanged.
- A real research run for the Intune question (this server, 2026-12-14): the
  search engines returned overview pages; following links reached Microsoft's
  "Criar políticas de conformidade do dispositivo no Microsoft Intune"; six
  pages read in 9.3 s; lesson with 11 steps and two cited sources. DuckDuckGo
  answered this data-center address with a human check and was paused, as
  designed.
- The same flow in a real browser (consent → progress → lesson → "está
  errado" → step fix → Knowledge page, light and dark themes): no console
  errors.

## [0.2.0] — 2026-12-14

Conversation, a language that grows with its user, and a Windows app.

### Added
- **Conversation** (`atlas_genesis.dialogue`): talk to Atlas Genesis and give it
  commands in Portuguese or English. Deterministic and symbolic — no language
  model, no tokens, no network. Every answer shows how the message was
  understood (intent, rule, reading confidence).
  - Learn tasks from examples written as prose ("transforme [1, 2] em [2, 1] e …")
    or as `input -> output`; answer ambiguity questions; apply, explain, judge.
  - **Skills**: a verified program, once named ("chame isso de espelhar"),
    becomes a new verb.
  - **Learned phrases**: after a message it did not understand,
    "quero dizer <command>" stores the message as a pattern over its data.
  - **Shortcuts**: "quando eu disser X, faça Y".
  - **Facts** in the semantic memory with validity time: a newer statement closes
    the older one; secrets are refused.
  - Built-in verbs, safe arithmetic, time, date, status, help.
  - Computer commands as action descriptors; destructive requests refused and audited.
- **Conversation page** in the app (now the home page), with options, feedback
  buttons, reasoning details, confirmation of web sites, the learned-language
  view, optional read-aloud with local voices.
- **Optional language bridge** to a local Ollama model: off by default,
  loopback only, advisory (it cannot execute anything).
- **Windows app** (`atlas_desktop`): an Edge app window over the loopback
  server, fixed-list actions (apps, known folders, web sites after
  confirmation, system information), the `atlas` terminal command and
  `--selftest`.
- **MSI installer** (`packaging/windows`): Python embeddable runtime with a
  pinned SHA-256, native launchers, Start menu and desktop shortcuts, `atlas` on
  PATH, pt-BR and en-US builds. The `windows-msi` workflow builds, installs,
  self-tests and uninstalls it on every pull request; releases only on `v*` tags.
- Docs: [conversation](docs/conversation.md), [Windows app](docs/windows-app.md),
  [ADR-0012](docs/adr/0012-conversation-and-windows-app.md); tests
  `test_dialogue.py` and `test_desktop.py`.

### Changed
- The app is branded Atlas Genesis (Atlas Lab remains the name of its pages).
- The static safety test bans the `eval`/`exec`/`compile` built-ins only;
  `re.compile` is allowed.

## [0.1.0] — Research prototype

> The prototype used version 0.1.0 in its package metadata. No release or tag was published for that version.

First research prototype: a CPU-first, standard-library-only implementation
of one integrated cognitive runtime that solves tasks given as examples,
remembers, compiles experience into validated abstractions and measures the
effort it spends.

### Added

- **Atlas Cognitive Representation (ACR)** — typed combinator expressions as
  immutable tuples; polymorphic first-order type system with unification,
  type anti-unification and signature generalisation; lossless s-expression
  syntax; content-addressed concept ids; 61 pure base operators (integer
  arithmetic, predicates and logic, polymorphic sequence operations,
  higher-order operators and combinators, character operations); closure
  compilation without `eval`/`exec`; sandbox value limits
  (`MAX_INT = 10**9`, `MAX_LEN = 256`, `MAX_RANGE = 64`).
  ([ADR-0003](docs/adr/0003-acr-typed-combinators.md))
- **Reasoning** — resumable, typed bottom-up enumerator with observational
  equivalence and probe-based fingerprints for function values, deterministic
  candidate counting and a bank-size cap
  ([ADR-0004](docs/adr/0004-bottom-up-enumeration-with-oe.md)); Elastic
  Cognitive Engine with recall → reuse → tiered search, CPU deadline and
  policy caps, alternative-solution search, ambiguity detection with a
  disambiguating query, and honest failure reports with the closest partial
  hypothesis. Optional verification of reused procedures against competing
  hypotheses (`verify_reuse`, off by default; per-solve overrides through
  `atlas.solve(task, **engine_options)`).
- **Adaptive Cognitive Compilation** — candidate templates from sub-programs
  and pairwise anti-unification; MDL scoring with a `min_tasks` reuse
  requirement; greedy selection; polymorphic signature inference from use
  sites; compiled, versioned, immutable `Library` with archival of unused
  abstractions ([ADR-0005](docs/adr/0005-mdl-antiunification-library-learning.md)).
- **Controlled evolution and security** — `Proposal` → authorization →
  sandboxed evaluation on validation tasks → promotion, rejection or pending
  approval; zero-regression and measurable-benefit rule; frozen `Policy` with
  fingerprint tamper check, protected targets and risk levels
  (auto / human / forbidden); rejected-template memory; revisiting failed
  tasks after promotions; rollback to any stored library version
  ([ADR-0006](docs/adr/0006-empirical-evolution-gate.md),
  [security guide](docs/security.md)).
- **Universal Cognitive Substrate and memory** — SQLite store (WAL) with
  nodes, edges, facts, episodes, library versions, proposals, metadata and a
  hash-chained audit log ([ADR-0007](docs/adr/0007-sqlite-substrate.md));
  episodic recall and reuse by type signature; semantic facts with epistemic
  status, provenance, confidence and validity intervals; contradictions kept
  and flagged, then resolved by weight of evidence; temporal succession for
  functional predicates; episode deduplication; persistence across restarts.
- **Metacognition** — logistic calibrator with a documented prior and online
  updates from feedback; Brier score, calibration error and reliability
  tables; per-(domain, tier) strategy monitor that can stop escalation early
  (disabled by default). No claim of awareness or experience is made.
- **World model** — action effects induced as ACR programs from
  interventions, active experiments on ambiguity (reused procedures are
  verified, so prior experience cannot replace an experiment), prediction, multi-step
  simulation, breadth-first planning and counterfactual comparison
  (deterministic, fully observable environments).
- **Language interface** — controlled example syntax parsed with
  `ast.literal_eval` (data only) and English rendering of programs from
  operator glosses ([ADR-0009](docs/adr/0009-language-as-interface.md)).
- **Curriculum** — procedural task generators for integer lists, strings,
  integers and grids, with a structured (latent motifs) and a control
  (primitives only) distribution; disjoint train / validation / test splits by
  program.
- **Runtime and measurement** — CPU-first resource profiles `tiny-2gb`,
  `small-4gb`, `medium-8gb`, `reference-12gb` (default), `large-16gb` and
  `test` ([ADR-0010](docs/adr/0010-cpu-first-profiles.md)); meters for CPU
  time, wall time, peak resident memory, traced memory, storage and RAPL
  energy where readable (unmeasurable quantities reported as `None`).
- **Validation** — Cognitive Efficiency Index profile (quality, effort,
  resources, ratios, anytime curve and area under it, paired bootstrap);
  experiment harness with the conditions `baseline`, `memory_only`,
  `atlas_full`, `atlas_ungated` and `atlas_single_task`.
- **Benchmarks** — `benchmarks/run_benchmarks.py` (cumulative, transfer,
  control, few-shot and resource-profile experiments, with full-cost
  accounting of consolidation and of the evolution gate), `benchmarks/ablation_oe.py`,
  `benchmarks/measure_memory.py` and `benchmarks/make_report.py` (report,
  summary and figures regenerated from raw results).
- **Results of the v0.1 run** (2026-12-14) — raw per-task records for 29
  jobs in `experiments/results/raw/`, the generated
  [report](experiments/results/REPORT.md) and `SUMMARY.json`, and the figures
  in `docs/assets/`. The hypothesis statuses are in
  [research/hypotheses.md](research/hypotheses.md).
- **Interfaces** — command-line interface (`solve`, `learn`, `stats`,
  `abstractions`, `history`, `rollback`, `profiles`) and the Python API
  (`AtlasGenesis`, `AtlasConfig`, `Task`, `SolveResult`); runnable examples
  (`quickstart.py`, `cumulative_learning.py`, `world_model_demo.py`,
  `knowledge_memory.py`).
- **Tests and CI** — unit tests for every subsystem and static safety tests
  (no network, process, threading, serialization or dynamic-import modules in
  the package; no dynamic code execution; no indirect process creation;
  `ctypes` confined to the memory meter; no I/O operators); GitHub Actions on
  Linux (Python 3.9, 3.11, 3.13),
  Windows and macOS (3.13).
- **Documentation** — README in English and Brazilian Portuguese, technical
  documentation and guides in `docs/`, architecture decision records
  ([docs/adr](docs/adr/README.md)), research notes in `research/`, and the
  source of the GitHub wiki in `wiki/`.
- **Atlas Lab** — the project's local test app (`python -m atlas_lab`, or
  `atlas-lab` once installed). See the [guide](docs/lab.md) and
  [ADR-0011](docs/adr/0011-local-lab-app.md).
  - What you can do: teach tasks by example; read the program, strategy,
    effort and calibrated confidence; answer ambiguity questions; give
    feedback; run programs on new inputs.
  - Consolidation, on request or automatically when the app is idle, always
    through the evolution gate.
  - Curriculum training with an automatic teacher, and a controlled learning
    test of the current memory against an empty one on unseen tasks, with
    bootstrap confidence intervals.
  - Views of effort over time, strategy share, calibration, the library
    timeline, abstractions, episodes, versions with restore, gate decisions,
    the audit chain, the policy and the limits.
  - How it is built: a separate package, so the core keeps no network or
    threading code. Standard-library HTTP server bound to loopback only;
    request guards against cross-site requests and DNS rebinding; a strict
    Content-Security-Policy; one worker thread owning the cognitive system;
    read-only views.
  - The web app: no build step, Portuguese and English, light and dark
    themes, installable as a progressive web app.
  - Tested end to end in `tests/test_lab.py`. CI also checks that the
    installed package ships the web app.
- **Core additions for hosts such as Atlas Lab:**
  - read-only memory: `Memory(path, readonly=True)` and
    `Substrate(path, readonly=True)`, through SQLite `mode=ro`;
  - queries: `Memory.episode`, `timeline`, `confirmed_tasks`,
    `library_versions`, `library_at`, `proposals` and `audit_log`;
  - `AtlasGenesis.feedback_episode` and `record_operator_action`;
  - `SolveResult.query_options`, the candidate answers to an ambiguity
    query, which the CLI now prints;
  - `parse_inputs` in the controlled language.

### Known limitations

- Research prototype for a single user; not a product and not a claim of
  general intelligence.
- Atlas Lab has no authentication: any process on the computer can use it
  while it runs. It is meant for a single-user machine, and its port must not
  be exposed beyond loopback ([security N10](docs/security.md#what-is-not-guaranteed)).
- Evaluated only on procedurally generated toy domains (integer lists,
  strings, small integers, small grids); not yet on external benchmarks such
  as ARC-AGI.
- Search reaches only short programs (at most 12–16 nodes on the named
  profiles, with an abstraction counting as one node) and runs at CPython
  speed; longer solutions depend on learned abstractions.
- No neural components and no learned search guidance
  ([ADR-0008](docs/adr/0008-no-neural-component-v0-1.md)).
- ACR has no lambdas and no recursion; observational equivalence on function
  values is approximate (probe-based) and can merge functions that differ
  outside the probes.
- Library learning is greedy and pairwise, with first-order templates of at
  most 3 holes and hand-set thresholds.
- The evolution gate decides on small validation sets; human approval is not
  implemented end to end (`pending_approval` is only recorded).
- The audit chain is not anchored externally; the database is trusted on
  load; limits are enforced in Python, not by an OS sandbox; task input sizes
  are not limited (see [docs/security.md](docs/security.md#what-is-not-guaranteed)).
- The world model covers deterministic, fully observable environments whose
  states are ACR values.
- Reuse accepts a stored procedure that fits the examples without searching
  for competing hypotheses unless `verify_reuse` is on; the benchmark report
  measures the precision of such answers.
- The language interface accepts only the controlled example syntax and
  renders English only.
- The calibrator starts from a hand-set prior and learns from limited
  feedback.
- Energy is measured only on Linux machines with a readable RAPL counter.
- Effort figures are comparable only within one code version (operators,
  constants, probes and operator order all change candidate counts).
- No database schema versioning or migration.
- Some targets of the specification cannot be evaluated in v0.1 — for
  example, reductions in external-token use, since the core uses no tokens at
  all.
- Negative results of the v0.1 run:
  - The effort saving is concentrated in hard tasks, and the median task is no
    cheaper.
  - The evolution gate consumed 58 % of all effort in the main experiment, with
    no measurable benefit over the ungated ablation at this scale.
  - The `min_tasks` threshold had no effect.
  - A library learned on lists did not transfer to other domains and made
    their search slightly more expensive.
  - Gains on the control distribution were as large as on the structured one.
- Measured results, positive and negative, are in
  [experiments/results/REPORT.md](experiments/results/REPORT.md).

[Unreleased]: https://github.com/sesantanajr/Atlas-Genesis/compare/v0.8.0...main
[0.8.0]: https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.8.0
[0.7.4]: https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.7.4
[0.6.0]: https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.6.0
[0.5.0]: https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.5.0
[0.4.0]: https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.4.0
[Research archive]: research/v5-phase0/README.md
[0.3.0]: https://github.com/sesantanajr/Atlas-Genesis/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/sesantanajr/Atlas-Genesis/releases/tag/v0.2.0
[0.1.0]: https://github.com/sesantanajr/Atlas-Genesis
