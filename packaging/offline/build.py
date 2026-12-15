"""Create the read-only Portuguese reference library. Build-time tools only."""
import argparse
import hashlib
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time
import unicodedata
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[2]
BASE = "https://huggingface.co/datasets/wikimedia/wikipedia/resolve/b04c8d1ceb2f5cd4588862100d08de323dccfbaa/20231101.pt/"
PARTS = (
    "059136d457150f9c033a4bdfb7fbea2eef2b6e58e03e2c0cb8275144ce99fb34",
    "5e9b4476c0d69b0bffdcf76529de424dfda9510e3a6867676e5d482e6c70f1be",
    "d136dc9359e96408ed739bedc3c7da0bb4ee4481597299eb5d4170b36d1fca9c",
    "786f1ee2e400298e4b0889de8eef4d8bc465629cf773970a84adb520ae900e4f",
    "181d7004d5cedf4704ec5baa5c1c549520634234e3bdf7ea9aa8cfeb0f505cbc",
    "5d60245e7e8c8176e2b9f7f0ed5ba5dcf4eb748bb94f852582ccac01d7ec72fd",
)
READER = "https://files.pythonhosted.org/packages/d2/b1/fd5c37c53d45efe979f67e9bd49aaceef640147bb18f0699a19edd1874d6/duckdb-1.4.4-cp314-cp314-win_amd64.whl"
READER_SHA = "59c8d76016dde854beab844935b1ec31de358d4053e792988108e995b18c08e7"
SCHEMA = """
CREATE TABLE articles(id INTEGER PRIMARY KEY, title TEXT NOT NULL, lookup TEXT NOT NULL, body BLOB NOT NULL);
CREATE VIRTUAL TABLE lookup_text USING fts5(title, lead, content='', detail=column,
                                           tokenize='unicode61 remove_diacritics 2');
CREATE TABLE edition(format INTEGER, snapshot TEXT, entries INTEGER, source TEXT);
"""
SPACES = re.compile(r"\s+")
ACCENTS = {i: None for i in range(0x300, 0x370)}


def checked(path, digest):
    if not path.is_file():
        return False
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(2 ** 20), b""):
            h.update(block)
    return h.hexdigest() == digest


def download(url, target, digest, offline):
    if not checked(target, digest):
        if offline:
            raise ValueError("Missing or invalid cached file " + str(target))
        print("Downloading", target.name, flush=True)
        part = target.with_suffix(".part")
        subprocess.run(["curl.exe" if sys.platform == "win32" else "curl", "--fail", "--silent",
                        "--show-error", "--location", "--proto", "=https", "--proto-redir", "=https",
                        "--connect-timeout", "25", "--max-time", "720", "--retry", "3",
                        "--output", str(part), url], check=True)
        if not checked(part, digest):
            raise ValueError("SHA-256 verification failed for " + target.name)
        part.replace(target)
    return target


def reader(base, offline):
    if sys.platform == "win32" and sys.version_info[:2] == (3, 14):
        wheel = download(READER, base / "reader.whl", READER_SHA, offline)
        with zipfile.ZipFile(wheel) as f:
            f.extract("_duckdb.cp314-win_amd64.pyd", base)
        sys.path.insert(0, str(base))
    import _duckdb
    if _duckdb.__version__ != "1.4.4":
        raise RuntimeError("Use duckdb==1.4.4 in the build environment")
    return _duckdb.connect(config={"threads": "2", "memory_limit": "768MB"})


def add_batch(conn, rows):
    docs, terms = [], []
    for article_id, title, text in rows:
        lead = SPACES.sub(" ", text).strip()
        if not title or len(lead) < 45:
            continue
        if len(lead) > 1800:
            pos = lead.rfind(". ", 1150, 1799)
            lead = lead[:pos + 1] if pos >= 0 else lead[:1800].rsplit(" ", 1)[0] + "…"
        key = unicodedata.normalize("NFD", title.casefold()).translate(ACCENTS)
        docs.append((article_id, title, key, zlib.compress(lead.encode("utf-8"), 3)))
        terms.append((article_id, title, lead[:350]))
    conn.executemany("INSERT INTO articles VALUES(?,?,?,?)", docs)
    conn.executemany("INSERT INTO lookup_text(rowid,title,lead) VALUES(?,?,?)", terms)
    return len(docs)


def build(base, output, offline):
    start = time.monotonic()
    base.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    src = reader(base, offline)
    temp = output.with_suffix(".building")
    temp.unlink(missing_ok=True)
    db = sqlite3.connect(temp)
    n = 0
    try:
        db.executescript("PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; PRAGMA cache_size=-131072;"
                         "PRAGMA temp_store=MEMORY; PRAGMA page_size=4096;" + SCHEMA)
        for idx, sha in enumerate(PARTS):
            name = f"train-{idx:05}-of-00006.parquet"
            path = download(BASE + name, base / name, sha, offline)
            q = src.execute("SELECT id::BIGINT,title,left(text,2048) FROM read_parquet(?)", [str(path)])
            while batch := q.fetchmany(3000):
                n += add_batch(db, batch)
            db.commit()
            print(f"Part {idx+1}/6, {n:,} articles, {time.monotonic()-start:.1f}s", flush=True)
        db.execute("CREATE INDEX by_title ON articles(lookup)")
        db.execute("INSERT INTO lookup_text(lookup_text) VALUES('optimize')")
        db.execute("INSERT INTO lookup_text(lookup_text) VALUES('integrity-check')")
        db.execute("INSERT INTO edition VALUES(1,'2023-11-01',?,?)", (n, BASE))
        db.commit()
        # A segment merge leaves empty pages. Compact before packaging.
        db.execute("VACUUM")
        if n < 1_000_000 or db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise RuntimeError("Incomplete or damaged library")
        for title in ("brasil", "fotossintese", "sqlite", "sistema solar"):
            assert db.execute("SELECT 1 FROM articles WHERE lookup=?", (title,)).fetchone(), title
    finally:
        src.close()
        db.close()
    temp.replace(output)
    print(f"Library ready. {n:,} entries. {output.stat().st_size:,} bytes.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=ROOT / "build/cache/offline")
    parser.add_argument("--output", type=Path, default=ROOT / "build/cache/ptwiki.sqlite3")
    parser.add_argument("--cache-only", action="store_true")
    args = parser.parse_args()
    build(args.cache.resolve(), args.output.resolve(), args.cache_only)
