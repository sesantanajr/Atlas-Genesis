# Conversation — talking to Atlas Genesis

Version 0.2 adds a way to **talk to Atlas Genesis and give it commands**, in
Brazilian Portuguese or English. It is the *Conversation* page of the app, the
`atlas` terminal command and the `atlas_genesis.dialogue` package.

It is not a chatbot wrapped around a language model. The conversation is
symbolic and deterministic, like the rest of the core:

- no language model, no tokens, no network;
- every answer says **how the message was understood**: the intent, the rule
  that recognised it and how sure that reading is;
- anything that is learned goes to the same memory, the same library and the
  same audit log as the rest of the system.

Version 0.3 adds **research**: questions about the world ("pesquise como
criar uma política de conformidade no Intune", "o que é BitLocker?") are
researched in public sources with your permission and answered with a lesson
that cites them; "ajudou", "está errado" and corrections teach it. See
[research.md](research.md).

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
| research and lessons (v0.3) | `pesquise sobre X` · `me ensine como …` · `o que é …?` · `aprenda com https://…` (`research X` · `teach me how to …` · `what is …?`) |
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

## Optional language bridge

For free-form small talk, messages Atlas does not understand can be handed to
a model the user already runs **on the same computer** with
[Ollama](https://ollama.com). The bridge ([atlas_lab/bridge.py](../atlas_lab/bridge.py)):

- is **off by default** (*Voice and bridge* → *Language bridge*);
- accepts loopback addresses only (`127.0.0.1`, `::1`, `localhost`) and
  bypasses proxies;
- is **advisory**: its answers are labelled with the model's name and it
  cannot execute anything. Learning, memory and actions stay with the core.

The core package still contains no network code; the bridge belongs to the app.

## Voice

*Read answers aloud* uses the speech synthesis of the browser window, which on
Windows uses the voices installed locally. Speech recognition is not offered:
in Edge and Chrome it sends audio to an online service.

## API

The Conversation page uses these endpoints of the loopback server (same
request guards as the rest of [Atlas Lab](lab.md)):

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/chat` | `{message, lang?}` → job whose result is the reply |
| POST | `/api/chat/confirm` | `{token, lang}` → carries out a confirmed action |
| GET | `/api/chat/history` | last messages (kept in memory, at most 300) |
| GET | `/api/chat/skills` | skills, shortcuts and learned phrases |
| POST | `/api/chat/clear` | clears the history (not what was learned) |
| GET/POST | `/api/bridge` | bridge settings (`?probe=1` lists local models) |
| POST | `/api/chat/bridge` | asks the bridge, when enabled |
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
