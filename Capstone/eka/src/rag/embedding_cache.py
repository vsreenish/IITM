"""embedding_cache.py — an embedding that was made once is kept, and used again.

Embedding is the slow, paid step of building an index: every chunk is sent to
a model. So the first time a chunk is embedded, its vector is written to a
file. The next run looks every chunk up in that file first, and sends the
model only the chunks that are not there.

A vector is kept under a key made from the two things it depends on:

    the embedder    which method, with which settings
    the text        the chunk, exactly as it was embedded

That one rule covers every case:

    same chunks, new retrieval or answer settings    every vector is found
    one document was edited                          only its chunks are embedded
    a different way of chunking                      the chunks that changed are embedded
    a different embedder, or a changed setting       nothing is found; all are embedded

The file is .cache/embedding_cache.db (SQLite), with one table:

    embeddings    one row per kept vector: its key, its embedder, the vector

    with EmbeddingCache(embedding_cache_db()) as cache:
        vector = cache.find(key)                 # None if it is not there
        cache.keep(embedder, {key: vector})

Unlike a run, a kept vector is not evidence. It can be deleted at any time;
the next run makes it again.

Questions are not kept here. A question is embedded every time it is asked, so
that the latency of a run is what a user would wait.
"""
from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

import numpy as np

from src.rag.types import Settings

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS embeddings (
    key       TEXT PRIMARY KEY,
    embedder  TEXT NOT NULL,
    vector    BLOB NOT NULL
);
CREATE INDEX IF NOT EXISTS embeddings_by_embedder ON embeddings (embedder);
"""


# ─── Naming what a vector depends on ────────────────────────────────────────

def embedder_name(method_name: str, settings: Settings) -> str:
    """An embedder with its settings, as one line: "fake-hash · delay_ms 5.0, dim 512".

    Every setting is part of the name. A setting that does not change the
    vectors (such as the stand-in's delay) therefore starts a new set of kept
    vectors too. That costs a little work, and can never give a wrong vector.
    """
    values = settings.model_dump(mode="json")
    if not values:
        return method_name

    written = ", ".join(f"{name} {value}" for name, value in sorted(values.items()))
    return f"{method_name} · {written}"


def cache_key(embedder: str, text: str) -> str:
    """A fingerprint of an embedder and a text: the same two always give the same key.

    SHA-256 turns any text into 64 characters. Change one letter of the text,
    or one setting of the embedder, and the key is a different one.
    """
    return hashlib.sha256(f"{embedder}\n{text}".encode()).hexdigest()


# ─── The file of kept vectors ───────────────────────────────────────────────

class EmbeddingCache:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.database = sqlite3.connect(self.path)
        self.database.executescript(CREATE_TABLE)

    def close(self) -> None:
        self.database.close()

    # These two let the cache be used as "with EmbeddingCache(path) as cache:",
    # which closes it at the end of the block even if something goes wrong.
    def __enter__(self) -> "EmbeddingCache":
        return self

    def __exit__(self, *error_details) -> None:
        self.close()

    def find(self, key: str) -> np.ndarray | None:
        """The vector kept under this key, or None if there is none."""
        row = self.database.execute(
            "SELECT vector FROM embeddings WHERE key = ?", (key,)).fetchone()
        if row is None:
            return None
        return np.frombuffer(row[0], dtype=np.float32)

    def keep(self, embedder: str, vectors: dict[str, np.ndarray]) -> None:
        """Write vectors to the file, each under its key: all of them, or none of them.

        A vector is stored as 32-bit numbers, four bytes each.
        """
        rows = []
        for key, vector in vectors.items():
            as_bytes = np.asarray(vector, dtype=np.float32).tobytes()
            rows.append((key, embedder, as_bytes))

        with self.database:     # one transaction
            self.database.executemany("INSERT OR REPLACE INTO embeddings VALUES (?, ?, ?)", rows)

    def summary(self) -> list[dict]:
        """What is kept, one line per embedder: how many vectors, and how many bytes."""
        rows = self.database.execute(
            "SELECT embedder, COUNT(*), SUM(LENGTH(vector)) FROM embeddings "
            "GROUP BY embedder ORDER BY embedder").fetchall()
        return [{"embedder": embedder, "vectors": vectors, "bytes": size}
                for embedder, vectors, size in rows]

    def delete(self, embedder: str) -> int:
        """Delete every vector one embedder made. Returns how many there were."""
        with self.database:
            deleted = self.database.execute(
                "DELETE FROM embeddings WHERE embedder = ?", (embedder,))
        return deleted.rowcount
