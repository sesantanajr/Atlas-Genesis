# Offline Library and personal notes · 0.9.0

[Português](https://github.com/sesantanajr/Atlas-Genesis/wiki/Biblioteca-pt-BR) · [Installation](https://github.com/sesantanajr/Atlas-Genesis/wiki/Windows-App) · [Technical reference](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/offline-library.md)

The Windows installer includes 1,111,309 Portuguese article introductions from a [November 2023 Wikipedia snapshot](https://huggingface.co/datasets/wikimedia/wikipedia/tree/b04c8d1ceb2f5cd4588862100d08de323dccfbaa/20231101.pt). The collection is a read-only SQLite database of about 923 MB. A source checkout requires a [separate build](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/offline-library.md#build-the-collection). [Credits](https://github.com/sesantanajr/Atlas-Genesis/blob/main/packaging/offline/CREDITOS.txt)

![Offline search](https://raw.githubusercontent.com/sesantanajr/Atlas-Genesis/main/docs/assets/biblioteca.png)

## Search

Send `offline: fotossíntese` or enter `sistema solar` in **Library**. FTS5 indexes titles and the first 350 characters. The app decompresses matching entries of up to 1,800 characters. Chat returns a shorter excerpt with the date and a source link. Opening the link needs internet access. Articles may be incomplete or outdated.

Ratings change the result order for that query. The effect fades over time. **Clear ratings** resets those preferences. To use only local research choose **Knowledge → Internet → Off**.

## Teach a personal answer

| Action | Example | Retention |
| --- | --- | --- |
| Observe | `observe: meeting room = Room 3` | 7 days, or 14 for a matching interest |
| Confirm | Repeat that observation at least 24 hours later, before expiry | 120 days |
| Pin | `teach: project database = SQLite` | Until you delete or revise it |
| Recall | `project database?` | Reading a note never confirms it |
| Review | `teach: project database = PostgreSQL` | Conflicting versions are suspended until you choose one |
| Delete | `forget note: project database` | Deletes this note. Chat history is separate |

**Load text** accepts TXT or Markdown files of up to 3,600 characters. Check the text before saving. Personal notes are shared across chats and stored unencrypted on your device. Avoid secrets. [Memory](https://github.com/sesantanajr/Atlas-Genesis/wiki/Memory) · [Research and Knowledge](https://github.com/sesantanajr/Atlas-Genesis/wiki/Research-and-Knowledge)
