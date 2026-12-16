# Offline library and personal memory

[Português](memoria-adaptativa.md) · [Windows installation](windows-app.md) · [Conversation](conversation.md) · [Web research](research.md)

Atlas Genesis 0.8.0 has three separate places to look for information. The Library searches an installed reference edition. The personal notebook stores what you teach. Public web research uses a temporary index with a separate permission setting. The software uses no generative model.

## Look up a subject

1. In **Knowledge → Internet**, choose **Off** to disable web research.
2. In Conversation, send `offline: fotossíntese`. Open **Library** to read a longer extract, review the source and check the edition date. Opening the external article requires a connection.
3. Try `compare energia solar e energia eólica` to see two extracts and their common terms when available. This comparison does not verify that the articles are accurate.
4. Rate a result to influence the order on subsequent searches. One vote per query hash and article ID is kept, with decreasing weight, for up to 180 days. The limit is 4,096 associations. Clear votes to remove them.

![Offline library](assets/biblioteca.png)

Both Windows installers include **1,111,309 Portuguese article introductions** from the [1 November 2023 edition](https://huggingface.co/datasets/wikimedia/wikipedia/tree/b04c8d1ceb2f5cd4588862100d08de323dccfbaa/20231101.pt). The read-only SQLite database is **922,771,456 bytes**. Its FTS5 index covers titles and the first 350 characters. The reader decompresses selected introductions up to 1,800 characters. Chat displays shorter extracts. Some leads are incomplete and facts may have changed. Each entry links to the original and its revision history. See [credits and sharing terms](../packaging/offline/CREDITOS.txt).

## Decide what to remember

| Message or action | Result |
| --- | --- |
| `observação: local da reunião = sala 3` | Start a provisional note for 7 days, or 14 for a matching interest. |
| Repeat the same observation after at least 24 hours and before expiry | Retain it for 120 days. Merely reading it does not confirm it. |
| `teach: project database = SQLite` | Pin a shared answer until it is removed or revised. |
| `project database?` | Read it back from a different conversation. |
| `teach: project database = PostgreSQL` | Pause the answer. Choose the previous or incoming version in Library. |
| `forget note: project database` | Remove that note. The chat record has a separate lifetime. |

![Reviewing a personal note](assets/lembrancas.png)

The provisional queue holds up to 512 observations without conflicts. Importing a TXT or Markdown file copies up to 3,600 characters into the form for review. Atlas does not monitor the original file. Retention measures probable usefulness. It cannot establish the truth of a statement.

Try `aprenda: Atlas depende de API`, then `aprenda: API depende de banco` and `dependências: Atlas`. The chain follows one confirmed prerequisite per key, up to 12 links. Cycles and unresolved values stop traversal. Explicit logic rules have a separate, per-chat notebook.

## Back up and update

Close Atlas before copying the Windows user folder `%LOCALAPPDATA%\AtlasGenesis`. The personal database is `atlas-lab.db`. It is unencrypted. Keep backups private and avoid entering secrets. Deleting a conversation clears its history and logic notebook. Shared notes, facts, skills, preferences and audit entries have separate lifetimes.

The edition installed under `app\atlas_genesis\knowledge\ptwiki.sqlite3` is independent of personal data. Updating the installer can replace the reference edition. Idle web review only revisits eligible routes. It does not download a new encyclopedia or install software.

## Build the collection

A source checkout works without the generated encyclopedia. The [builder](../packaging/offline/build.py) verifies the SHA-256 of six pinned Parquet files before use. On a preparation machine with Python 3.12, SQLite FTS5, curl, internet access and several GB free, run these commands from the repository root on Linux. The first download totals about 1.58 GB. DuckDB is a build dependency only.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install duckdb==1.4.4
.venv/bin/python packaging/offline/build.py --output atlas_genesis/knowledge/ptwiki.sqlite3
python3 -m atlas_lab
```

Open `http://127.0.0.1:8765/`. Check the entry count under Library and try an offline query. For a disconnected checkout, copy the resulting database to the same path and keep the [credits](../packaging/offline/CREDITOS.txt) with the edition. The generated database stays out of Git. If no edition is found, check the path and FTS5 support. The personal notebook works independently.

## Local API

The [server](../atlas_lab/server.py) applies the [Atlas Lab request guards](lab.md#security-model). It binds to loopback for a single user. Do not expose it to a public network.

| Request | Body or result |
| --- | --- |
| `GET /api/library` | Edition status and notebook view |
| `POST /api/library/search` | `{"query":"fotossíntese"}` with up to 180 characters |
| `POST /api/library` | `{"action":"pin","title":"project database","value":"SQLite"}` or `observe`. Title up to 160 characters and value up to 3,600. |
| `POST /api/library` | `keep`, `replace` or `delete` as the action with the note's current integer `id` and `revision` |
| `POST /api/library` | `vote` with `query`, article `id` and boolean `helpful`, or `clear_votes` with no other fields |

See the [reader](../atlas_genesis/knowledge/library.py), [notebook](../atlas_genesis/knowledge/notebook.py), [portable policy](../atlas_genesis/knowledge/adaptive.py), [native policy](../native/policy.rs) and [offline tests](../tests/test_offline.py).
