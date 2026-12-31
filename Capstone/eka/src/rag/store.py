"""store.py — Step 4 of the pipeline: keep the vectors, and find the closest ones.

A vector store does two things:

    add(chunks, vectors)     keep each chunk beside its vector
    search(vector, k)        return the k chunks whose vectors are closest

For now there is one store, MemoryStore, which keeps everything in memory and
compares the question with every stored vector (the Week 6 approach). The
Qdrant and Chroma stores are added in the store lab, with the same two methods.
"""
from __future__ import annotations

import numpy as np

from src.rag.embeddings import normalise
from src.rag.types import Chunk, Hit, NoSettings


class MemoryStore:
    """Exact search over vectors held in memory."""

    def __init__(self) -> None:
        self.chunks: list[Chunk] = []
        self.vectors = np.zeros((0, 0), dtype=np.float32)    # one row per chunk

    def add(self, chunks: list[Chunk], vectors: np.ndarray) -> None:
        if len(chunks) != len(vectors):
            raise ValueError("one vector per chunk is required")

        new_vectors = normalise(np.asarray(vectors, dtype=np.float32))

        store_is_empty = len(self.chunks) == 0
        if store_is_empty:
            self.vectors = new_vectors
        else:
            self.vectors = np.vstack([self.vectors, new_vectors])

        self.chunks.extend(chunks)

    def search(self, vector: np.ndarray, k: int) -> list[Hit]:
        """The k closest chunks, best first."""
        if not self.chunks:
            return []

        question_vector = np.asarray(vector, dtype=np.float32).reshape(1, -1)
        question_vector = normalise(question_vector)[0]

        # Every vector has length 1, so this one multiplication gives the
        # cosine similarity between the question and every chunk.
        scores = self.vectors @ question_vector

        # Positions of the k highest scores. "stable" keeps equal scores in stored order.
        best_first = np.argsort(-scores, kind="stable")[:k]

        hits = []
        for rank, position in enumerate(best_first, start=1):
            hits.append(Hit(
                chunk=self.chunks[position],
                score=float(scores[position]),
                rank=rank,
            ))
        return hits

    def __len__(self) -> int:
        return len(self.chunks)


def memory_store(settings: NoSettings) -> MemoryStore:
    """Make a new, empty in-memory store. It has nothing to set."""
    return MemoryStore()
