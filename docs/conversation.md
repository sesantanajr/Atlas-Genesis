# Conversation — talking to Atlas Genesis

Atlas understands a controlled set of phrases in Portuguese and English. Use **Conversation** in the app, the `atlas` terminal command or the `atlas_genesis.dialogue` package. Local replies use explicit rules, stored examples and extracts. No generative model or inference service is needed.

- Search the installed [collection](offline-library.md) with `offline: fotossíntese`. Its source and edition date accompany the answer.
- Send `teach: project database = SQLite`, then `project database?`. The personal notebook survives a restart. A conflicting value requires a decision in Library.
- [Public web research](research.md) asks permission by default. In **Knowledge → Internet**, choose **Off** for local use. New pages are indexed temporarily. Questions, ratings, corrections and selected relations can persist.
- Start a new chat for a fresh history and logic context. Notes, skills, preferences and general facts remain shared. Personal data is stored locally without application-level encryption.

## What is different: a language that grows

Most assistants come with a fixed vocabulary or a model trained on someone
else's text. Atlas Genesis starts with a small vocabulary and **grows a
language with its user**, in three ways. Each one is stored, audited and
reversible.

| You say | What Atlas does | What it becomes |
|---|---|---|
| `transforme [1, 2, 3] em [3, 2, 1] e [4, 5] em [5, 4]` | searches for the smallest verified program that explains the examples: `(reverse x0)` | an episode in memory, with effort and calibrated confidence |
| `chame isso de espelhar` | stores the program as a **skill** | a new verb: `espelhar [7, 8, 9]` → `[9, 8, 7]` |
| `organiza pra mim [3, 1, 2]` → *not understood* → `quero dizer ordene [3, 1, 2]` | learns the **phrase pattern** `organiza pra mim …` = `ordene …` | `organiza pra mim [9, 4, 7]` now works with any data |
| `quando eu disser bom dia, diga que horas são` | stores a **shortcut** | `bom dia` answers with the time |

Skills are programs in the [ACR](acr-specification.md): typed, total and
checked on every example before they are kept. A phrase pattern keeps the
places of the data (`§`) and maps them onto the command, so it generalises to
new values instead of remembering one sentence.

The *Learned language* button of the Conversation page lists everything
learned this way.

## What it understands

Messages are matched by ordered rules over a *skeleton* of the message: the
text folded to lower case without accents, with every data literal (lists,
grids, text in quotes, integers) replaced by `§`. Literals are read with
`ast.literal_eval`, so data is never executed.

| Intent | Examples (pt-BR / en) |
|---|---|
| learn from examples | `[1, 2] -> [2, 1]; [3, 4, 5] -> [5, 4, 3]` · `turn "abc" into "ABC" and "oi" into "OI"` |
| answer an ambiguity question | when several programs fit, Atlas asks for the output of one input; click an option or type it |
| apply the last rule | `e para [9, 8]?` · `what about [1, 2]?` · a bare `[5, 6]` |
| name / use / list / forget a skill | `chame isso de X` · `X [1, 2]` · `meus comandos` · `esqueça X` |
| built-in verbs | `ordene`, `inverta`, `some`, `o maior de`, `maiúsculas`, `sem repetidos`, `dobre`, `os pares de`… (`sort`, `reverse`, `sum`, `uppercase`, …) |
| feedback | `certo` / `errado` (`right` / `wrong`): calibrates confidence; a wrong solution is never reused |
| explain | `explique` · `why`: program, controlled-English description, strategy, effort |
| remember / recall / forget facts | `lembre que a reunião é às 15h` · `quando é a reunião?` · `o que você lembra?` · `esqueça a reunião` |
| shortcuts and phrases | `quando eu disser X, faça Y` · `quero dizer …` (`when I say X, do Y` · `I mean …`) |
| arithmetic | `quanto é 15% de 240?` · `2 elevado a 10` · `what is 7 * 6?` |
| consolidate | `consolide` · `consolidate`: compiles experience into abstractions through the evolution gate |
| computer commands | `abra a calculadora` · `abra a pasta Downloads` · `abra github.com` · `como está o computador?` |
| navigation | `vá para a página de memória` · `go to the memory page` |
| time, date, status, help | `que horas são?` · `que dia é hoje?` · `o que você aprendeu?` · `ajuda` |
| web research and lessons | `pesquise sobre X` · `me ensine como …` · `o que é …?` · `aprenda com https://…` (`research X` · `teach me how to …` · `what is …?`) |
| feedback on a lesson | `ajudou` · `está errado` · `passo 2: …` · `correção: …` · `pesquise de novo` (`it helped` · `that's wrong` · `step 2: …`) |
| what it learned | `o que você aprendeu sobre X?` · `o que aprendeu com os erros?` · `estude as pendências` · `esqueça o que aprendeu sobre X` |

