# Conversation — a language that grows

Atlas Genesis 0.2 can be **talked to and given commands**, in Portuguese or
English: the *Conversation* page of the app and the `atlas` terminal command.
Since 0.3 it also **researches** what it does not know and learns from your
corrections — see [Research and Knowledge](Research-and-Knowledge).
There is no language model inside. The conversation is symbolic,
deterministic and local, and **every answer says how the message was
understood** (intent, rule, reading confidence).

## Teach it, name it, use it

```text
you   > transforme [1, 2, 3] em [3, 2, 1] e [4, 5] em [5, 4]
atlas > Entendi a regra.  (reverse x0)  · confiança 38% · 2.088 candidatos · busca
you   > chame isso de espelhar
atlas > Pronto! "espelhar" agora é um comando meu.
you   > espelhar [7, 8, 9]
atlas > [7, 8, 9] → [9, 8, 7]
```

The program is found by the same [Elastic Cognitive Engine](Elastic-Cognitive-Engine)
and stored in the same [Memory](Memory) as everything else; naming it turns a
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
| `lembre que a reunião é às 15h` / `quando é a reunião?` | stores a fact with time; a newer one closes the old, history kept; refuses secrets |
| `quanto é 15% de 240?` | safe arithmetic, words or symbols |
| `ordene`, `some`, `maiúsculas`, `sem repetidos`… | built-in verbs |
| `explique` · `certo` / `errado` | program, meaning, effort · feedback that calibrates confidence |
| `consolide` | compiles experience into abstractions through the [evolution gate](Cognitive-Evolution-and-Safety) |
| `abra a calculadora` · `abra a pasta Downloads` · `abra github.com` | fixed list of apps and folders; web sites after confirmation |
| `desligue o computador` · `abra o terminal` | refused and audited |

## Optional language bridge

For free-form small talk, messages Atlas does not understand can go to a model
**you run on the same computer** with Ollama — off by default, loopback only,
labelled, and unable to execute anything.

<p align="center">
  <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/AtlasGenesis-0.3.0-x64-en-US.msi"><img src="https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/download-msi-en.svg" alt="Download Atlas Genesis 0.3.0 for Windows (MSI x64, English)" width="340"></a>
  <br>
  <sub><a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/AtlasGenesis-0.3.0-x64-pt-BR.msi">Portuguese installer</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases/download/v0.3.0/SHA256SUMS.txt">SHA256SUMS</a> · <a href="https://github.com/sesantanajr/Atlas-Genesis/releases">All releases</a></sub>
</p>

Full guide: [docs/conversation.md](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/conversation.md) ·
Decision: [ADR-0012](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/adr/0012-conversation-and-windows-app.md) ·
Install on Windows: [Windows App](Windows-App)
