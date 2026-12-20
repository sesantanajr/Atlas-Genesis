"""One bounded notebook per dialogue. All edits run on the existing single writer."""
from __future__ import annotations

from atlas_genesis.dialogue import Conversation, studio
from atlas_genesis.knowledge.notebook import private

HISTORY = 10


def exists(memory, thread):
    return bool(memory.ucs.db.execute("SELECT 1 FROM atlas_dialogues WHERE id=?", (thread,)).fetchone())


def valid(value):
    return "\0" not in value and not any(0xd800 <= ord(ch) <= 0xdfff for ch in value)


def read(memory, thread):
    return memory.get("canvas." + thread, {"revision": 0, "versions": []})


def erase(memory, thread, revision):
    # Keep a monotonically increasing revision to reject a stale editor even
    # after deletion and recreation. There is no user content in a tombstone.
    memory.ucs.set_meta("canvas." + thread, {"revision": revision + 1, "versions": []})


def edit(atlas, job, thread, revision, action, title, text):
    memory = atlas.memory
    if not exists(memory, thread):
        return {"status": "unknown"}
    state = read(memory, thread)
    if state["revision"] != revision:
        return {"status": "conflict"}
    if action == "delete":
        erase(memory, thread, revision)
    else:
        if private(title) or private(text):
            return {"status": "private"}
        versions = state["versions"]
        if versions and (versions[0]["title"], versions[0]["text"]) == (title, text):
            return {"status": "saved", "revision": revision}
        version = dict(revision=revision+1, title=title, text=text, at=atlas.clock())
        memory.ucs.set_meta("canvas." + thread, dict(revision=revision+1, versions=[version, *versions[:HISTORY-1]]))
        memory.ucs.db.execute("""UPDATE atlas_dialogues SET updated=?, title=CASE WHEN title='' THEN ?
                                  ELSE title END WHERE id=?""", (atlas.clock(), title[:60] or "Canvas", thread))
    memory.commit()
    return {"status": "saved", "revision": revision+1}


def analyze(atlas, job, thread, mode, text, query, lang, seed):
    conv = Conversation(atlas, thread=thread)
    return studio.execute(conv.brain, mode, text, query, lang, seed)