When nothing matches, Atlas says so, suggests close commands — including
"pesquise sobre …" for the words it did not understand — and invites the
correction `quero dizer …`. It does not guess, and it does not search the
internet on its own: research starts only from an explicit request or a
question, and asks for permission by default.

## Facts

Facts go to the semantic memory of the core (`facts` table), with source
`user`, epistemic status `reported` and a validity time. A newer statement
about the same subject (`a reunião é às 16h`) **closes the old one in time**
instead of overwriting it: the history stays. Forgetting marks facts obsolete.
Passwords, tokens, card numbers and personal documents are refused.

## Commands to the computer

The dialogue core only **describes** actions; it has no operating-system
code. The host carries them out from fixed tables
([atlas_desktop/actions.py](../atlas_desktop/actions.py)):

- **apps**: Notepad, Calculator, File Explorer, Paint, Settings, Task Manager,
  Control Panel, Snipping Tool, the browser;
- **folders**: Downloads, Documents, Desktop, Pictures, Music, Videos, home;
- **web sites**: `http`/`https` only, and only after the user presses
  *Open* (the token is single-use and expires in 10 minutes);
- **system information**: memory, disk, processors (read only).

Shutting down, restarting, deleting, installing, formatting, registry edits
and opening a terminal or PowerShell are **refused** by the core, and the
refusal is written to the audit log. Every executed action is audited too.

## Controlled deduction and personal memory

Send `logic: Every production server is critical.`, then `logic: web-02 is a production server.`,
then `logic: Is web-02 critical?` and `Why?`. The equivalent Portuguese prefix is
`lógica:`. Each chat owns its proof context. Explicit skills and general facts
are shared. A new chat does not erase the shared memory.
[Guia prático em português](memoria-adaptativa.md).

## Voice

*Read answers aloud* uses the speech synthesis of the browser window, which on
Windows uses the voices installed locally. Speech recognition is not offered:
in Edge and Chrome it sends audio to an online service.

## API

The Conversation page uses these endpoints of the loopback server (same
request guards as the rest of [Atlas Lab](lab.md)):

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/chat` | `{message, lang?, thread?}` → job whose result is the reply |
| POST | `/api/chat/confirm` | `{token, lang}` → carries out a confirmed action |
| GET | `/api/chat/history` | saved history for this chat, up to 300 messages |
| GET | `/api/chat/skills` | skills, shortcuts and learned phrases |
| POST | `/api/chat/clear` | clears this chat's history and logic context. Shared memory remains |
| GET/POST | `/api/chats` | list chats or create one, pass its `thread` to chat and history |
| GET | `/api/brain` | profile, routes, relations and recheck state |
| POST | `/api/profile` | set voice, level, format and interests |
| POST | `/api/bye` | a window is closing (the desktop app stops when none is left) |

## Python

```python
from atlas_genesis import AtlasGenesis
from atlas_genesis.dialogue import Conversation

with AtlasGenesis("atlas.db") as atlas:
    talk = Conversation(atlas)
    print(talk.handle("transforme [1, 2, 3] em [3, 2, 1] e [4, 5] em [5, 4]")["text"])
    print(talk.handle("chame isso de espelhar")["text"])
    print(talk.handle("espelhar [7, 8, 9]")["text"])
```

`handle(message, lang=None, act=None)` returns a JSON-ready reply; `act`
receives the reply when it carries actions, before the turn is stored.

## Limits

- The vocabulary is small and rule-based. It understands what it was built
  to understand, plus what you teach it; it does not understand arbitrary
  prose. This is a deliberate trade: every interpretation is inspectable.
- Lessons are extractive: they repeat what the sources say, with citations;
  they do not write new text or reconcile sources that disagree
  ([research.md](research.md#limits)).
- Learning by example inherits the limits of the core: small programs over
  lists, text, integers and grids ([whitepaper](whitepaper.md)).
- The conversation layer is engineering, not a scientific result: no
  hypothesis of the programme is claimed to be supported by it.
