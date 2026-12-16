# Conversation — talking to Atlas Genesis

Atlas understands a controlled set of phrases in Portuguese and English. Use **Conversation** in the app, the `atlas` terminal command or the `atlas_genesis.dialogue` package. Local replies use explicit rules, stored examples and extracts. No generative model or inference service is needed.

- Search the installed [collection](offline-library.md) with `offline: fotossíntese`. Its source and edition date accompany the answer.
- Send `teach: project database = SQLite`, then `project database?`. The personal notebook survives a restart. A conflicting value requires a decision in Library.
- [Public web research](research.md) asks permission by default. In **Knowledge → Internet**, choose **Off** for local use. New pages are indexed temporarily. Questions, ratings, corrections and selected relations can persist.
- Start a new chat for a fresh history and logic context. The local project's Library notes, preferences and goals remain available. Personal data is stored locally without application-level encryption.

## Files in chat

Ask for the result directly. Local builders prepare supported files from the request. You can preview, copy or download them. Atlas never runs these drafts. With permission, it can check for expected terms on specific documentation pages. Matches show what was found. They cannot validate a script in your environment.

| Ask | Output |
| --- | --- |
| `Create a Windows 11 maintenance script for Intune remediation` | Detection and remediation PowerShell files for Windows component store health |
| `Create a PowerShell inventory script for Windows in CSV` | OS version and free disk space in a new CSV |
| `Create a Python CSV to JSON converter without duplicates` | UTF-8 flat table conversion. Reverse direction and semicolon delimiters supported. |
| `Write JavaScript code to count words` | Node.js text statistics. Python is also supported. |
| `Create an HTML portfolio titled "My work" with a dark theme` | A responsive HTML page with local CSS and optional contact section. A form is a non-submitting preview. |
| `Change the color to green` then `Save this style` | Edit the previous page, then remember color and theme across chats. Use `Forget style` to remove the preference. |
| `Create an HTML page about fotossíntese offline` | Escaped extracts and credits from the Portuguese edition |
| `Make a study plan about fotossíntese in 5 days` | Study text, recall questions and answers. Plans support 1–30 days, plus summaries and flashcards. |

![Intune files and documentation checks](assets/entregas.png)

The Intune example scopes maintenance to component store health. Detection returns 1 only for a repairable image. The default `CheckHealth` inspects existing flags. Ask for a full scan to use `ScanHealth`. Remediation checks again, uses `RestoreHealth` if indicated and verifies the result. Code 2 requests manual review. Windows Update may be required. No automatic restart. Review signing policy, use UTF-8 and pilot in 64-bit system context. See [Microsoft Intune](https://learn.microsoft.com/en-us/intune/device-management/tools/deploy-remediations) and [DISM](https://learn.microsoft.com/en-us/powershell/module/dism/repair-windowsimage?view=windowsserver2025-ps).

Local draft files are available in the most recent 30 messages. Save study files made from web extracts before leaving the active response. A reopened conversation retains source references. Web text is kept out of program code and escaped in educational HTML. The builders cover a bounded range of requests. For other tasks Atlas can ask for details or offer research.

[Intent and source rules](../atlas_genesis/dialogue/workshop.py) · [File builders](../atlas_genesis/dialogue/recipes.py) · [Regression tests](../tests/test_workshop.py)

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
`lógica:`. Each chat owns its proof context, explicit skills and personal facts.
A proof button resolves its original answer ID within the same thread.

## Commitments in the local experiment

Start `python -m examples.monitor_lab --port 0`. Try “Monitor Piloto until 4 pm. Alert after two hours without syncing.” Select “Piloto móvel”. Use “Show goal 1”, “Pause goal 1”, “Resume goal 1” or “Cancel goal 1”. The terminal accepts `restart`, a blank line for each simulated collection and `quit` to close the temporary database. See the [complete demonstration](guia-evolucao.md).
[Guia prático em português](memoria-adaptativa.md).

## Voice

*Read answers aloud* selects a local browser voice. Dictation starts only on a button press with on-device recognition available. Check and edit the transcript before inserting it, then send it separately. When local support is missing, type your message. No audio is saved by Atlas.

When the host asks for research consent, the operation token is bound to the requesting chat. Supply the same `thread` on research start, decline and status lookup. A delayed result retains the original request ID. The local project administrator still controls shared source preferences and can inspect operational logs.

## API

The Conversation page uses these endpoints of the loopback server (same
request guards as the rest of [Atlas Lab](lab.md)):

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/chat` | `{message, lang?, thread?}` → job whose result is the reply |
| POST | `/api/chat/confirm` | `{token, lang, thread?}` consumes a one-time local confirmation |
| POST | `/api/chat` | `{answer_id, thread?, lang?}` opens a stored proof |
| POST | `/api/goals` | list, inspect or change state by ID and revision. Create through chat |
| GET | `/api/notifications?after=0` | bounded, filtered event batch and cursor |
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
