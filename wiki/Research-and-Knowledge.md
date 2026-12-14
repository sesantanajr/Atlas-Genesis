# Research and Knowledge — it researches, learns, and learns from its mistakes

*Português abaixo.*

Since **0.3**, when Atlas Genesis does not know something it **researches**
free public sources (with your permission), **reads** the pages, **keeps**
what it read and answers with a **lesson that cites its sources**. When you
say what was wrong, it **learns from the mistake** and the next answer
changes. There is still no language model and no paid API: every sentence of
a lesson is a sentence of a page it read, or of a correction you taught it.

<p align="center">
  <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/AtlasGenesis-0.3.0-x64-en-US.msi"><img src="https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/download-msi-en.svg" alt="Download Atlas Genesis 0.3.0 for Windows (MSI x64, English)" width="320"></a>
  <br>
  <sub><a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/AtlasGenesis-0.3.0-x64-pt-BR.msi">Portuguese installer</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases">All releases</a></sub>
</p>

## The loop

| Step | What happens |
|---|---|
| 1. Understand | the question is classified (how to, what is, why, list, compare) and turned into a query and a topic |
| 2. Memory first | if it already studied the subject well enough, it answers from memory and says when it studied it |
| 3. Ask | otherwise it asks before using the internet (*Always ask* is the default; *Allow* and *Off* are on the Knowledge page) |
| 4. Search | DuckDuckGo, Microsoft Learn (Microsoft subjects), Wikipedia, optionally your own SearXNG |
| 5. Read | up to 4 pages, then the most promising links inside them — an overview page usually links to the procedure |
| 6. Keep | pages become passages (steps, notes, tables, prose) in the same SQLite memory, indexed with BM25 and a Portuguese↔English glossary |
| 7. Answer | a lesson: summary, prerequisites, numbered steps, warnings, numbered sources with date and trust |
| 8. Learn | "it helped" / "that's wrong" adjust the passages, the trust in each site and the ranker's weights |

## Learning from mistakes

| You say | It does |
|---|---|
| *it helped* | trusts those passages and their site more |
| *that's wrong* | stops using those passages for this subject and asks why |
| *another subject* | blocks those pages for this question and asks how you would put it |
| *out of date* | marks the pages stale and researches again |
| *unreliable source* | distrusts the site and researches without it |
| *step 2: …* | stores the corrected step and shows it, marked "corrected by you", in every later lesson |
| *correction: …* | stores your answer and shows it first from then on |

Ask "what did you learn from your mistakes?" for the error journal. The
**Knowledge** page shows the pages studied, lessons, your ratings, the error
journal, your corrections, sources and trust, the study queue and the ranker's
weights. "Forget what you learned about X" deletes a topic.

## Safety and privacy

- The cognitive core still has no network code; research is a separate
  package (`atlas_research`), used only after your consent.
- Only the question text leaves the computer (as a search query), with a
  generic user agent and no cookies. Questions about you are answered from
  your facts and not researched unless you say "research …".
- Only public addresses on ports 80/443, checked again on every redirect and
  after connecting (DNS rebinding); robots.txt, one request per second per
  site, 3 MB per page.
- Page text is data: nothing in it is executed or obeyed.

## Limits

Pages that need JavaScript, PDFs and videos are not read. Lessons are
extractive: they do not write new text or reconcile sources that disagree.
DuckDuckGo often asks data-center addresses for a human check; Atlas pauses
it for 10 minutes and never bypasses it.

Full guide: [docs/research.md](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/research.md) ·
Decision: [ADR-0013](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0013-research-knowledge-and-learning-from-errors.md) ·
Security: [docs/security.md](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/security.md)

---

## Em português

Desde a **0.3**, quando não sabe algo, o Atlas Genesis **pesquisa** em fontes
públicas e gratuitas (com a sua permissão), **lê** as páginas, **guarda** o
que leu e responde com uma **lição que cita as fontes**. Quando você diz o que
estava errado, ele **aprende com o erro** e a próxima resposta muda. Continua
sem modelo de linguagem e sem API paga.

```text
você  > pesquise sobre intune e me ensine como configurar uma politica de conformidade
atlas > Vou pesquisar …   [Pesquisar agora · Sempre permitir · Não]
atlas > Criar políticas de conformidade do dispositivo no Microsoft Intune
        Antes de começar · Passo a passo (11 passos) · Atenção · Fontes [1] [2]
        [Ajudou] [Está errado] [Corrigir um passo] [Pesquisar de novo]
você  > está errado
atlas > O que estava errado?  [Era outro assunto · Está desatualizado · Um passo está errado · A fonte não é confiável · Vou escrever a correção]
você  > passo 2: Selecione Dispositivos > Conformidade
atlas > Aprendi com o erro: passo 2 corrigido …
```

| Você diz | Ele faz |
|---|---|
| pesquise sobre X · me ensine como … · o que é …? · aprenda com https://… | pesquisa (pedindo licença) e responde com uma lição |
| ajudou · está errado | ajusta a confiança nos trechos, nos sites e no critério de escolha |
| era outro assunto · está desatualizado · a fonte não é confiável | conserta do jeito certo para cada motivo |
| passo 2: … · correção: … · quero dizer … | guarda a sua correção e passa a usá-la |
| pesquise de novo · estude as pendências | pesquisa outra vez · estuda as perguntas que ficaram sem resposta |
| o que você aprendeu sobre X? · o que aprendeu com os erros? | mostra o que sabe e o diário de erros |
| esqueça o que aprendeu sobre X | apaga o assunto |

A página **Conhecimento** do app mostra tudo: páginas estudadas, lições,
acerto recente (as suas avaliações), o que aprendeu com os erros, as suas
correções, a internet (perguntar sempre / permitir / desligada), fontes e
confiança, fila de estudo e os pesos do critério.
