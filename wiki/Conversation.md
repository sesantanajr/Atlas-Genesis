# Conversation

[Exemplos em português](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/memoria-adaptativa.md) · [Windows app](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App) · [Full guide](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/conversation.md)

Atlas interprets a limited set of English and Portuguese phrases. Send one message at a time. The following examples illustrate different kinds of learning. Output wording and confidence can vary with the history of your database.

## Follow a goal

Open **Goals** to filter by group, number or state. [Run the sample incident](https://github.com/sesantanajr/Atlas-Genesis/wiki/Monitoring-and-Continuity) to see how the assistant asks for clarification, distinguishes an unavailable reading from an alert, checks a reported change time and confirms a recovery. A question about cancelling a goal leaves it unchanged.

## Ask for a file

[Files in chat](https://github.com/sesantanajr/Atlas-Genesis/wiki/Files-in-chat) · [Arquivos no chat](https://github.com/sesantanajr/Atlas-Genesis/wiki/Arquivos-no-chat)

Try `Build a dark HTML portfolio`, then `Change the color to green`. Drafts appear in a plain text preview with separate copy and download buttons. Check the scope of a result and review it before use.

## Search, teach and check

- `offline: fotossíntese` searches the [bundled collection](https://github.com/sesantanajr/Atlas-Genesis/wiki/Offline-Library).
- `teach: project database = SQLite` pins a shared answer. Ask `project database?` in a new conversation. Use the Library to resolve a conflicting value.
- In one conversation, send `logic: Every production server is critical.`, then `logic: web-02 is a production server.` and `logic: Is web-02 critical?`. Ask `Why?` to inspect the proof.
- A rule can support a claim, oppose it, do both or leave it open. Clearing the chat clears that notebook. Library notes are shared within the project. Personal facts, aliases and named skills stay in their own chat.
- In the synthetic lab, use “Monitor Piloto until 4 pm. Alert after two hours without syncing.” and choose the intended group. Inspect **Goals** from a second browser. The terminal controls the simulator.
- Practice an explicitly taught card with `English: ontem = yesterday`, `practice English` and `answer: yesterday`. Cards persist in this conversation until forgotten.
- [Online research](https://github.com/sesantanajr/Atlas-Genesis/wiki/Research-and-Knowledge) asks permission by default. The internet can be disabled under Knowledge.

## Teach it, name it, use it

```text
you   > transforme [1, 2, 3] em [3, 2, 1] e [4, 5] em [5, 4]
atlas > Entendi a regra.  (reverse x0)  · confiança 38% · 2.088 candidatos · busca
you   > chame isso de espelhar
atlas > Pronto! "espelhar" agora é um comando meu.
you   > espelhar [7, 8, 9]
atlas > [7, 8, 9] → [9, 8, 7]
```

The program is found by the same [Elastic Cognitive Engine](https://github.com/sesantanajr/Atlas-Genesis/wiki/Elastic-Cognitive-Engine)
and stored in [procedural memory](https://github.com/sesantanajr/Atlas-Genesis/wiki/Memory); naming it turns a
verified program into a **verb** of the conversation.

## It learns your phrases

```text
you   > organiza pra mim [3, 1, 2]
atlas > Não entendi … diga: quero dizer <um comando que eu conheço>
you   > quero dizer ordene [3, 1, 2]
atlas > Aprendi uma expressão nova: "organiza pra mim …" já vai funcionar.
you   > organiza pra mim [9, 4, 7]
atlas > [9, 4, 7] → [4, 7, 9]
```

The phrase is stored as a **pattern over its data** (the `…`), so it works
with new values. Shortcuts work too: *"quando eu disser bom dia, diga que
horas são"*. Everything learned is listed under **Learned language**,
audited and reversible ("esqueça …").

## What else

| Ask | Atlas |
|---|---|
| `lembre que a reunião é às 15h` / `quando é a reunião?` | stores a fact with time; a newer one closes the old, history kept, with a heuristic filter for secrets |
| `quanto é 15% de 240?` | safe arithmetic, words or symbols |
| `ordene`, `some`, `maiúsculas`, `sem repetidos`… | built-in verbs |
| `explique` · `certo` / `errado` | program, meaning, effort · feedback that calibrates confidence |
| `consolide` | compiles experience into abstractions through the [evolution gate](https://github.com/sesantanajr/Atlas-Genesis/wiki/Cognitive-Evolution-and-Safety) |
| `abra a calculadora` · `abra a pasta Downloads` · `abra github.com` | fixed list of apps and folders; web sites after confirmation |
| `desligue o computador` · `abra o terminal` | refused and audited |

## Limits

Desktop actions use a limited set of targets. Availability depends on the host. Avoid entering secrets. The filters cannot recognise every sensitive value. Review [security](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/security.md) before sharing a machine.
