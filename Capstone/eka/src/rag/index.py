"""index.py — build the index: chunk every document, embed the chunks, store the vectors.

This is the part of the pipeline that runs once, before any question is asked:

    Step 1  chunk     cut every document into chunks
    Step 2  embed     turn every chunk into a vector
    Step 3  store     put the chunks and their vectors in the vector store

Which chunker, embedder and store are used comes from the configuration.

Step 2 is the slow, paid one, so its work is kept: a chunk that was embedded
before is not embedded again (see embedding_cache.py).
"""
from __future__ import annotations

import numpy as np

from src.pipeline.calls import CallRecorder
from src.rag.embedding_cache import EmbeddingCache, cache_key, embedder_name
from src.rag.types import Chunk, Document, Index, Settings
from src.workbench.config import PipelineConfig
from src.workbench.menu import Method
from src.workbench.projects import embedding_cache_db


def build_index(documents: list[Document], config: PipelineConfig,
                recorder: CallRecorder) -> Index:
    chunker, chunk_settings = config.method_and_settings("chunk")
    embedder, embed_settings = config.method_and_settings("embed")
    store_maker, store_settings = config.method_and_settings("store")

    # Step 1: chunk every document.
    chunks: list[Chunk] = []
    for document in documents:
        chunks += chunker.function(document, chunk_settings)

    if not chunks:
        raise ValueError("The chunker produced no chunks.")

    # Step 2: embed every chunk, using again the vectors that were made before.
    chunk_texts = [chunk.text for chunk in chunks]
    with EmbeddingCache(embedding_cache_db()) as cache:
        vectors, reused = embed_or_reuse(chunk_texts, embedder, embed_settings, recorder, cache)

    # The same embedder, with the same settings, is kept in the index:
    # a question must be embedded exactly the way the chunks were.
    def embed(texts: list[str], recorder: CallRecorder) -> np.ndarray:
        return embedder.function(texts, embed_settings, recorder)

    # Step 3: store the chunks beside their vectors.
    store = store_maker.function(store_settings)
    store.add(chunks, vectors)

    stats = chunk_statistics(chunks)
    stats["embeddings_reused"] = reused
    stats["embeddings_built"] = len(chunks) - reused
    # Every store so far lives in memory and is filled again by each run.
    # A store that stays on disk can be used again; it will say "reused" here.
    stats["store"] = "built"

    return Index(chunks=chunks, store=store, embed=embed, stats=stats)


# ─── Step 2 in detail ───────────────────────────────────────────────────────

def embed_or_reuse(texts: list[str], embedder: Method, settings: Settings,
                   recorder: CallRecorder, cache: EmbeddingCache) -> tuple[np.ndarray, int]:
    """One vector per text, in the order of the texts, and how many of them were reused.

        Step 1  look every text up in the cache
        Step 2  embed the texts that were not found, and keep their vectors
        Step 3  put all the vectors in the order of the texts

    When every text is found, the embedder is not called at all.
    """
    name = embedder_name(embedder.name, settings)
    keys = [cache_key(name, text) for text in texts]

    # Step 1: look every text up.
    vector_of: dict[str, np.ndarray] = {}       # key → vector
    for key in keys:
        found = cache.find(key)
        if found is not None:
            vector_of[key] = found

    reused = sum(1 for key in keys if key in vector_of)

    # Step 2: embed what was not found. Two chunks with the same text share a key,
    # so that text is sent once.
    missing: dict[str, str] = {}                # key → text
    for key, text in zip(keys, texts):
        if key not in vector_of:
            missing[key] = text

    if missing:
        new_vectors = embedder.function(list(missing.values()), settings, recorder)

        # The run uses the vectors as the cache stores them (32-bit numbers),
        # so a later run that reuses them works with exactly the same numbers.
        new_vectors = np.asarray(new_vectors, dtype=np.float32)

        made = dict(zip(missing, new_vectors))
        cache.keep(name, made)
        vector_of.update(made)

    # Step 3: one row per text.
    vectors = np.vstack([vector_of[key] for key in keys])
    return vectors, reused


def chunk_statistics(chunks: list[Chunk]) -> dict:
    """How many chunks there are, and how long they are in characters."""
    lengths = [len(chunk.text) for chunk in chunks]
    return {
        "n_chunks": len(chunks),
        "chars_avg": round(sum(lengths) / len(lengths), 1),
        "chars_min": min(lengths),
        "chars_max": max(lengths),
    }
